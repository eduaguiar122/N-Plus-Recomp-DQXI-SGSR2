"""dqxi_sgsr2.sh end to end against a fake adb (no device): bench, varredura-ligar/desligar, relogio-antigo/perfil, restaurar-env, vetores-*, gfxr-*.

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
DEVICE = os.path.abspath(os.path.join(HERE, '..', 'device'))
SCRIPT = os.path.join(DEVICE, 'dqxi_sgsr2.sh')
PKG = 'org.nx2a.dragonquestxide.mobile.test'

FAKE_ADB = r'''#!/usr/bin/env python3
import importlib.util, os, re, shutil, subprocess, sys
F = os.environ['FAKE_ROOT']
def rw(s): return re.sub(r'(?<![\w./-])/(sdcard|sys|data)/', lambda m: F + m.group(0), s)   # absolute phone paths only
def log(x):
    with open(F + '/adb.log', 'a') as f: f.write(x + '\n')
a = sys.argv[1:]
log(' '.join(a))
if a[:2] == ['devices', '-l']:
    print('List of devices attached')
    p = F + '/devices.txt'
    sys.stdout.write(open(p).read() if os.path.exists(p) else 'emu-1 device product:e3q model:SM_S928B device:e3q transport_id:1\n')
    sys.exit(0)
serial = ''
if a and a[0] == '-s': serial, a = a[1], a[2:]
env = dict(os.environ, PATH=F + '/devbin:' + os.environ['PATH'], FAKE_SERIAL=serial)
if a[0] in ('shell', 'exec-out'):
    sys.exit(subprocess.call(['bash', '-c', rw(' '.join(a[1:]))], env=env))
if a[0] == 'pull':
    shutil.copy(rw(a[1]), a[2])
    if os.path.exists(F + '/corrupt_pull'):
        with open(a[2], 'r+b') as f: f.seek(100); b = f.read(1); f.seek(100); f.write(bytes([b[0] ^ 1]))
    sys.exit(0)
if a[0] == 'push': shutil.copy(a[1], rw(a[2])); sys.exit(0)
if a[0] == 'uninstall': open(F + '/UNINSTALLED', 'w').close(); sys.exit(0)
if a[0] == 'logcat':
    if os.path.exists(F + '/logcat.txt'): sys.stdout.write(open(F + '/logcat.txt').read()); sys.exit(0)   # a whole phone's logcat
    print('12-09 20:00:00.000  4242  4250 I dmhost  : [vk] SGSR2: on (hook nplus-3.7.6-2026-12-09.3, x)')
    if os.path.exists(F + '/gfxr_layer'): print('12-10 12:00:00.000  4242  4250 I gfxrecon: Initializing GFXReconstruct capture layer')
    sys.exit(0)
if a[0] == 'install' and a[1:4] == ['-g', '-t', '-r'] and len(a) == 5:   # only for the GFXReconstruct app, never for the game
    import zipfile
    spec = importlib.util.spec_from_file_location('ax', os.environ['FAKE_DEVICE_DIR'] + '/axml_edit.py')
    ax = importlib.util.module_from_spec(spec); spec.loader.exec_module(ax)
    if ax.summary(zipfile.ZipFile(a[4]).read('AndroidManifest.xml'))['package'] != 'com.lunarg.gfxreconstruct.replay':
        print('Failure [the kit must use install -g -t -r only for the GFXReconstruct app]'); sys.exit(1)
    open(F + '/gfxr_installed', 'w').close()
    print('Performing Streamed Install'); print('Success'); sys.exit(0)
if a[0] == 'install':
    if a[1:2] != ['-r'] or len(a) != 3:
        print('Failure [the kit must use install -r APK only]'); sys.exit(1)
    spec = importlib.util.spec_from_file_location('tool', os.environ['FAKE_DEVICE_DIR'] + '/dqxi_sgsr2_apk.py')
    tool = importlib.util.module_from_spec(spec); spec.loader.exec_module(tool)
    inst = F + '/data/app/pkg/base.apk'
    try:
        new_signer = tool.verify_v2(a[2])[0]
    except tool.Refused:
        print('Failure [INSTALL_PARSE_FAILED_NO_CERTIFICATES]'); sys.exit(1)
    if new_signer != tool.verify_v2(inst)[0]:
        print('Failure [INSTALL_FAILED_UPDATE_INCOMPATIBLE: signatures do not match]'); sys.exit(1)
    import zipfile
    vc = lambda f: tool.ax.summary(zipfile.ZipFile(f).read('AndroidManifest.xml'))['version_code']
    if vc(a[2]) < vc(inst):
        print('Failure [INSTALL_FAILED_VERSION_DOWNGRADE]'); sys.exit(1)
    shutil.copy(a[2], inst)
    print('Performing Streamed Install'); print('Success'); sys.exit(0)
sys.exit(1)
'''
DEV_PY = r'''#!/usr/bin/env python3
# stand-ins for the phone's pm, dumpsys, run-as, getprop, ps, settings and setprop (the installed APK is FAKE_ROOT/data/app/pkg/base.apk;
# the global settings and the system properties are FAKE_ROOT/settings.json and props.json)
import importlib.util, json, os, subprocess, sys, zipfile
F = os.environ['FAKE_ROOT']
PKG = 'org.nx2a.dragonquestxide.mobile.test'
me = os.path.basename(sys.argv[0]); a = sys.argv[1:]
inst = F + '/data/app/pkg/base.apk'
def summary():
    spec = importlib.util.spec_from_file_location('ax', os.environ['FAKE_DEVICE_DIR'] + '/axml_edit.py')
    ax = importlib.util.module_from_spec(spec); spec.loader.exec_module(ax)
    return ax.summary(zipfile.ZipFile(inst).read('AndroidManifest.xml'))
if me == 'pm':
    if a[:2] == ['path', PKG] and os.path.exists(inst): print('package:/data/app/pkg/base.apk'); sys.exit(0)
    if a[:2] == ['path', 'com.lunarg.gfxreconstruct.replay'] and os.path.exists(F + '/gfxr_installed'):
        print('package:/data/app/gfxr/base.apk'); sys.exit(0)
    if a[:2] == ['list', 'packages']: print('package:com.android.settings'); print('package:' + PKG); sys.exit(0)
    sys.exit(1)
if me == 'dumpsys':
    if a[:1] == ['battery']: print('  level: 80'); print('  temperature: 334')
    elif a[:1] == ['thermalservice']: print('Thermal Status: 1')
    elif a[:1] == ['meminfo']: print('        TOTAL PSS:  2100000            TOTAL RSS:  2300000')
    elif a[:2] == ['package', PKG] and os.path.exists(inst):
        if os.environ.get('FAKE_DUMPSYS_FAIL'): sys.exit(5)
        s = summary()
        print('Packages:'); print('  Package [%s] (1a2b3c):' % PKG)
        print('    versionCode=%d minSdk=29 targetSdk=36' % s['version_code']); print('    versionName=%s' % s['version_name'])
        print('    pkgFlags=[ HAS_CODE %sALLOW_CLEAR_USER_DATA ]' % ('DEBUGGABLE ' if s['debuggable'] else ''))
        # a real dumpsys package goes on for hundreds of KB (permissions, dexopt, queries...): more than a pipe holds, so a reader that
        # stops early (grep -m) breaks the pipe, as on the phone
        sys.stdout.write(''.join('      android.permission.FAKE_%06d: granted=true\n' % i for i in range(30000)))
    sys.exit(0)
if me == 'run-as':
    if not a or a[0] != PKG or not summary()['debuggable']:
        print('run-as: package not debuggable: %s' % (a[0] if a else ''), file=sys.stderr); sys.exit(1)
    os.chdir(F + '/data/data/' + PKG)
    sys.exit(subprocess.call(a[1:]))
if me == 'getprop':
    serials = dict(l.split() for l in open(F + '/serials.txt')) if os.path.exists(F + '/serials.txt') else {}
    v = {'ro.product.cpu.abi': os.environ.get('FAKE_ABI', 'arm64-v8a'), 'ro.serialno': serials.get(os.environ.get('FAKE_SERIAL', ''), 'R5CX0001'),
         'ro.product.model': 'SM-S928B', 'ro.build.version.release': '15', 'ro.build.version.sdk': '35', 'ro.soc.model': 'SM8650',
         'ro.hardware.egl': 'adreno', 'ro.hardware.vulkan': 'adreno'}
    print(v.get(a[0], '') if a else ''); sys.exit(0)
if me == 'ps':
    if os.path.exists(F + '/game_open'): print(PKG)
    sys.exit(0)
def store(name):
    p = F + '/' + name
    return p, (json.load(open(p)) if os.path.exists(p) else {})
if me == 'settings' and a[1:2] == ['global']:
    p, d = store('settings.json')
    if a[0] == 'get': print(d.get(a[2], 'null')); sys.exit(0)
    if a[0] == 'put': d[a[2]] = a[3]
    elif a[0] == 'delete': print('Deleted %d rows' % (d.pop(a[2], None) is not None))
    else: sys.exit(1)
    json.dump(d, open(p, 'w')); sys.exit(0)
if me == 'setprop' and len(a) == 2:
    p, d = store('props.json')
    d[a[0]] = a[1]; json.dump(d, open(p, 'w'))
    # the capture layer, when it loaded in the running game: the trigger writes <capture_file>_<time>.gfxr
    if a == ['debug.gfxrecon.capture_android_trigger', 'true'] and os.path.exists(F + '/gfxr_layer') and os.path.exists(F + '/game_open'):
        with open(os.path.splitext(d['debug.gfxrecon.capture_file'])[0] + '_20261210T120000.gfxr', 'wb') as f: f.write(b'\0' * (2 << 20))
    sys.exit(0)
sys.exit(1)
'''
PIDOF = '#!/bin/bash\n[[ -f "$FAKE_ROOT/game_open" ]] && echo 4242 || exit 1\n'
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
        for name in ('pm', 'dumpsys', 'run-as', 'getprop', 'ps', 'settings', 'setprop'):
            write_exec(os.path.join(devbin, name), DEV_PY)
        self.bin = os.path.join(self.tmp, 'bin')
        os.makedirs(self.bin)
        write_exec(os.path.join(self.bin, 'adb'), FAKE_ADB)
        write_exec(os.path.join(self.bin, 'sleep'), SLEEP)
        self.home = os.path.join(self.tmp, 'home')
        os.makedirs(self.home)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def run_kit(self, *args, ok=True, extra_env=None, stdin=''):
        env = dict(os.environ, FAKE_ROOT=self.root, HOME=self.home, PATH=self.bin + ':' + os.environ['PATH'], PYTHONDONTWRITEBYTECODE='1',
                   FAKE_DEVICE_DIR=DEVICE, **(extra_env or {}))
        env.pop('XDG_CONFIG_HOME', None)   # the kit's key search falls back to $HOME/.config, which is inside the test's fake home
        r = subprocess.run(['bash', SCRIPT, *args], capture_output=True, text=True, env=env, timeout=300, input=stdin)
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
        self.run_kit('teste30', 'original')
        self.assertIn('DM_FPS_TARGET=30', read(env_txt))
        self.run_kit('teste30', 'interpolado')
        self.assertIn('DM_VK_SGSR2_FG=1', read(env_txt))
        self.assertNotIn('DM_VK_SGSR2_FG=0', read(env_txt))
        self.run_kit('ensaio', 'variante', '2cs')
        self.assertIn('DM_VK_SGSR2_VARIANT=2cs', read(env_txt))
        self.run_kit('ensaio', 'variante', 'invalida', ok=False)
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

    def test_log_shows_the_pace(self):
        # the log summary carries the engine's [pace] lines (real FPS, CPU and GPU time a frame), so a session needs no bench to show its rate
        with open(os.path.join(self.files, 'log.txt'), 'a') as f:
            f.write('\n'.join(ROUND) + '\n')
            f.write('[dm] [pace] 47.2 fps (itv 1v=300 2v=280 3v+=20), work p50=15.0/p90=19.0/p95=21.0 ms, GPU=19.8 ms, late=30/64, fg=off, thermal=0.80\n')
        r = self.run_kit('log')
        self.assertIn('ritmo (linhas [pace]', r.stdout)
        self.assertIn('    58.9 fps', r.stdout)
        self.assertIn('    47.2 fps', r.stdout)
        self.assertIn('scene: render 1280x720..1600x900', r.stdout)

    def test_vetores_cycle(self):
        # the motion vector census: switches in env.txt with backup (game closed), the capture request file, only the new log lines,
        # the console variable lines of the whole session, only the two-channel dumps named in the log, the verdict, the pacote
        # without images, and env.txt back to the original
        env_txt = os.path.join(self.files, 'env.txt')
        original = read(env_txt)
        r = self.run_kit('vetores-capturar', ok=False)
        self.assertIn('abra o jogo', r.stderr)
        self.run_kit('vetores-identidade')
        self.assertIn('DM_VK_SGSR2_MVSCAN=2', read(env_txt))
        self.run_kit('vetores-ligar')
        t = read(env_txt)
        self.assertIn('DM_VK_SGSR2_MVSCAN=1', t)
        self.assertIn('DM_UE_CVAR_SCAN=2', t)
        open(os.path.join(self.root, 'game_open'), 'w').close()
        self.run_kit('vetores-desligar', ok=False)   # never while the game runs
        r = self.run_kit('vetores-capturar', ok=False)   # this session of the game was started before vetores-ligar
        self.assertIn('o censo não está ligado', r.stderr)
        self.assertFalse(os.path.exists(os.path.join(self.files, 'mv_capturar')))
        self.run_kit('vetores-capturar', '30', ok=False)   # at least 60 s
        with open(os.path.join(self.files, 'log.txt'), 'a') as f:
            f.write('[dm] [vk] SGSR2: on (hook nplus-3.7.6-2026-12-10.5, frame 1)\n'
                    '[dm] [vk] [MV] motion vector census on (hook nplus-3.7.6-2026-12-10.5): waiting for mv_capturar in DM_ROOT\n'
                    '[dm] main: cvar main+0x84ec100: int 0 / 0 "Defines the motion blur method"\n'
                    '[dm] main: console variable census: 1 float or int objects in main+0x84ec000..+0x8528000 (0 bytes unreadable; read only; DM_UE_CVAR_SCAN=2)\n')
        rem = '/sdcard/Android/data/%s/files' % PKG
        cap = ['[dm] [vk] [MV] capture requested, seen at present 4200: capturing at present 4440',
               '[dm] [vk] [MV] capture 1: pass lists of presents 4440..4442, two-channel 16-bit colour targets dumped']
        for present in (4440, 4441, 4442):
            cap += ['[dm] [vk] --- submission at present %d' % present,
                    '[dm] [vk] --- pass 0: 1280x720, colour formats 0 0, depth format 129; d=4000000:C(1280x720/129)',
                    '[dm] [vk] --- pass 1: 1280x720, colour formats 77 0, depth format 129; c0=5000000:C(1280x720/77) d=4000000:L(1280x720/129)',
                    '[dm] [vk]     ended from 0x1 (40 draws)']
            cap += ['[dm] [vk] --- pass %d: 1280x720, colour formats 97 0, depth format 129; c0=7000000:C(1280x720/97) d=4000000:L(1280x720/129)' % k
                    for k in range(2, 6)]
            cap.append('[dm] [vk]     it reads 5000000')
        cap += ['[dm] [vk] [MV] capture 1: pass lists done',
                "[dm] [vk] pass dump 00 is the submission's pass 1 (present 4441)",
                '[dm] [vk] pass dump 00: depth 1280x720 format 129, values 0.000000 .. 1 → %s/pass_00.ppm' % rem,
                "[dm] [vk] pass dump 01 is the submission's pass 1 (present 4441)",
                '[dm] [vk] pass dump 01: 1280x720 RG16 format 77, values 0.00000 .. 0.51000, nonzero texels 500, box 1,2-3,4 → %s/pass_01.ppm' % rem,
                '[dm] [vk] [MV] capture 1: done']
        with open(os.path.join(self.root, 'round.txt'), 'w') as f:
            f.write('\n'.join(cap) + '\n')
        for name, data in (('pass_00.ppm', b'P6 depth'), ('pass_00.ppm.f32', b'depth'), ('pass_01.ppm', b'P6 rg'), ('pass_01.ppm.f32', b'\0' * 16)):
            with open(os.path.join(self.files, name), 'wb') as f:
                f.write(data)
        r = self.run_kit('vetores-capturar', '60')
        self.assertIn('VOLTE AO JOGO AGORA', r.stdout)
        self.assertIn('o jogo viu o pedido', r.stdout)
        self.assertIn('VEREDITO: CANDIDATO R16G16_UNORM COM TEXELS ESCRITOS', r.stdout)
        self.assertTrue(os.path.exists(os.path.join(self.files, 'mv_capturar')))   # the request (the real engine removes it when it sees it)
        vet = os.path.join(self.home, 'dqxi-sgsr2', 'vetores')
        caps = os.listdir(vet)
        self.assertEqual(len(caps), 1)
        d = os.path.join(vet, caps[0])
        self.assertEqual(sorted(os.listdir(d)), ['censo-cvars.txt', 'log.txt', 'pass_01.ppm', 'pass_01.ppm.f32', 'relatorio.txt'])
        self.assertEqual(read(os.path.join(d, 'log.txt')).splitlines(), cap)   # only the capture's lines
        cv = read(os.path.join(d, 'censo-cvars.txt'))
        self.assertIn('Defines the motion blur method', cv)
        self.assertIn('motion vector census on', cv)
        self.assertNotIn('boot line', cv)
        self.assertIn('arquivo .f32 incompleto', read(os.path.join(d, 'relatorio.txt')))
        resumo = self.run_kit('vetores-resumo').stdout
        self.assertNotIn('main+', resumo)
        self.assertIn('sem par completo', resumo)
        r = self.run_kit('vetores-relatorio')
        self.assertIn('VEREDITO: CANDIDATO R16G16_UNORM COM TEXELS ESCRITOS', r.stdout)
        downloads = os.path.join(self.home, 'storage', 'downloads')
        os.makedirs(downloads)
        self.run_kit('pacote')
        txt = [n for n in os.listdir(downloads) if n.endswith('.txt')][0]
        text = read(os.path.join(downloads, txt))
        self.assertIn('VETORES DE MOVIMENTO ' + caps[0], text)
        self.assertIn('VEREDITO: CANDIDATO R16G16_UNORM COM TEXELS ESCRITOS', text)
        zname = [n for n in os.listdir(downloads) if n.endswith('.zip')][0]
        with zipfile.ZipFile(os.path.join(downloads, zname)) as z:
            names = sorted(z.namelist())
        self.assertEqual(names, ['LEIA-ME.txt'] + ['vetores/%s/%s' % (caps[0], f) for f in ('censo-cvars.txt', 'log.txt', 'relatorio.txt')])
        os.unlink(os.path.join(self.root, 'game_open'))
        self.run_kit('vetores-desligar')
        self.assertEqual(read(env_txt), original)

    def gfxr_zip(self, folder, package='com.lunarg.gfxreconstruct.replay'):
        # the shape of LunarG's Android release: <top>/tools/replay-debug.apk, which carries the layer for arm64
        apk = os.path.join(self.tmp, 'replay-debug.apk')
        with zipfile.ZipFile(apk, 'w') as z:
            z.writestr('AndroidManifest.xml', fx.manifest(fx.tree(fx.app_attrs(True), package=package, version_code=1, version_name='1.0')))
            z.writestr('lib/arm64-v8a/libVkLayer_gfxreconstruct.so', b'\x7fELF layer')
        path = os.path.join(folder, 'gfxreconstruct-vulkan-sdk-1.4.363.0-android.zip')
        with zipfile.ZipFile(path, 'w') as z:
            z.write(apk, 'gfxreconstruct-vulkan-sdk-1.4.363.0/tools/replay-debug.apk')
            z.writestr('gfxreconstruct-vulkan-sdk-1.4.363.0/USAGE_android.md', 'usage')
        return path

    def test_gfxr_cycle(self):
        # GFXReconstruct: the official app installed only after the checks and the typed confirmation; the 4 gpu_debug global settings
        # saved (with a hash) before they change, and only with the game closed; the trigger and the capture left on the phone; the
        # settings back to what they were and the properties cleared; a backup that does not match its hash is refused
        settings, props = os.path.join(self.root, 'settings.json'), os.path.join(self.root, 'props.json')
        with open(settings, 'w') as f:
            json.dump({'enable_gpu_debug_layers': '0'}, f)
        adb_log = lambda: read(os.path.join(self.root, 'adb.log'))
        yes = {'DQXI_CONFIRMAR': 'sim'}
        r = self.run_kit('gfxr-instalar', ok=False)
        self.assertIn('baixe pelo navegador', r.stderr)
        downloads = os.path.join(self.home, 'storage', 'downloads')
        os.makedirs(downloads)
        bad = self.gfxr_zip(downloads, package='com.example.other')
        r = self.run_kit('gfxr-instalar', ok=False, extra_env=yes)
        self.assertIn('nada foi instalado', r.stderr)
        os.unlink(bad)
        self.gfxr_zip(downloads)
        r = self.run_kit('gfxr-instalar', ok=False)   # nothing typed
        self.assertIn('cancelado', r.stderr)
        self.assertNotIn(' install ', adb_log())
        r = self.run_kit('gfxr-instalar', extra_env=yes)
        self.assertIn('com.lunarg.gfxreconstruct.replay', r.stdout)
        self.assertTrue(os.path.exists(os.path.join(self.root, 'gfxr_installed')))
        self.assertEqual([l for l in adb_log().splitlines() if ' install ' in l][0].split()[2:6], ['install', '-g', '-t', '-r'])

        r = self.run_kit('gfxr-capturar', ok=False)
        self.assertIn('abra o jogo', r.stderr)
        open(os.path.join(self.root, 'game_open'), 'w').close()
        r = self.run_kit('gfxr-capturar', ok=False)
        self.assertIn('rode antes  gfxr-ligar', r.stderr)
        r = self.run_kit('gfxr-ligar', ok=False)
        self.assertIn('o jogo está aberto', r.stderr)
        self.assertEqual(json.loads(read(settings)), {'enable_gpu_debug_layers': '0'})
        os.unlink(os.path.join(self.root, 'game_open'))
        self.run_kit('gfxr-ligar')
        self.assertEqual(json.loads(read(settings)), {'enable_gpu_debug_layers': '1', 'gpu_debug_app': PKG,
                                                     'gpu_debug_layers': 'VK_LAYER_LUNARG_gfxreconstruct',
                                                     'gpu_debug_layer_app': 'com.lunarg.gfxreconstruct.replay'})
        p = json.loads(read(props))
        self.assertEqual(p['debug.gfxrecon.capture_file'], self.files + '/captura.gfxr')
        self.assertEqual(p['debug.gfxrecon.memory_tracking_mode'], 'userfaultfd')   # N+ has its own SIGSEGV handler (page_guard clashes)
        self.assertEqual(p['debug.gfxrecon.log_file'], self.files + '/gfxr-log.txt')
        self.assertEqual(p['debug.gfxrecon.capture_android_trigger'], 'false')
        self.assertEqual(p['debug.gfxrecon.capture_trigger_frames'], '2')
        backup = os.path.join(self.home, 'dqxi-sgsr2', 'backup')
        self.assertEqual(read(os.path.join(backup, 'gpu-settings-original.txt')),
                         'enable_gpu_debug_layers=0\ngpu_debug_app=null\ngpu_debug_layers=null\ngpu_debug_layer_app=null\n')
        self.run_kit('gfxr-ligar')   # again: the original backup is the state before the first change, kept as it was
        self.assertIn('enable_gpu_debug_layers=0', read(os.path.join(backup, 'gpu-settings-original.txt')))
        self.assertEqual(len([n for n in os.listdir(backup) if n.startswith('gpu-settings-2')]), 4)   # 2 backups + 2 hashes

        open(os.path.join(self.root, 'game_open'), 'w').close()
        r = self.run_kit('gfxr-capturar', '60', ok=False)   # the layer did not load in the game: said, never silent
        self.assertIn('não mostra a camada', r.stderr)
        self.assertIn('nenhuma captura saiu', r.stderr)
        self.assertIn('A camada carregou dentro do jogo: não aparece', r.stdout)   # and the diagnosis is kept for the pacote
        self.assertEqual(json.loads(read(props))['debug.gfxrecon.capture_android_trigger'], 'false')
        open(os.path.join(self.root, 'gfxr_layer'), 'w').close()
        r = self.run_kit('gfxr-capturar', '60')
        self.assertNotIn('não mostra a camada', r.stderr)
        self.assertIn('VOLTE AO JOGO AGORA', r.stdout)
        self.assertIn('captura_20261210T120000.gfxr  (2 MiB)', r.stdout)
        self.assertIn('fica no celular', r.stdout)
        self.assertEqual(json.loads(read(props))['debug.gfxrecon.capture_android_trigger'], 'false')
        self.assertEqual([n for _, _, fs in os.walk(self.home) for n in fs if n.endswith('.gfxr')], [])   # never copied off the phone

        self.run_kit('gfxr-desligar', ok=False)   # never while the game runs
        os.unlink(os.path.join(self.root, 'game_open'))
        # the attempt left a crash in the logcat (with other apps' lines around it) and the layer's own log in the game's folder
        with open(os.path.join(self.root, 'logcat.txt'), 'w') as f:
            f.write('12-10 12:00:00.100  1500  1600 I ActivityManager: Start proc 4242:%s/u0a345 for top-activity\n'
                    '12-10 12:00:00.200  9000  9001 I chatty  : another app, private 5511999999999\n'
                    '12-10 12:00:00.400  4242  4300 I gfxrecon: Initializing GFXReconstruct capture layer\n'
                    '12-10 12:00:01.000  4242  4310 F libc    : Fatal signal 11 (SIGSEGV), code 2, fault addr 0x7a00000000 in tid 4310 (dm-vk), pid 4242 (%s)\n'
                    '12-10 12:00:01.200  1500  1600 I ActivityManager: Process %s (pid 4242) has died: fg  TOP\n' % (PKG, PKG, PKG))
        with open(os.path.join(self.files, 'gfxr-log.txt'), 'w') as f:
            f.write('[gfxrecon] INFO - Initializing GFXReconstruct capture layer\n[gfxrecon] ERROR - userfaultfd: operation not permitted\n')
        r = self.run_kit('gfxr-desligar')
        self.assertIn('de volta ao que eram antes', r.stdout)
        self.assertIn('Fatal signal 11', r.stdout)
        self.assertIn('userfaultfd: operation not permitted', r.stdout)
        self.assertEqual(json.loads(read(settings)), {'enable_gpu_debug_layers': '0'})
        self.assertTrue(all(v == '' for v in json.loads(read(props)).values()))
        self.run_kit('gfxr-diagnostico')
        gdir = os.path.join(self.home, 'dqxi-sgsr2', 'gfxr')
        diags = sorted(n for n in os.listdir(gdir) if n[0].isdigit())   # (the folder also keeps the app's APK)
        self.assertEqual(len(diags), 4, diags)   # failed capture, capture, desligar, diagnostico
        last = os.path.join(gdir, diags[-1])
        self.assertEqual(sorted(os.listdir(last)), ['gfxr-log.txt', 'log-jogo-fim.txt', 'logcat-filtrado.txt', 'resumo.txt'])
        self.assertNotIn('5511999999999', read(os.path.join(last, 'logcat-filtrado.txt')))
        os.makedirs(downloads, exist_ok=True)
        self.run_kit('pacote')
        txt = [n for n in os.listdir(downloads) if n.startswith('dqxi-logs-') and n.endswith('.txt')][0]
        text = read(os.path.join(downloads, txt))
        self.assertIn('CAPTURA GFXR (diagnóstico) ' + diags[-1], text)
        self.assertIn('userfaultfd: operation not permitted', text)
        self.assertNotIn('5511999999999', text)
        zname = [n for n in os.listdir(downloads) if n.startswith('dqxi-logs-') and n.endswith('.zip')][0]
        with zipfile.ZipFile(os.path.join(downloads, zname)) as z:
            names = z.namelist()
        self.assertIn('gfxr/%s/logcat-filtrado.txt' % diags[-1], names)
        self.assertFalse(any(n.endswith('.gfxr') for n in names))

        self.run_kit('gfxr-ligar')
        with open(os.path.join(backup, 'gpu-settings-original.txt'), 'a') as f:
            f.write('gpu_debug_app=x\n')
        r = self.run_kit('gfxr-desligar', ok=False)
        self.assertIn('não confere', r.stderr)

    def test_pacote_bundles_only_the_logs(self):
        # what the owner asked for: every test log in one file in Downloads to send; the key, saves, APKs, adb address and logcat stay out
        work = os.path.join(self.home, 'dqxi-sgsr2')
        downloads = os.path.join(self.home, 'storage', 'downloads')
        os.makedirs(downloads)
        ident = ('[dm] [vk] SGSR2 ident: frame_id %d pass_id 3 role output res_uid %d (CHANGED) (since frame 1) VkImage 0x1 VkDeviceMemory 0x2 '
                 'sub 0x0 pool 0x0+0x0 format 37 1920x1080 samples 1 usage 0x17 layout 2 view_uid 1 VkImageView 0x3')
        first = ['[dm] boot', '[dm] [vk] SGSR2: on (hook nplus-3.7.6-2026-12-09.3, x)', ROUND[0]] + [ident % (i, 1 + i % 3) for i in range(30)]
        later = first + ["[dm] main: dynamic resolution budgets 16.500 15.000 17.500 14.000 ms (the game's 33.000 30.000 35.000 28.000; preference 100, 60 fps target)",
                         '[dm] [vk] scene: render 960x540..960x540 of 1600x900, mean 36.0% of its pixels, 0 size changes in 601 frames (presents 1-601, SGSR 2 on)',
                         '[dm] [pace] 52.0 fps (itv 1v=400 2v=190 3v+=10), work p50=12.0/p90=14.0/p95=15.0 ms, GPU=17.9 ms, late=20/64, fg=off, thermal=0.50']
        for name, lines in (('20261209-191854-046', first), ('20261209-195445-498', later)):
            d = os.path.join(work, 'logs', name)
            os.makedirs(d)
            with open(os.path.join(d, 'log.txt'), 'w') as f:
                f.write('\n'.join(lines) + '\n')
            with open(os.path.join(d, 'sgsr2.txt'), 'w') as f:
                f.write('\n'.join(l for l in lines if 'SGSR2' in l) + '\n')
        secret = '{"n": "1", "e": "3", "d": "424242424242", "cert": "00"}'
        for rel in ('chave-port.json', 'chaves/k.json', 'logs/logcat-20261209.txt', 'backup/dados-1.tar', 'apk/base-196609.apk',
                    'relatorios/identidade-1.txt', 'logs/20261209-195445-498/extra.json'):
            os.makedirs(os.path.dirname(os.path.join(work, rel)), exist_ok=True)
            with open(os.path.join(work, rel), 'w') as f:
                f.write(secret + ' 192.0.2.10:5555 account@example.com\n')
        os.symlink(os.path.join(work, 'chaves/k.json'), os.path.join(work, 'logs/20261209-195445-498/log.prev.txt'))
        os.symlink(os.path.join(work, 'logs/20261209-195445-498'), os.path.join(work, 'logs/20261209-000000-000'))
        r = self.run_kit('pacote')
        txts = [n for n in os.listdir(downloads) if n.endswith('.txt')]
        zips = [n for n in os.listdir(downloads) if n.endswith('.zip')]
        self.assertEqual((len(txts), len(zips)), (1, 1), os.listdir(downloads))
        self.assertIn(txts[0], r.stdout)
        text = read(os.path.join(downloads, txts[0]))
        self.assertIn('SESSÃO 20261209-191854-046', text)
        self.assertIn('SESSÃO 20261209-195445-498', text)
        self.assertIn('mesma sessão do jogo que 20261209-191854-046', text)   # the second copy carries only its new lines
        self.assertEqual(text.count('[dm] boot'), 1)
        self.assertIn('output: 30 registros, 3 res_uid diferentes, 30 CHANGED', text)
        self.assertNotIn('SGSR2 ident: frame_id', text)
        self.assertIn('52.0 fps', text)
        self.assertIn('960x540..960x540', text)
        for bad in ('424242424242', '192.0.2.10', 'account@example.com'):
            self.assertNotIn(bad, text)
        with zipfile.ZipFile(os.path.join(downloads, zips[0])) as z:
            names = sorted(z.namelist())
            blob = b''.join(z.read(n) for n in names)
        self.assertEqual(names, ['LEIA-ME.txt', 'logs/20261209-191854-046/log.txt', 'logs/20261209-191854-046/sgsr2.txt',
                                 'logs/20261209-195445-498/log.txt', 'logs/20261209-195445-498/sgsr2.txt'])
        self.assertIn(b'SGSR2 ident: frame_id', blob)   # the zip keeps the full files
        for bad in (b'424242424242', b'192.0.2.10', b'account@example.com'):
            self.assertNotIn(bad, blob)

    def test_estado_lists_new_keys(self):
        r = self.run_kit('relogio-antigo')
        r = subprocess.run(['bash', SCRIPT], capture_output=True, text=True,
                           env=dict(os.environ, FAKE_ROOT=self.root, HOME=self.home, PATH=self.bin + ':' + os.environ['PATH'], FAKE_DEVICE_DIR=DEVICE))
        self.assertIn('bench <rótulo>', r.stdout)
        self.assertIn('pacote', r.stdout)
        self.assertIn('fora da lista do N+ 3.7.6', r.stdout)   # the whole header, to its last line
        self.assertIn('relogio-antigo', r.stdout)


# ======================================================================================================================
# identidade / copiar-apk / preparar-diag / instalar / depuracao / backup-dados / logcat / restaurar / motor, against the fake phone:
# a synthetic signed port (tests/axml_fixtures.py) is "installed" at FAKE_ROOT/data/app/pkg/base.apk; the fake adb install checks
# the signature and the version code like Android does; run-as works only when the installed manifest is debuggable.
# ======================================================================================================================
import hashlib  # noqa: E402
import json  # noqa: E402
import sys  # noqa: E402
import zipfile  # noqa: E402
sys.path.insert(0, HERE)
import axml_fixtures as fx  # noqa: E402

SGSR2_HOST = fx.fake_elf_build_id('efbf398a1c13ff7e', b'[vk] SGSR2: on (hook nplus-3.7.6-2026-12-09.3, x)', b' fs=bf89a9ea913b4025 view=...')
ORIGINAL_HOST = fx.fake_elf_build_id('830f73b18bbc8b75', b'original engine')


def sha(path):
    with open(path, 'rb') as f:
        return hashlib.sha256(f.read()).hexdigest()


class InstallFlow(unittest.TestCase):
    setUp_base = TermuxKit.setUp
    tearDown = TermuxKit.tearDown
    run_kit = TermuxKit.run_kit

    @classmethod
    def setUpClass(cls):
        cls.keys = tempfile.mkdtemp()
        cls.key, cls.other = fx.new_key(), fx.new_key()
        cls.key_path = os.path.join(cls.keys, 'signing-key.json')
        with open(cls.key_path, 'w') as f:
            json.dump(cls.key, f)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.keys, ignore_errors=True)

    def setUp(self):
        self.setUp_base()
        self.app = os.path.join(self.root, 'data', 'app', 'pkg')
        os.makedirs(self.app)
        self.installed = os.path.join(self.app, 'base.apk')
        fx.make_apk(self.installed, fx.manifest(fx.tree(fx.app_attrs(False))), self.key, ORIGINAL_HOST)
        self.private = os.path.join(self.root, 'data', 'data', PKG)
        os.makedirs(os.path.join(self.private, 'files', 'save'))
        os.makedirs(os.path.join(self.private, 'cache'))
        with open(os.path.join(self.private, 'files', 'save', 'slot0.sav'), 'wb') as f:
            f.write(b'pretend save data ' * 50)
        with open(os.path.join(self.private, 'cache', 'big.bin'), 'wb') as f:
            f.write(b'cache')
        self.host = os.path.join(self.tmp, 'libdmhost.so')
        with open(self.host, 'wb') as f:
            f.write(SGSR2_HOST)
        self.work = os.path.join(self.home, 'dqxi-sgsr2')
        self.env = {'DQXI_CONFIRMAR': 'sim', 'DQXI_ALLOW_UNKNOWN_SOURCE': '1'}

    def kit(self, *args, ok=True, **kw):
        return self.run_kit(*args, ok=ok, extra_env={**self.env, **kw.pop('env', {})}, **kw)

    def adb_log(self):
        p = os.path.join(self.root, 'adb.log')
        return read(p).splitlines() if os.path.exists(p) else []

    def save_sha(self):
        return sha(os.path.join(self.private, 'files', 'save', 'slot0.sav'))

    def prepare_diag(self):
        self.kit('copiar-apk')
        self.kit('preparar-diag', self.key_path, self.host)
        out = [d for d in os.listdir(self.work) if d.startswith('out-')]
        self.assertEqual(len(out), 1)
        return os.path.join(self.work, out[0])

    def test_full_cycle_install_debug_backup_restore(self):
        save0, base_sha = self.save_sha(), sha(self.installed)
        r = self.kit('identidade')
        self.assertIn('Title ID:     01006C300E9F0000', r.stdout)
        self.assertIn('manifesto=false  Android=não', r.stdout)
        self.assertIn('ABI arm64-v8a', r.stdout)
        out = self.prepare_diag()
        self.assertEqual(sorted(os.listdir(out)), ['dqxi-restore.apk', 'dqxi-sgsr2-debuggable.apk', 'receipt.json'])
        diag = os.path.join(out, 'dqxi-sgsr2-debuggable.apk')
        r = self.kit('instalar', diag)
        self.assertIn('versionCode 262145 -> 262146', r.stdout)
        self.assertIn('RESULTADO: run-as funciona.', r.stdout)
        self.assertIn('debuggable no Android: sim', r.stdout)
        self.assertEqual(sha(self.installed), sha(diag))
        reports = os.listdir(os.path.join(self.work, 'relatorios'))
        self.assertTrue(any(x.startswith('instalacao-') for x in reports))
        self.assertTrue(any(x.startswith('depuracao-') for x in reports))
        r = self.kit('backup-dados')
        tars = [x for x in os.listdir(os.path.join(self.work, 'backup')) if x.endswith('.tar')]
        self.assertEqual(len(tars), 1)
        with open(os.path.join(self.work, 'backup', tars[0] + '.lista.txt')) as f:
            names = f.read().split()
        self.assertIn('./files/save/slot0.sav', names)
        self.assertFalse(any('cache/big.bin' in n for n in names))
        self.kit('logcat')
        self.assertTrue(any(x.startswith('logcat-') for x in os.listdir(os.path.join(self.work, 'logs'))))
        r = self.kit('restaurar')
        self.assertIn('versionCode 262146 -> 262147; motor original; debuggable true -> false', r.stdout)
        self.assertEqual(sha(self.installed), sha(os.path.join(out, 'dqxi-restore.apk')))
        r = self.kit('depuracao')
        self.assertIn('RESULTADO: run-as NÃO funciona', r.stdout)
        r = self.kit('backup-dados', ok=False)
        self.assertNotEqual(r.returncode, 0)
        # never uninstalled, always "install -r", saves untouched, the copy of the original port kept
        self.assertFalse(os.path.exists(os.path.join(self.root, 'UNINSTALLED')))
        installs = [ln for ln in self.adb_log() if ' install' in ' ' + ln]
        self.assertEqual(len(installs), 2)
        self.assertTrue(all(ln.split()[2:4] == ['install', '-r'] for ln in installs), installs)
        self.assertEqual(self.save_sha(), save0)
        self.assertEqual(sha(os.path.join(self.work, 'apk', 'base-262145.apk')), base_sha)

    def test_refusals_change_nothing(self):
        out = self.prepare_diag()
        diag = os.path.join(out, 'dqxi-sgsr2-debuggable.apk')
        before = sha(self.installed)
        # the game is open
        open(os.path.join(self.root, 'game_open'), 'w').close()
        r = self.kit('instalar', diag, ok=False)
        self.assertIn('o jogo está aberto', r.stderr)
        os.remove(os.path.join(self.root, 'game_open'))
        # no confirmation typed
        r = self.run_kit('instalar', diag, ok=False, extra_env={'DQXI_ALLOW_UNKNOWN_SOURCE': '1'}, stdin='\n')
        self.assertIn('cancelado', r.stderr)
        # another signer
        other = os.path.join(self.tmp, 'other.apk')
        fx.make_apk(other, fx.manifest(fx.tree(fx.app_attrs(True), version_code=262150)), self.other, SGSR2_HOST)
        r = self.kit('instalar', other, ok=False)
        self.assertIn('recusado na verificação', r.stderr)
        # the restore command with a non-original engine
        r = self.kit('restaurar', diag, ok=False)
        self.assertIn('não tem o motor original', r.stderr)
        self.assertEqual(sha(self.installed), before)
        # going back to a lower versionCode after the diagnostic APK
        self.kit('instalar', diag)
        r = self.kit('instalar', os.path.join(self.work, 'apk', 'base-262145.apk'), ok=False)
        self.assertIn('recusado na verificação', r.stderr)
        self.assertEqual(sha(self.installed), sha(diag))
        self.assertFalse(os.path.exists(os.path.join(self.root, 'UNINSTALLED')))

    def test_key_and_engine_found_without_typing_paths(self):
        # what a phone user does: copy, let the kit find the key among the files in Downloads, take the last imported engine,
        # install the newest generated APK
        downloads = os.path.join(self.home, 'storage', 'downloads')
        os.makedirs(downloads)
        motor = os.path.join(self.work, 'motor', '20261209-155853-426')
        os.makedirs(motor)
        shutil.copy(self.host, os.path.join(motor, 'libdmhost.so'))
        self.kit('copiar-apk')
        r = self.kit('chave', ok=False)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn('Assinaturas dos seus jogos', r.stdout)
        self.assertIn('Android/media/org.nx2a.builder.', r.stdout)
        self.assertIn('ERRO: a chave do port ainda não está no celular', r.stderr)
        self.assertNotIn('ERRO inesperado', r.stderr)   # the phone showed one here: the refusal is expected, not a kit failure
        r = self.kit('preparar-diag', ok=False)
        self.assertIn('sem a chave do port', r.stderr)
        self.assertIn('Android/media/org.nx2a.builder.', r.stdout)
        self.assertNotIn('ERRO inesperado', r.stderr)
        # the creator's own folder (porter/paths.py settings_root outside Windows and macOS) and a subfolder of Download are searched
        ring = os.path.join(self.home, '.config', 'nx2android', 'signing-key-backups')
        os.makedirs(ring)
        with open(os.path.join(ring, 'k.json'), 'w') as f:
            json.dump(self.key, f)
        r = self.kit('chave')
        self.assertIn(os.path.join(ring, 'k.json'), r.stdout)
        os.remove(os.path.join(ring, 'k.json'))
        sub = os.path.join(downloads, 'N-Plus')
        os.makedirs(sub)
        with open(os.path.join(sub, 'N-Plus-assinaturas.json'), 'w') as f:
            json.dump({'format': 'n-plus-signing-keys', 'entries': [{'key': self.key}]}, f)
        r = self.kit('chave')
        self.assertIn(os.path.join(sub, 'N-Plus-assinaturas.json'), r.stdout)
        os.remove(os.path.join(sub, 'N-Plus-assinaturas.json'))
        with open(os.path.join(downloads, 'outra chave.json'), 'w') as f:
            json.dump(self.other, f)
        with open(os.path.join(downloads, 'notas.json'), 'w') as f:
            f.write('{"not": "a key"}')
        with open(os.path.join(downloads, 'quebrado.json'), 'w') as f:
            f.write('{')
        right = os.path.join(downloads, 'assinaturas (1).json')
        with open(right, 'w') as f:
            json.dump({'format': 'n-plus-signing-keys', 'entries': [{'key': self.other}, {'key': self.key}]}, f)
        r = self.kit('chave')
        self.assertIn('  ' + right, r.stdout)
        self.assertNotIn('outra chave', r.stdout)
        self.assertNotIn(str(self.key['d']), r.stdout + r.stderr)
        r = self.kit('preparar-diag')
        self.assertIn('chave: ' + right, r.stdout)
        self.assertIn('motor: ' + os.path.join(motor, 'libdmhost.so'), r.stdout)
        r = self.kit('instalar')
        self.assertIn('dqxi-sgsr2-debuggable.apk', r.stdout)
        self.assertIn('RESULTADO: run-as funciona.', r.stdout)

    def test_key_copied_from_the_creator_on_the_phone(self):
        # what the phone showed: the N+ creator (org.nx2a.builder.mods) keeps the key as Android/media/<package>/keys/<certificate>.json,
        # where Termux may not read; the kit copies it through adb into ~/dqxi-sgsr2/chaves and leaves the original untouched
        signer = hashlib.sha256(bytes.fromhex(self.key['cert'])).hexdigest()
        keys = os.path.join(self.root, 'sdcard', 'Android', 'media', 'org.nx2a.builder.mods', 'keys')
        os.makedirs(keys)
        original = os.path.join(keys, signer + '.json')
        with open(original, 'w') as f:
            json.dump(self.key, f)
        with open(os.path.join(keys, 'f' * 64 + '.json'), 'w') as f:
            json.dump(self.other, f)
        before = sha(original)
        self.kit('copiar-apk')
        r = self.kit('chave')
        copy = os.path.join(self.work, 'chaves', 'org.nx2a.builder.mods-' + signer + '.json')
        self.assertIn('  ' + copy, r.stdout)
        self.assertIn('copiada do criador do N+', r.stderr)
        self.assertEqual(sha(copy), before)
        self.assertEqual(sha(original), before)
        self.assertEqual(stat.S_IMODE(os.stat(copy).st_mode), 0o600)
        self.assertEqual(stat.S_IMODE(os.stat(os.path.dirname(copy)).st_mode), 0o700)
        self.assertFalse(os.path.exists(os.path.join(self.work, 'chaves', 'org.nx2a.builder.mods-' + 'f' * 64 + '.json')))
        self.assertNotIn(str(self.key['d']), r.stdout + r.stderr)
        r = self.kit('preparar-diag', 'auto', self.host)
        self.assertIn('chave: ' + copy, r.stdout)
        self.assertEqual(sha(original), before)

    def test_failures_are_never_silent(self):
        # dumpsys failing on the phone: a clear message
        r = self.kit('copiar-apk', ok=False, env={'FAKE_DUMPSYS_FAIL': '1'})
        self.assertNotEqual(r.returncode, 0)
        self.assertIn('não consegui ler o versionCode', r.stderr)
        # a command the kit does not guard (here: ~/dqxi-sgsr2/apk is a file, so mkdir fails): the ERR trap names it, once
        os.makedirs(self.work)
        open(os.path.join(self.work, 'apk'), 'w').close()
        r = self.kit('copiar-apk', ok=False)
        self.assertNotEqual(r.returncode, 0)
        self.assertEqual(r.stderr.count('ERRO inesperado'), 1, r.stderr)
        self.assertIn('mkdir', r.stderr)

    def test_other_package_name_is_suggested(self):
        r = self.kit('identidade', ok=False, env={'DQXI_PKG': 'org.nx2a.outro.jogo'})
        self.assertIn('Pacotes parecidos: org.nx2a.dragonquestxide.mobile.test', r.stderr)

    def test_device_checks(self):
        devices = os.path.join(self.root, 'devices.txt')
        with open(devices, 'w') as f:
            f.write('emu-1 device product:e3q model:SM_S928B device:e3q transport_id:1\n'
                    'emu-2 device product:x model:Pixel_8 device:x transport_id:2\n')
        with open(os.path.join(self.root, 'serials.txt'), 'w') as f:
            f.write('emu-1 R5CX0001\nemu-2 PIXEL0002\n')
        r = self.kit('identidade', ok=False)
        self.assertIn('2 aparelhos diferentes', r.stderr)
        with open(devices, 'w') as f:   # the same phone twice (localhost and mDNS)
            f.write('localhost:40001 device product:e3q model:SM_S928B device:e3q transport_id:1\n'
                    'adb-R5CX0001-abc._adb-tls-connect._tcp device product:e3q model:SM_S928B device:e3q transport_id:2\n')
        with open(os.path.join(self.root, 'serials.txt'), 'w') as f:
            f.write('localhost:40001 R5CX0001\nadb-R5CX0001-abc._adb-tls-connect._tcp R5CX0001\n')
        self.kit('identidade')
        with open(devices, 'w') as f:
            f.write('emu-2 device product:x model:Pixel_8 device:x transport_id:2\n')
        r = self.kit('identidade', ok=False)
        self.assertIn('não é o SM_S928B', r.stderr)
        with open(devices, 'w') as f:
            f.write('emu-1 unauthorized transport_id:1\n')
        r = self.kit('identidade', ok=False)
        self.assertIn('autorize a depuração', r.stderr)
        os.remove(devices)
        r = self.kit('identidade', ok=False, env={'FAKE_ABI': 'armeabi-v7a'})
        self.assertIn('só para arm64-v8a', r.stderr)
        open(os.path.join(self.root, 'corrupt_pull'), 'w').close()
        r = self.kit('copiar-apk', ok=False)
        self.assertIn('não confere com o aparelho', r.stderr)
        self.assertFalse(os.path.exists(os.path.join(self.work, 'apk', 'base-262145.apk')))

    def test_motor_import(self):
        def artifact(name, extra=None, bad_hash=False):
            files = {'libdmhost.so': SGSR2_HOST, 'engine-receipt.json': json.dumps({'commit': 'c' * 40, 'problems': []}).encode(),
                     'LEIA-ME.txt': b'leia\n', 'LICENSE-GPL-3.0.txt': b'gpl\n'}
            sums = ''.join('%s  %s\n' % (hashlib.sha256(b).hexdigest(), n) for n, b in sorted(files.items()))
            if bad_hash:
                sums = sums.replace(hashlib.sha256(SGSR2_HOST).hexdigest(), '0' * 64)
            files['SHA256SUMS.txt'] = sums.encode()
            if extra:
                files[extra] = b'x'
            z = os.path.join(self.tmp, name)
            with zipfile.ZipFile(z, 'w') as zf:
                for n, b in files.items():
                    zf.writestr(n, b)
            return z
        r = self.kit('motor', artifact('ok.zip'))
        self.assertIn('build ID efbf398a1c13ff7e', r.stdout)
        self.assertIn(hashlib.sha256(SGSR2_HOST).hexdigest(), read(os.path.join(self.work, 'known-hosts.txt')))
        imported = sorted(os.listdir(os.path.join(self.work, 'motor')))[-1]
        self.assertEqual(read(os.path.join(self.work, 'motor', imported, 'LICENSE-GPL-3.0.txt')), 'gpl\n')
        self.assertNotEqual(self.kit('motor', artifact('extra.zip', extra='base.apk'), ok=False).returncode, 0)
        self.assertNotEqual(self.kit('motor', artifact('lic.zip', extra='LICENSE-../x.txt'), ok=False).returncode, 0)
        self.assertNotEqual(self.kit('motor', artifact('hash.zip', bad_hash=True), ok=False).returncode, 0)


if __name__ == '__main__':
    unittest.main()
