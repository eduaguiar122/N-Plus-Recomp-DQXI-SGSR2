#!/usr/bin/env python3
"""Receipt and artifact folders for one engine build (GitHub workflow sgsr2-engine.yml, or by hand after build_host.sh).

    engine_receipt.py --work WORK --version 3.7.6 --commit SHA --out DIR [--llvm NDK_LLVM_BIN]

Reads WORK/out-<v>-release/libdmhost.so (reference) and WORK/out-<v>-release-symbols/{libdmhost.so,libdmhost.so.debug}, and writes:
    DIR/engine/   libdmhost.so (the stripped library of the symbols build: the one to install), engine-receipt.json, SHA256SUMS.txt, LEIA-ME.txt
    DIR/symbols/  libdmhost.so.debug (same build ID; never goes to the phone), engine-receipt.json, SHA256SUMS.txt
    both:         LICENSE-*.txt/.md, the licence texts of the combined work (GPL-3.0-or-later, MIT, BSD-3-Clause)
Fails (exit 1) when: the engine lacks the SGSR 2 / DQXI profile markers, the profile header is not the official one, the .debug file does not
pair with the library, or a code difference between the reference and the symbols build is not one of the harmless kinds.
The receipt holds hashes, build IDs and versions only.
"""
import argparse
import hashlib
import importlib.util
import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROFILE_H = '44f87aee257569aabde9cb40d35024b083148b8e7ae7619cfc73af5682089bf1'
ZIP_SHA = {'3.7.6': '435c21c4c413f0c47077e53d8728d28e00c509ce2a6f5d7e78daab676a2ecf77'}
# what this tree built on the development machine (NDK r27c 27.2.12479018); a different hash on CI is reported, not hidden
EXPECTED = {'3.7.6': {'release': '7e10202629e5070314aaf30c050cd2a0ac0b3edf9c53e816de1063709939d8cd',
                      'symbols_lib': '26c9d0269bd4cc9de24cefa40c65d856555e4a7298fdfb79d4bf52b52962def4',
                      'symbols_debug': 'f50bdb18dce6043c60cdd98bc1113dbc72f21af49d7b3798214bb258c64591ba'}}
HOOK_REV = 'nplus-3.7.6-2026-12-10.7'
# the library is a combined work (GPL-3.0-or-later, see sgsr2/LICENCAS.md section 4): every artifact carries these texts, taken from the
# extracted N+ tree the build used (the BSD-3 one is created by the patch), plus the AMD MIT notice kept in the RCAS shader header
LICENSE_FILES = (('LICENSE-GPL-3.0.txt', 'dm/android/lsfg/COPYING'), ('LICENSE-lsfg.md', 'dm/android/lsfg/LICENSE.md'),
                 ('LICENSE-nxnative-MIT.txt', 'LICENSE'), ('LICENSE-sgsr2-BSD-3-Clause.txt', 'dm/LICENSE.sgsr2.txt'))
RCAS_SHADER = 'dm/android/shaders/sgsr2_rcas.comp'


def license_texts(nxnative):
    """{artifact name: bytes} for the licence texts; raises when one is missing (an artifact without them is not published)."""
    out = {}
    for name, rel in LICENSE_FILES:
        out[name] = (nxnative / rel).read_bytes()
    lines = (nxnative / RCAS_SHADER).read_text(encoding='utf-8').splitlines()
    start = next(i for i, ln in enumerate(lines) if 'Copyright (c) 2021 Advanced Micro Devices' in ln)
    end = next(i for i in range(start, len(lines)) if 'DEALINGS IN THE SOFTWARE' in lines[i])
    out['LICENSE-rcas-AMD-MIT.txt'] = ('RCAS (sgsr2_rcas.comp), after FsrRcasF of AMD FidelityFX Super Resolution 1.0:\n\n'
                                       + '\n'.join(ln[3:] if ln.startswith('// ') else ln.lstrip('/') for ln in lines[start:end + 1])
                                       + '\n').encode('utf-8')
    return out


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def sha256(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


LEIA_ME = """Motor SGSR 2 do DQXI S para o N+ Recomp {version} (rev {rev}), gerado pelo GitHub Actions
commit {commit}

libdmhost.so       o motor otimizado (mesmo código do release, compilado com -g e depois sem os símbolos)
                   sha256 {lib_sha}
                   build ID {build_id}
engine-receipt.json hashes, build IDs, versão do N+, patch, NDK e as verificações feitas
SHA256SUMS.txt     confira com:  sha256sum -c SHA256SUMS.txt

No Termux, com o kit em ~/dqxi-kit (git clone -b dqxi/sgsr2-debuggable do fork N-Plus-Recomp-DQXI-SGSR2):
  bash ~/dqxi-kit/sgsr2/device/dqxi_sgsr2.sh motor ~/storage/downloads/dqxi-sgsr2-engine-{commit}.zip
O kit extrai só estes arquivos para ~/dqxi-sgsr2/motor/<data>, roda o sha256sum -c, confere os marcadores do SGSR 2
e do perfil do DQXI e se este recibo não tem problemas. À mão, o equivalente é:
  sha256sum -c SHA256SUMS.txt
  python3 -I ~/dqxi-kit/sgsr2/device/dqxi_sgsr2_apk.py check-host --host libdmhost.so

Os símbolos (libdmhost.so.debug) estão no outro artefato, "dqxi-sgsr2-symbols-...": servem só para o LLDB / ndk-stack
no PC (ou nesta sessão de nuvem); não vão para o celular e não deixam o jogo mais lento.
Este artefato não tem APK, chave, ROM, save nem arquivo do jogo.

Licença: como o motor oficial, este libdmhost.so inclui o LSFG do N+ e por isso é obra combinada sob GPL-3.0-or-later
(LICENSE-GPL-3.0.txt, LICENSE-lsfg.md); o resto é MIT (LICENSE-nxnative-MIT.txt, LICENSE-rcas-AMD-MIT.txt) e BSD-3-Clause
(LICENSE-sgsr2-BSD-3-Clause.txt). Código-fonte correspondente: o ZIP oficial do N+ Recomp {version} (sha256 {zip_sha})
mais sgsr2/patches/nplus-{version}-sgsr2.patch do commit {commit} do repositório público eduaguiar122/N-Plus-Recomp-DQXI-SGSR2;
monta-se com  bash sgsr2/build/build_host.sh {version} --symbols  (o recibo traz os hashes esperados).
"""


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    p.add_argument('--work', required=True)
    p.add_argument('--version', default='3.7.6')
    p.add_argument('--commit', required=True)
    p.add_argument('--out', required=True)
    p.add_argument('--llvm', help='NDK llvm bin folder (for the instruction-level comparison)')
    p.add_argument('--ndk', help='NDK folder (source.properties is read for the revision)')
    a = p.parse_args(argv)
    elf = load(HERE / 'elf_check.py', 'elf_check')
    apk = load(HERE.parent / 'device' / 'dqxi_sgsr2_apk.py', 'dqxi_sgsr2_apk')
    work = Path(a.work)
    ref = work / ('out-%s-release' % a.version) / 'libdmhost.so'
    sym_dir = work / ('out-%s-release-symbols' % a.version)
    lib, dbg = sym_dir / 'libdmhost.so', sym_dir / 'libdmhost.so.debug'
    patch = HERE.parent / 'patches' / ('nplus-%s-sgsr2.patch' % a.version)
    problems = []
    host = apk.check_host(lib)
    if not (host['sgsr2'] and host['dqxi_profile']):
        problems.append('engine without the SGSR 2 / DQXI profile markers')
    if apk.SGSR2_MARKER + HOOK_REV.split('nplus-3.7.6-')[1].encode() not in lib.read_bytes():
        problems.append('engine without the hook revision %s' % HOOK_REV)
    profile = sha256(sym_dir / 'gen' / '01006C300E9F0000' / 'game_profile.h')
    if profile != PROFILE_H:
        problems.append('game_profile.h differs from the official DQXI template')
    pair = elf.pair(lib, dbg)
    problems += ['symbols: ' + x for x in pair]
    same, compared = elf.same_code(ref, lib)
    classified = None
    if same and a.llvm:
        classified = load(HERE / 'code_diff_classify.py', 'cdc').classify(a.llvm, str(ref), str(lib), str(dbg))
        if not classified.get('same_layout') or classified['unexplained']:
            problems.append('unexplained code differences between the release and the symbols build')
    ndk_rev = None
    if a.ndk and (Path(a.ndk) / 'source.properties').exists():
        for ln in (Path(a.ndk) / 'source.properties').read_text().splitlines():
            if ln.startswith('Pkg.Revision'):
                ndk_rev = ln.split('=', 1)[1].strip()
    exp = EXPECTED.get(a.version, {})
    got = {'release': sha256(ref), 'symbols_lib': sha256(lib), 'symbols_debug': sha256(dbg)}
    receipt = {
        'format': 'dqxi-sgsr2-engine-receipt', 'version': 1, 'commit': a.commit, 'title_id': '01006C300E9F0000',
        'nplus': {'version': a.version, 'release_zip_sha256': ZIP_SHA.get(a.version)},
        'patch': {'file': patch.name, 'sha256': sha256(patch)}, 'hook_revision': HOOK_REV, 'ndk_revision': ndk_rev,
        'game_profile_h_sha256': profile,
        'engine': {**elf.info(lib), 'sgsr2_marker': host['sgsr2'], 'dqxi_profile_marker': host['dqxi_profile'], 'install': True},
        'symbols': {**elf.info(dbg), 'pairs_with_engine': not pair, 'install': False},
        'reference_release': {**elf.info(ref), 'install': False,
                              'note': 'build_host.sh without --symbols: the reference release; the engine above is the same code compiled with -g'},
        'code_vs_reference': {'loaded_sections_compared': compared, 'differences': same, 'instruction_level': classified},
        'matches_development_build': {k: got[k] == exp.get(k) for k in got},
        'problems': problems,
    }
    for k in ('engine', 'symbols', 'reference_release'):
        receipt[k].pop('file', None)
    out = Path(a.out)
    eng, sym = out / 'engine', out / 'symbols'
    for d in (eng, sym):
        if d.exists():
            shutil.rmtree(d)
        d.mkdir(parents=True)
    shutil.copy2(lib, eng / 'libdmhost.so')
    shutil.copy2(dbg, sym / 'libdmhost.so.debug')
    try:
        licenses = license_texts(work / ('src-%s' % a.version) / 'N-Plus-Recomp' / 'nxnative')
    except (OSError, StopIteration) as e:
        licenses = {}
        problems.append('licence texts missing from the build tree (%s)' % e)
    for d in (eng, sym):
        for name, blob in licenses.items():
            (d / name).write_bytes(blob)
    text = json.dumps(receipt, indent=1, sort_keys=True) + '\n'
    for d in (eng, sym):
        (d / 'engine-receipt.json').write_text(text, encoding='utf-8')
    (eng / 'LEIA-ME.txt').write_text(LEIA_ME.format(version=a.version, rev=HOOK_REV, commit=a.commit, lib_sha=got['symbols_lib'],
                                                    build_id=receipt['engine']['build_id'], zip_sha=ZIP_SHA.get(a.version)),
                                     encoding='utf-8')
    for d in (eng, sym):
        lines = ['%s  %s\n' % (sha256(f), f.name) for f in sorted(d.iterdir()) if f.name != 'SHA256SUMS.txt']
        (d / 'SHA256SUMS.txt').write_text(''.join(lines), encoding='ascii')
    print(text)
    for k, ok in receipt['matches_development_build'].items():
        if not ok:
            print('NOTE: %s differs from the development build (%s); see the receipt' % (k, exp.get(k)), file=sys.stderr)
    if problems:
        print('FAILED: ' + '; '.join(problems), file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
