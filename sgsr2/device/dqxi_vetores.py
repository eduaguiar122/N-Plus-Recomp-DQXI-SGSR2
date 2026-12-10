#!/usr/bin/env python3
"""Censo de vetores de movimento do DQXI S (motor rev .5): diz se o próprio jogo grava um alvo de velocidade que o SGSR 2 possa ler.

uso: dqxi_vetores.py <pasta da captura>

A pasta é a que `dqxi_sgsr2.sh vetores-capturar` grava em ~/dqxi-sgsr2/vetores/<data>/:
  log.txt          as linhas do log.txt do jogo desde o pedido de captura ([MV], listas de passes, pass dump)
  censo-cvars.txt  as linhas "main: cvar" da varredura das variáveis de console (DM_UE_CVAR_SCAN=2), lidas no início do jogo
  pass_NN.ppm/.f32 as imagens de 2 canais de 16 bits que o motor salvou (e a profundidade do mesmo passe)

O que o motor registra (gfx_vk_exec.c / gfx_vk_exec_sgsr2.inc, DM_VK_SGSR2_MVSCAN=1):
  "--- pass K: WxH, colour formats a b, depth format d; c0=<offset>:<L|C|D>(WxH/<VkFormat>) ... d=..." no começo de cada passe;
  "    it reads <offset> ..." no fim (as imagens que o passe amostrou); "pass dump NN: WxH RG16 format F, ..., nonzero texels N, box ..."

A Unreal 4.18 (caminho deferred) grava a velocidade em PF_G16R16 = VK_FORMAT_R16G16_UNORM (77), num passe próprio depois do pré-passe de
profundidade (ou numa saída extra do G-buffer), só quando AA temporal, motion blur, SSR temporal ou AO de campo de distância pedem. Zero
nos dois canais quer dizer "nenhum objeto em movimento escreveu aqui" (a câmera entra pela reprojeção). Fora deste formato, nada é
tratado como velocidade.

Saída: relatório em texto (português) com o veredito, os passes com alvos de 2 canais, quem os lê, as estatísticas das imagens e as
variáveis de console ligadas a velocidade. Só lê arquivos; nada é enviado a lugar nenhum.
"""
from array import array
import collections
import os
import re
import sys

RG16 = {77: 'R16G16_UNORM', 78: 'R16G16_SNORM', 81: 'R16G16_UINT', 82: 'R16G16_SINT', 83: 'R16G16_SFLOAT'}
OTHER_TWO = {16: 'R8G8_UNORM', 103: 'R32G32_SFLOAT'}
DEPTH = {124: 'D16', 125: 'X8_D24', 126: 'D32F', 129: 'D24S8', 130: 'D32FS8'}
NAMES = {9: 'R8', 37: 'RGBA8', 43: 'RGBA8_SRGB', 44: 'BGRA8', 50: 'BGRA8_SRGB', 64: 'A2B10G10R10', 70: 'R16', 76: 'R16F', 91: 'RGBA16',
         97: 'RGBA16F', 98: 'R32UI', 100: 'R32F', 109: 'RGBA32F', 122: 'B10G11R11F', 123: 'E5B9G9R9', **RG16, **OTHER_TWO, **DEPTH}

RE_SUB = re.compile(r'--- submission at present (\d+)')
RE_PASS = re.compile(r'--- pass (\d+): (\d+)x(\d+), colour formats (-?\d+) (-?\d+), depth format (-?\d+);(.*)$')
RE_ATT = re.compile(r'\b(c\d|d)=([0-9a-f]+):([LCD])\((\d+)x(\d+)(?:/(-?\d+))?\)')
RE_READS = re.compile(r'(?<!\w)(it|before it, dispatches) reads((?: [0-9a-f]+)+)\s*$')
RE_DRAWS = re.compile(r'ended from 0x[0-9a-f]+ \((\d+) draws\)')
RE_SHADERS = re.compile(r'shaders at draw \d+: vs ([0-9a-f]+) fs ([0-9a-f]+)')
RE_MV_ON = re.compile(r'\[MV\] motion vector census on \(hook ([^)]+)\)')
RE_MV_REQ = re.compile(r'\[MV\] capture requested, seen at present (\d+): capturing at present (\d+)')
RE_MV_START = re.compile(r'\[MV\] capture (\d+): pass lists of presents (\d+)\.\.(\d+)')
RE_MV_NONE = re.compile(r'\[MV\] capture (\d+): no pass had a two-channel 16-bit colour target')
RE_MV_DONE = re.compile(r'\[MV\] capture (\d+): done')
RE_DUMP_OF = re.compile(r"pass dump (\d+) is the submission's pass (-?\d+) \(present (\d+)\)")
RE_DUMP_RG = re.compile(r'pass dump (\d+): (\d+)x(\d+) RG16 format (\d+), values (\S+) \.\. (\S+), nonzero texels (\d+), box (\d+),(\d+)-(\d+),(\d+) \S+ (\S+)')
RE_DUMP_DEPTH = re.compile(r'pass dump (\d+): depth (\d+)x(\d+) format (\d+), values (\S+) \.\. (\S+) \S+ (\S+)')
RE_CVAR = re.compile(r'main: cvar main\+(0x[0-9a-f]+): (int|float) (\S+) / (\S+) "(.*)"\s*$')
RE_CENSUS = re.compile(r'main: console variable census: (.*)$')
RE_HOOK = re.compile(r'SGSR2: on \(hook ([^,]+),')

# Palavras do texto de ajuda das variáveis que decidem se a Unreal grava velocidade (e o AA que o jogo usa)
CVAR_KEYS = (
    ('motion blur', 'motion blur'), ('motionblur', 'motion blur'), ('velocity', 'velocidade'), ('temporal', 'temporal (TAA/SSR)'),
    ('taa', 'temporal (TAA/SSR)'), ('anti-alias', 'anti-aliasing'), ('antialias', 'anti-aliasing'), ('anti alias', 'anti-aliasing'),
    ('screen space reflection', 'SSR'), ('ssr', 'SSR'), ('distance field', 'AO de campo de distância'), ('jitter', 'jitter'),
)


def fmt_name(f):
    return NAMES.get(f, str(f))


def read_lines(path):
    try:
        with open(path, encoding='utf-8', errors='replace') as fh:
            return fh.read().splitlines()
    except OSError:
        return []


def parse(lines):
    cap = {'on': None, 'requests': [], 'captures': {}, 'passes': [], 'dumps': {}, 'hook': None}
    cur_present, cur_pass, sub_index = None, None, -1
    pending = []   # "before it, dispatches reads ...": logged just before the header of the pass it precedes (the dispatches since the last pass)
    for line in lines:
        m = RE_HOOK.search(line)
        if m and not cap['hook']:
            cap['hook'] = m[1]
        m = RE_MV_ON.search(line)
        if m:
            cap['on'] = m[1]
            continue
        m = RE_MV_REQ.search(line)
        if m:
            cap['requests'].append((int(m[1]), int(m[2])))
            continue
        m = RE_MV_START.search(line)
        if m:
            cap['captures'][int(m[1])] = {'from': int(m[2]), 'to': int(m[3]), 'none': False, 'done': False}
            continue
        m = RE_MV_NONE.search(line)
        if m and int(m[1]) in cap['captures']:
            cap['captures'][int(m[1])]['none'] = True
            continue
        m = RE_MV_DONE.search(line)
        if m and int(m[1]) in cap['captures']:
            cap['captures'][int(m[1])]['done'] = True
            continue
        m = RE_SUB.search(line)
        if m:
            cur_present = int(m[1])
            sub_index += 1
            cur_pass = None
            pending = []
            continue
        m = RE_PASS.search(line)
        if m and cur_present is not None:
            atts = []
            for a in RE_ATT.finditer(m[7]):
                atts.append({'slot': a[1], 'off': a[2], 'load': a[3], 'w': int(a[4]), 'h': int(a[5]),
                             'fmt': int(a[6]) if a[6] is not None else None})
            cur_pass = {'present': cur_present, 'sub': sub_index, 'pass': int(m[1]), 'w': int(m[2]), 'h': int(m[3]),
                        'cfmt': (int(m[4]), int(m[5])), 'dfmt': int(m[6]), 'atts': atts, 'reads': [], 'pre_reads': pending,
                        'draws': None, 'shaders': []}
            pending = []
            # the first two colour formats are on the line itself: fill them in for an engine without /<format>
            cols = [a for a in atts if a['slot'].startswith('c')]
            for a in cols:
                i = int(a['slot'][1:])
                if i < 2 and a['fmt'] is None and cur_pass['cfmt'][i] > 0:
                    a['fmt'] = cur_pass['cfmt'][i]
            for a in atts:
                if a['slot'] == 'd' and a['fmt'] is None:
                    a['fmt'] = cur_pass['dfmt']
            cap['passes'].append(cur_pass)
            continue
        m = RE_READS.search(line)
        if m and cur_present is not None:
            if m[1] == 'it':
                if cur_pass is not None:
                    cur_pass['reads'].extend(m[2].split())
            else:
                pending.extend(m[2].split())
            continue
        m = RE_DRAWS.search(line)
        if m and cur_pass is not None:
            cur_pass['draws'] = int(m[1])
            continue
        m = RE_SHADERS.search(line)
        if m and cur_pass is not None and len(cur_pass['shaders']) < 8:
            cur_pass['shaders'].append((m[1], m[2]))
            continue
        m = RE_DUMP_OF.search(line)
        if m:
            cap['dumps'].setdefault(int(m[1]), {})['of'] = (int(m[2]), int(m[3]))
            continue
        m = RE_DUMP_RG.search(line)
        if m:
            cap['dumps'].setdefault(int(m[1]), {}).update(kind='rg', w=int(m[2]), h=int(m[3]), fmt=int(m[4]), lo=float(m[5]), hi=float(m[6]),
                                                          nonzero=int(m[7]), box=tuple(int(m[i]) for i in range(8, 12)), path=m[12])
            continue
        m = RE_DUMP_DEPTH.search(line)
        if m:
            cap['dumps'].setdefault(int(m[1]), {}).update(kind='depth', w=int(m[2]), h=int(m[3]), fmt=int(m[4]), path=m[7])
    return cap


def parse_cvars(lines):
    out, census = [], None
    for line in lines:
        m = RE_CVAR.search(line)
        if m:
            out.append({'off': m[1], 'type': m[2], 'v0': m[3], 'v1': m[4], 'help': m[5]})
            continue
        m = RE_CENSUS.search(line)
        if m:
            census = m[1]
    return out, census


def scene_size(passes):
    sizes = collections.Counter((p['w'], p['h']) for p in passes if any(a['slot'] == 'd' for a in p['atts']) and p['w'] * p['h'] >= 640 * 360)
    return sizes.most_common(1)[0][0] if sizes else None


def dump_stats(folder, d):
    """Estatísticas de um pass_NN.ppm.f32 de 2 canais (r, g por texel). Devolve (estatísticas, None) ou (None, motivo)."""
    name = os.path.basename(d.get('path', ''))
    p = os.path.join(folder, name + '.f32')
    if not name or not os.path.isfile(p) or os.path.islink(p):
        return None, 'arquivo .f32 não está na pasta: estatística só pela linha do log'
    n = d['w'] * d['h'] * 2
    a = array('f')
    try:
        with open(p, 'rb') as fh:
            a.fromfile(fh, n)
    except (OSError, EOFError):
        return None, f'arquivo .f32 incompleto (esperava {n * 4} bytes): estatística só pela linha do log'
    if sys.byteorder != 'little':
        a.byteswap()
    unorm = d['fmt'] == 77
    mags = []
    nz = 0
    for i in range(0, n, 2):
        r, g = a[i], a[i + 1]
        if r == 0.0 and g == 0.0:
            continue
        nz += 1
        if unorm:   # Unreal 4.18: EncodeVelocityToTexture(V) = V * (0.499 * 0.5) + 32767/65535, V em NDC; o TAA desloca o UV por V * (0.5, -0.5)
            vx = (r - 32767.0 / 65535.0) / (0.499 * 0.5)
            vy = (g - 32767.0 / 65535.0) / (0.499 * 0.5)
            mags.append(((vx * 0.5 * d['w']) ** 2 + (vy * 0.5 * d['h']) ** 2) ** 0.5)
    out = {'texels': n // 2, 'nonzero': nz}
    if mags:
        mags.sort()
        out['px_p50'] = mags[len(mags) // 2]
        out['px_p95'] = mags[min(len(mags) - 1, len(mags) * 95 // 100)]
        out['px_max'] = mags[-1]
    return out, None


def analyze(folder):
    lines = read_lines(os.path.join(folder, 'log.txt'))
    cvar_lines = read_lines(os.path.join(folder, 'censo-cvars.txt'))
    cap = parse(lines)
    cvars, census = parse_cvars(cvar_lines or lines)
    out = ['CENSO DE VETORES DE MOVIMENTO (DQXI S, SGSR 2)', '']
    hook = cap['on'] or cap['hook'] or next((RE_MV_ON.search(l)[1] for l in cvar_lines if RE_MV_ON.search(l)), None) \
        or next((RE_HOOK.search(l)[1] for l in cvar_lines if RE_HOOK.search(l)), None)
    out.append(f'motor: {hook or "(sem linha do motor no trecho)"}')
    caps = cap['captures']
    passes = cap['passes']
    presents = sorted({p['present'] for p in passes})
    rg = []   # (pass, attachment)
    other_two = []
    for p in passes:
        for a in p['atts']:
            if a['slot'].startswith('c') and a['fmt'] in RG16:
                rg.append((p, a))
            elif a['slot'].startswith('c') and a['fmt'] in OTHER_TWO:
                other_two.append((p, a))
    scene = scene_size(passes)
    out.append(f'capturas no trecho: {len(caps)}; presents listados: {len(presents)} ({presents[0]}..{presents[-1]})' if presents
               else f'capturas no trecho: {len(caps)}; nenhum passe listado')
    out.append(f'passes listados: {len(passes)}; tamanho da cena (passes com profundidade): {"%dx%d" % scene if scene else "(não achado)"}')
    scene_passes = [p for p in passes if scene and (p['w'], p['h']) == scene]
    out.append(f'passes no tamanho da cena: {len(scene_passes)}')
    window = next(iter(caps.values()), {})
    complete = (len(caps) == 1 and window['done'] and window['to'] - window['from'] == 2
                and presents == list(range(window['from'], window['to'] + 1))
                and all(any(p['present'] == n for p in scene_passes) for n in presents)
                and len(scene_passes) >= 4)

    # consumers: a later pass (same present) or dispatch that samples the image
    def consumers(p0, off):
        found = []
        for q in passes:
            if q['present'] != p0['present'] or (q['sub'], q['pass']) <= (p0['sub'], p0['pass']):
                continue
            if off in q['reads'] or off in q['pre_reads']:
                found.append(q)
            if any(a['off'] == off for a in q['atts']):
                break  # a later producer now owns this offset
        return found

    rg_dumps = [d for d in cap['dumps'].values() if d.get('kind') == 'rg']
    verdict, detail = None, []
    matched = []
    for p, a in rg:
        if not scene or (a['w'], a['h']) != scene or a['fmt'] != 77:
            continue
        # Rev .5 identifies a dump by present + pass, but pass numbers restart
        # at each submission. Refuse ambiguous owners and multiple matching MRTs.
        owners = [q for q in passes if (q['present'], q['pass']) == (p['present'], p['pass'])]
        if len(owners) != 1 or sum(x['fmt'] in RG16 for x in p['atts']) != 1:
            continue
        for d in rg_dumps:
            if (d.get('of') == (p['pass'], p['present'])
                    and (d['fmt'], d['w'], d['h']) == (a['fmt'], a['w'], a['h'])
                    and 0 <= d['nonzero'] <= a['w'] * a['h']):
                matched.append((d, p, a, consumers(p, a['off'])))
    all_formats = all(a['fmt'] is not None for p in passes for a in p['atts'])
    if not complete or (not rg and not (all_formats and window.get('none'))):
        verdict = 'CAPTURA INCOMPLETA'
        detail.append('Faltam quadros, formatos ou confirmação final do motor. Repita uma única captura no mapa.')
    elif not rg:
        verdict = 'O JOGO NÃO GERA VETORES DE MOVIMENTO NESTA CONFIGURAÇÃO'
        detail.append(f'Nenhum dos {len(passes)} passes de {len(presents)} quadros escreveu um alvo R16G16 na lista de anexos.')
    elif matched:
        d, p, a, users = max(matched, key=lambda row: (bool(row[0]['nonzero']), bool(row[3])))
        if d['nonzero']:
            verdict = 'CANDIDATO R16G16_UNORM COM TEXELS ESCRITOS'
            detail.append('Compare câmera parada, movimento conhecido e sinal nos dois eixos. Formato e ocupação ainda não identificam velocidade.')
        else:
            verdict = 'CANDIDATO R16G16_UNORM VAZIO NO DUMP PAREADO'
        detail.append(f"Present {p['present']}, passe {p['pass']}, {a['slot']}, texels escritos {d['nonzero']}, leitores posteriores {len(users)}.")
    else:
        verdict = 'ALVO DE DOIS CANAIS SEM DUMP NATIVO PAREADO'
        detail.append('Confira formato, dimensão, present, submissão e passe antes de interpretar o conteúdo.')
    out += ['', f'VEREDITO: {verdict}'] + [f'  {t}' for t in detail]

    if rg:
        out += ['', 'ALVOS DE 2 CANAIS DE 16 BITS (candidatos a velocidade):']
        for p, a in rg:
            users = consumers(p, a['off'])
            out.append(f"  present {p['present']} passe {p['pass']}: {a['slot']} {fmt_name(a['fmt'])} {a['w']}x{a['h']} imagem {a['off']} "
                       f"(início {dict(L='carrega', C='limpa', D='descarta')[a['load']]}), {p['draws'] if p['draws'] is not None else '?'} draws, "
                       f"profundidade {fmt_name(p['dfmt'])}; lido depois por: "
                       + (', '.join(f"passe {q['pass']} ({q['w']}x{q['h']})" for q in users[:6]) or 'ninguém neste quadro'))
            for vs, fs in p['shaders'][:3]:
                out.append(f'      shaders vs {vs} fs {fs}')
    if other_two:
        out += ['', 'OUTROS ALVOS DE 2 CANAIS (não são o formato da velocidade da Unreal):']
        for p, a in other_two[:12]:
            out.append(f"  present {p['present']} passe {p['pass']}: {a['slot']} {fmt_name(a['fmt'])} {a['w']}x{a['h']}")
    if rg_dumps:
        out += ['', 'IMAGENS SALVAS (2 canais):']
        for k in sorted(cap['dumps']):
            d = cap['dumps'][k]
            if d.get('kind') != 'rg':
                continue
            of = d.get('of')
            out.append(f"  pass_{k:02d}: {d['w']}x{d['h']} {fmt_name(d['fmt'])} do passe {of[0] if of else '?'} (present {of[1] if of else '?'}); "
                       f"valores {d['lo']:.5f}..{d['hi']:.5f}; texels escritos {d['nonzero']} de {d['w'] * d['h']} "
                       f"({100.0 * d['nonzero'] / max(1, d['w'] * d['h']):.2f}%), caixa {d['box'][0]},{d['box'][1]}-{d['box'][2]},{d['box'][3]}")
            st, why = dump_stats(folder, d)
            if st and 'px_p50' in st:
                out.append(f"      movimento (decodificação da Unreal 4.18, INFERIDO): mediana {st['px_p50']:.2f} px, p95 {st['px_p95']:.2f} px, "
                           f"máximo {st['px_max']:.2f} px por quadro")
            elif why:
                out.append(f'      ({why})')
    out += ['', 'MAPA DO QUADRO (passes no tamanho da cena, primeiro present listado):']
    if scene_passes:
        first = scene_passes[0]['present']
        for p in [q for q in scene_passes if q['present'] == first][:80]:
            cols = ' '.join(f"{a['slot']}={fmt_name(a['fmt'])}" for a in p['atts'] if a['slot'].startswith('c'))
            dep = next((fmt_name(a['fmt']) for a in p['atts'] if a['slot'] == 'd'), '-')
            out.append(f"  sub {p['sub']} passe {p['pass']:3d}: {cols or '(sem cor)'}; prof {dep}; draws {p['draws'] if p['draws'] is not None else '?'}")
    else:
        out.append('  (nenhum)')

    out += ['', 'VARIÁVEIS DE CONSOLE LIGADAS A VELOCIDADE / AA (texto de ajuda; só leitura):']
    if census:
        out.append(f'  varredura: {census}')
    hits = []
    for c in cvars:
        h = c['help'].lower()
        tags = sorted({tag for key, tag in CVAR_KEYS if key in h})
        if tags:
            hits.append((c, tags))
    if hits:
        for c, tags in hits[:80]:
            out.append(f"  main+{c['off']} {c['type']} {c['v0']} / {c['v1']} [{', '.join(tags)}] \"{c['help']}\"")
    elif cvars:
        out.append(f'  nenhuma das {len(cvars)} variáveis lidas fala de motion blur, velocidade, AA temporal ou SSR no texto de ajuda')
    else:
        out.append('  (sem varredura: rode vetores-ligar, feche e abra o jogo; a varredura sai no log uns segundos depois do título)')
    out += ['', 'Classes: o veredito vem do log do aparelho (COMPROVADO_DEVICE quando a captura está completa); a conversão em pixels '
            'usa a codificação da Unreal 4.18 (INFERIDO).']
    return verdict, out


RE_ID = re.compile(r'\[MV-ID\] pair ([12]) usable=([01]) eligible=(\d+)/(\d+) unsupported=(\d+)/(\d+) '
                   r'overflow=(\d+)/(\d+) mesh=(\d+) bindings=(\d+)\s*$')


def main(argv):
    summary = len(argv) == 3 and argv[1] == '--resumo'
    if (len(argv) != 2 and not summary) or not os.path.isdir(argv[-1]):
        print(__doc__)
        return 2
    folder = argv[-1]
    verdict, out = analyze(folder)
    if summary:
        print('VEREDITO:', verdict)
        rows = [m.groups() for line in read_lines(os.path.join(folder, 'log.txt'))
                if (m := RE_ID.search(line))]
        if [r[0] for r in rows] != ['1', '2'] or verdict == 'CAPTURA INCOMPLETA':
            print('Identidade: sem par completo da sonda .6.')
        else:
            for pair, usable, na, nb, ua, ub, oa, ob, mesh, bindings in rows:
                print(f'Par {pair}: válido={usable}, elegíveis={na}/{nb}, sem suporte={ua}/{ub}, '
                      f'excedentes={oa}/{ob}, malha 1:1={mesh}, malha+UBO 1:1={bindings}')
    else:
        print('\n'.join(out))
    return 0 if verdict and verdict != 'CAPTURA INCOMPLETA' else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv))
