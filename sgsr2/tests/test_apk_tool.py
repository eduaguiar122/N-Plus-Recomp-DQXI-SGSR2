#!/usr/bin/env python3
"""Tests for sgsr2/device/dqxi_sgsr2_apk.py on synthetic APKs made by N+'s own mkapk.py (no game data).
Run: python3 -m unittest sgsr2/tests/test_apk_tool.py   (standard library only; generates throwaway RSA keys)"""
import importlib.util
import json
import os
import struct
import subprocess
import sys
import tempfile
import unittest
import unittest.mock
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

    def build(self, out, key=None, host=None, apk=None, unknown=True, debuggable=False):
        args = tool.argparse.Namespace(apk=str(apk or self.apk), key=str(key or self.key), host=str(host or self.host), out=str(out),
                                       allow_unknown_source=unknown, debuggable=debuggable)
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


# ======================================================================================================================
# build --debuggable: the mission's cases 1-18 on synthetic ports (mkapk.py release ports, and ports written by
# tests/axml_fixtures.py with debuggable false / true / absent). aapt2 and apksigner, when found, read the results independently.
# ======================================================================================================================
sys.path.insert(0, str(Path(__file__).resolve().parent))
import axml_fixtures as fx  # noqa: E402

AAPT2, APKSIGNER = fx.build_tool('aapt2'), fx.build_tool('apksigner')
ORIGINAL_HOST = fx.fake_elf_build_id('830f73b18bbc8b75aa55', b'original engine of the port')
SGSR2_HOST_ID = fx.fake_elf_build_id('b79475ef6d4e0235cc66', b'[vk] SGSR2: on (hook nplus-3.7.6-2026-12-09.1, x)', b' fs=bf89a9ea913b4025 view=...')
SKIP = {'AndroidManifest.xml', tool.HOST, tool.COMPAT}


def entries(apk):
    with zipfile.ZipFile(apk) as z:
        return {i.filename: z.read(i) for i in z.infolist() if not i.filename.startswith('META-INF/')}


def manifest_of(apk):
    with zipfile.ZipFile(apk) as z:
        return z.read('AndroidManifest.xml')


class DebuggableApk(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.dir = Path(cls.tmp.name)
        cls.key_path = cls.dir / 'signing-key.json'
        cls.other_key_path = cls.dir / 'other-key.json'
        cls.key = fx.new_key()
        cls.other_key = fx.new_key()
        cls.key_path.write_text(json.dumps(cls.key))
        cls.other_key_path.write_text(json.dumps(cls.other_key))
        cls.host = cls.dir / 'libdmhost-sgsr2.so'
        cls.host.write_bytes(SGSR2_HOST_ID)
        cls.ports = {}
        for name, dbg in (('false', False), ('true', True), ('absent', None)):
            cls.ports[name] = fx.make_apk(cls.dir / ('port-%s.apk' % name), fx.manifest(fx.tree(fx.app_attrs(dbg))), cls.key, ORIGINAL_HOST)
        cls.ports['utf8-absent'] = fx.make_apk(cls.dir / 'port-utf8.apk', fx.manifest(fx.tree(fx.app_attrs(None)), utf8=True), cls.key, ORIGINAL_HOST)
        # N+'s own writer (mkapk.py --release: debuggable=false), as real ports are made
        so = cls.dir / 'orig.so'
        so.write_bytes(ORIGINAL_HOST)
        cls.ports['mkapk'] = cls.dir / 'port-mkapk.apk'
        subprocess.run([sys.executable, '-B', str(DEVICE / 'nplus_apk' / 'mkapk.py'), str(so), str(cls.ports['mkapk']), str(cls.key_path),
                        '--package', fx.PKG, '--lib', 'dmhost', '--title-id', fx.TITLE, '--version-code', '262145', '--version-name', '1.0.4',
                        '--release'], check=True, capture_output=True)
        cls.out = {}
        for name in cls.ports:
            cls.out[name] = cls.dir / ('out-' + name)
            cls.receipt = cls.run_build(cls.ports[name], cls.out[name], debuggable=True)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    @classmethod
    def run_build(cls, apk, out, key=None, debuggable=True, host=None):
        args = tool.argparse.Namespace(apk=str(apk), key=str(key or cls.key_path), host=str(host or cls.host), out=str(out),
                                       allow_unknown_source=True, debuggable=debuggable)
        return tool.build(args)

    def dbg_apk(self, name):
        return self.out[name] / 'dqxi-sgsr2-debuggable.apk'

    def restore_apk(self, name):
        return self.out[name] / 'dqxi-restore.apk'

    def aapt2_debuggable(self, apk):
        """The debuggable state as the official aapt2 reads it from the final file: True / False / None (attribute absent)."""
        if not AAPT2:
            return 'skip'
        badging = fx.aapt2_badging(apk)
        tree = fx.aapt2_xmltree(apk)
        attr = [ln.strip() for ln in tree.splitlines() if ':debuggable(0x0101000f)=' in ln]
        self.assertLessEqual(len(attr), 1)
        state = None if not attr else attr[0].endswith('=true')
        self.assertEqual('application-debuggable' in badging.splitlines(), state is True)
        return state

    # ---- cases 1, 2, 3, 16, 17 ----
    def test_case1_16_17_false_port(self):
        for name in ('false', 'mkapk'):
            with self.subTest(name):
                self.assertEqual(sorted(p.name for p in self.out[name].iterdir()), ['dqxi-restore.apk', 'dqxi-sgsr2-debuggable.apk', 'receipt.json'])
                self.assertIs(tool.inspect(self.ports[name])['debuggable'], False)
                self.assertIs(tool.inspect(self.dbg_apk(name))['debuggable'], True)
                self.assertIs(tool.ax.debuggable(manifest_of(self.dbg_apk(name))), True)
                self.assertIs(tool.inspect(self.restore_apk(name))['debuggable'], False)
                if AAPT2:
                    self.assertIs(self.aapt2_debuggable(self.dbg_apk(name)), True)
                    self.assertIs(self.aapt2_debuggable(self.restore_apk(name)), False)
                r = json.loads((self.out[name] / 'receipt.json').read_text())
                self.assertEqual((r['input']['debuggable'], r['dqxi-sgsr2-debuggable.apk']['debuggable'], r['dqxi-restore.apk']['debuggable']),
                                 (False, True, False))

    def test_case2_true_port(self):
        self.assertIs(tool.inspect(self.dbg_apk('true'))['debuggable'], True)
        self.assertIs(tool.inspect(self.restore_apk('true'))['debuggable'], True)
        if AAPT2:
            self.assertIs(self.aapt2_debuggable(self.dbg_apk('true')), True)
            self.assertIs(self.aapt2_debuggable(self.restore_apk('true')), True)

    def test_case3_absent_port(self):
        for name in ('absent', 'utf8-absent'):
            with self.subTest(name):
                self.assertIsNone(tool.inspect(self.ports[name])['debuggable'])
                self.assertIs(tool.inspect(self.dbg_apk(name))['debuggable'], True)
                self.assertIsNone(tool.inspect(self.restore_apk(name))['debuggable'])
                if AAPT2:
                    self.assertIsNone(self.aapt2_debuggable(self.ports[name]))
                    self.assertIs(self.aapt2_debuggable(self.dbg_apk(name)), True)
                    self.assertIsNone(self.aapt2_debuggable(self.restore_apk(name)))
                # the restore manifest is the original byte for byte except the two version-code words
                a, b = manifest_of(self.ports[name]), manifest_of(self.restore_apk(name))
                self.assertEqual(len(a), len(b))
                self.assertLessEqual(len([i for i in range(len(a)) if a[i] != b[i]]), 8)

    # ---- cases 9, 10 ----
    def test_case9_10_identity_permissions_components(self):
        for name in self.ports:
            orig = tool.inspect(self.ports[name])
            for apk in (self.dbg_apk(name), self.restore_apk(name)):
                with self.subTest(name, apk=apk.name):
                    info = tool.inspect(apk)
                    for k in ('package', 'title_id', 'version_name', 'permissions', 'components', 'label'):
                        self.assertEqual(info[k], orig[k], k)
                    s0, s1 = tool.ax.summary(manifest_of(self.ports[name])), tool.ax.summary(manifest_of(apk))
                    self.assertEqual(s0['meta_data'], s1['meta_data'])
                    if AAPT2:
                        keep = lambda t: sorted(ln for ln in t.splitlines() if ln.startswith(('uses-permission', 'launchable-activity', 'sdkVersion',
                                                                                              'targetSdkVersion', 'application-label', 'native-code')))
                        self.assertEqual(keep(fx.aapt2_badging(self.ports[name])), keep(fx.aapt2_badging(apk)))
                        self.assertIn("package: name='%s'" % fx.PKG, fx.aapt2_badging(apk))

    # ---- cases 11, 12 ----
    def test_case11_12_dex_assets_driver_libs_untouched(self):
        for name in self.ports:
            a = entries(self.ports[name])
            for apk in (self.dbg_apk(name), self.restore_apk(name)):
                with self.subTest(name, apk=apk.name):
                    b = entries(apk)
                    # N+'s updater adds the compatible-engines list when the port had none (mkapk.py writes none without --asset)
                    self.assertEqual(set(b) - set(a), set() if tool.COMPAT in a else {tool.COMPAT})
                    self.assertTrue(set(a) <= set(b))
                    for n in set(a) - SKIP:
                        self.assertEqual(a[n], b[n], n)
                    if name != 'mkapk':   # mkapk.py without --dex writes a port with no classes.dex (hasCode=false)
                        self.assertEqual(a['classes.dex'], b['classes.dex'])
                        self.assertEqual(tool.inspect(apk)['classes_dex_sha256'], tool.sha256(a['classes.dex']))
            if name != 'mkapk':
                b = entries(self.dbg_apk(name))
                for n in ('lib/arm64-v8a/libadrenotools.so', 'lib/arm64-v8a/libmain_hook.so', 'assets/pretend-romfs-index.bin',
                          'res/drawable-nodpi-v4/icon.png'):
                    self.assertEqual(a[n], b[n], n)
            self.assertEqual(entries(self.dbg_apk(name))[tool.HOST], SGSR2_HOST_ID)
            self.assertEqual(entries(self.restore_apk(name))[tool.HOST], ORIGINAL_HOST)

    # ---- case 13 ----
    def test_case13_certificate_kept(self):
        cert_sha = tool.sha256(bytes.fromhex(self.key['cert']))
        for name in self.ports:
            for apk in (self.ports[name], self.dbg_apk(name), self.restore_apk(name)):
                with self.subTest(name, apk=apk.name):
                    self.assertEqual(tool.inspect(apk)['signer_sha256'], cert_sha)
                    if APKSIGNER:
                        self.assertEqual(fx.apksigner_cert_sha256(apk), cert_sha)

    def test_case13_mismatched_key_refused(self):
        # a key file whose certificate is the port's but whose numbers are another key's: refused, nothing written
        frank = dict(self.other_key, cert=self.key['cert'])
        p = self.dir / 'frankenkey.json'
        p.write_text(json.dumps(frank))
        out = self.dir / 'out-franken'
        with self.assertRaises(tool.Refused):
            self.run_build(self.ports['false'], out, key=p)
        self.assertFalse(out.exists() and any(out.iterdir()))
        out = self.dir / 'out-otherkey'
        with self.assertRaises(tool.Refused):
            self.run_build(self.ports['false'], out, key=self.other_key_path)
        self.assertFalse(out.exists() and any(out.iterdir()))

    # ---- case 14 ----
    def test_case14_tampered_apks_refused(self):
        for src in (self.ports['false'], self.dbg_apk('false')):
            data = bytearray(src.read_bytes())
            i = data.find(b'pretend game asset')
            data[i] ^= 1
            bad = self.dir / ('tampered-' + src.name)
            bad.write_bytes(bytes(data))
            with self.assertRaises(tool.Refused):
                tool.inspect(bad)
            if APKSIGNER:
                with self.assertRaises(AssertionError):
                    fx.apksigner_cert_sha256(bad)
        out = self.dir / 'out-tampered'
        with self.assertRaises(tool.Refused):
            self.run_build(self.dir / 'tampered-port-false.apk', out)
        self.assertFalse(out.exists() and any(out.iterdir()))
        with self.assertRaises(tool.Refused):
            tool.preflight(self.dir / 'tampered-dqxi-sgsr2-debuggable.apk', self.ports['false'])

    # ---- case 15 ----
    def test_case15_version_codes_install_and_restore(self):
        for name in self.ports:
            r = json.loads((self.out[name] / 'receipt.json').read_text())
            base = tool.inspect(self.ports[name])['version_code']
            self.assertEqual(r['dqxi-sgsr2-debuggable.apk']['version_code'], base + 1)
            self.assertEqual(r['dqxi-restore.apk']['version_code'], base + 2)
            self.assertEqual(tool.inspect(self.dbg_apk(name))['version_code'], base + 1)
            self.assertEqual(tool.inspect(self.restore_apk(name))['version_code'], base + 2)
        # install over the original, then restore over the diagnostic APK: accepted; going backwards: refused
        p = tool.preflight(self.dbg_apk('false'), self.ports['false'])
        self.assertEqual((p['new_host_kind'], p['new_debuggable'], p['installed_debuggable']), ('sgsr2', True, False))
        p = tool.preflight(self.restore_apk('false'), self.dbg_apk('false'))
        self.assertEqual((p['new_host_kind'], p['new_debuggable']), ('original', False))
        for new, installed in ((self.dbg_apk('false'), self.restore_apk('false')), (self.ports['false'], self.dbg_apk('false')),
                               (self.dbg_apk('false'), self.dbg_apk('false'))):
            with self.assertRaises(tool.Refused):
                tool.preflight(new, installed)
        # a new engine built from the same original copy as the installed diagnostic APK: same versionCode, refused with the way out
        with self.assertRaisesRegex(tool.Refused, 'igual ao instalado.*restaurar, copiar-apk, preparar'):
            tool.preflight(self.dbg_apk('false'), self.dbg_apk('false'))
        with self.assertRaisesRegex(tool.Refused, 'menor que o instalado'):
            tool.preflight(self.dbg_apk('false'), self.restore_apk('false'))
        # restore installed, a new round starts from it (+3, +4) and stays monotonic
        out = self.dir / 'out-round2'
        r = self.run_build(self.restore_apk('false'), out)
        self.assertEqual((r['dqxi-sgsr2-debuggable.apk']['version_code'], r['dqxi-restore.apk']['version_code']), (262148, 262149))
        tool.preflight(out / 'dqxi-sgsr2-debuggable.apk', self.restore_apk('false'))

    def test_preflight_refusals(self):
        other = fx.make_apk(self.dir / 'other-signer.apk', fx.manifest(fx.tree(fx.app_attrs(False), version_code=262150)), self.other_key, ORIGINAL_HOST)
        game = fx.make_apk(self.dir / 'other-game.apk', fx.manifest(fx.tree(fx.app_attrs(False), version_code=262150, title='0100000000010000')),
                           self.key, ORIGINAL_HOST)
        vn = fx.make_apk(self.dir / 'other-vn.apk', fx.manifest(fx.tree(fx.app_attrs(False), version_code=262150, version_name='1.0.5')),
                         self.key, ORIGINAL_HOST)
        pkg = fx.make_apk(self.dir / 'other-pkg.apk', fx.manifest(fx.tree(fx.app_attrs(False), version_code=262150, package=fx.PKG + '.b')),
                          self.key, ORIGINAL_HOST)
        noprofile = fx.make_apk(self.dir / 'sgsr2-noprofile.apk', fx.manifest(fx.tree(fx.app_attrs(False), version_code=262150)), self.key,
                                fx.fake_elf_build_id('00', b'SGSR2: on (hook nplus-3.7.6-x'))
        unknown = fx.make_apk(self.dir / 'unknown-host.apk', fx.manifest(fx.tree(fx.app_attrs(False), version_code=262150)), self.key,
                              fx.fake_elf(b'some engine'))
        for new in (other, game, vn, pkg, noprofile, unknown):
            with self.subTest(new.name):
                with self.assertRaises(tool.Refused):
                    tool.preflight(new, self.ports['false'])
        tool.preflight(unknown, self.ports['false'], allow_unknown_host=True)

    # ---- case 8 in the real pipeline: a manifest edit that changes anything else is never signed ----
    def test_case8_unexpected_manifest_change_is_refused(self):
        real = tool.ax.set_debuggable

        def also_exports(raw, value):
            out = bytearray(real(raw, value))
            doc = tool.ax.Axml(bytes(out))
            svc = doc.elements('service')[0]
            i = next(i for i, a in enumerate(svc.attrs) if doc.resid(a[1]) == 0x01010010)
            struct.pack_into('<I', out, svc.off + 16 + svc.attr_start + i * svc.attr_size + 16, 0xffffffff)
            return bytes(out)

        def does_nothing(raw, value):
            return raw
        for evil in (also_exports, does_nothing):
            with self.subTest(evil.__name__):
                out = self.dir / ('out-evil-' + evil.__name__)
                with unittest.mock.patch.object(tool.ax, 'set_debuggable', evil):
                    with self.assertRaises(tool.Refused):
                        self.run_build(self.ports['false'], out)
                self.assertFalse(out.exists() and any(out.iterdir()))

    def test_unsorted_application_refused_for_insert_but_default_mode_works(self):
        raw = fx.manifest(fx.tree(list(reversed(fx.app_attrs(None)))), order='as-given')
        apk = fx.make_apk(self.dir / 'port-unsorted.apk', raw, self.key, ORIGINAL_HOST)
        out = self.dir / 'out-unsorted'
        with self.assertRaises(tool.Refused):
            self.run_build(apk, out)
        self.assertFalse(out.exists() and any(out.iterdir()))
        r = self.run_build(apk, self.dir / 'out-unsorted-default', debuggable=False)
        self.assertIsNone(r['dqxi-sgsr2.apk']['debuggable'])

    def test_default_mode_keeps_the_manifest(self):
        for name in ('false', 'absent'):
            out = self.dir / ('out-default-' + name)
            r = self.run_build(self.ports[name], out, debuggable=False)
            self.assertEqual(sorted(p.name for p in out.iterdir()), ['dqxi-restore.apk', 'dqxi-sgsr2.apk', 'receipt.json'])
            a = manifest_of(self.ports[name])
            for apk in ('dqxi-sgsr2.apk', 'dqxi-restore.apk'):
                b = manifest_of(out / apk)
                self.assertEqual(len(a), len(b))
                self.assertLessEqual(len([i for i in range(len(a)) if a[i] != b[i]]), 8)
                self.assertEqual(r[apk]['debuggable'], tool.inspect(self.ports[name])['debuggable'])

    def test_input_with_sgsr2_engine_refused(self):
        with self.assertRaises(tool.Refused):
            self.run_build(self.dbg_apk('false'), self.dir / 'out-again')

    # ---- receipt (artifact E) and case 18 ----
    def test_receipt_contents(self):
        r = json.loads((self.out['false'] / 'receipt.json').read_text())
        self.assertEqual(r['version'], 2)
        self.assertEqual((r['package'], r['title_id'], r['version_name']), (fx.PKG, fx.TITLE, '1.0.4'))
        self.assertEqual(r['certificate_sha256'], tool.sha256(bytes.fromhex(self.key['cert'])))
        self.assertEqual(r['input']['apk_sha256'], tool.sha256_file(self.ports['false']))
        self.assertEqual(r['input']['host_sha256'], tool.sha256(ORIGINAL_HOST))
        self.assertEqual(r['input']['host_build_id'], '830f73b18bbc8b75aa55')
        self.assertEqual(r['sgsr2_host'], {'sha256': tool.sha256(SGSR2_HOST_ID), 'build_id': 'b79475ef6d4e0235cc66'})
        for apk in ('dqxi-sgsr2-debuggable.apk', 'dqxi-restore.apk'):
            self.assertEqual(r[apk]['apk_sha256'], tool.sha256_file(self.out['false'] / apk))
            self.assertEqual(r[apk]['signer_sha256'], r['certificate_sha256'])
        self.assertEqual(r['dqxi-restore.apk']['host_build_id'], '830f73b18bbc8b75aa55')

    def test_case18_no_private_key_in_receipt_or_logs(self):
        d = int(self.key['d'])
        secrets = [str(d), format(d, 'x'), format(d, 'X'), d.to_bytes((d.bit_length() + 7) // 8, 'big').hex()]
        private_tmp = self.dir / 'tmp-cli'
        private_tmp.mkdir()
        env = dict(os.environ, TMPDIR=str(private_tmp), PYTHONDONTWRITEBYTECODE='1')
        runs = [subprocess.run([sys.executable, '-B', str(DEVICE / 'dqxi_sgsr2_apk.py'), 'build', '--apk', str(self.ports['absent']), '--key',
                                str(self.key_path), '--host', str(self.host), '--out', str(self.dir / 'out-cli'), '--allow-unknown-source',
                                '--debuggable'], capture_output=True, text=True, env=env),
                subprocess.run([sys.executable, '-B', str(DEVICE / 'dqxi_sgsr2_apk.py'), 'build', '--apk', str(self.ports['absent']), '--key',
                                str(self.other_key_path), '--host', str(self.host), '--out', str(self.dir / 'out-cli-refused'),
                                '--allow-unknown-source', '--debuggable'], capture_output=True, text=True, env=env)]
        self.assertEqual(runs[0].returncode, 0, runs[0].stderr)
        self.assertEqual(runs[1].returncode, 2)
        self.assertIn('RECUSADO', runs[1].stderr)
        texts = [r.stdout + r.stderr for r in runs]
        texts += [(o / 'receipt.json').read_text() for o in list(self.out.values()) + [self.dir / 'out-cli']]
        for t in texts:
            self.assertNotIn('"d"', t)
            for s in secrets:
                self.assertNotIn(s, t)
        self.assertEqual(list(private_tmp.iterdir()), [], 'the temporary copy of the key must be gone')
        self.assertEqual(sorted(p.name for p in (self.dir / 'out-cli').iterdir()), ['dqxi-restore.apk', 'dqxi-sgsr2-debuggable.apk', 'receipt.json'])


if __name__ == '__main__':
    unittest.main()
