#!/usr/bin/env python3
"""Explain every .text difference between two builds of the same library that have the same layout (elf_check.py same-code
reports the count), using the NDK's llvm-objdump and llvm-nm.

    code_diff_classify.py LLVM_BIN_DIR A.so B.so SYMBOLS(.debug or unstripped)

Each differing instruction is put in one of two harmless classes, or listed as unexplained (exit 1):
  - "independent instructions in another order": inside one function, the differing positions hold the same instructions
    (same multiset), only scheduled differently;
  - "branch target moved onto the nop before the same block": the same branch whose target differs by 4 bytes, landing on the
    alignment nop that precedes the block in both builds.
Used for the --release vs --release --symbols comparison (clang -g perturbs scheduling slightly; the code is otherwise the same).
"""
import collections
import json
import re
import subprocess
import sys


def dis(llvm, lib):
    out = subprocess.run([llvm + '/llvm-objdump', '-d', '--no-show-raw-insn', '--section=.text', lib], capture_output=True, text=True,
                         check=True).stdout
    ins = {}
    for ln in out.splitlines():
        m = re.match(r'\s*([0-9a-f]+):\s+(.*)$', ln)
        if m:
            ins[int(m.group(1), 16)] = m.group(2).split('//')[0].split('<')[0].strip()
    return ins


def functions(llvm, symbols):
    out = []
    nm = subprocess.run([llvm + '/llvm-nm', '--defined-only', '-n', '-S', symbols], capture_output=True, text=True, check=True).stdout
    for ln in nm.splitlines():
        p = ln.split()
        if len(p) >= 4 and p[2] in 'tT':
            out.append((int(p[0], 16), int(p[1], 16), p[3]))
    return out


def classify(llvm, a_lib, b_lib, symbols):
    a, b = dis(llvm, a_lib), dis(llvm, b_lib)
    if sorted(a) != sorted(b):
        return {'same_layout': False}
    kinds, unexplained, funcs = collections.Counter(), [], []
    covered = set()
    for start, size, name in functions(llvm, symbols):
        ks = [k for k in range(start, start + size, 4) if k in a and a[k] != b[k]]
        covered.update(range(start, start + size, 4))
        if not ks:
            continue
        funcs.append(name)
        rest = []
        for k in ks:
            x, y = a[k].split(), b[k].split()
            if (len(x) == len(y) and x[:-1] == y[:-1] and x[0].startswith(('b', 'cb', 'tb'))
                    and re.fullmatch(r'0x[0-9a-f]+', x[-1]) and re.fullmatch(r'0x[0-9a-f]+', y[-1])):
                tx, ty = int(x[-1], 16), int(y[-1], 16)
                lo = min(tx, ty)
                if abs(tx - ty) == 4 and a.get(lo) == 'nop' and b.get(lo) == 'nop':
                    kinds['branch target moved onto the nop before the same block'] += 1
                    continue
            rest.append(k)
        if rest:
            if collections.Counter(a[k] for k in rest) == collections.Counter(b[k] for k in rest):
                kinds['independent instructions in another order'] += len(rest)
            else:
                unexplained.append({'function': name, 'at': [hex(k) for k in rest]})
    outside = [hex(k) for k in a if a[k] != b[k] and k not in covered]
    if outside:
        unexplained.append({'function': None, 'at': outside})
    return {'same_layout': True, 'differing_instructions': sum(kinds.values()) + sum(len(u['at']) for u in unexplained),
            'functions': len(funcs), 'classes': dict(kinds), 'unexplained': unexplained}


if __name__ == '__main__':
    if len(sys.argv) != 5:
        print(__doc__, file=sys.stderr)
        sys.exit(2)
    r = classify(*sys.argv[1:5])
    print(json.dumps(r, indent=1))
    sys.exit(0 if r.get('same_layout') and not r['unexplained'] else 1)
