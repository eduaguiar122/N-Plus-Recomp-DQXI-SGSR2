"""dqxi_gfxr_diag.py: only the game's graphics and crash lines leave the phone, and the summary says what happened."""
import importlib.util
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.abspath(os.path.join(HERE, '..', 'device', 'dqxi_gfxr_diag.py'))
spec = importlib.util.spec_from_file_location('diag', TOOL)
diag = importlib.util.module_from_spec(spec)
spec.loader.exec_module(diag)
PKG = diag.PKG

LOGCAT = f'''--------- beginning of main
12-10 12:00:00.100  1500  1600 I ActivityManager: Start proc 4242:{PKG}/u0a345 for next-top-activity {{{PKG}/org.nx2a.InstalledGameActivity}}
12-10 12:00:00.200  9000  9001 I chatty  : other app line with a phone number 5511999999999
12-10 12:00:00.300  4242  4242 I GraphicsEnvironment: Debug layer list: VK_LAYER_LUNARG_gfxreconstruct
12-10 12:00:00.400  4242  4300 I gfxrecon: Initializing GFXReconstruct capture layer
12-10 12:00:00.500  4242  4300 I gfxrecon: Memory tracking mode: page_guard
12-10 12:00:00.600  4242  4300 I SemGameManager: game account and settings that should not leave
12-10 12:00:00.700  4242  4300 I dmhost  : [vk] Vulkan driver through adrenotools
12-10 12:00:00.800  4242  4300 E gfxrecon: Failed to map memory
12-10 12:00:00.900  9000  9002 F DEBUG   : pid: 9000, tid: 9002, name: x >>> com.other.app <<<
12-10 12:00:01.000  4242  4310 F libc    : Fatal signal 11 (SIGSEGV), code 2 (SEGV_ACCERR), fault addr 0x7a00000000 in tid 4310 (dm-vk), pid 4242 ({PKG})
--------- beginning of crash
12-10 12:00:01.100  7777  7777 F DEBUG   : *** *** *** *** *** *** *** *** *** *** *** *** *** *** *** ***
12-10 12:00:01.110  7777  7777 F DEBUG   : Build fingerprint: 'samsung/e3qxxx/e3q:17/XYZ/1:user/release-keys'
12-10 12:00:01.120  7777  7777 F DEBUG   : pid: 4242, tid: 4310, name: dm-vk  >>> {PKG} <<<
12-10 12:00:01.130  7777  7777 F DEBUG   : signal 11 (SIGSEGV), code 2 (SEGV_ACCERR), fault addr 0x0000007a00000000
12-10 12:00:01.140  7777  7777 F DEBUG   :       #00 pc 0000000000123456  /data/app/~~a==/{PKG}-b==/lib/arm64/libdmhost.so
12-10 12:00:01.150  8888  8888 F DEBUG   :       #00 pc 0000000000000001  /system/lib64/other.so
12-10 12:00:01.200  1500  1600 I ActivityManager: Process {PKG} (pid 4242) has died: fg  TOP
12-10 12:00:01.300  1500  1600 I ActivityManager: Process com.other.app (pid 9000) has died
'''


class Diag(unittest.TestCase):
    def test_filter_keeps_only_the_game(self):
        out = diag.filter_logcat(LOGCAT)
        text = '\n'.join(out)
        for keep in ('Start proc 4242', 'Debug layer list', 'Initializing GFXReconstruct', 'Failed to map memory', 'Fatal signal 11',
                     '>>> %s <<<' % PKG, '#00 pc 0000000000123456', 'has died: fg', '[vk] Vulkan driver'):
            self.assertIn(keep, text)
        for drop in ('5511999999999', 'SemGameManager', 'com.other.app', 'Build fingerprint', 'other.so', 'beginning of'):
            self.assertNotIn(drop, text)

    def test_summary(self):
        lc = diag.filter_logcat(LOGCAT)
        res = '\n'.join(diag.summarize(lc, ['[gfxrecon] ERROR - userfaultfd not available'], ['[dm] CRASH sig=11 code=2 addr=0x7a00000000']))
        self.assertIn('O Android ligou a camada para o jogo: sim', res)
        self.assertIn('A camada carregou dentro do jogo: sim', res)
        self.assertIn('Failed to map memory', res)
        self.assertIn('userfaultfd not available', res)
        self.assertIn('page_guard', res)
        self.assertIn('Fatal signal 11', res)
        self.assertIn('#00 pc 0000000000123456', res)
        self.assertIn('[dm] CRASH sig=11', res)
        empty = '\n'.join(diag.summarize([], [], []))
        self.assertIn('não aparece no logcat', empty)
        self.assertIn('o Android pode já ter apagado', empty)

    def test_cli_writes_the_files(self):
        tmp = tempfile.mkdtemp()
        try:
            lc = os.path.join(tmp, 'logcat.txt')
            with open(lc, 'w') as f:
                f.write(LOGCAT)
            game = os.path.join(tmp, 'log.txt')
            with open(game, 'w') as f:
                f.write(''.join('[dm] line %d\n' % i for i in range(1000)) + '[dm] CRASH sig=11\n')
            out = os.path.join(tmp, 'out')
            r = subprocess.run([sys.executable, '-I', TOOL, lc, os.path.join(tmp, 'missing.txt'), game, out], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn('Fatal signal 11', r.stdout)
            self.assertEqual(sorted(os.listdir(out)), ['log-jogo-fim.txt', 'logcat-filtrado.txt', 'resumo.txt'])
            with open(os.path.join(out, 'log-jogo-fim.txt')) as f:
                tail = f.read().splitlines()
            self.assertEqual(len(tail), diag.GAME_TAIL)
            self.assertEqual(tail[-1], '[dm] CRASH sig=11')
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == '__main__':
    unittest.main()
