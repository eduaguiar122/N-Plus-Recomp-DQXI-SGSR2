#!/usr/bin/env python3
"""Tests for sgsr2/device/dqxi_sgsr2_apk.py on synthetic APKs made by N+'s own mkapk.py (no game data).
Run: python3 -m unittest sgsr2/tests/test_apk_tool.py   (standard library only; generates throwaway RSA keys)"""
import importlib.util
import json
import struct
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

DEVICE = Path(__file__).resolve().parents[1] / 'device'
spec = importlib.util.spec_from_file_location('tool', DEVICE / 'dqxi_sgsr2_apk.py')
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)


def fake_elf(*markers):
    head = bytearray(64)
    head[:7] = b'\x7fELF\x02\x01\x01'
    struct.pack_into('<H', head, 18, 183)
    return bytes(head) + b'\0' * 4096 + b''.join(markers)


SGSR2_HOST = fake_elf(b'[vk] SGSR2: on (hook nplus-3.7.6-2026-12-09.1, x)', b' fs=bf89a9ea913b4025 view=...')


class ApkTool(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.dir = Path(cls.tmp.name)
        cls.key = cls.dir / 'signing-key.json'
        cls.other_key = cls.dir / 'other-key.json'
        cls.apk = cls.make_apk('port.apk', cls.key, '01006C300E9F0000', fake_elf(b'original engine'))
        cls.make_apk('other.apk', cls.other_key, '01006C300E9F0000', fake_elf(b'x'))   # creates other_key
        cls.not_dqxi = cls.make_apk('notdqxi.apk', cls.key, '0100000000010000', fake_elf(b'y'))
        cls.host = cls.dir / 'libdmhost-sgsr2.so'
        cls.host.write_bytes(SGSR2_HOST)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    @classmethod
    def make_apk(cls, name, key, title, so_bytes):
        so = cls.dir / (name + '.so')
        so.write_bytes(so_bytes)
        compat = cls.dir / (name + '.compat')
        compat.write_text('3227f75530a6555e58ce01876bfcd4f3c20270fdb86c35d8230f0afff10fadfa\n')
        romfs = cls.dir / (name + '.romfs')
        romfs.write_bytes(b'pretend game asset ' * 100)
        out = cls.dir / name
        subprocess.run([sys.executable, str(DEVICE / 'nplus_apk' / 'mkapk.py'), str(so), str(out), str(key),
                        '--package', 'org.nx2a.dragonquestxide.mobile.test', '--lib', 'dmhost', '--title-id', title,
                        '--version-code', '262145', '--version-name', '1.0.4', '--release',
                        '--asset', 'nx2-compatible-hosts.txt=' + str(compat), '--asset', 'pretend.bin=' + str(romfs)],
                       check=True, capture_output=True)
        return out

    def build(self, out, key=None, host=None, apk=None, unknown=True):
        argv = ['build', '--apk', str(apk or self.apk), '--key', str(key or self.key), '--host', str(host or self.host),
                '--out', str(out)] + (['--allow-unknown-source'] if unknown else [])
        args = tool.argparse.Namespace(apk=argv[2], key=argv[4], host=argv[6], out=argv[8], allow_unknown_source=unknown)
        return tool.build(args)

    def test_inspect_reads_identity_and_signer(self):
        info = tool.inspect(self.apk)
        self.assertEqual(info['title_id'], '01006C300E9F0000')
        self.assertEqual(info['version_code'], 262145)
        cert = bytes.fromhex(json.loads(self.key.read_text())['cert'])
        self.assertEqual(info['signer_sha256'], tool.sha256(cert))

    def test_build_keeps_signer_and_everything_but_the_engine(self):
        out = self.dir / 'out-ok'
        r = self.build(out)
        orig = tool.inspect(self.apk)
        for name, code, host in (('dqxi-sgsr2.apk', 262146, tool.sha256(SGSR2_HOST)),
                                 ('dqxi-restore.apk', 262147, orig['host_sha256'])):
            info = tool.inspect(out / name)
            self.assertEqual(info['signer_sha256'], orig['signer_sha256'])
            self.assertEqual(info['version_code'], code)
            self.assertEqual(info['host_sha256'], host)
            self.assertIn(orig['host_sha256'], info['compat_hosts'])
            with zipfile.ZipFile(self.apk) as a, zipfile.ZipFile(out / name) as b:
                self.assertEqual(a.read('assets/pretend.bin'), b.read('assets/pretend.bin'))
            self.assertEqual(r[name]['host_sha256'], host)
        text = (out / 'receipt.json').read_text()
        key = json.loads(self.key.read_text())
        self.assertNotIn(key['d'], text)
        self.assertNotIn('"d"', text)
        self.assertEqual(sorted(p.name for p in out.iterdir()), ['dqxi-restore.apk', 'dqxi-sgsr2.apk', 'receipt.json'])

    def test_backup_collection_selects_the_matching_key(self):
        backup = self.dir / 'backup.json'
        entries = [{'key': json.loads(p.read_text()), 'packages': []} for p in (self.other_key, self.key)]
        backup.write_text(json.dumps({'format': 'n-plus-signing-keys', 'version': 1, 'entries': entries}))
        r = self.build(self.dir / 'out-backup', key=backup)
        self.assertEqual(r['input']['signer_sha256'], tool.inspect(self.apk)['signer_sha256'])

    def test_wrong_key_is_refused_and_nothing_written(self):
        out = self.dir / 'out-wrongkey'
        with self.assertRaises(tool.Refused):
            self.build(out, key=self.other_key)
        self.assertFalse(any(out.glob('*.apk')) if out.exists() else False)

    def test_unknown_source_engine_needs_the_flag(self):
        with self.assertRaises(tool.Refused):
            self.build(self.dir / 'out-unknown', unknown=False)

    def test_host_without_sgsr2_markers_is_refused(self):
        bad = self.dir / 'plain.so'
        bad.write_bytes(fake_elf(b'nothing'))
        with self.assertRaises(tool.Refused):
            self.build(self.dir / 'out-badhost', host=bad)

    def test_other_game_is_refused(self):
        with self.assertRaises(tool.Refused):
            self.build(self.dir / 'out-notdqxi', apk=self.not_dqxi)

    def test_tampered_apk_fails_v2_verification(self):
        data = bytearray(self.apk.read_bytes())
        i = data.find(b'pretend game asset')
        data[i] ^= 1
        bad = self.dir / 'tampered.apk'
        bad.write_bytes(bytes(data))
        with self.assertRaises(tool.Refused):
            tool.verify_v2(bad)


if __name__ == '__main__':
    unittest.main()
