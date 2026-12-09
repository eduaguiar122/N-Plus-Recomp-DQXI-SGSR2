#!/usr/bin/env python3
"""Update only the native engine (libdmhost.so, classes.dex, compatibility hosts, versionCode)
of an already-built N+ Recomp Android APK while preserving its package, icons, driver, and data.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import struct
import zipfile

from apksign import build_zip, cert, gen_key, sign_v2

ABI = 'lib/arm64-v8a/'
HOST_LIB = 'libdmhost.so'
COMPAT_ASSET = 'assets/nx2-compatible-hosts.txt'
SCOPED_COMPAT_ASSET = 'assets/nx2-compatible-data.json'
HEX64_RE = re.compile(r'^[0-9a-fA-F]{64}$')


def _read_u16_str_len(data, pos, utf8):
    if utf8:
        n_chars = data[pos]; pos += 1
        if n_chars & 0x80:
            n_chars = ((n_chars & 0x7f) << 8) | data[pos]; pos += 1
        n_bytes = data[pos]; pos += 1
        if n_bytes & 0x80:
            n_bytes = ((n_bytes & 0x7f) << 8) | data[pos]; pos += 1
        return data[pos:pos + n_bytes].decode('utf-8', 'replace')
    n_chars = struct.unpack_from('<H', data, pos)[0]; pos += 2
    if n_chars & 0x8000:
        n_chars = ((n_chars & 0x7fff) << 16) | struct.unpack_from('<H', data, pos)[0]; pos += 2
    return data[pos:pos + n_chars * 2].decode('utf-16-le', 'replace')


def _parse_string_pool(raw, offset, chunk_size):
    count, _styles, flags, strings_off, _styles_off = struct.unpack_from('<IIIII', raw, offset + 8)
    utf8 = bool(flags & 0x100)
    offsets = struct.unpack_from(f'<{count}I', raw, offset + 28)
    base = offset + strings_off
    end = offset + chunk_size
    out = []
    for off in offsets:
        if base + off >= end:
            out.append('')
        else:
            out.append(_read_u16_str_len(raw, base + off, utf8))
    return out


def inspect_axml(raw):
    """Extract manifest metadata and byte offsets for versionCode & org.nx2a.pack_version_code."""
    if len(raw) < 8 or struct.unpack_from('<HH', raw, 0)[0] != 0x0003:
        raise ValueError('Invalid binary AndroidManifest.xml header')
    pos = 8
    strings = []
    res_ids = []
    info = {
        'package': '',
        'version_code': 0,
        'version_name': '',
        'title_id': '',
        'pack_version_code': None,
        'label': '',
        '_code_offsets': [],
    }
    while pos + 8 <= len(raw):
        ctype, _hdr_size, csize = struct.unpack_from('<HHI', raw, pos)
        if csize < 8 or pos + csize > len(raw):
            break
        if ctype == 0x0001 and not strings:
            strings = _parse_string_pool(raw, pos, csize)
        elif ctype == 0x0180:
            res_ids = list(struct.unpack_from(f'<{(csize - 8) // 4}I', raw, pos + 8))
        elif ctype == 0x0102 and pos + 36 <= len(raw):
            tag_idx, attr_start, attr_size, attr_count = struct.unpack_from('<IIHHH', raw, pos + 16)[1:5]
            tag = strings[tag_idx] if 0 <= tag_idx < len(strings) else ''
            # StartTag payload header is 16 bytes past the 8-byte chunk header; attributes start at +attr_start past chunk payload(+16? wait: check standard AXML)
            # In AXML StartTag (mkapk.py:160): chunk header(8) + line/comment(8) + ns/name/attrStart(20) = 36 bytes total header, attr_start=20 from offset+16 = offset+36.
            base = pos + 16 + attr_start
            attrs = []
            for i in range(attr_count):
                ap = base + i * attr_size
                if ap + 20 > pos + csize:
                    break
                _ans, aname_idx, araw_idx, _asize, _azero, atype, adata = struct.unpack_from('<IIIHBBI', raw, ap)
                aname = strings[aname_idx] if 0 <= aname_idx < len(strings) else ''
                rid = res_ids[aname_idx] if 0 <= aname_idx < len(res_ids) else 0
                attrs.append((aname, rid, atype, adata, araw_idx, ap + 16))
            if tag == 'manifest':
                for aname, rid, atype, adata, _araw, voff in attrs:
                    if aname == 'package' and atype == 0x03 and 0 <= adata < len(strings):
                        info['package'] = strings[adata]
                    elif (aname == 'versionCode' or rid == 0x0101021b) and atype in (0x10, 0x11):
                        info['version_code'] = adata
                        info['_code_offsets'].append(voff)
                    elif (aname == 'versionName' or rid == 0x0101021c) and atype == 0x03 and 0 <= adata < len(strings):
                        info['version_name'] = strings[adata]
            elif tag == 'application':
                for aname, rid, atype, adata, _araw, _voff in attrs:
                    if (aname == 'label' or rid == 0x01010001) and atype == 0x03 and 0 <= adata < len(strings):
                        info['label'] = strings[adata]
            elif tag == 'meta-data':
                mname = ''
                mval = None
                for aname, rid, atype, adata, _araw, voff in attrs:
                    if (aname == 'name' or rid == 0x01010003) and atype == 0x03 and 0 <= adata < len(strings):
                        mname = strings[adata]
                    elif aname == 'value' or rid == 0x01010024:
                        mval = (atype, adata, voff)
                if mname == 'org.nx2a.title_id' and mval and mval[0] == 0x03 and 0 <= mval[1] < len(strings):
                    info['title_id'] = strings[mval[1]].upper()
                elif mname == 'org.nx2a.pack_version_code' and mval:
                    if mval[0] not in (0x10, 0x11):
                        raise ValueError('Unsupported non-integer org.nx2a.pack_version_code in AndroidManifest.xml')
                    info['pack_version_code'] = mval[1]
                    info['_code_offsets'].append(mval[2])
        pos += csize
    if not info['package'] or not info['_code_offsets']:
        raise ValueError('Could not read package/versionCode from AndroidManifest.xml')
    return info


def patch_axml_version_code(raw, new_code):
    if new_code < 1 or new_code > 0x7fffffff:
        raise ValueError(f'versionCode out of valid signed 32-bit range: {new_code}')
    info = inspect_axml(raw)
    buf = bytearray(raw)
    for off in info['_code_offsets']:
        struct.pack_into('<I', buf, off, new_code)
    return bytes(buf), info


def _load_or_create_key(key_path):
    if key_path and os.path.exists(key_path):
        with open(key_path, 'r', encoding='utf-8') as f:
            raw = json.load(f)
        k = {a: int(v) for a, v in raw.items() if a != 'cert'}
        crt = bytes.fromhex(raw['cert'])
        return k, crt
    k = gen_key()
    crt = cert(k)
    if key_path:
        os.makedirs(os.path.dirname(os.path.abspath(key_path)), exist_ok=True)
        with open(key_path, 'w', encoding='utf-8') as f:
            json.dump({**{a: str(v) for a, v in k.items()}, 'cert': crt.hex()}, f)
    return k, crt


def _compat_hosts_bytes(old_host_sha256, existing_bytes, extra_hosts):
    seen = set()
    ordered = []
    candidates = [old_host_sha256]
    if existing_bytes:
        candidates += existing_bytes.decode('ascii', 'ignore').splitlines()
    candidates += list(extra_hosts or ())
    for item in candidates:
        h = item.strip().lower()
        if HEX64_RE.fullmatch(h) and h not in seen:
            seen.add(h)
            ordered.append(h)
        if len(ordered) >= 64:
            break
    return ''.join(h + '\n' for h in ordered).encode('ascii')


def update_apk(src_apk, out_apk, key_json, host_so, dex_path=None, compat_hosts=(), extra_sos=(), version_code=None, scoped_compat=None):
    """Rebuild src_apk keeping icons/driver/assets while updating the host engine, dex, compat hashes, and versionCode."""
    host_bytes = Path(host_so).read_bytes()
    new_host_sha = hashlib.sha256(host_bytes).hexdigest()
    dex_bytes = Path(dex_path).read_bytes() if dex_path else None
    extra_map = {os.path.basename(p): Path(p).read_bytes() for p in (extra_sos or ())}
    scoped_bytes = json.dumps(scoped_compat, sort_keys=True, separators=(',', ':')).encode('ascii') if scoped_compat else None
    if scoped_bytes is not None and (len(scoped_bytes) > 16384 or scoped_compat.get('target_host_sha256') != new_host_sha):
        raise ValueError('Invalid scoped data compatibility rule for the target host')

    with zipfile.ZipFile(src_apk, 'r') as z:
        names = [i.filename for i in z.infolist()]
        if 'AndroidManifest.xml' not in names or (ABI + HOST_LIB) not in names:
            raise ValueError(f'{src_apk}: not a valid N+ Recomp APK (missing manifest or {ABI}{HOST_LIB})')
        old_manifest = z.read('AndroidManifest.xml')
        old_info = inspect_axml(old_manifest)
        new_code = int(version_code) if version_code is not None else max(old_info['version_code'] + 1, 1)
        if new_code <= old_info['version_code']:
            new_code = old_info['version_code'] + 1
        new_manifest, _ = patch_axml_version_code(old_manifest, new_code)
        old_host_sha = hashlib.sha256(z.read(ABI + HOST_LIB)).hexdigest()
        old_compat = z.read(COMPAT_ASSET) if COMPAT_ASSET in names else b''
        compat_bytes = _compat_hosts_bytes(old_host_sha, old_compat, compat_hosts)

        entries = []
        seen_names = set()
        for info in z.infolist():
            fn = info.filename
            # An input APK cannot carry a bridge into an unrelated target.
            # Only the current updater's audited policy may publish this asset.
            if fn == SCOPED_COMPAT_ASSET:
                continue
            if fn.startswith('META-INF/') or fn.endswith('/'):
                continue
            align = 16384 if fn.startswith(ABI) else 4
            if fn == 'AndroidManifest.xml':
                data = new_manifest
            elif fn == ABI + HOST_LIB:
                data = host_bytes
            elif fn == 'classes.dex' and dex_bytes is not None:
                data = dex_bytes
            elif fn == COMPAT_ASSET:
                data = compat_bytes
            elif fn.startswith(ABI) and os.path.basename(fn) in extra_map:
                data = extra_map[os.path.basename(fn)]
            else:
                data = z.read(info)
            entries.append((fn, data, align))
            seen_names.add(fn)

        if dex_bytes is not None and 'classes.dex' not in seen_names:
            entries.append(('classes.dex', dex_bytes, 4))
            seen_names.add('classes.dex')
        for lib_name, lib_bytes in extra_map.items():
            full = ABI + lib_name
            if full not in seen_names:
                entries.append((full, lib_bytes, 16384))
                seen_names.add(full)
        if COMPAT_ASSET not in seen_names:
            entries.append((COMPAT_ASSET, compat_bytes, 4))
        if scoped_bytes is not None:
            entries.append((SCOPED_COMPAT_ASSET, scoped_bytes, 4))

    k, crt = _load_or_create_key(key_json)
    zbytes, cd, eocd = build_zip(entries)
    apk_bytes = sign_v2(zbytes, cd, eocd, k, crt)
    out_abs = os.path.abspath(out_apk)
    os.makedirs(os.path.dirname(out_abs), exist_ok=True)
    tmp = out_abs + '.partial'
    with open(tmp, 'wb') as f:
        f.write(apk_bytes)
    os.replace(tmp, out_abs)
    return {
        'package': old_info['package'],
        'label': old_info['label'],
        'title_id': old_info['title_id'],
        'old_version_code': old_info['version_code'],
        'new_version_code': new_code,
        'version_name': old_info['version_name'],
        'old_host_sha256': old_host_sha,
        'new_host_sha256': new_host_sha,
        'signer_sha256': hashlib.sha256(crt).hexdigest(),
        'out_apk': out_abs,
    }


def main():
    p = argparse.ArgumentParser(description='Update only the N+ Recomp engine inside an existing game APK.')
    p.add_argument('src')
    p.add_argument('out')
    p.add_argument('key')
    p.add_argument('--host', required=True)
    p.add_argument('--dex')
    p.add_argument('--compat-host', action='append', default=[])
    p.add_argument('--extra-so', action='append', default=[])
    p.add_argument('--version-code', type=int)
    p.add_argument('--json', action='store_true')
    a = p.parse_args()
    res = update_apk(a.src, a.out, a.key, a.host, dex_path=a.dex,
                     compat_hosts=a.compat_host, extra_sos=a.extra_so, version_code=a.version_code)
    if a.json:
        print(json.dumps(res, ensure_ascii=False))
    else:
        print(f"{res['package']} ({res['title_id']}): versionCode {res['old_version_code']} -> {res['new_version_code']} -> {res['out_apk']}")


if __name__ == '__main__':
    main()
