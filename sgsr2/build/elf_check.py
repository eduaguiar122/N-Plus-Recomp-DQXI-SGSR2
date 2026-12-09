#!/usr/bin/env python3
"""ELF facts about the engine and its symbols, with the Python standard library only (no binutils needed; runs in Termux).

    elf_check.py info      LIB [LIB...]        build ID, stripped or not, debug/symbol sections, as JSON
    elf_check.py same-code A B                 exit 0 when the loaded sections (code, read-only data, data, dynamic tables) are identical
                                               byte for byte, the GNU build-ID note aside: proves that two builds run the same code
    elf_check.py pair      LIB DEBUG           exit 0 when DEBUG is the separate debug file of LIB: same build ID, DEBUG holds .debug_info
                                               and .symtab, LIB holds neither, and both describe the same loaded sections (addresses, sizes)

Used by sgsr2/build/build_host.sh --symbols and the GitHub workflow; the results go into the build receipt.
"""
import hashlib
import json
import struct
import sys
from pathlib import Path

SHF_ALLOC = 0x2
SHT_NOBITS = 8


class ElfError(ValueError):
    pass


def sections(blob):
    if blob[:4] != b'\x7fELF' or blob[4] != 2 or blob[5] != 1:
        raise ElfError('not a little-endian ELF64 file')
    shoff, = struct.unpack_from('<Q', blob, 0x28)
    shentsize, shnum, shstrndx = struct.unpack_from('<HHH', blob, 0x3a)
    if shoff == 0 or shentsize != 64 or shoff + shnum * 64 > len(blob) or shstrndx >= shnum:
        raise ElfError('no readable section headers')
    raw = [struct.unpack_from('<IIQQQQIIQQ', blob, shoff + i * 64) for i in range(shnum)]
    strtab = raw[shstrndx]
    names = blob[strtab[4]:strtab[4] + strtab[5]]
    out = []
    for name, stype, flags, addr, off, size, _link, _info, _align, _ent in raw:
        end = names.index(b'\0', name)
        n = names[name:end].decode('ascii', 'replace')
        if stype != SHT_NOBITS and off + size > len(blob):
            raise ElfError('section %s past the end of the file' % n)
        out.append({'name': n, 'type': stype, 'flags': flags, 'addr': addr, 'size': size,
                    'data': None if stype == SHT_NOBITS else blob[off:off + size]})
    return out


def build_id(blob):
    for s in sections(blob):
        if s['name'] == '.note.gnu.build-id' and s['data']:
            namesz, descsz, ntype = struct.unpack_from('<III', s['data'], 0)
            if ntype == 3:
                at = 12 + ((namesz + 3) & ~3)
                return s['data'][at:at + descsz].hex()
    return None


def info(path):
    blob = Path(path).read_bytes()
    secs = sections(blob)
    names = {s['name'] for s in secs}
    return {'file': Path(path).name, 'sha256': hashlib.sha256(blob).hexdigest(), 'size': len(blob), 'build_id': build_id(blob),
            'debug_info': '.debug_info' in names, 'symtab': '.symtab' in names, 'dynsym': '.dynsym' in names,
            'debug_line': '.debug_line' in names, 'gnu_debuglink': '.gnu_debuglink' in names,
            'stripped': '.symtab' not in names and not any(n.startswith('.debug_') for n in names)}


def loaded(blob):
    return [s for s in sections(blob) if s['flags'] & SHF_ALLOC and s['name'] != '.note.gnu.build-id']


def same_code(a, b):
    sa, sb = loaded(Path(a).read_bytes()), loaded(Path(b).read_bytes())
    diffs = []
    if [(s['name'], s['addr'], s['size']) for s in sa] != [(s['name'], s['addr'], s['size']) for s in sb]:
        diffs.append('loaded section layout differs')
    for x, y in zip(sa, sb):
        if x['name'] == y['name'] and x['data'] != y['data']:
            if x['data'] is not None and y['data'] is not None and len(x['data']) == len(y['data']):
                words = sum(1 for i in range(0, len(x['data']), 4) if x['data'][i:i + 4] != y['data'][i:i + 4])
                diffs.append('section %s differs in %d of %d 4-byte words' % (x['name'], words, (len(x['data']) + 3) // 4))
            else:
                diffs.append('section %s differs' % x['name'])
    return diffs, [s['name'] for s in sa]


def pair(lib, debug):
    lb, db = Path(lib).read_bytes(), Path(debug).read_bytes()
    problems = []
    li, di = build_id(lb), build_id(db)
    if not li or li != di:
        problems.append('build IDs differ (%s, %s)' % (li, di))
    dn = {s['name'] for s in sections(db)}
    ln = {s['name'] for s in sections(lb)}
    for need in ('.debug_info', '.debug_line', '.symtab'):
        if need not in dn:
            problems.append('%s missing from the debug file' % need)
    if '.debug_info' in ln or '.symtab' in ln:
        problems.append('the library is not stripped')
    if [(s['name'], s['addr'], s['size']) for s in loaded(lb)] != [(s['name'], s['addr'], s['size']) for s in loaded(db)]:
        problems.append('the debug file describes other loaded sections')
    return problems


def main(argv):
    if len(argv) >= 2 and argv[0] == 'info':
        print(json.dumps([info(p) for p in argv[1:]], indent=1))
        return 0
    if len(argv) == 3 and argv[0] == 'same-code':
        diffs, names = same_code(argv[1], argv[2])
        print(json.dumps({'same_code': not diffs, 'compared_sections': names, 'differences': diffs}, indent=1))
        return 0 if not diffs else 1
    if len(argv) == 3 and argv[0] == 'pair':
        problems = pair(argv[1], argv[2])
        print(json.dumps({'pair': not problems, 'problems': problems}, indent=1))
        return 0 if not problems else 1
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == '__main__':
    try:
        sys.exit(main(sys.argv[1:]))
    except ElfError as e:
        print('ELF: %s' % e, file=sys.stderr)
        sys.exit(2)
