"""dqxi_vetores.py (motion vector census, engine rev .5): the verdict from a capture's log lines, in the engine's own formats.

Synthetic captures: two presents of a deferred frame (depth pre-pass, G-buffer, lighting, post) with or without a two-channel 16-bit
colour target, the pass dump lines and the .f32 values. Checks: a scene-size R16G16_UNORM target that a later pass or dispatch reads
and whose dump has written texels is reported as the game's motion vectors (with the Unreal 4.18 decoding in pixels); no such target
in a complete capture is reported as absent; a capture that did not finish is incomplete (exit 1); an empty target asks for a repeat;
the console variable census is filtered by help text; an engine without /<format> in the header still has its first two formats.
"""
from array import array
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.abspath(os.path.join(HERE, '..', 'device', 'dqxi_vetores.py'))
REMOTE = '/sdcard/Android/data/org.nx2a.dragonquestxide.mobile.test/files'


def frame(present, velocity=None, reader='pass', fmt_in_header=True):
    """The pass list of one present (UE4 deferred, 1280x720 scene). velocity: None, or the VkFormat of a c0 target in its own pass."""
    f = (lambda x: f'/{x}') if fmt_in_header else (lambda x: '')
    L = [f'[dm] [vk] --- submission at present {present}',
         f'[dm] [vk] --- pass 0: 1280x720, colour formats 0 0, depth format 129; d=4000000:C(1280x720{f(129)})',
         '[dm] [vk]     shaders at draw 1: vs 1111111111111111 fs 0000000000000000',
         '[dm] [vk]     ended from 0x123456 (310 draws)']
    n = 1
    vel_off = '5000000'
    if velocity is not None:
        L += [f'[dm] [vk] --- pass {n}: 1280x720, colour formats {velocity} 0, depth format 129; c0={vel_off}:C(1280x720{f(velocity)}) d=4000000:L(1280x720{f(129)})',
              '[dm] [vk]     shaders at draw 1: vs 2222222222222222 fs 3333333333333333',
              '[dm] [vk]     ended from 0x123456 (42 draws)']
        n += 1
    L += [f'[dm] [vk] --- pass {n}: 1280x720, colour formats 37 37, depth format 129; c0=6000000:C(1280x720{f(37)}) c1=6400000:C(1280x720{f(37)}) '
          f'c2=6800000:C(1280x720{f(37)}) d=4000000:L(1280x720{f(129)})',
          '[dm] [vk]     ended from 0x123456 (310 draws)']
    n += 1
    if reader == 'dispatch' and velocity is not None:
        L.append(f'[dm] [vk]     before it, dispatches reads 6000000 {vel_off}')
    L += [f'[dm] [vk] --- pass {n}: 1280x720, colour formats 97 0, depth format 129; c0=7000000:C(1280x720{f(97)}) d=4000000:L(1280x720{f(129)})',
          '[dm] [vk]     ended from 0x123456 (12 draws)',
          '[dm] [vk]     it reads 6000000 6400000 6800000 4000000' + (f' {vel_off}' if reader == 'pass' and velocity is not None else '')]
    n += 1
    for k in range(3):
        L += [f'[dm] [vk] --- pass {n}: 1280x720, colour formats 97 0, depth format 129; c0=7400000:L(1280x720{f(97)}) d=4000000:L(1280x720{f(129)})',
              '[dm] [vk]     ended from 0x123456 (4 draws)', '[dm] [vk]     it reads 7000000']
        n += 1
    L += [f'[dm] [vk] --- pass {n}: 1920x1080, colour formats 44 0, depth format 0; c0=8000000:D(1920x1080{f(44)})', '[dm] [vk]     ended from 0x123456 (1 draws)']
    return L


def capture(velocity=None, reader='pass', nonzero=1000, done=True, fmt_in_header=True):
    L = ['[dm] [pace] 30.0 fps (itv 1v=0 2v=600 3v+=0), work p50=20.0/p90=22.0/p95=23.0 ms, GPU=21.0 ms, late=0/64, fg=off, thermal=0.30',
         '[dm] [vk] [MV] capture requested, seen at present 4200: capturing at present 4440',
         '[dm] [vk] [MV] capture 1: pass lists of presents 4440..4442, two-channel 16-bit colour targets dumped']
    L += frame(4440, velocity, reader, fmt_in_header) + ['[dm] [vk] pass dump: the next submission\'s passes from pass 0']
    L += frame(4441, velocity, reader, fmt_in_header)
    L += frame(4442, velocity, reader, fmt_in_header) + ['[dm] [vk] [MV] capture 1: pass lists done']
    if velocity is None:
        L.append('[dm] [vk] [MV] capture 1: no pass had a two-channel 16-bit colour target')
    else:
        L += ["[dm] [vk] pass dump 00 is the submission's pass 1 (present 4441)",
              f'[dm] [vk] pass dump 00: depth 1280x720 format 129, values 0.000000 .. 1 → {REMOTE}/pass_00.ppm',
              "[dm] [vk] pass dump 01 is the submission's pass 1 (present 4441)",
              f'[dm] [vk] pass dump 01: 1280x720 RG16 format {velocity}, values 0.00000 .. 0.51000, nonzero texels {nonzero}, '
              f'box {"600,300-699,399" if nonzero else "0,0-0,0"} → {REMOTE}/pass_01.ppm']
    if done:
        L.append('[dm] [vk] [MV] capture 1: done')
    return L


CVARS = ['[dm] [vk] SGSR2: on (hook nplus-3.7.6-2026-12-10.5, frame 1)',
         '[dm] [vk] [MV] motion vector census on (hook nplus-3.7.6-2026-12-10.5): waiting for mv_capturar in DM_ROOT',
         '[dm] main: cvar main+0x84ec100: int 0 / 0 "Defines the motion blur method"',
         '[dm] main: cvar main+0x84ec200: int 2 / 2 "Selects the anti-aliasing method: 0 off, 1 FXAA, 2 Temporal AA"',
         '[dm] main: cvar main+0x84ec300: float 1 / 1 "Scale of the shadow depth bias"',
         '[dm] main: console variable census: 3 float or int objects in main+0x84ec000..+0x8528000 (0 bytes unreadable; read only; DM_UE_CVAR_SCAN=2)']


class Vetores(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True)

    def run_tool(self, lines, cvars=CVARS, f32=None):
        with open(os.path.join(self.d, 'log.txt'), 'w', encoding='utf-8') as f:
            f.write('\n'.join(lines) + '\n')
        cv = os.path.join(self.d, 'censo-cvars.txt')
        if cvars is not None:
            with open(cv, 'w', encoding='utf-8') as f:
                f.write('\n'.join(cvars) + '\n')
        elif os.path.exists(cv):
            os.unlink(cv)
        if f32 is not None:
            with open(os.path.join(self.d, 'pass_01.ppm.f32'), 'wb') as f:
                f32.tofile(f)
        r = subprocess.run([sys.executable, '-I', TOOL, self.d], capture_output=True, text=True, timeout=120)
        return r.returncode, r.stdout

    def test_native_velocity_found(self):
        # the Unreal encoding: 0 = nothing written; written texels hold V * 0.2495 + 32767/65535 (V in NDC); V.x = 0.01 is 6.4 px at 1280
        w, h = 1280, 720
        a = array('f', bytes(w * h * 2 * 4))
        base = 32767.0 / 65535.0
        for y in range(300, 400):
            for x in range(600, 610):
                i = 2 * (y * w + x)
                a[i], a[i + 1] = base + 0.01 * 0.499 * 0.5, base
        rc, out = self.run_tool(capture(velocity=77), f32=a)
        self.assertEqual(rc, 0, out)
        self.assertIn('VEREDITO: CANDIDATO R16G16_UNORM COM TEXELS ESCRITOS', out)
        self.assertIn('motor: nplus-3.7.6-2026-12-10.5', out)
        self.assertIn('passe 1: c0 R16G16_UNORM 1280x720 imagem 5000000 (início limpa), 42 draws, profundidade D24S8; lido depois por: passe 3 (1280x720)', out)
        self.assertIn('texels escritos 1000 de 921600', out)
        self.assertIn('mediana 6.40 px', out)
        self.assertIn('main+0x84ec100 int 0 / 0 [motion blur] "Defines the motion blur method"', out)
        self.assertIn('[anti-aliasing, temporal (TAA/SSR)]', out)
        self.assertNotIn('shadow depth bias', out)
        self.assertIn('passes no tamanho da cena: 21', out)

    def test_read_by_a_dispatch(self):
        rc, out = self.run_tool(capture(velocity=77, reader='dispatch'))
        self.assertEqual(rc, 0, out)
        self.assertIn('VEREDITO: CANDIDATO R16G16_UNORM COM TEXELS ESCRITOS', out)
        self.assertIn('lido depois por: passe 3', out)
        self.assertIn('arquivo .f32 não está na pasta', out)

    def test_short_f32_is_said(self):
        rc, out = self.run_tool(capture(velocity=77), f32=array('f', [0.5] * 16))
        self.assertEqual(rc, 0, out)
        self.assertIn('arquivo .f32 incompleto', out)

    def test_absent(self):
        rc, out = self.run_tool(capture(velocity=None))
        self.assertEqual(rc, 0, out)
        self.assertIn('VEREDITO: O JOGO NÃO GERA VETORES DE MOVIMENTO NESTA CONFIGURAÇÃO', out)
        self.assertIn('Nenhum dos 21 passes de 3 quadros', out)
        self.assertIn('sub 0 passe   0: (sem cor); prof D24S8; draws 310', out)
        self.assertIn('c0=RGBA8 c1=RGBA8 c2=RGBA8', out)
        self.assertIn('"Defines the motion blur method"', out)

    def test_empty_target(self):
        rc, out = self.run_tool(capture(velocity=77, nonzero=0))
        self.assertEqual(rc, 0, out)
        self.assertIn('VEREDITO: CANDIDATO R16G16_UNORM VAZIO NO DUMP PAREADO', out)

    def test_incomplete(self):
        rc, out = self.run_tool(capture(velocity=None, done=False))
        self.assertEqual(rc, 1, out)
        self.assertIn('VEREDITO: CAPTURA INCOMPLETA', out)
        rc, out = self.run_tool(['[dm] boot'], cvars=None)
        self.assertEqual(rc, 1, out)
        self.assertIn('CAPTURA INCOMPLETA', out)
        self.assertIn('(sem varredura', out)

    def test_old_header_without_formats(self):
        # an engine before rev .5 prints c0=OFF:L(WxH) only: the line's first two colour formats and the depth format fill them in
        rc, out = self.run_tool(capture(velocity=83, fmt_in_header=False))
        self.assertEqual(rc, 0, out)
        self.assertIn('c0 R16G16_SFLOAT 1280x720', out)

    def test_rejects_unrelated_dump_and_incomplete_positive(self):
        lines = [line.replace("pass 1 (present 4441)", "pass 4 (present 4441)") for line in capture(77)]
        rc, report = self.run_tool(lines)
        self.assertEqual(rc, 0)
        self.assertIn('VEREDITO: ALVO DE DOIS CANAIS SEM DUMP NATIVO PAREADO', report)
        rc, report = self.run_tool(capture(77, done=False))
        self.assertEqual(rc, 1)
        self.assertIn('CAPTURA INCOMPLETA', report)

    def test_missing_mrt_format_is_inconclusive(self):
        rc, report = self.run_tool(capture(fmt_in_header=False))
        self.assertEqual(rc, 1)
        self.assertIn('CAPTURA INCOMPLETA', report)

    def test_shareable_pair_summary(self):
        pairs = [f'[MV-ID] pair {i} usable=1 eligible=80/81 unsupported=2/1 overflow=0/0 mesh=30 bindings=20'
                 for i in (1, 2)]
        self.run_tool(capture() + pairs)
        run = subprocess.run([sys.executable, '-I', TOOL, '--resumo', self.d], capture_output=True, text=True)
        self.assertEqual(run.returncode, 0)
        self.assertIn('malha+UBO 1:1=20', run.stdout)
        self.assertNotIn('main+', run.stdout)
        self.assertNotIn('motion blur method', run.stdout)

    def test_usage(self):
        r = subprocess.run([sys.executable, '-I', TOOL], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 2)
        self.assertIn('uso: dqxi_vetores.py', r.stdout)


if __name__ == '__main__':
    unittest.main()
