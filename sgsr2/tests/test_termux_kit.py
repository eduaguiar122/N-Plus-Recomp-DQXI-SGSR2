"""dqxi_sgsr2.sh end to end against a fake adb (no device): bench, varredura-ligar/desligar, relogio-antigo/perfil, restaurar-env.

The fake adb runs each "adb shell" command with bash on a local folder that stands for /sdcard and /sys, with small stand-ins for
pidof and dumpsys; "sleep" is replaced so a 30 s round takes no time, and its first call appends the round's log lines (in the
engine's own formats) to the game's log.txt, as the running game would. Checks: the round cuts only the new lines, writes
amostras.tsv / resultado.txt / matriz.tsv; the env.txt switches keep a verified backup and restaurar-env puts the original back.
"""
import os
import shutil
import stat
import subprocess
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, '..', 'device', 'dqxi_sgsr2.sh')
PKG = 'org.nx2a.dragonquestxide.mobile.test'

FAKE_ADB = r'''#!/usr/bin/env python3
import os, shutil, subprocess, sys
F = os.environ['FAKE_ROOT']
def rw(s): return s.replace('/sdcard/', F + '/sdcard/').replace('/sys/', F + '/sys/')
a = sys.argv[1:]
if a[:2] == ['devices', '-l']:
    print('List of devices attached'); print('emu-1 device product:e3q model:SM_S928B device:e3q transport_id:1'); sys.exit(0)
if a and a[0] == '-s': a = a[2:]
if a[0] == 'shell':
    env = dict(os.environ, PATH=F + '/devbin:' + os.environ['PATH'])
    sys.exit(subprocess.call(['bash', '-c', rw(a[1])], env=env))
if a[0] == 'pull': shutil.copy(rw(a[1]), a[2]); sys.exit(0)
if a[0] == 'push': shutil.copy(a[1], rw(a[2])); sys.exit(0)
sys.exit(1)
'''
PIDOF = '#!/bin/bash\n[[ -f "$FAKE_ROOT/game_open" ]] && echo 4242 || exit 1\n'
DUMPSYS = r'''#!/bin/bash
case "$1" in
  battery) echo '  level: 80'; echo '  temperature: 334';;
  thermalservice) echo 'Thermal Status: 1';;
  meminfo) echo '        TOTAL PSS:  2100000            TOTAL RSS:  2300000';;
esac
'''
ROUND = [
    '[dm] [pace] 58.9 fps (itv 1v=560 2v=38 3v+=2), work p50=14.1/p90=15.9/p95=16.4 ms, GPU=13.2 ms, late=0/64, fg=off, thermal=0.30',
    "[dm] main: dynamic resolution budgets 16.500 15.000 17.500 14.000 ms (the game's 33.000 30.000 35.000 28.000; preference 100, 60 fps target)",
    '[dm] [vk] scene: render 1280x720..1600x900 of 1600x900, mean 70.0% of its pixels, 20 size changes in 600 frames (presents 600-1200, SGSR 2 off)',
]
SLEEP = '#!/bin/bash\nf="$FAKE_ROOT/sdcard/Android/data/%s/files/log.txt"\nif [[ ! -f "$FAKE_ROOT/appended" ]]; then touch "$FAKE_ROOT/appended"; cat "$FAKE_ROOT/round.txt" >> "$f"; fi\n' % PKG


def write_exec(path, text):
    with open(path, 'w') as f:
        f.write(text)
    os.chmod(path, os.stat(path).st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)


def read(path):
    with open(path, encoding='utf-8') as f:
        return f.read()


class TermuxKit(unittest.TestCase):
    def setUp(self):
        if not shutil.which('bash'):
            self.skipTest('no bash')
        self.tmp = tempfile.mkdtemp()
        self.root = os.path.join(self.tmp, 'dev')
        self.files = os.path.join(self.root, 'sdcard', 'Android', 'data', PKG, 'files')
        os.makedirs(self.files)
        os.makedirs(os.path.join(self.root, 'sys', 'class', 'kgsl', 'kgsl-3d0', 'devfreq'))
        os.makedirs(os.path.join(self.root, 'sys', 'devices', 'system', 'cpu', 'cpu7', 'cpufreq'))
        with open(os.path.join(self.root, 'sys', 'class', 'kgsl', 'kgsl-3d0', 'devfreq', 'cur_freq'), 'w') as f:
            f.write('680000000\n')
        with open(os.path.join(self.root, 'sys', 'class', 'kgsl', 'kgsl-3d0', 'gpu_busy_percentage'), 'w') as f:
            f.write('93 %\n')
        with open(os.path.join(self.root, 'sys', 'devices', 'system', 'cpu', 'cpu7', 'cpufreq', 'scaling_cur_freq'), 'w') as f:
            f.write('3014400\n')
        with open(os.path.join(self.files, 'log.txt'), 'w') as f:
            f.write('[dm] boot line 1\n[dm] boot line 2\n')
        with open(os.path.join(self.files, 'env.txt'), 'w') as f:
            f.write('DM_FPS_TARGET=30\nTU_DEBUG=sysmem\n')
        with open(os.path.join(self.files, 'graphics.settings'), 'w') as f:
            f.write('version=2\nfps_limit=60\nsgsr2=0\nue_budget=100\n')
        with open(os.path.join(self.root, 'round.txt'), 'w') as f:
            f.write('\n'.join(ROUND) + '\n')
        devbin = os.path.join(self.root, 'devbin')
        os.makedirs(devbin)
        write_exec(os.path.join(devbin, 'pidof'), PIDOF)
        write_exec(os.path.join(devbin, 'dumpsys'), DUMPSYS)
        self.bin = os.path.join(self.tmp, 'bin')
        os.makedirs(self.bin)
        write_exec(os.path.join(self.bin, 'adb'), FAKE_ADB)
        write_exec(os.path.join(self.bin, 'sleep'), SLEEP)
        self.home = os.path.join(self.tmp, 'home')
        os.makedirs(self.home)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def run_kit(self, *args, ok=True):
        env = dict(os.environ, FAKE_ROOT=self.root, HOME=self.home, PATH=self.bin + ':' + os.environ['PATH'], PYTHONDONTWRITEBYTECODE='1')
        r = subprocess.run(['bash', SCRIPT, *args], capture_output=True, text=True, env=env, timeout=120)
        if ok:
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return r

    def test_bench_round(self):
        r = self.run_kit('bench', 'B-60-dinamica', '30', ok=False)
        self.assertNotEqual(r.returncode, 0)   # game closed: refused
        self.assertIn('abra o jogo', r.stderr)
        open(os.path.join(self.root, 'game_open'), 'w').close()
        r = self.run_kit('bench', 'B-60-dinamica', '30')
        bench = os.path.join(self.home, 'dqxi-sgsr2', 'bench')
        rounds = [d for d in os.listdir(bench) if d.startswith('B-60-dinamica-')]
        self.assertEqual(len(rounds), 1)
        d = os.path.join(bench, rounds[0])
        self.assertEqual(read(os.path.join(d, 'log-trecho.txt')).splitlines(), ROUND)   # only the round's lines
        samples = read(os.path.join(d, 'amostras.tsv')).splitlines()
        self.assertEqual(samples[0], 't\tgpu_mhz\tgpu_busy\tcpu_big_mhz\tbat_c\ttermico')
        self.assertEqual(len(samples), 1 + 7)   # 0, 5, ... 30 s
        self.assertEqual(samples[1].split('\t'), ['0', '680', '93', '3014', '33.4', '1'])
        self.assertIn('ue_budget=100', read(os.path.join(d, 'config.txt')))
        self.assertIn('TOTAL PSS', read(os.path.join(d, 'memoria-fim.txt')))
        res = read(os.path.join(d, 'resultado.txt'))
        self.assertIn('fps             58.9', res)
        self.assertIn('scene_mean_pct  70.0', res)
        self.assertIn('budget_ms       16.5/15.0/17.5/14.0', res)
        m = read(os.path.join(bench, 'matriz.tsv')).splitlines()
        self.assertEqual(len(m), 2)
        self.assertTrue(m[1].startswith('B-60-dinamica\t58.9\t'))
        self.assertFalse(os.path.exists(os.path.join(d, 'log-completo.txt')))

    def test_bad_label_refused(self):
        r = self.run_kit('bench', 'a b', ok=False)
        self.assertNotEqual(r.returncode, 0)

    def test_env_switches_and_restore(self):
        env_txt = os.path.join(self.files, 'env.txt')
        original = read(env_txt)
        self.run_kit('varredura-ligar')
        self.assertIn('DM_UE_CVAR_SCAN=1', read(env_txt))
        self.run_kit('relogio-antigo')
        t = read(env_txt)
        self.assertIn('DM_GPU_TICK_RATE=19.2', t)
        self.assertIn('DM_UE_CVAR_SCAN=1', t)
        self.run_kit('relogio-perfil')
        self.assertNotIn('DM_GPU_TICK_RATE', read(env_txt))
        self.run_kit('varredura-desligar')
        self.assertEqual(read(env_txt), original)
        self.run_kit('relogio-antigo')
        self.run_kit('restaurar-env')
        self.assertEqual(read(env_txt), original)
        backups = os.listdir(os.path.join(self.home, 'dqxi-sgsr2', 'backup'))
        self.assertIn('env-original.txt', backups)
        self.assertIn('env-original.txt.sha256', backups)
        open(os.path.join(self.root, 'game_open'), 'w').close()
        r = self.run_kit('varredura-ligar', ok=False)   # never while the game runs
        self.assertNotEqual(r.returncode, 0)
        self.assertEqual(read(env_txt), original)

    def test_estado_lists_new_keys(self):
        r = self.run_kit('relogio-antigo')
        r = subprocess.run(['bash', SCRIPT], capture_output=True, text=True,
                           env=dict(os.environ, FAKE_ROOT=self.root, HOME=self.home, PATH=self.bin + ':' + os.environ['PATH']))
        self.assertIn('bench <rótulo>', r.stdout)
        self.assertIn('relogio-antigo', r.stdout)


if __name__ == '__main__':
    unittest.main()
