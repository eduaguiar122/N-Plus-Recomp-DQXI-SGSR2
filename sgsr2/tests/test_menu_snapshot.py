"""Exercise the production status publisher and menu reader on two host threads."""
from pathlib import Path
import os
import subprocess
import tempfile
import unittest


class MenuSnapshot(unittest.TestCase):
    def test_concurrent_status(self):
        patch = (Path(__file__).resolve().parents[1] / 'patches/nplus-3.7.6-sgsr2.patch').read_text()
        body = patch.split('+// Only the replay reads', 1)[1].split('\n', 1)[1]
        body = body.split('+// DM_VK_SGSR2_IDENT=', 1)[0]
        code = '\n'.join(line[1:] for line in body.splitlines() if line.startswith('+'))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            (path/'test.c').write_text(HEAD + code + TAIL)
            exe = path/'snapshot'
            subprocess.run([os.environ.get('CC', 'cc'), '-std=c11', '-pthread', '-O1',
                            str(path/'test.c'), '-o', str(exe)], check=True)
            subprocess.run([exe], check=True, timeout=15)


HEAD = """
#include <pthread.h>
#include <stdint.h>
#include <stdatomic.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
enum { SG_REASONS = 2 };
static uint64_t g_tex_frame;
static struct {
    int failed, unconfigured, on, done;
    uint64_t done_present, skipped[SG_REASONS];
    uint32_t last_rw, last_rh, out_w, out_h;
} g_sg;
"""

TAIL = """
static _Atomic int start;
static void *reader(void *unused) {
    (void)unused;
    atomic_store(&start, 1);
    for (int i = 0; i < 20000; ++i) {
        char text[128];
        int state = vk_sgsr2_status(text, sizeof text);
        if (state == 0 && !strcmp(text, "Off")) continue;
        if (state != 1 || (strcmp(text, "Active 100x50 -> 200x100") &&
                           strcmp(text, "Active 200x100 -> 400x200"))) abort();
    }
    return NULL;
}
int main(void) {
    pthread_t t;
    if (pthread_create(&t, NULL, reader, NULL)) return 1;
    while (!atomic_load(&start)) {}
    g_sg.on = g_sg.done = 1;
    for (unsigned i = 0; i < 20000; ++i) {
        unsigned w = (i % 2 + 1) * 100;
        g_tex_frame = i; g_sg.done_present = i + 1;
        g_sg.last_rw = w; g_sg.last_rh = w / 2;
        g_sg.out_w = 2 * w; g_sg.out_h = w;
        sg_publish_status();
    }
    if (pthread_join(t, NULL)) return 1;
    char text[128];
    g_tex_frame += 4; g_sg.skipped[0] = 5; sg_publish_status();
    if (vk_sgsr2_status(text, sizeof text) != 2 || strcmp(text, "Waiting (5 frames by game)")) return 2;
    g_sg.failed = 1; sg_publish_status();
    if (vk_sgsr2_status(text, sizeof text) != -1) return 3;
    g_sg.failed = 0; g_sg.unconfigured = 1; sg_publish_status();
    if (vk_sgsr2_status(text, sizeof text) != -1 || strcmp(text, "No SGSR 2 profile for this game")) return 4;
    return 0;
}
"""
