#!/usr/bin/env python3
"""Resumo de uma rodada de medição do DQXI S no N+ (rev .3): lê o trecho do log.txt do jogo gravado durante a rodada e as amostras
do aparelho (GPU, CPU, temperatura) que dqxi_sgsr2.sh bench coletou, e escreve resultado.txt e uma linha em matriz.tsv.

Só lê arquivos locais. Nada sai do aparelho. As linhas reconhecidas são as que o motor escreve (formatos do código, não inventados):
  [pace] <fps> fps (itv 1v=.. 2v=.. 3v+=..), work p50=../p90=../p95=.. ms, GPU=.. ms, late=../64, fg=.., thermal=..   (perf_android.c, a cada 600 quadros)
  [nvn] timing up to frame N: <nome> p50 x / p95 y / max z ms (n frames); ...   (hle_nvn.c tsummary, a cada 300 quadros: frame time, GPU...)
  [nvn] frame interval up to frame N: >T ms a / b frames, p99 x ms                                                      (hle_nvn.c)
  [vk] replay per frame (last 600): ... replay X ms ..., queue submit Y ms ...; GPU busy Z ms; ...                       (gfx_vk_present.c)
  [vk] scene: render WxH..WxH of WxH, mean P% of its pixels, N size changes in F frames (..., SGSR 2 on|off)           (rev .3)
  main: dynamic resolution budgets a b c d ms (the game's ...; preference P, T fps target)                              (rev .3)
  [vk] counter timestamps: R MHz NVN ticks (...)                                                                        (rev .3)
  main: Unreal t.MaxFPS (game thread) A → B fps (...)                                                                   (hle_fpslock.c)
  [vk] SGSR2 GPU time, ms, median / p95 / max of N frames (...): ...                                                    (gfx_vk_sgsr2_frame.c)

uso: dqxi_bench_parse.py <pasta da rodada> <rótulo> [matriz.tsv]
  a pasta tem log-trecho.txt (as linhas novas do log.txt) e amostras.tsv (t, gpu_mhz, gpu_busy, cpu_big_mhz, bateria_c, termico)
"""
import os
import re
import statistics
import sys

RE_PACE = re.compile(r'\[pace\] ([\d.]+) fps \(itv 1v=(\d+) 2v=(\d+) 3v\+=(\d+)\), work p50=([\d.]+)/p90=([\d.]+)/p95=([\d.]+) ms, GPU=([\d.]+) ms, late=(\d+)/64, fg=(\w+).*?thermal=([\d.-]+)')
RE_CPU_SPAN = re.compile(r'cpu_span p50=([\d.]+)/p95=([\d.]+) ms \(n=(\d+)\)')
RE_TIMING = re.compile(r'\[nvn\] timing up to frame \d+:(.*)$')
RE_TITEM = re.compile(r' ([^;]+?) p50 ([\d.]+) / p95 ([\d.]+) / max ([\d.]+) ms \((\d+) frames\);')
RE_ITV = re.compile(r'\[nvn\] frame interval up to frame \d+: >([\d.]+)ms (\d+) / (\d+) frames, p99 ([\d.]+) ms')
RE_REPLAY = re.compile(r'replay per frame \(last 600\): ([\d.]+) draws, replay ([\d.]+) ms .*?queue submit ([\d.]+) ms.*?GPU busy ([\d.]+) ms')
RE_SCENE = re.compile(r'scene: render (\d+)x(\d+)\.\.(\d+)x(\d+) of (\d+)x(\d+), mean ([\d.]+)% of its pixels, (\d+) size changes in (\d+) frames \(presents \d+-\d+, SGSR 2 (on|off)\)')
RE_BUDGET = re.compile(r'dynamic resolution budgets ([\d.]+) ([\d.]+) ([\d.]+) ([\d.]+) ms \(the game\'s ([\d.]+) ([\d.]+) ([\d.]+) ([\d.]+).*?preference (\d+), (\d+) fps target\)')
RE_BUDGET_READY = re.compile(r'dynamic resolution budgets at main\+0x[0-9a-f]+ .*?the game\'s values ([\d.]+) ([\d.]+) ([\d.]+) ([\d.]+) ms')
RE_TICK = re.compile(r'counter timestamps: ([\d.]+) MHz NVN ticks')
RE_MAXFPS = re.compile(r'Unreal t\.MaxFPS \(game thread\) (\S+) → (\d+) fps')
RE_SGSR2 = re.compile(r'SGSR2 GPU time, ms, median / p95 / max of (\d+) frames[^:]*: (.*?); slot busy')
RE_GUIDED = re.compile(r'SGSR2 FG: (\d+) originals, (\d+) intermediate submissions in ([\d.]+) s')
RE_REFUSED = re.compile(r'\[RED\] main: dynamic resolution budget')


def mean(xs):
    return statistics.fmean(xs) if xs else None


def fmt(x, nd=1):
    return '-' if x is None else f'{x:.{nd}f}'


def parse_log(lines):
    r = {'pace': [], 'timing': {}, 'itv': [], 'replay': [], 'scene': [], 'budget': None, 'budget_game': None, 'tick': None,
         'maxfps': None, 'sgsr2': None, 'guided': [], 'refused': False}
    for ln in lines:
        m = RE_PACE.search(ln)
        if m:
            r['pace'].append({'fps': float(m[1]), 'i1': int(m[2]), 'i2': int(m[3]), 'i3': int(m[4]), 'p50': float(m[5]), 'p90': float(m[6]),
                              'p95': float(m[7]), 'gpu': float(m[8]), 'late': int(m[9]), 'fg': m[10], 'thermal': float(m[11])})
            cpu = RE_CPU_SPAN.search(ln)
            if cpu and 16 <= int(cpu[3]) <= 64:
                r['pace'][-1]['cpu_span'] = (float(cpu[1]), float(cpu[2]))
            continue
        m = RE_TIMING.search(ln)
        if m:
            for it in RE_TITEM.finditer(m[1] + ';' if not m[1].endswith(';') else m[1]):
                r['timing'].setdefault(it[1].strip(), []).append((float(it[2]), float(it[3]), float(it[4]), int(it[5])))
            continue
        m = RE_ITV.search(ln)
        if m:
            r['itv'].append({'over': int(m[2]), 'n': int(m[3]), 'p99': float(m[4])})
            continue
        m = RE_REPLAY.search(ln)
        if m:
            r['replay'].append({'draws': float(m[1]), 'replay': float(m[2]), 'submit': float(m[3]), 'gpu_busy': float(m[4])})
            continue
        m = RE_SCENE.search(ln)
        if m:
            r['scene'].append({'min': (int(m[1]), int(m[2])), 'max': (int(m[3]), int(m[4])), 'alloc': (int(m[5]), int(m[6])), 'mean_pct': float(m[7]),
                               'changes': int(m[8]), 'frames': int(m[9]), 'sgsr2': m[10]})
            continue
        m = RE_BUDGET.search(ln)
        if m:
            r['budget'] = {'now': [float(m[i]) for i in range(1, 5)], 'game': [float(m[i]) for i in range(5, 9)], 'pref': int(m[9]), 'target': int(m[10])}
            continue
        m = RE_BUDGET_READY.search(ln)
        if m:
            r['budget_game'] = [float(m[i]) for i in range(1, 5)]
            continue
        m = RE_TICK.search(ln)
        if m:
            r['tick'] = m[1]
            continue
        m = RE_MAXFPS.search(ln)
        if m:
            r['maxfps'] = int(m[2])
            continue
        m = RE_SGSR2.search(ln)
        if m:
            r['sgsr2'] = m[2].strip()
            continue
        m = RE_GUIDED.search(ln)
        if m and float(m[3]) > 0:
            r['guided'].append((int(m[1]), int(m[2]), float(m[3])))
            continue
        if RE_REFUSED.search(ln):
            r['refused'] = True
    return r


def parse_samples(path):
    rows = []
    if not os.path.exists(path):
        return rows
    with open(path, encoding='utf-8', errors='replace') as f:
        for ln in f:
            p = ln.rstrip('\n').split('\t')
            if len(p) < 6 or p[0] == 't':
                continue
            def num(s):
                try:
                    return float(s)
                except ValueError:
                    return None
            rows.append({'t': num(p[0]), 'gpu_mhz': num(p[1]), 'gpu_busy': num(p[2]), 'cpu_big_mhz': num(p[3]), 'bat_c': num(p[4]), 'thermal': p[5]})
    return rows


def summarize(r, samples):
    s = {}
    pace = r['pace']
    s['fps'] = mean([p['fps'] for p in pace])
    s['work_p50'] = mean([p['p50'] for p in pace])
    s['work_p95'] = mean([p['p95'] for p in pace])
    s['gpu_ms'] = mean([p['gpu'] for p in pace])
    s['pace_windows'] = len(pace)
    ft = r['timing'].get('frame time')   # hle_nvn.c g_tname: frame time, frame work, NVN submit+present, GPU, ...
    s['frame_p50'] = mean([t[0] for t in ft]) if ft else None
    s['frame_p95'] = mean([t[1] for t in ft]) if ft else None
    gt = r['timing'].get('GPU')
    s['gpu_p50'] = mean([t[0] for t in gt]) if gt else None
    s['gpu_p95'] = mean([t[1] for t in gt]) if gt else None
    p99 = [i['p99'] for i in r['itv']]
    s['frame_p99'] = mean(p99)
    s['low1'] = 1000.0 / max(p99) if p99 else None   # 1% low: 1000 / o pior p99 do intervalo entre quadros na rodada
    s['frame_mean'] = 1000.0 / s['fps'] if s['fps'] else None
    rp = r['replay']
    s['replay_ms'] = mean([x['replay'] for x in rp])
    s['submit_ms'] = mean([x['submit'] for x in rp])
    s['gpu_busy_ms'] = mean([x['gpu_busy'] for x in rp])
    sc = r['scene']
    if sc:
        s['scene_min'] = '%dx%d' % min((x['min'] for x in sc), key=lambda wh: wh[0] * wh[1])
        s['scene_max'] = '%dx%d' % max((x['max'] for x in sc), key=lambda wh: wh[0] * wh[1])
        s['scene_alloc'] = '%dx%d' % sc[-1]['alloc']
        s['scene_mean_pct'] = mean([x['mean_pct'] for x in sc])
        s['scene_changes'] = sum(x['changes'] for x in sc)
        s['sgsr2'] = sc[-1]['sgsr2']
    s['gpu_mhz'] = mean([x['gpu_mhz'] for x in samples if x['gpu_mhz'] is not None])
    s['gpu_busy'] = mean([x['gpu_busy'] for x in samples if x['gpu_busy'] is not None])
    s['cpu_big_mhz'] = mean([x['cpu_big_mhz'] for x in samples if x['cpu_big_mhz'] is not None])
    bats = [x['bat_c'] for x in samples if x['bat_c'] is not None]
    s['bat_start'] = bats[0] if bats else None
    s['bat_end'] = bats[-1] if bats else None
    th = [x['thermal'] for x in samples if x['thermal'] not in ('', '-')]
    s['thermal_max'] = max(th) if th else None
    return s


COLUMNS = ['rotulo', 'fps', 'frame_mean', 'frame_p50', 'frame_p95', 'frame_p99', 'low1', 'work_p50', 'work_p95', 'gpu_ms', 'gpu_p50', 'gpu_p95', 'gpu_busy_ms',
           'replay_ms', 'submit_ms', 'scene_min', 'scene_max', 'scene_alloc', 'scene_mean_pct', 'scene_changes', 'sgsr2', 'maxfps',
           'tick_mhz', 'budget_pref', 'budget_ms', 'gpu_mhz', 'gpu_busy', 'cpu_big_mhz', 'bat_start', 'bat_end', 'thermal_max', 'sgsr2_gpu']


def row(label, r, s):
    b = r['budget']
    vals = {'rotulo': label, 'maxfps': r['maxfps'], 'tick_mhz': r['tick'], 'budget_pref': b['pref'] if b else None,
            'budget_ms': '/'.join(fmt(x) for x in b['now']) if b else ('/'.join(fmt(x) for x in r['budget_game']) if r['budget_game'] else None),
            'sgsr2_gpu': r['sgsr2']}
    vals.update(s)
    out = []
    for c in COLUMNS:
        v = vals.get(c)
        out.append('-' if v is None else (fmt(v) if isinstance(v, float) else str(v)))
    return out


def thermal_summary(pace):
    ranges = (('desconhecido', -float('inf'), 0), ('<0.85', 0, 0.85),
              ('0.85–0.92', 0.85, 0.92), ('>=0.92', 0.92, float('inf')))
    lines = []
    for label, low, high in ranges:
        windows = [p for p in pace if low <= p['thermal'] < high and p['fps'] > 0]
        if windows:
            # Each pace window represents 600 frames. Combine their elapsed times.
            fps = statistics.harmonic_mean(p['fps'] for p in windows)
            spans = [p['cpu_span'][1] for p in windows if 'cpu_span' in p]
            lines.append(f'  thermal {label}: {len(windows)} janelas; {fps:.1f} fps; '
                         f'GPU {fmt(mean([p["gpu"] for p in windows]))} ms; '
                         f'CPU span p95 médio {fmt(mean(spans))} ms')
    return lines


def main(argv):
    if len(argv) < 3:
        print(__doc__)
        return 2
    d, label = argv[1], argv[2]
    matrix = argv[3] if len(argv) > 3 else None
    with open(os.path.join(d, 'log-trecho.txt'), encoding='utf-8', errors='replace') as f:
        r = parse_log(f.readlines())
    samples = parse_samples(os.path.join(d, 'amostras.tsv'))
    s = summarize(r, samples)
    vals = row(label, r, s)
    lines = [f'rodada: {label}']
    for c, v in zip(COLUMNS, vals):
        lines.append(f'  {c:15s} {v}')
    lines.extend(thermal_summary(r['pace']))
    if r['guided']:
        originals, intermediates, seconds = map(sum, zip(*r['guided']))
        lines.append(f'  Interpolação SGSR 2 em {seconds:.1f} s de janelas completas')
        lines.append(f'    Originais aceitos pelo Vulkan: {originals} ({originals / seconds:.1f} FPS)')
        lines.append(f'    Intermediários aceitos: {intermediates}')
        lines.append(f'    Saída enviada ao Android: {(originals + intermediates) / seconds:.1f} FPS')
    if r['refused']:
        lines.append('  ATENÇÃO: o motor recusou os orçamentos (estrutura diferente); veja log-trecho.txt')
    if not r['pace']:
        lines.append('  ATENÇÃO: nenhuma linha [pace] na rodada (rodada curta demais? use 90 s ou mais)')
    if not r['scene']:
        lines.append('  ATENÇÃO: nenhuma linha "scene:" (a rodada não chegou a 600 quadros com cena 3D, ou o motor não é o rev .3)')
    text = '\n'.join(lines) + '\n'
    with open(os.path.join(d, 'resultado.txt'), 'w', encoding='utf-8') as f:
        f.write(text)
    if matrix:
        new = not os.path.exists(matrix)
        with open(matrix, 'a', encoding='utf-8') as f:
            if new:
                f.write('\t'.join(COLUMNS) + '\n')
            f.write('\t'.join(vals) + '\n')
    sys.stdout.write(text)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
