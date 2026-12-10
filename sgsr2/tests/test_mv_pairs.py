"""Compile the replay's actual matching function against synthetic draw keys."""
from pathlib import Path
import subprocess
import tempfile
import unittest


class DrawPairs(unittest.TestCase):
    def test_only_unique_in_both_frames(self):
        patch = (Path(__file__).resolve().parents[1] / 'patches/nplus-3.7.6-sgsr2.patch').read_text()
        start = patch.index('+static int mv_order(')
        end = patch.index('+static void sg_mv_summary(', start)
        source = '\n'.join(line[1:] for line in patch[start:end].splitlines())
        fixture = """
int main(void) {
    uint64_t a[] = {4, 4, 3, 6, 5, 2}, b[] = {2, 6, 4, 3, 3, 9};
    return mv_pairs(a, 6, b, 6) != 2 || mv_pairs(a, 6, b, 0) != 0;
}
"""
        with tempfile.TemporaryDirectory() as temp:
            exe = str(Path(temp) / 'pairs')
            subprocess.run(['cc', '-std=c11', '-Wall', '-Werror', '-x', 'c', '-', '-o', exe],
                           input='#include <stdint.h>\n#include <stdlib.h>\n' + source + fixture,
                           text=True, check=True)
            subprocess.run([exe], check=True)
