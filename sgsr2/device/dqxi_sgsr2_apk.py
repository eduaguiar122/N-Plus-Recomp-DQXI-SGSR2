#!/usr/bin/env python3
"""Install the SGSR 2 engine (libdmhost.so) into an existing N+ Recomp DQXI S port, the same way the
N+ "Atualizar" tab does: same package, same signer, versionCode + 1, everything else byte-identical
(RomFS, shaders, mods, icons, driver, classes.dex). Saves and the PT-BR mod live in the app's data and
are kept by Android on an update install.

    dqxi_sgsr2_apk.py inspect   --apk base.apk
    dqxi_sgsr2_apk.py build     --apk base.apk --key KEY.json --host libdmhost.so --out DIR [--debuggable]
    dqxi_sgsr2_apk.py preflight --apk NEW.apk --installed INSTALLED.apk     (checks before an install; changes nothing)
    dqxi_sgsr2_apk.py check-host --host libdmhost.so                        (ARM64, SGSR 2 and DQXI profile markers, build ID)
    dqxi_sgsr2_apk.py find-key --signer CERT_SHA256 --path a.json b.json     (which files hold that certificate's key; prints paths only)

`build` writes two APKs and a receipt into DIR:
    dqxi-sgsr2.apk     the port with the SGSR 2 engine (versionCode + 1), manifest as the original
                       (with --debuggable: dqxi-sgsr2-debuggable.apk, the same with <application android:debuggable="true">,
                       for run-as, debug layers and a debugger; not for performance measurements)
    dqxi-restore.apk   the port with its ORIGINAL engine and ORIGINAL manifest (versionCode + 2): the way back, installable over either
    receipt.json       hashes, identity and versions only (no key material)

KEY.json is the N+ signing key of this port: the creator's signing-key.json, or a signature backup exported
from N+ (format "n-plus-signing-keys"). The tool only selects the entry whose certificate signed the APK;
it never creates a key (a new key would make Android refuse the update, or, worse, invite an uninstall
that deletes the saves). Every output is verified (APK Signature Scheme v2 recomputed here, same
certificate as the input) before it is written.

Only the Python standard library is used (Termux: pkg install python). The APK packer is N+'s own
(nplus_apk/apkupdate.py + apksign.py, MIT, copied unchanged from N+ 3.7.6 nxnative).
"""
import argparse
import hashlib
import importlib.util
import json
import os
import struct
import sys
import tempfile
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
DQXI = '01006C300E9F0000'
HOST = 'lib/arm64-v8a/libdmhost.so'
COMPAT = 'assets/nx2-compatible-hosts.txt'
SCOPED = 'assets/nx2-compatible-data.json'
# N+ 3.7.6 catalog row of 01006C300E9F0000 (engine-variants/v1/templates/catalog.json, compatible_data_hosts):
# engines whose shader/data packs the current DQXI profile reads (profile_h 44f87aee...). The SGSR 2 host is
# built from the same profile (game_profile.h hash identical), so a port running one of these can switch.
KNOWN_SOURCE_HOSTS = {
    '0ab08b2fb1c3595e235fdd4e8362007dc81e93196969f35ad82aec9042f85bc8',
    '3227f75530a6555e58ce01876bfcd4f3c20270fdb86c35d8230f0afff10fadfa',   # N+ 3.7.0 template
    '3c438fb4837d27890d43136e3c2cecb63fa0d2ab1f19e194de63bd9dce5dd583',
    '79a8516cf772d4b11bf03ce0aa654455648ce66e4cc830175044311e31860269',
    '8f0edb7ead43dcf5fd661bbd51d3358a84dd0532e2557af851fa20feed8cce45',   # N+ 3.7.6 template
}
# DQXI 1.0.3 built with the earlier profile header: N+ itself keeps this engine (porter/menu_update.py).
REFUSED_SOURCE_HOSTS = {'cd1217d68ae1e58ef86bde5be385d015774ddd9a61075a3b52ee3397890344ea'}
SGSR2_MARKER = b'SGSR2: on (hook nplus-3.7.6-'
PROFILE_MARKER = b'fs=bf89a9ea913b4025'


class Refused(Exception):
    pass


def _load(name, folder='nplus_apk'):
    sys.path.insert(0, str(HERE / folder))
    try:
        spec = importlib.util.spec_from_file_location(name, HERE / folder / (name + '.py'))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod
    finally:
        sys.path.pop(0)


ax = _load('axml_edit', '.')   # strict manifest reader and the android:debuggable editor (this folder)


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


# ---------------- APK Signature Scheme v2 verification ----------------
def _lp(buf, pos):
    if pos + 4 > len(buf):
        raise Refused('assinatura do APK: registro incompleto')
    n = struct.unpack_from('<I', buf, pos)[0]
    if pos + 4 + n > len(buf):
        raise Refused('assinatura do APK: tamanho inválido')
    return buf[pos + 4:pos + 4 + n], pos + 4 + n


def _seq(buf):
    out, pos = [], 0
    while pos < len(buf):
        item, pos = _lp(buf, pos)
        out.append(item)
    return out


def _der(buf, pos):
    tag, n = buf[pos], buf[pos + 1]
    pos += 2
    if n & 0x80:
        k = n & 0x7f
        n = int.from_bytes(buf[pos:pos + k], 'big')
        pos += k
    return tag, buf[pos:pos + n], pos + n


def _rsa_from_spki(spki):
    tag, body, _ = _der(spki, 0)
    _, _alg, p = _der(body, 0)
    tag, bits, _ = _der(body, p)
    if tag != 0x03 or bits[0] != 0:
        raise Refused('chave pública do APK não é RSA')
    _, seq, _ = _der(bits[1:], 0)
    t1, n, p = _der(seq, 0)
    t2, e, _ = _der(seq, p)
    return int.from_bytes(n, 'big'), int.from_bytes(e, 'big')


def cert_public_key(cert):
    """(n, e) of the RSA key in an X.509 certificate's SubjectPublicKeyInfo (DER walk, no library)."""
    try:
        _, tbs_cert, _ = _der(cert, 0)
        _, tbs, _ = _der(tbs_cert, 0)
        fields, p = [], 0
        while p < len(tbs):
            tag, body, p2 = _der(tbs, p)
            fields.append((tag, tbs[p:p2]))
            p = p2
        if fields and fields[0][0] == 0xa0:   # [0] version
            fields = fields[1:]
        # serial, signature algorithm, issuer, validity, subject, subjectPublicKeyInfo
        return _rsa_from_spki(fields[5][1])
    except (IndexError, ValueError):
        raise Refused('certificado ilegível')


def elf_build_id(blob):
    """The GNU build ID (hex) of an ELF64 little-endian file, from its PT_NOTE segments, or None."""
    if blob[:4] != b'\x7fELF' or blob[4] != 2 or blob[5] != 1:
        return None
    phoff, = struct.unpack_from('<Q', blob, 32)
    phentsize, phnum = struct.unpack_from('<HH', blob, 54)
    for i in range(phnum):
        p_type, _flags, p_off, _va, _pa, p_filesz = struct.unpack_from('<IIQQQQ', blob, phoff + i * phentsize)
        if p_type != 4:   # PT_NOTE
            continue
        pos, end = p_off, p_off + p_filesz
        while pos + 12 <= end:
            namesz, descsz, ntype = struct.unpack_from('<III', blob, pos)
            name = blob[pos + 12:pos + 12 + namesz]
            desc_at = pos + 12 + ((namesz + 3) & ~3)
            if ntype == 3 and name.rstrip(b'\0') == b'GNU':
                return blob[desc_at:desc_at + descsz].hex()
            pos = desc_at + ((descsz + 3) & ~3)
    return None


def verify_v2(apk_path):
    """Recompute the v2 content digest and check the RSA signature; return (sha256 of the signer certificate, cert DER)."""
    apksign = _load('apksign')
    data = Path(apk_path).read_bytes()
    eocd = data.rfind(b'PK\x05\x06', max(0, len(data) - 65557))
    if eocd < 0:
        raise Refused('APK sem diretório ZIP')
    cd_size, cd_off = struct.unpack_from('<II', data, eocd + 12)
    if cd_off + cd_size != eocd or data[cd_off - 16:cd_off] != b'APK Sig Block 42':
        raise Refused('APK sem assinatura v2 (bloco ausente)')
    size = struct.unpack_from('<Q', data, cd_off - 24)[0]
    start = cd_off - size - 8
    if start < 0 or struct.unpack_from('<Q', data, start)[0] != size:
        raise Refused('bloco de assinatura corrompido')
    pos, end, v2 = start + 8, cd_off - 24, None
    while pos < end:
        n = struct.unpack_from('<Q', data, pos)[0]
        pid = struct.unpack_from('<I', data, pos + 8)[0]
        if pid == 0x7109871a:
            if v2 is not None:
                raise Refused('assinatura v2 duplicada')
            v2 = data[pos + 12:pos + 8 + n]
        pos += 8 + n
    if v2 is None:
        raise Refused('o APK não tem assinatura v2 (o N+ assina com v2)')
    signers = _seq(_lp(v2, 0)[0])
    if len(signers) != 1:
        raise Refused('o APK deve ter exatamente um signatário')
    signed, p = _lp(signers[0], 0)
    sigs, p = _lp(signers[0], p)
    spki, _ = _lp(signers[0], p)
    n, e = _rsa_from_spki(spki)
    ok = False
    for s in _seq(sigs):
        alg = struct.unpack_from('<I', s, 0)[0]
        sig, _ = _lp(s, 4)
        if alg != 0x0103:
            continue
        kl = (n.bit_length() + 7) // 8
        em = pow(int.from_bytes(sig, 'big'), e, n).to_bytes(kl, 'big')
        di = bytes.fromhex('3031300d060960864801650304020105000420') + hashlib.sha256(signed).digest()
        ok = em == b'\x00\x01' + b'\xff' * (kl - len(di) - 3) + b'\x00' + di
    if not ok:
        raise Refused('assinatura RSA v2 inválida')
    digests, p = _lp(signed, 0)
    certs, _ = _lp(signed, p)
    want = None
    for d in _seq(digests):
        if struct.unpack_from('<I', d, 0)[0] == 0x0103:
            want = _lp(d, 4)[0]
    new_eocd = data[eocd:eocd + 16] + struct.pack('<I', start) + data[eocd + 20:]
    if want is None or apksign.chunked_sha256([data[:start], data[cd_off:eocd], new_eocd]) != want:
        raise Refused('o conteúdo do APK não confere com a assinatura v2')
    cert_list = _seq(certs)
    if not cert_list or spki not in cert_list[0]:
        raise Refused('o certificado do APK não corresponde à chave que assinou')
    return sha256(cert_list[0]), cert_list[0]


# ---------------- inputs ----------------
def inspect(apk):
    upd = _load('apkupdate')
    with zipfile.ZipFile(apk) as z:
        names = z.namelist()
        if len(names) != len(set(names)):
            raise Refused('o APK tem entradas repetidas')
        if 'AndroidManifest.xml' not in names:
            raise Refused('o APK não tem AndroidManifest.xml')
        manifest = z.read('AndroidManifest.xml')
        try:
            info = upd.inspect_axml(manifest)
            strict = ax.summary(manifest)   # a second, independent and strict reading of the same manifest
        except ValueError as e:
            raise Refused('manifesto ilegível: %s' % e)
        info.pop('_code_offsets', None)
        for k in ('package', 'version_code', 'version_name', 'title_id'):
            if (strict[k] or None) != (info[k] or None):
                raise Refused('as duas leituras do manifesto discordam em %s' % k)
        info['debuggable'] = strict['debuggable']
        info['permissions'] = strict['permissions']
        info['components'] = strict['components']
        info['manifest_sha256'] = sha256(manifest)
        host = z.read(HOST) if HOST in names else None
        info['host_sha256'] = sha256(host) if host else None
        info['host_build_id'] = elf_build_id(host) if host else None
        info['host_sgsr2'] = bool(host and SGSR2_MARKER in host)
        info['host_dqxi_profile'] = bool(host and PROFILE_MARKER in host)
        info['has_scoped_rule'] = SCOPED in names
        info['compat_hosts'] = z.read(COMPAT).decode('ascii', 'ignore').split() if COMPAT in names else []
        info['has_classes_dex'] = 'classes.dex' in names
        info['classes_dex_sha256'] = sha256(z.read('classes.dex')) if 'classes.dex' in names else None
    info['signer_sha256'], _ = verify_v2(apk)
    info['apk_sha256'] = sha256_file(apk)
    return info


def select_key(path, signer):
    raw = json.loads(Path(path).read_text(encoding='utf-8-sig'))
    if isinstance(raw, dict) and raw.get('format') == 'n-plus-signing-keys':
        candidates = [e.get('key') for e in raw.get('entries', []) if isinstance(e, dict)]
    elif isinstance(raw, dict) and set(raw) == {'n', 'e', 'd', 'cert'}:
        candidates = [raw]
    else:
        raise Refused('arquivo de chave não reconhecido: use o signing-key.json do criador ou um backup de assinaturas do N+')
    for key in candidates:
        if not isinstance(key, dict) or set(key) != {'n', 'e', 'd', 'cert'}:
            continue
        cert = bytes.fromhex(key['cert'])
        if sha256(cert) != signer:
            continue
        n, e, d = int(key['n']), int(key['e']), int(key['d'])
        if cert_public_key(cert) != (n, e):
            raise Refused('a chave encontrada não corresponde ao próprio certificado')
        probe = int.from_bytes(hashlib.sha256(cert).digest(), 'big') % n
        if pow(pow(probe, d, n), e, n) != probe:
            raise Refused('a chave privada não corresponde ao certificado')
        return key
    raise Refused('nenhuma chave deste arquivo assinou o APK: exporte as assinaturas do N+ que criou este port')


def find_keys(signer, paths, max_size=4 << 20):
    """The files among paths (signing-key.json or an N+ signature backup) that hold the key of this certificate, checked like select_key.
    Unreadable, foreign or oversized files are skipped quietly: this only answers "which of these files is the key of my port"."""
    found = []
    for path in paths:
        try:
            if not Path(path).is_file() or Path(path).stat().st_size > max_size:
                continue
            select_key(path, signer)
        except (Refused, OSError, ValueError, TypeError, KeyError, AttributeError):
            continue
        found.append(str(path))
    return found


def check_host(host_path):
    blob = Path(host_path).read_bytes()
    if blob[:4] != b'\x7fELF' or blob[4] != 2 or struct.unpack_from('<H', blob, 18)[0] != 183:
        raise Refused('o motor escolhido não é uma biblioteca ARM64')
    return {'sha256': sha256(blob), 'sgsr2': SGSR2_MARKER in blob, 'dqxi_profile': PROFILE_MARKER in blob, 'build_id': elf_build_id(blob)}


# ---------------- build ----------------
def _manifest_patcher(original_patch, debuggable):
    """N+'s versionCode patch, then (when asked) android:debuggable = true, then a strict check of the result: this runs inside
    apkupdate.update_apk after it read the manifest and before it signs, so a manifest that fails the check is never signed."""
    def patch(raw, new_code):
        out, info = original_patch(raw, new_code)
        if debuggable:
            out = ax.set_debuggable(out, True)
        ax.check_changes(raw, out, version_code=new_code, debuggable_to=True if debuggable else None)
        return out, info
    return patch


def _repack(upd, src, out, keyfile, host, compat, version_code, debuggable=False):
    original = upd.patch_axml_version_code
    upd.patch_axml_version_code = _manifest_patcher(original, debuggable)   # this module instance only (_load gives a fresh one)
    try:
        return upd.update_apk(str(src), str(out), str(keyfile), str(host), dex_path=None,
                              compat_hosts=sorted(compat), extra_sos=(), version_code=version_code)
    except ax.AxmlError as e:
        raise Refused('manifesto: %s' % e)
    finally:
        upd.patch_axml_version_code = original


def _files(z):
    names = [i.filename for i in z.infolist()]
    if len(names) != len(set(names)):
        raise Refused('APK com entradas repetidas')
    return {n for n in names if not n.startswith('META-INF/') and not n.endswith('/')}


def _verify_output(src, out, info, host_sha, version_code, compat, debuggable_to=None):
    """Everything about the generated APK, read back from the file: signature, manifest (only versionCode and, when asked,
    android:debuggable may differ), engine, compatibility list, and every other entry byte-identical to the original."""
    upd = _load('apkupdate')
    signer, _ = verify_v2(out)
    if signer != info['signer_sha256']:
        raise Refused('a assinatura gerada diverge da original (APK descartado)')
    with zipfile.ZipFile(src) as a, zipfile.ZipFile(out) as b:
        old_m, new_m = a.read('AndroidManifest.xml'), b.read('AndroidManifest.xml')
        try:
            s = ax.check_changes(old_m, new_m, version_code=version_code, debuggable_to=debuggable_to)
        except ax.AxmlError as e:
            raise Refused('manifesto do APK gerado: %s' % e)
        new = upd.inspect_axml(new_m)
        if new['package'] != info['package'] or new['version_code'] != version_code or s['package'] != info['package']:
            raise Refused('pacote ou versionCode inesperado no APK gerado')
        if (s['title_id'] or '') != (info['title_id'] or '') or s['version_name'] != info['version_name']:
            raise Refused('Title ID ou versionName mudou no APK gerado')
        if s['permissions'] != info['permissions'] or s['components'] != info['components']:
            raise Refused('permissões ou componentes mudaram no APK gerado')
        want_dbg = info['debuggable'] if debuggable_to is None else debuggable_to
        if s['debuggable'] != want_dbg:
            raise Refused('android:debuggable inesperado no APK gerado')
        if sha256(b.read(HOST)) != host_sha:
            raise Refused('o motor dentro do APK gerado não é o escolhido')
        listed = set(b.read(COMPAT).decode('ascii').split())
        if not compat <= listed:
            raise Refused('lista de motores compatíveis incompleta no APK gerado')
        skip = {'AndroidManifest.xml', HOST, COMPAT}
        an, bn = _files(a), _files(b)
        if an - {SCOPED} != bn - ({COMPAT} - an):
            raise Refused('o APK gerado não tem os mesmos arquivos do original')
        for name in sorted(an - skip - {SCOPED}):
            if a.read(name) != b.read(name):
                raise Refused('arquivo alterado sem motivo: ' + name)
    return s


def build(args):
    upd = _load('apkupdate')
    debuggable = bool(getattr(args, 'debuggable', False))
    src = Path(args.apk).resolve()
    info = inspect(src)
    if (info.get('title_id') or '').upper() != DQXI:
        raise Refused('este APK não é o port do DRAGON QUEST XI S (%s)' % info.get('title_id'))
    if info['host_sha256'] in REFUSED_SOURCE_HOSTS:
        raise Refused('este port usa o motor 1.0.3 com o perfil antigo; o próprio N+ não troca esse motor')
    if info['has_scoped_rule']:
        raise Refused('o APK tem uma regra de dados vinculada ao motor atual (nx2-compatible-data.json); troca não suportada')
    if info['host_sgsr2']:
        raise Refused('o APK de entrada já tem um motor SGSR 2: instale antes o dqxi-restore.apk e copie o APK de novo')
    if info['host_sha256'] not in KNOWN_SOURCE_HOSTS and not args.allow_unknown_source:
        raise Refused('o motor instalado (%s) não está na lista do N+ 3.7.6 para o DQXI; atualize o port pelo N+ 3.7.6 '
                      'primeiro, ou use --allow-unknown-source se souber o que faz' % info['host_sha256'])
    host = check_host(args.host)
    if not host['dqxi_profile'] or not host['sgsr2']:
        raise Refused('o motor escolhido não é o build SGSR 2 do DQXI para o N+ 3.7.6')
    if info['version_code'] + 2 > 0x7fffffff:
        raise Refused('versionCode do APK de entrada alto demais')
    key = select_key(args.key, info['signer_sha256'])
    out_dir = Path(args.out).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    compat = set(KNOWN_SOURCE_HOSTS) | {info['host_sha256']}
    with zipfile.ZipFile(src) as z:
        original_host_bytes = z.read(HOST)
    receipt = {'format': 'dqxi-sgsr2-apk-receipt', 'version': 2, 'package': info['package'],
               'title_id': info['title_id'], 'version_name': info['version_name'],
               'certificate_sha256': info['signer_sha256'],
               'input': {'apk_sha256': info['apk_sha256'], 'version_code': info['version_code'], 'debuggable': info['debuggable'],
                         'host_sha256': info['host_sha256'], 'host_build_id': info['host_build_id'],
                         'signer_sha256': info['signer_sha256'], 'manifest_sha256': info['manifest_sha256']},
               'sgsr2_host': {'sha256': host['sha256'], 'build_id': host['build_id']}}
    sg_name = 'dqxi-sgsr2-debuggable.apk' if debuggable else 'dqxi-sgsr2.apk'
    with tempfile.TemporaryDirectory(prefix='dqxi-sgsr2-') as tmp:
        tmp = Path(tmp)
        os.chmod(tmp, 0o700)
        keyfile = tmp / 'k.json'
        fd = os.open(keyfile, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, 'w') as f:
            json.dump(key, f)
        original_host = tmp / 'original-libdmhost.so'
        original_host.write_bytes(original_host_bytes)
        try:
            plan = [(sg_name, Path(args.host).resolve(), host['sha256'], host['build_id'], info['version_code'] + 1, True if debuggable else None),
                    ('dqxi-restore.apk', original_host, info['host_sha256'], info['host_build_id'], info['version_code'] + 2, None)]
            for name, host_path, host_sha, build_id, code, dbg in plan:
                staged = tmp / name
                _repack(upd, src, staged, keyfile, host_path, compat | {host_sha}, code, debuggable=bool(dbg))
                s = _verify_output(src, staged, info, host_sha, code, compat | {host_sha}, debuggable_to=dbg)
                final = out_dir / name
                os.replace(staged, final) if staged.stat().st_dev == out_dir.stat().st_dev else final.write_bytes(staged.read_bytes())
                receipt[name] = {'apk_sha256': sha256_file(final), 'version_code': code, 'debuggable': s['debuggable'],
                                 'host_sha256': host_sha, 'host_build_id': build_id, 'signer_sha256': info['signer_sha256']}
        finally:
            with open(keyfile, 'r+b') as f:
                f.write(b'\0' * max(1, os.path.getsize(keyfile)))
            keyfile.unlink()
    (out_dir / 'receipt.json').write_text(json.dumps(receipt, indent=1, sort_keys=True) + '\n', encoding='utf-8')
    return receipt


def preflight(new_apk, installed_apk, allow_unknown_host=False):
    """Checks before `adb install -r NEW` over the installed port (its copy pulled just before). Changes nothing."""
    new, old = inspect(new_apk), inspect(installed_apk)
    if new['signer_sha256'] != old['signer_sha256']:
        raise Refused('o certificado do APK novo não é o do port instalado: o Android recusaria (e desinstalar apagaria os saves)')
    if new['package'] != old['package']:
        raise Refused('pacote diferente do instalado (%s × %s)' % (new['package'], old['package']))
    if (new['title_id'] or '').upper() != DQXI or (old['title_id'] or '').upper() != DQXI:
        raise Refused('não é o port do DQXI S (Title ID %s)' % new['title_id'])
    if new['version_name'] != old['version_name']:
        raise Refused('versão do jogo diferente (%s × %s)' % (new['version_name'], old['version_name']))
    if new['version_code'] < old['version_code']:
        raise Refused('versionCode %d é menor que o instalado (%d): o Android recusaria' % (new['version_code'], old['version_code']))
    if new['version_code'] == old['version_code']:   # the kit only goes up, so that dqxi-restore.apk (+2) always installs over it
        raise Refused('versionCode %d é igual ao instalado: este APK saiu da mesma cópia do port que o instalado. Volte ao original e gere '
                      'de novo (cada comando sozinho): restaurar, copiar-apk, preparar (ou preparar-diag), instalar' % new['version_code'])
    sg = new['host_sgsr2'] and new['host_dqxi_profile']
    # an original engine is accepted when N+ 3.7.6 lists it for DQXI, or when the installed APK names it as compatible
    # (dqxi-sgsr2*.apk lists the engine it replaced: that is how dqxi-restore.apk goes back over it)
    known = new['host_sha256'] in KNOWN_SOURCE_HOSTS or new['host_sha256'] in old['compat_hosts']
    if not sg and not known and not allow_unknown_host:
        raise Refused('o motor do APK novo não é o SGSR 2 do DQXI nem um motor do N+ 3.7.6 para o DQXI')
    if new['host_sgsr2'] and not new['host_dqxi_profile']:
        raise Refused('motor SGSR 2 sem o perfil do DQXI')
    return {'package': new['package'], 'title_id': new['title_id'], 'version_name': new['version_name'],
            'installed_version_code': old['version_code'], 'new_version_code': new['version_code'],
            'installed_debuggable': old['debuggable'], 'new_debuggable': new['debuggable'],
            'installed_host_sha256': old['host_sha256'], 'new_host_sha256': new['host_sha256'], 'new_host_build_id': new['host_build_id'],
            'new_host_kind': 'sgsr2' if sg else 'original', 'signer_sha256': new['signer_sha256'], 'new_apk_sha256': new['apk_sha256']}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    sub = p.add_subparsers(dest='cmd', required=True)
    i = sub.add_parser('inspect')
    i.add_argument('--apk', required=True)
    b = sub.add_parser('build')
    b.add_argument('--apk', required=True)
    b.add_argument('--key', required=True)
    b.add_argument('--host', required=True)
    b.add_argument('--out', required=True)
    b.add_argument('--allow-unknown-source', action='store_true')
    b.add_argument('--debuggable', action='store_true', help='SGSR 2 APK with android:debuggable="true" (diagnostics; restore keeps the original)')
    f = sub.add_parser('preflight')
    f.add_argument('--apk', required=True)
    f.add_argument('--installed', required=True)
    f.add_argument('--allow-unknown-host', action='store_true')
    c = sub.add_parser('check-host')
    c.add_argument('--host', required=True)
    k = sub.add_parser('find-key', help='print the files (one per line) that hold the private key of this certificate; never the key')
    k.add_argument('--signer', required=True, help='sha256 of the APK signer certificate (inspect: signer_sha256)')
    k.add_argument('--path', nargs='+', required=True)
    a = p.parse_args(argv)
    try:
        if a.cmd == 'find-key':
            for path in find_keys(a.signer, a.path):
                print(path)
        elif a.cmd == 'check-host':
            h = check_host(a.host)
            print(json.dumps(h, indent=1, sort_keys=True))
            if not (h['sgsr2'] and h['dqxi_profile']):
                raise Refused('o motor não tem as marcas do SGSR 2 e do perfil do DQXI')
        elif a.cmd == 'inspect':
            info = inspect(a.apk)
            info['known_source_host'] = info['host_sha256'] in KNOWN_SOURCE_HOSTS
            print(json.dumps(info, indent=1, sort_keys=True))
        elif a.cmd == 'preflight':
            print(json.dumps(preflight(a.apk, a.installed, a.allow_unknown_host), indent=1, sort_keys=True))
        else:
            r = build(a)
            print(json.dumps(r, indent=1, sort_keys=True))
            sg = 'dqxi-sgsr2-debuggable.apk' if a.debuggable else 'dqxi-sgsr2.apk'
            print('OK: instale %s por cima do port (mesma assinatura: saves, mods e tradução ficam). '
                  'Para voltar, instale dqxi-restore.apk.' % sg)
    except Refused as e:
        print('RECUSADO: ' + str(e), file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
