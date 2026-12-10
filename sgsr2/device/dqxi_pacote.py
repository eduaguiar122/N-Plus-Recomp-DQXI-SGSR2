#!/usr/bin/env python3
"""Junta os logs dos testes do kit num relatório de texto e num zip, para o dono mandar para análise.

uso: dqxi_pacote.py <pasta do kit (~/dqxi-sgsr2)> <relatorio.txt> <logs.zip> [revisão do kit]

Só lê ~/dqxi-sgsr2/logs/<data>/, ~/dqxi-sgsr2/bench/, ~/dqxi-sgsr2/vetores/<data>/ e ~/dqxi-sgsr2/gfxr/<data>/, e só arquivos com os
nomes das listas abaixo (os que o kit grava ali com o log do jogo, as medições, o relatório do censo de vetores e o diagnóstico da
captura GFXReconstruct). Nunca entra: a chave, os APKs, os backups da pasta privada (saves), o motor, os relatórios de identidade (têm
o endereço do adb), o logcat inteiro (tem linhas de outros apps: do diagnóstico GFXR só entram as linhas do jogo, filtradas por
dqxi_gfxr_diag.py), as capturas .gfxr e as imagens que o censo de vetores copia (pass_NN.ppm/.f32): ficam só no aparelho.

O relatório de texto traz, por sessão: o resumo do `log`, os registros "SGSR2 ident" resumidos por papel e res_uid (são um por
quadro, por isso só o resumo) e o log.txt inteiro sem essas linhas. Quando duas cópias são da mesma sessão do jogo (a segunda
começa igual à primeira), só a parte nova entra. O zip leva os arquivos completos, com as linhas "SGSR2 ident".
"""
import collections
import os
from pathlib import Path
import re
import sys
import time
import zipfile

LOG_FILES = ('log.txt', 'log.prev.txt', 'sgsr2.txt', 'fps-resolucao.txt')
VETORES_FILES = ('relatorio.txt', 'censo-cvars.txt', 'log.txt')   # nunca as imagens pass_NN.ppm / .f32
GFXR_FILES = ('resumo.txt', 'gfxr-log.txt', 'log-jogo-fim.txt', 'logcat-filtrado.txt')   # nunca a captura .gfxr
FOLDERS = (('vetores', VETORES_FILES, 'VETORES DE MOVIMENTO'), ('gfxr', GFXR_FILES, 'CAPTURA GFXR (diagnóstico)'))
BENCH_FILES = ('resultado.txt', 'config.txt', 'amostras.tsv', 'log-trecho.txt', 'memoria-inicio.txt', 'memoria-fim.txt')
MAX_BODY_LINES = 40000   # por sessão no texto (o zip leva tudo)
RE_IDENT = re.compile(r'SGSR2 ident: .*?role (\w+) res_uid (\d+)')

SUMMARY = (   # (rótulo, padrão, qual linha): o mesmo resumo do comando log
    ('SGSR2 ligado', r'SGSR2: on', 'count'),
    ('primeira imagem', r'SGSR2: first frame', 'first'),
    ('quadros reconstruídos', r'frames upscaled by SGSR2', 'last'),
    ('tempo de GPU do SGSR 2', r'SGSR2 GPU time', 'last'),
    ('relógio da GPU', r'counter timestamps', 'first'),
    ('limite do jogo', r't\.MaxFPS', 'last'),
    ('orçamentos', r'dynamic resolution budget', 'last'),
    ('cena', r'scene: render', 'last'),
)


def read_lines(path):
    with open(path, encoding='utf-8', errors='replace') as f:
        return f.read().splitlines()


def kit_file(work, path, directory=False):
    # Check every component: both a session folder and a permitted filename can be links.
    root = Path(work)
    candidate = Path(path)
    for part in candidate.relative_to(root).parts:
        root = root / part
        if root.is_symlink():
            return False
    return candidate.is_dir() if directory else candidate.is_file()


def sessions(work):
    d = os.path.join(work, 'logs')
    if not kit_file(work, d, directory=True):
        return []
    return sorted(n for n in os.listdir(d) if kit_file(work, os.path.join(d, n), directory=True) and re.fullmatch(r'[0-9-]+', n))


def summary(lines):
    out = []
    for label, pat, how in SUMMARY:
        rx = re.compile(pat)
        hits = [l for l in lines if rx.search(l)]
        v = str(len(hits)) if how == 'count' else (hits[0] if how == 'first' else hits[-1]) if hits else '(nenhuma)'
        out.append(f'  {label:24s} {v}')
    fails = [l for l in lines if re.search(r'SGSR2.*(fail|error|disabled)', l, re.I) and 'SGSR2 ident' not in l]
    out.append(f'  {"falhas do SGSR 2":24s} {len(fails)}')
    out.append('  ritmo ([pace], uma linha a cada 600 quadros):')
    out += ['    ' + l for l in lines if '[pace]' in l] or ['    (nenhuma)']
    return out


def ident_summary(lines):
    per = collections.Counter()
    changed = collections.Counter()
    for l in lines:
        m = RE_IDENT.search(l)
        if m:
            per[(m[1], int(m[2]))] += 1
            if '(CHANGED)' in l:
                changed[m[1]] += 1
    if not per:
        return ['  (nenhum registro SGSR2 ident)']
    roles = collections.defaultdict(list)
    for (role, uid), n in per.items():
        roles[role].append((n, uid))
    out = []
    for role in sorted(roles):
        items = sorted(roles[role], reverse=True)
        top = ', '.join(f'res_uid {u}: {n}' for n, u in items[:8])
        out.append(f'  {role}: {sum(n for n, _ in items)} registros, {len(items)} res_uid diferentes, {changed[role]} CHANGED; {top}'
                   + (' …' if len(items) > 8 else ''))
    return out


def build(work, txt, zpath, rev=''):
    names = sessions(work)
    out = [f'DQXI S / SGSR 2: logs dos testes ({time.strftime("%Y-%m-%d %H:%M:%S")}, kit {rev or "?"})',
           'Gerado por dqxi_sgsr2.sh pacote. Só logs do jogo e medições: sem chave, APK, save, endereço do adb nem logcat inteiro (do diagnóstico GFXR, só as linhas do jogo).', '']
    prev = None   # (sessão, linhas) da última cópia incluída
    for name in names:
        d = os.path.join(work, 'logs', name)
        logf = os.path.join(d, 'log.txt') if kit_file(work, os.path.join(d, 'log.txt')) else os.path.join(d, 'log.prev.txt')
        if not kit_file(work, logf):
            continue
        lines = read_lines(logf)
        out += ['=' * 100, f'SESSÃO {name} ({os.path.basename(logf)}, {len(lines)} linhas)', '-- resumo']
        out += summary(lines)
        out += ['-- SGSR2 ident (resumo por papel)'] + ident_summary(lines)
        start = 0
        if prev and len(lines) >= len(prev[1]) and prev[1] and lines[:len(prev[1])] == prev[1]:
            start = len(prev[1])
            out.append(f'-- log (mesma sessão do jogo que {prev[0]}: só as linhas {start + 1} em diante; sem as linhas SGSR2 ident)')
        else:
            out.append('-- log (sem as linhas SGSR2 ident)')
        body = [l for l in lines[start:] if 'SGSR2 ident:' not in l]
        if len(body) > MAX_BODY_LINES:
            out.append(f'   ({len(body) - MAX_BODY_LINES} linhas do começo cortadas aqui; o zip tem o arquivo inteiro)')
            body = body[-MAX_BODY_LINES:]
        out += body
        out.append('')
        prev = (name, lines)
    bench = os.path.join(work, 'bench')
    if kit_file(work, bench, directory=True):
        for name in sorted(os.listdir(bench)):
            d = os.path.join(bench, name)
            if not kit_file(work, d, directory=True):
                continue
            out += ['=' * 100, f'MEDIÇÃO {name}']
            for f in ('resultado.txt', 'config.txt', 'amostras.tsv'):
                p = os.path.join(d, f)
                if kit_file(work, p):
                    out += [f'-- {f}'] + read_lines(p)
            out.append('')
        if kit_file(work, os.path.join(bench, 'matriz.tsv')):
            out += ['=' * 100, 'MATRIZ (bench/matriz.tsv)'] + read_lines(os.path.join(bench, 'matriz.tsv'))
    caps = []   # (pasta, data, arquivos)
    for folder, files, title in FOLDERS:
        base = os.path.join(work, folder)
        if not kit_file(work, base, directory=True):
            continue
        for name in sorted(n for n in os.listdir(base) if re.fullmatch(r'[0-9-]+', n) and kit_file(work, os.path.join(base, n), directory=True)):
            caps.append((folder, name, files))
            out += ['=' * 100, f'{title} {name}']
            for f in files:
                p = os.path.join(base, name, f)
                if kit_file(work, p):
                    lines = read_lines(p)
                    out.append(f'-- {f}' + (f' (as últimas {MAX_BODY_LINES} de {len(lines)} linhas; o zip tem o arquivo inteiro)' if len(lines) > MAX_BODY_LINES else ''))
                    out += lines[-MAX_BODY_LINES:]
            out.append('')
    if not names and not caps and not kit_file(work, bench, directory=True):
        out.append('(nenhum log: rode antes  bash dqxi_sgsr2.sh log  depois de jogar)')
    with open(txt + '.partial', 'w', encoding='utf-8') as f:
        f.write('\n'.join(out) + '\n')
    os.replace(txt + '.partial', txt)

    count = 0
    with zipfile.ZipFile(zpath + '.partial', 'w', zipfile.ZIP_DEFLATED) as z:
        for name in names:
            for f in LOG_FILES:
                p = os.path.join(work, 'logs', name, f)
                if kit_file(work, p):
                    z.write(p, f'logs/{name}/{f}'); count += 1
        if kit_file(work, bench, directory=True):
            for name in sorted(os.listdir(bench)):
                for f in BENCH_FILES:
                    p = os.path.join(bench, name, f)
                    if kit_file(work, p):
                        z.write(p, f'bench/{name}/{f}'); count += 1
            if kit_file(work, os.path.join(bench, 'matriz.tsv')):
                z.write(os.path.join(bench, 'matriz.tsv'), 'bench/matriz.tsv'); count += 1
        for folder, name, files in caps:
            for f in files:
                p = os.path.join(work, folder, name, f)
                if kit_file(work, p):
                    z.write(p, f'{folder}/{name}/{f}'); count += 1
        z.writestr('LEIA-ME.txt', __doc__)
    os.replace(zpath + '.partial', zpath)
    return len(names), count


def main(argv):
    if len(argv) < 4:
        print(__doc__)
        return 2
    n, count = build(argv[1], argv[2], argv[3], argv[4] if len(argv) > 4 else '')
    print(f'{n} sessão(ões) de log; {count} arquivo(s) no zip')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
