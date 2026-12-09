"""Synthetic binary manifests and APKs for the tests, written here from the AXML format itself (not with N+'s mkapk.py, so the reader
and the editor are checked against a second writer). No game data: names and values only look like an N+ DQXI port's."""
import glob
import os
import re
import shutil
import struct
import subprocess
from pathlib import Path

ANDROID_NS = 'http://schemas.android.com/apk/res/android'
IDS = {'theme': 0x01010000, 'label': 0x01010001, 'icon': 0x01010002, 'name': 0x01010003, 'permission': 0x01010006, 'hasCode': 0x0101000c,
       'debuggable': 0x0101000f, 'exported': 0x01010010, 'authorities': 0x01010018, 'grantUriPermissions': 0x0101001b,
       'configChanges': 0x0101001f, 'value': 0x01010024, 'minSdkVersion': 0x0101020c, 'versionCode': 0x0101021b, 'versionName': 0x0101021c,
       'targetSdkVersion': 0x01010270, 'allowBackup': 0x01010280, 'isGame': 0x010103f4, 'extractNativeLibs': 0x010104ea,
       'usesCleartextTraffic': 0x010104ec, 'appCategory': 0x01010545, 'requestLegacyExternalStorage': 0x01010603,
       'enableOnBackInvokedCallback': 0x0101066c}
PKG = 'org.nx2a.dragonquestxide.mobile.test'
TITLE = '01006C300E9F0000'
NO = 0xffffffff


def app_attrs(debuggable=None, extra=()):
    a = [(True, 'label', 'DRAGON QUEST XI S'), (True, 'icon', ('ref', 0x7f010000)), (True, 'hasCode', True)]
    if debuggable is not None:
        a.append((True, 'debuggable', debuggable))
    a += [(True, 'isGame', True), (True, 'extractNativeLibs', True), (True, 'requestLegacyExternalStorage', True), (True, 'appCategory', 0),
          (True, 'enableOnBackInvokedCallback', False)]
    return a + list(extra)


def tree(app, package=PKG, version_code=262145, version_name='1.0.4', title=TITLE, perms=('android.permission.VIBRATE', 'android.permission.INTERNET'),
         note=None):
    meta_extra = [('meta-data', [(True, 'name', 'org.test.note'), (True, 'value', note)], [])] if note else []
    return ('manifest', [(False, 'package', package), (True, 'versionCode', version_code), (True, 'versionName', version_name)], [
        ('uses-sdk', [(True, 'minSdkVersion', 29), (True, 'targetSdkVersion', 36)], []),
        *[('uses-permission', [(True, 'name', p)], []) for p in perms],
        ('application', app, [
            ('activity', [(True, 'name', 'org.nx2a.InstalledGameActivity'), (True, 'exported', True), (True, 'theme', ('ref', 0x01030010)),
                          (True, 'configChanges', ('hex', 0x40003fff))], [
                ('meta-data', [(True, 'name', 'org.nx2a.title_id'), (True, 'value', title)], []),
                ('meta-data', [(True, 'name', 'org.nx2a.pack_version_code'), (True, 'value', version_code)], []),
                ('intent-filter', [], [('action', [(True, 'name', 'android.intent.action.MAIN')], []),
                                       ('category', [(True, 'name', 'android.intent.category.LAUNCHER')], [])])]),
            ('activity', [(True, 'name', 'android.app.NativeActivity'), (True, 'exported', False)],
             [('meta-data', [(True, 'name', 'android.app.lib_name'), (True, 'value', 'dmhost')], [])] + meta_extra),
            ('service', [(True, 'name', 'org.nx2a.TestService'), (True, 'exported', False)], []),
            ('receiver', [(True, 'name', 'org.nx2a.InstallDataReceiver'), (True, 'exported', True), (True, 'permission', 'android.permission.DUMP')], []),
            ('provider', [(True, 'name', 'org.nx2a.GameBaseProvider'), (True, 'authorities', package + '.nx2updates'), (True, 'exported', False),
                          (True, 'grantUriPermissions', True)], [])])])


def u8len(n):
    return bytes([n]) if n < 0x80 else bytes([0x80 | (n >> 8), n & 0xff])


def _walk(n):
    yield n
    for k in n[2]:
        yield from _walk(k)


def manifest(root, utf8=False, order='aapt', map_extra=(), comments=False):
    """AXML bytes of `root` ((tag, [(android?, name, value)], children)).
    order: 'aapt' (resource-ID order, plain attributes last) or 'as-given'. map_extra: attribute names to give resource-map slots
    even if unused (aapt would not; it exercises the editor's reuse of an existing mapped string)."""
    used = {n for el in _walk(root) for is_ns, n, _ in el[1] if is_ns}
    res_names = sorted(used | set(map_extra), key=lambda n: IDS[n])
    strings = list(res_names)

    def s(x):
        if x not in strings:
            strings.append(x)
        return strings.index(x)
    s('android')
    s(ANDROID_NS)
    body = []
    line = [1]

    def chunk(t, payload):
        return struct.pack('<HHI', t, 16, 8 + len(payload)) + payload

    def comment():
        return s('comment line %d' % line[0]) if comments else NO

    def node(el):
        tag, attrs, kids = el
        enc = []
        for is_ns, name, v in attrs:
            ns = s(ANDROID_NS) if is_ns else NO
            if isinstance(v, bool):
                raw, dt, data = NO, 0x12, NO if v else 0
            elif isinstance(v, int):
                raw, dt, data = NO, 0x10, v
            elif isinstance(v, tuple):
                raw, dt, data = NO, 0x01 if v[0] == 'ref' else 0x11, v[1]
            else:
                raw, dt, data = s(v), 0x03, s(v)
            enc.append((IDS[name] if is_ns else NO, struct.pack('<IIIHBBI', ns, s(name), raw, 8, 0, dt, data)))
        named = [(rid, e, None if is_ns else name) for (rid, e), (is_ns, name, _) in zip(enc, attrs)]
        if order == 'aapt':
            named.sort(key=lambda e: e[0])
        a = b''.join(e for _, e, _ in named)
        special = [next((i + 1 for i, x in enumerate(named) if x[2] == k), 0) for k in ('id', 'class', 'style')]
        body.append(chunk(0x0102, struct.pack('<II', line[0], comment()) + struct.pack('<IIHHHHHH', NO, s(tag), 20, 20, len(attrs), *special) + a))
        line[0] += 1
        for k in kids:
            node(k)
        body.append(chunk(0x0103, struct.pack('<IIII', line[0], NO, NO, s(tag))))
        line[0] += 1
    ns = struct.pack('<IIII', 1, NO, s('android'), s(ANDROID_NS))
    node(root)
    nodes = chunk(0x0100, ns) + b''.join(body) + chunk(0x0101, ns)
    offs, data = [], b''
    for x in strings:
        offs.append(len(data))
        if utf8:
            b = x.encode('utf-8')
            data += u8len(len(x)) + u8len(len(b)) + b + b'\0'
        else:
            data += struct.pack('<H', len(x)) + x.encode('utf-16-le') + b'\0\0'
    data += b'\0' * (-len(data) % 4)
    hdr = struct.pack('<IIIII', len(strings), 0, 0x100 if utf8 else 0, 28 + 4 * len(strings), 0)
    pool_body = hdr + b''.join(struct.pack('<I', o) for o in offs) + data
    pool = struct.pack('<HHI', 1, 28, 8 + len(pool_body)) + pool_body
    rmap = struct.pack('<HHI', 0x180, 8, 8 + 4 * len(res_names)) + b''.join(struct.pack('<I', IDS[n]) for n in res_names)
    doc = pool + rmap + nodes
    return struct.pack('<HHI', 3, 8, 8 + len(doc)) + doc


def fake_elf(*markers):
    head = bytearray(64)
    head[:7] = b'\x7fELF\x02\x01\x01'
    struct.pack_into('<H', head, 18, 183)
    return bytes(head) + b'\0' * 4096 + b''.join(markers)


def fake_elf_build_id(build_id, *markers):
    """A minimal ELF64 AArch64 file with one PT_NOTE segment holding a GNU build-id note (what elf_build_id must find)."""
    desc = bytes.fromhex(build_id)
    note = struct.pack('<III', 4, len(desc), 3) + b'GNU\0' + desc + b'\0' * (-len(desc) % 4)
    head = bytearray(64)
    head[:7] = b'\x7fELF\x02\x01\x01'
    struct.pack_into('<HHI', head, 16, 3, 183, 1)
    struct.pack_into('<Q', head, 32, 64)            # e_phoff
    struct.pack_into('<HHH', head, 52, 64, 56, 1)   # e_ehsize, e_phentsize, e_phnum
    ph = struct.pack('<IIQQQQQQ', 4, 4, 120, 0, 0, len(note), len(note), 4)
    return bytes(head) + ph + note + b'\0' * 4096 + b''.join(markers)


def make_apk(path, manifest_bytes, key, host, extra_entries=()):
    """A signed (APK Signature Scheme v2) port-like APK, with N+'s own stored-ZIP writer and signer."""
    import importlib.util
    here = Path(__file__).resolve().parents[1] / 'device' / 'nplus_apk'
    spec = importlib.util.spec_from_file_location('apksign_fx', here / 'apksign.py')
    apksign = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(apksign)
    k = {a: int(v) for a, v in key.items() if a != 'cert'}
    entries = [('AndroidManifest.xml', manifest_bytes, 4), ('classes.dex', b'dex\n035\0' + b'pretend java menu' * 64, 4),
               ('lib/arm64-v8a/libdmhost.so', host, 16384),
               ('lib/arm64-v8a/libadrenotools.so', fake_elf(b'pretend driver loader'), 16384),
               ('lib/arm64-v8a/libmain_hook.so', fake_elf(b'pretend hook'), 16384),
               ('assets/nx2-compatible-hosts.txt', b'3227f75530a6555e58ce01876bfcd4f3c20270fdb86c35d8230f0afff10fadfa\n', 4),
               ('assets/pretend-romfs-index.bin', b'pretend game asset ' * 200, 4),
               ('res/drawable-nodpi-v4/icon.png', b'\x89PNG pretend icon', 4)] + list(extra_entries)
    z, cd, eocd = apksign.build_zip(entries)
    Path(path).write_bytes(apksign.sign_v2(z, cd, eocd, k, bytes.fromhex(key['cert'])))
    return Path(path)


def new_key():
    import importlib.util
    here = Path(__file__).resolve().parents[1] / 'device' / 'nplus_apk'
    spec = importlib.util.spec_from_file_location('apksign_fx', here / 'apksign.py')
    apksign = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(apksign)
    k = apksign.gen_key()
    return {**{a: str(v) for a, v in k.items()}, 'cert': apksign.cert(k).hex()}


# ---------------- the official Android tools, when present (independent checks) ----------------
def build_tool(name):
    """Path of an Android SDK build-tools program (aapt2, apksigner), or None (an error with DQXI_REQUIRE_SDK_TOOLS=1). Looks at
    ANDROID_BUILD_TOOLS, then $ANDROID_HOME / $ANDROID_SDK_ROOT build-tools (newest), then PATH."""
    cands = []
    if os.environ.get('ANDROID_BUILD_TOOLS'):
        cands.append(os.path.join(os.environ['ANDROID_BUILD_TOOLS'], name))
    for root in (os.environ.get('ANDROID_HOME'), os.environ.get('ANDROID_SDK_ROOT')):
        if root:
            cands += sorted(glob.glob(os.path.join(root, 'build-tools', '*', name)), reverse=True)
    cands.append(shutil.which(name) or '')
    for c in cands:
        if c and os.path.isfile(c) and os.access(c, os.X_OK):
            return c
    if os.environ.get('DQXI_REQUIRE_SDK_TOOLS') == '1':   # CI: the independent checks must run, never be skipped
        raise RuntimeError('%s not found (DQXI_REQUIRE_SDK_TOOLS=1): the independent aapt2/apksigner checks would be skipped' % name)
    return None


def aapt2_xmltree(apk):
    tool = build_tool('aapt2')
    r = subprocess.run([tool, 'dump', 'xmltree', '--file', 'AndroidManifest.xml', str(apk)], capture_output=True, text=True)
    if r.returncode:
        raise AssertionError('aapt2 xmltree failed: ' + r.stderr)
    return r.stdout


def aapt2_badging(apk):
    tool = build_tool('aapt2')
    r = subprocess.run([tool, 'dump', 'badging', str(apk)], capture_output=True, text=True)
    if r.returncode:
        raise AssertionError('aapt2 badging failed: ' + r.stderr)
    return r.stdout


def apksigner_cert_sha256(apk):
    tool = build_tool('apksigner')
    r = subprocess.run([tool, 'verify', '--min-sdk-version', '29', '--print-certs', '-v', str(apk)], capture_output=True, text=True)
    if r.returncode:
        raise AssertionError('apksigner verify failed: ' + r.stdout + r.stderr)
    # "Signer #1 certificate SHA-256 digest: <hex>" or, in other versions, "Signer (minSdkVersion=..): certificate SHA-256 digest: <hex>"
    found = set(re.findall(r'certificate SHA-256 digest: ([0-9a-f]{64})', r.stdout))
    if len(found) != 1:
        raise AssertionError('apksigner printed %d certificate digests' % len(found))
    return found.pop()
