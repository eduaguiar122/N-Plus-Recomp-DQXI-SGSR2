"""dqxi_bench_parse.py on log lines written with the engine's own format strings (perf_android.c [pace], hle_nvn.c tsummary,
gfx_vk_present.c replay per frame, rev .3 scene / budgets / counter timestamps, hle_fpslock.c t.MaxFPS, SGSR2 GPU time).
The lines below are printf-formatted copies of those strings with made-up numbers: they check the parser, not the game."""
import importlib.util
import os
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('dqxi_bench_parse', os.path.join(HERE, '..', 'device', 'dqxi_bench_parse.py'))
bp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bp)

LOG = [
    '[dm] [vk] counter timestamps: 614.4 MHz NVN ticks (game profile gpu_tick_rate)',
    '[dm] main: Unreal t.MaxFPS (game thread) 30 → 60 fps (DM_FPS_TARGET)',
    '[dm] main: Unreal t.MaxFPS (render thread) 30 → 60 fps (DM_FPS_TARGET)',
    "[dm] main: dynamic resolution budgets at main+0x84ecdc8 (+0x18 each): TAutoConsoleVariable<float> as t.MaxFPS (vtable main+0x7a1b2c0); "
    "the game's values 33.000 30.000 35.000 28.000 ms (render thread 33.000 30.000 35.000 28.000); preference 0, 60 fps target",
    "[dm] main: dynamic resolution budgets 16.500 15.000 17.500 14.000 ms (the game's 33.000 30.000 35.000 28.000; preference 100, 60 fps target)",
    '[dm] [pace] 48.2 fps (itv 1v=100 2v=480 3v+=20), work p50=19.8/p90=24.1/p95=26.0 ms, GPU=18.5 ms, late=3/64, fg=off, thermal=0.42',
    '[dm] [pace] 51.8 fps (itv 1v=200 2v=390 3v+=10), work p50=18.2/p90=22.0/p95=23.0 ms, GPU=17.1 ms, late=1/64, fg=off, thermal=0.47',
    '[dm] [nvn] timing up to frame 3000: frame time p50 16.70 / p95 33.40 / max 50.10 ms (300 frames); frame work p50 15.00 / p95 20.00 / max 30.00 ms (300 frames);'
    ' GPU p50 17.00 / p95 21.00 / max 25.00 ms (300 frames);',
    '[dm] [nvn] frame interval up to frame 3000: >16.7ms 120 / 300 frames, p99 40.00 ms',
    '[dm] [nvn] frame interval up to frame 3300: >16.7ms 100 / 300 frames, p99 50.00 ms',
    '[dm] [vk] replay per frame (last 600): 2100 draws, replay 6.10 ms (descriptor sets 1.00, pipeline keys 0.50), queue submit 0.40 ms, uniform shadows 120 KB; '
    'GPU busy 17.80 ms; texture uploads 1.0 (0.10 MB, 0.20 ms)',
    '[dm] [vk] scene: render 1280x720..1600x900 of 1600x900, mean 71.5% of its pixels, 37 size changes in 600 frames (presents 2400-3000, SGSR 2 off)',
    '[dm] [vk] scene: render 1280x720..1440x810 of 1600x900, mean 66.0% of its pixels, 12 size changes in 600 frames (presents 3000-3600, SGSR 2 off)',
    '[dm] [vk] SGSR2 GPU time, ms, median / p95 / max of 600 frames (each pass with the barrier after it): convert 0.30 / 0.40 / 0.90, activate 0.20 / 0.30 / 0.50, '
    'upscale 0.90 / 1.10 / 2.00, total 1.40 / 1.80 / 3.40; slot busy 0, lost 0',
]
def read(path):
    with open(path, encoding='utf-8') as f:
        return f.read()


SAMPLES = 't\tgpu_mhz\tgpu_busy\tcpu_big_mhz\tbat_c\ttermico\n0\t680\t91\t3000\t33.1\t0\n5\t680\t95\t3100\t33.4\t1\n10\t545\t97\t2900\t33.9\t1\n'


class BenchParse(unittest.TestCase):
    def test_guided_submissions(self):
        lines = ['[vk] SGSR2 FG: 300 originals, 290 intermediate submissions in 10.200 s',
                 '[vk] SGSR2 FG: 300 originals, 0 intermediate submissions in 10.000 s']
        self.assertEqual(bp.parse_log(lines)['guided'], [(300, 290, 10.2), (300, 0, 10.0)])
        self.assertEqual(bp.parse_log([])['guided'], [])

    def test_summary(self):
        r = bp.parse_log(LOG)
        self.assertEqual(r['tick'], '614.4')
        self.assertEqual(r['maxfps'], 60)
        self.assertEqual(r['budget']['pref'], 100)
        self.assertEqual(r['budget']['now'], [16.5, 15.0, 17.5, 14.0])
        self.assertEqual(r['budget_game'], [33.0, 30.0, 35.0, 28.0])
        self.assertEqual(len(r['pace']), 2)
        self.assertEqual(len(r['scene']), 2)
        self.assertIn('total 1.40', r['sgsr2'])
        with tempfile.TemporaryDirectory() as d:
            sp = os.path.join(d, 'amostras.tsv')
            with open(sp, 'w') as f:
                f.write(SAMPLES)
            s = bp.summarize(r, bp.parse_samples(sp))
        self.assertAlmostEqual(s['fps'], 50.0)
        self.assertAlmostEqual(s['work_p50'], 19.0)
        self.assertAlmostEqual(s['frame_p50'], 16.7)
        self.assertAlmostEqual(s['frame_p95'], 33.4)
        self.assertAlmostEqual(s['gpu_p50'], 17.0)
        self.assertAlmostEqual(s['low1'], 20.0)           # 1000 / worst p99 (50 ms)
        self.assertAlmostEqual(s['gpu_busy_ms'], 17.8)
        self.assertEqual(s['scene_min'], '1280x720')
        self.assertEqual(s['scene_max'], '1600x900')
        self.assertAlmostEqual(s['scene_mean_pct'], 68.75)
        self.assertEqual(s['scene_changes'], 49)
        self.assertEqual(s['sgsr2'], 'off')
        self.assertAlmostEqual(s['gpu_mhz'], (680 + 680 + 545) / 3)
        self.assertEqual(s['bat_start'], 33.1)
        self.assertEqual(s['bat_end'], 33.9)

    def test_main_writes_result_and_matrix(self):
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, 'log-trecho.txt'), 'w', encoding='utf-8') as f:
                f.write('\n'.join(LOG) + '\n')
            with open(os.path.join(d, 'amostras.tsv'), 'w') as f:
                f.write(SAMPLES)
            m = os.path.join(d, 'matriz.tsv')
            import contextlib, io
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(bp.main(['x', d, 'B-60-dinamica', m]), 0)
                self.assertEqual(bp.main(['x', d, 'B-60-dinamica-2', m]), 0)
            rows = read(m).splitlines()
            self.assertEqual(rows[0].split('\t'), bp.COLUMNS)
            self.assertEqual(len(rows), 3)
            first = dict(zip(bp.COLUMNS, rows[1].split('\t')))
            self.assertEqual(first['rotulo'], 'B-60-dinamica')
            self.assertEqual(first['budget_ms'], '16.5/15.0/17.5/14.0')
            self.assertEqual(first['tick_mhz'], '614.4')
            self.assertIn('rodada: B-60-dinamica', read(os.path.join(d, 'resultado.txt')))

    def test_thermal_bands_and_optional_cpu(self):
        base = next(line for line in LOG if '[pace]' in line)
        windows = [base.replace('0.42', str(t)).replace('48.2 fps', f'{fps} fps')
                   for t, fps in ((-1, 30), (0.84, 60), (0.85, 60), (0.91, 30), (0.92, 40))]
        windows[-1] += ', cpu_span p50=4.00/p95=6.25 ms (n=64)'
        bands = bp.thermal_summary(bp.parse_log(windows)['pace'])
        self.assertEqual(len(bands), 4)
        self.assertIn('0.85–0.92: 2 janelas; 40.0 fps', bands[2])
        self.assertIn('CPU span p95 médio - ms', bands[1])
        self.assertIn('>=0.92: 1 janelas; 40.0 fps', bands[3])
        self.assertIn('6.2 ms', bands[3])

    def test_empty_round_warns(self):
        with tempfile.TemporaryDirectory() as d:
            open(os.path.join(d, 'log-trecho.txt'), 'w').close()
            import contextlib, io
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(bp.main(['x', d, 'vazia']), 0)
            t = read(os.path.join(d, 'resultado.txt'))
            self.assertIn('nenhuma linha [pace]', t)
            self.assertIn('nenhuma linha "scene:"', t)


if __name__ == '__main__':
    unittest.main()
