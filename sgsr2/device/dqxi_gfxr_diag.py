#!/usr/bin/env python3
"""Diagnóstico da captura GFXReconstruct: por que o jogo não abriu (ou caiu) com a camada ligada.

uso: dqxi_gfxr_diag.py <logcat.txt> <gfxr-log.txt|-> <log-do-jogo.txt|-> <pasta de saída> [pacote]

Do logcat (formato threadtime) fica só o que é do jogo e da parte gráfica: as linhas dos processos do jogo com marcadores
gráficos ou de queda (gfxrecon, vulkan, libc, linker, Adreno, dmhost...), a ficha de queda (DEBUG) que fala do jogo, sem a
impressão digital do sistema, e as linhas do ActivityManager sobre o jogo começar ou morrer. Linhas de outros apps não entram.
Grava logcat-filtrado.txt, resumo.txt e (se existirem) gfxr-log.txt e log-jogo-fim.txt (o fim do log do jogo).
"""
import os
import re
import sys

PKG = 'org.nx2a.dragonquestxide.mobile.test'
RE_LINE = re.compile(r'^\d\d-\d\d \d\d:\d\d:\d\d\.\d+\s+(\d+)\s+(\d+)\s+([VDIWEFA])\s+(.*?)\s*: (.*)$')
TAGS = {'gfxrecon', 'vulkan', 'libc', 'AndroidRuntime', 'dmhost', 'linker', 'nativeloader', 'GraphicsEnvironment', 'GraphicsEnv',
        'libEGL', 'adrenotools', 'turnip', 'MESA', 'DEBUG', 'crash_dump64'}
AM_TAGS = ('ActivityManager', 'ActivityTaskManager')
AM_WORDS = ('Start proc', 'has died', 'Killing', 'ANR in', 'Force finishing', 'crash', 'Process ')
MAX_LINES = 600
GAME_TAIL = 300


def tag_ok(tag):
    return tag in TAGS or tag.startswith('Adreno') or tag.startswith('gfxrecon')


def game_pids(lines, pkg):
    pk = re.escape(pkg)
    pats = (re.compile(r'Start proc (\d+):%s(?::[\w.]+)?/' % pk), re.compile(r'Process %s(?::[\w.]+)? \(pid (\d+)\)' % pk),
            re.compile(r'Killing (\d+):%s' % pk), re.compile(r'pid[: ]+(\d+)[^>]*>>> %s' % pk), re.compile(r'pid (\d+) \(%s' % pk))
    pids = set()
    for l in lines:
        for p in pats:
            pids.update(p.findall(l))
    return pids


def filter_logcat(text, pkg=PKG):
    lines = [l for l in text.splitlines() if l and not l.startswith('---------')]
    pids = game_pids(lines, pkg)
    crash_pids = set()   # crash_dump processes whose report names the game
    for l in lines:
        m = RE_LINE.match(l)
        if m and m.group(4) in ('DEBUG', 'crash_dump64') and ('>>> %s' % pkg in l or 'Cmdline: %s' % pkg in l):
            crash_pids.add(m.group(1))
    out = []
    for l in lines:
        m = RE_LINE.match(l)
        if not m or 'Build fingerprint' in l:
            continue
        pid, tag, msg = m.group(1), m.group(4), m.group(5)
        if (pid in pids and tag_ok(tag)) or tag.startswith('gfxrecon') or (pid in crash_pids and tag in ('DEBUG', 'crash_dump64')) \
                or (tag in AM_TAGS and pkg in msg and any(w in msg for w in AM_WORDS)):
            out.append(l)
    return out[-MAX_LINES:]


def first(lines, pat, n=1):
    r = re.compile(pat)
    return [l for l in lines if r.search(l)][:n]


def summarize(logcat, gfxr_log, game_log):
    out = []
    enabled = first(logcat, r'(GraphicsEnvironment|GraphicsEnv|vulkan).*gfxreconstruct', 2)
    loaded = first(logcat + gfxr_log, r'Initializing GFXReconstruct capture layer')
    out.append('O Android ligou a camada para o jogo: ' + ('sim' if enabled else 'não aparece no logcat'))
    out.append('A camada carregou dentro do jogo: ' + ('sim' if loaded else 'não aparece'))
    errors = first(logcat, r'\s[EF]\s+gfxrecon\s*:', 12) + first(gfxr_log, r'\b(ERROR|FATAL)\b', 12)
    if errors:
        out += ['Erros da camada:'] + ['  ' + l for l in errors]
    tracking = first(logcat + gfxr_log, r'(?i)(page.?guard|userfaultfd|memory tracking)', 4)
    if tracking:
        out += ['Rastreio de memória:'] + ['  ' + l for l in tracking]
    fatal = first(logcat, r'Fatal signal|signal \d+ \(SIG|Abort message', 4) + first(logcat, r'DEBUG\s*:\s+#0[0-7] ', 8)
    if fatal:
        out += ['Queda do jogo (sistema):'] + ['  ' + l for l in fatal]
    died = first(logcat, r'(has died|Killing \d+:)', 3)
    if died:
        out += ['Fim do processo:'] + ['  ' + l for l in died]
    game = first(game_log, r'CRASH|failed: -\d|\[RED\]|(?i:fatal)|SIGSEGV|abort', 12)
    if game:
        out += ['Log do jogo (motor):'] + ['  ' + l for l in game]
    if not (enabled or loaded or errors or fatal or died or game):
        out.append('Nada do jogo nem da camada no logcat: o Android pode já ter apagado as linhas (faça a tentativa e rode o diagnóstico logo depois).')
    return out


def read_lines(path):
    if path == '-' or not os.path.isfile(path):
        return []
    with open(path, encoding='utf-8', errors='replace') as f:
        return f.read().splitlines()


def main(argv):
    if len(argv) < 5:
        print(__doc__)
        return 2
    logcat_path, gfxr_path, game_path, outdir = argv[1:5]
    pkg = argv[5] if len(argv) > 5 else PKG
    with open(logcat_path, encoding='utf-8', errors='replace') as f:
        logcat = filter_logcat(f.read(), pkg)
    gfxr_log, game_log = read_lines(gfxr_path), read_lines(game_path)[-GAME_TAIL:]
    os.makedirs(outdir, exist_ok=True)
    files = [('logcat-filtrado.txt', logcat), ('gfxr-log.txt', gfxr_log), ('log-jogo-fim.txt', game_log)]
    for name, lines in files:
        if lines or name == 'logcat-filtrado.txt':
            with open(os.path.join(outdir, name), 'w', encoding='utf-8') as f:
                f.write('\n'.join(lines) + ('\n' if lines else ''))
    res = summarize(logcat, gfxr_log, game_log)
    with open(os.path.join(outdir, 'resumo.txt'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(res) + '\n')
    print('\n'.join(res))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
