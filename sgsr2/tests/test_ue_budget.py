"""DQXI S dynamic resolution budgets (hle_fpslock.c ueb_tick, rev .3), compiled from the patch itself.

The block sits between "// UEB_BEGIN" and "// UEB_END" in the patch's hle_fpslock.c. This test takes those added lines out of
patches/nplus-3.7.6-sgsr2.patch and compiles them with the host C compiler (cc, clang or gcc; skipped when there is none) next to
a small harness: rd() and the guest write are plain memory operations on a fake main image (main+0x84ec000..+0x8528000), so the
checks run on the real code without a device. What it checks:

  * nothing is written before the objects exist, or while their values are not 8-100 ms (the game's config not loaded yet);
  * a budget object whose vtable is not t.MaxFPS's (TAutoConsoleVariable<float>) refuses the feature for the run, writing nothing;
  * preference 0 (the default) never writes; 100 at 60 fps halves the game's 30 fps budgets; 85 and 70 lower them further;
  * both copies (game thread, render thread) are written; a value the game sets later becomes the new base;
  * going back to preference 0 puts the game's values back; at 30 fps with preference 100 the values stay the game's;
  * DM_UE_DYNRES_BUDGET sets the preference at start; DM_UE_CVAR_SCAN=1 logs the console objects around, with their help text;
  * DM_UE_CVAR_SCAN=2 (rev .5) logs every such object of main's data, writes nothing, and does not run without the data range.
"""
import os
import shutil
import subprocess
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
PATCH = os.path.join(HERE, '..', 'patches', 'nplus-3.7.6-sgsr2.patch')


def extract_block():
    out, inside, in_file = [], False, False
    with open(PATCH, encoding='utf-8') as f:
        for line in f:
            if line.startswith('diff --git '):
                in_file = line.rstrip().endswith('/host/hle_fpslock.c')
                continue
            if not in_file:
                continue
            body = line[1:] if line[:1] in '+ ' else None
            if body is None:
                if inside:
                    raise AssertionError('UEB block interrupted in the patch')
                continue
            if '// UEB_BEGIN' in body:
                inside = True
                continue
            if '// UEB_END' in body:
                return ''.join(out)
            if inside:
                if not line.startswith('+'):
                    raise AssertionError('UEB block is not all added lines')
                out.append(body)
    raise AssertionError('UEB_BEGIN / UEB_END not found in the patch')


HARNESS_HEAD = r'''
#include <stdatomic.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define LOG(...) (printf(__VA_ARGS__), printf("\n"))
static int rd(uint64_t a, void *out, size_t n) { if (a < 0x1000) return 0; memcpy(out, (const void *)(uintptr_t)a, n); return 1; }
static int g_writes;
static void dm_guest_write_prepare(void *p, size_t n) { (void)p; (void)n; g_writes++; }
'''

HARNESS_TAIL = r'''
#define IMG_LO 0x84ec000ull
#define IMG_HI 0x8528000ull
static uint8_t g_img[IMG_HI - IMG_LO];
static uint8_t *g_base;
static float g_val[4][2], g_maxfps[2];
static const uint64_t VT_F = 0x7100001000ull, VT_I = 0x7100002000ull;
static void put64(uint64_t off, uint64_t v) { memcpy(g_base + off, &v, 8); }
static void fresh(void) {
    memset(&g_ueb, 0, sizeof g_ueb); atomic_store(&g_ueb_pref, -1); memset(g_img, 0, sizeof g_img); memset(g_val, 0, sizeof g_val); g_writes = 0;
    g_ueb.on = 1; unsetenv("DM_UE_DYNRES_BUDGET"); unsetenv("DM_UE_CVAR_SCAN");
}
static void objects(uint64_t vt_budget) {
    put64(k_ueb_float_obj, VT_F); put64(k_ueb_float_obj + 0x10, (uint64_t)(uintptr_t)g_maxfps);
    put64(k_ueb_int_obj, VT_I);
    for (int i = 0; i < 4; i++) { put64(k_ueb_obj[i], vt_budget); put64(k_ueb_obj[i] + 0x10, (uint64_t)(uintptr_t)g_val[i]); }
}
static void set_vals(float a, float b, float c, float d) { float v[4] = {a, b, c, d}; for (int i = 0; i < 4; i++) g_val[i][0] = g_val[i][1] = v[i]; }
static void ticks(int target) { for (int k = 0; k < 15; k++) ueb_tick(g_base, target); }
static int fails;
static void near(const char *what, float got, float want) {
    if (got < want - 0.001f || got > want + 0.001f) { printf("FAIL %s: %.4f, want %.4f\n", what, got, want); fails++; }
}
static void vals(const char *what, float a, float b, float c, float d) {
    float w[4] = {a, b, c, d}; char t[96];
    for (int i = 0; i < 4; i++) for (int c2 = 0; c2 < 2; c2++) { snprintf(t, sizeof t, "%s [%d][%d]", what, i, c2); near(t, g_val[i][c2], w[i]); }
}
int main(void) {
    g_base = (uint8_t *)((uintptr_t)g_img - IMG_LO);
    if (strlen(k_ueb_build) != 32) { printf("FAIL build id\n"); fails++; }
    // 1. objects not there yet, then values not set: nothing written, still waiting
    fresh(); ticks(60);
    if (g_ueb.state != 0 || g_writes) { printf("FAIL 1: state %d writes %d\n", g_ueb.state, g_writes); fails++; }
    objects(VT_F); ticks(60);
    if (g_ueb.state != 0 || g_writes) { printf("FAIL 1b: state %d writes %d\n", g_ueb.state, g_writes); fails++; }
    set_vals(33, 30, 35, 200); ticks(60);   // one value outside 8-100 ms
    if (g_ueb.state != 0 || g_writes) { printf("FAIL 1c: state %d writes %d\n", g_ueb.state, g_writes); fails++; }
    // 2. the game's values: ready; preference 0 writes nothing
    set_vals(33, 30, 35, 28); ticks(60);
    if (g_ueb.state != 1 || g_writes) { printf("FAIL 2: state %d writes %d\n", g_ueb.state, g_writes); fails++; }
    vals("2", 33, 30, 35, 28);
    // 3. preference 100 at 60 fps: half the 30 fps budgets, both copies
    dm_ue_budget_set(100); ticks(60); vals("3", 16.5f, 15, 17.5f, 14);
    { float b[4], n[4]; int pref, tg, st = dm_ue_budget_info(b, n, &pref, &tg);
      if (st != 1 || pref != 100 || tg != 60) { printf("FAIL 3 info: %d %d %d\n", st, pref, tg); fails++; }
      near("3 base", b[0], 33); near("3 now", n[3], 14); }
    // 4. preference 85 and 70
    dm_ue_budget_set(85); ticks(60); vals("4a", 33 * 0.425f, 30 * 0.425f, 35 * 0.425f, 28 * 0.425f);
    dm_ue_budget_set(70); ticks(60); vals("4b", 33 * 0.35f, 30 * 0.35f, 35 * 0.35f, 28 * 0.35f);
    dm_ue_budget_set(33); ticks(60); vals("4c (invalid preference ignored)", 33 * 0.35f, 30 * 0.35f, 35 * 0.35f, 28 * 0.35f);
    // 5. the game sets its own value (its settings): the new base
    g_val[0][0] = g_val[0][1] = 40; ticks(60); vals("5", 40 * 0.35f, 30 * 0.35f, 35 * 0.35f, 28 * 0.35f);
    // 6. back to 0: the game's values
    dm_ue_budget_set(0); ticks(60); vals("6", 40, 30, 35, 28);
    g_writes = 0; ticks(60);
    if (g_writes) { printf("FAIL 6b: %d writes after restoring\n", g_writes); fails++; }
    // 7. 30 fps target with preference 100: the game's values stay
    fresh(); objects(VT_F); set_vals(33, 30, 35, 28); dm_ue_budget_set(100); ticks(30); vals("7", 33, 30, 35, 28);
    if (g_writes) { printf("FAIL 7: %d writes at 30 fps\n", g_writes); fails++; }
    // 8. another class's vtable: refused for the run
    fresh(); objects(VT_I); set_vals(33, 30, 35, 28); dm_ue_budget_set(100); ticks(60); ticks(60); vals("8", 33, 30, 35, 28);
    { float b[4], n[4]; int pref, tg; if (g_ueb.state != -1 || g_writes || dm_ue_budget_info(b, n, &pref, &tg) != -1) { printf("FAIL 8: state %d writes %d\n", g_ueb.state, g_writes); fails++; } }
    // 9. DM_UE_DYNRES_BUDGET at start
    fresh(); setenv("DM_UE_DYNRES_BUDGET", "70", 1); objects(VT_F); set_vals(33, 30, 35, 28); ticks(60); vals("9", 33 * 0.35f, 30 * 0.35f, 35 * 0.35f, 28 * 0.35f);
    // 10. the console object scan: a float object 0x18 after the last budget, with its help text (UTF-32)
    fresh(); setenv("DM_UE_CVAR_SCAN", "1", 1); objects(VT_F); set_vals(33, 30, 35, 28);
    static uint32_t help[64]; static uint8_t cobj[0x80]; static float extra[2] = {80, 80};
    const char *msg = "Minimum screen percentage (test)"; size_t ln = strlen(msg);
    for (size_t i = 0; i < ln; i++) help[i] = (uint32_t)msg[i];
    uint64_t hp = (uint64_t)(uintptr_t)help; int32_t num = (int32_t)ln + 1, max = 64;
    memcpy(cobj + 8, &hp, 8); memcpy(cobj + 16, &num, 4); memcpy(cobj + 20, &max, 4);
    put64(k_ueb_obj[3] + 0x18, VT_F); put64(k_ueb_obj[3] + 0x20, (uint64_t)(uintptr_t)cobj); put64(k_ueb_obj[3] + 0x28, (uint64_t)(uintptr_t)extra);
    fflush(stdout); ticks(60);
    // 11. the census of main's data (DM_UE_CVAR_SCAN=2, rev .5): an int object far from the budgets, with its help text; nothing written
    fresh(); setenv("DM_UE_CVAR_SCAN", "2", 1); objects(VT_F); set_vals(33, 30, 35, 28); g_ueb.lo = IMG_LO; g_ueb.hi = IMG_HI;
    static uint32_t help2[64]; static uint8_t cobj2[0x80]; static int32_t mbq[2] = {3, 3};
    const char *msg2 = "Defines the motion blur method (test)"; size_t ln2 = strlen(msg2);
    for (size_t i = 0; i < ln2; i++) help2[i] = (uint32_t)msg2[i];
    uint64_t hp2 = (uint64_t)(uintptr_t)help2; int32_t num2 = (int32_t)ln2 + 1, max2 = 64;
    memcpy(cobj2 + 8, &hp2, 8); memcpy(cobj2 + 16, &num2, 4); memcpy(cobj2 + 20, &max2, 4);
    put64(0x84ec100, VT_I); put64(0x84ec108, (uint64_t)(uintptr_t)cobj2); put64(0x84ec110, (uint64_t)(uintptr_t)mbq);
    fflush(stdout); ticks(60);
    if (g_writes) { printf("FAIL 11: %d writes in the census\n", g_writes); fails++; }
    // 12. the census without main's data range: refused, nothing read or written
    fresh(); setenv("DM_UE_CVAR_SCAN", "2", 1); objects(VT_F); set_vals(33, 30, 35, 28);
    fflush(stdout); ticks(60);
    if (g_writes) { printf("FAIL 12: %d writes\n", g_writes); fails++; }
    printf("RESULT %s\n", fails ? "FAIL" : "OK");
    return fails != 0;
}
'''


def find_cc():
    for cc in ('cc', 'clang', 'gcc'):
        path = shutil.which(cc)
        if path:
            return path
    return None


class UeBudgetTest(unittest.TestCase):
    def test_budget_logic(self):
        cc = find_cc()
        if not cc:
            self.skipTest('no C compiler')
        block = extract_block()
        with tempfile.TemporaryDirectory() as d:
            src = os.path.join(d, 'ueb.c')
            exe = os.path.join(d, 'ueb')
            with open(src, 'w', encoding='utf-8') as f:
                f.write(HARNESS_HEAD + block + HARNESS_TAIL)
            subprocess.run([cc, '-std=gnu11', '-O1', '-Wall', '-Wextra', '-Werror', '-Wno-unused-function', '-o', exe, src], check=True)
            r = subprocess.run([exe], capture_output=True, text=True, timeout=60)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn('RESULT OK', r.stdout)
            self.assertIn('TAutoConsoleVariable<float> as t.MaxFPS', r.stdout)
            self.assertIn('has vtable', r.stdout)   # case 8's refusal line
            self.assertIn('"Minimum screen percentage (test)"', r.stdout)
            self.assertIn('main+0x84ece28: float 80 / 80', r.stdout)
            self.assertIn('main: cvar main+0x84ec100: int 3 / 3 "Defines the motion blur method (test)"', r.stdout)
            self.assertIn('main: console variable census: 6 float or int objects in main+0x84ec000..+0x8528000 (0 bytes unreadable', r.stdout)
            self.assertIn("main's data range unknown", r.stdout)


if __name__ == '__main__':
    unittest.main()
