"""The SGSR 2 menu language rule (graphics_android.c sg_lang_pt), compiled from the patch itself.

The function sits between "// SG_LANG_BEGIN" and "// SG_LANG_END" in the patch's graphics_android.c. This test takes those added
lines out of patches/nplus-3.7.6-sgsr2.patch, compiles them with the host C compiler (cc, clang or gcc; skipped when there is none)
and checks it against GameMenuTheme.portuguese() of N+ 3.7.6: the menu's own choice in nx2_menu_ui.xml first ("pt" or any other
non-"auto" value), else the locale (language pt, or country BR).
"""
import os
import shutil
import subprocess
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
PATCH = os.path.join(HERE, '..', 'patches', 'nplus-3.7.6-sgsr2.patch')

PREFS_PT = "<?xml version='1.0' encoding='utf-8' standalone='yes' ?>\n<map>\n    <string name=\"language\">pt</string>\n</map>\n"
PREFS_EN = PREFS_PT.replace('>pt<', '>en<')
PREFS_AUTO = PREFS_PT.replace('>pt<', '>auto<')
PREFS_OTHER = "<map>\n    <boolean name=\"seen\" value=\"true\" />\n</map>\n"

CASES = [
    # (prefs, locale, expected)
    (PREFS_PT, 'en-US', 1),
    (PREFS_EN, 'pt-BR', 0),
    (PREFS_AUTO, 'pt-BR', 1),
    (PREFS_AUTO, 'en-US', 0),
    (PREFS_OTHER, 'pt-PT', 1),
    (PREFS_OTHER, 'en-BR', 1),
    (PREFS_OTHER, 'en_BR', 1),
    (PREFS_OTHER, 'pt', 1),
    (PREFS_OTHER, 'PT-br', 1),
    (PREFS_OTHER, 'en-Latn-BR', 1),
    (PREFS_OTHER, 'es-419', 0),
    (PREFS_OTHER, 'brx-IN', 0),
    (PREFS_OTHER, 'en-BRA', 0),
    (PREFS_OTHER, 'ptx-US', 0),
    (PREFS_OTHER, '', 0),
    (None, 'pt-BR', 1),
    (None, None, 0),
    ('<string name="language"', 'pt-BR', 1),     # no value: the locale decides
    ('<string name="language"></string>', 'pt-BR', 0),   # an empty choice is not "auto" (Java: "pt".equals(""))
]


def extract_function():
    out, inside = [], False
    with open(PATCH, encoding='utf-8') as f:
        for line in f:
            if not line.startswith('+'):
                if inside:
                    raise AssertionError('SG_LANG block interrupted in the patch')
                continue
            body = line[1:]
            if '// SG_LANG_BEGIN' in body:
                inside = True
                continue
            if '// SG_LANG_END' in body:
                return ''.join(out)
            if inside:
                out.append(body)
    raise AssertionError('SG_LANG_BEGIN/END not found in the patch')


def c_string(value):
    if value is None:
        return 'NULL'
    return '"' + value.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n') + '"'


class MenuLanguage(unittest.TestCase):
    def test_rule_matches_java(self):
        cc = next((c for c in ('cc', 'clang', 'gcc') if shutil.which(c)), None)
        if not cc:
            self.skipTest('no C compiler')
        func = extract_function()
        rows = ',\n'.join(f'    {{{c_string(p)}, {c_string(l)}, {e}}}' for p, l, e in CASES)
        src = ('#include <stdio.h>\n#include <string.h>\n' + func +
               'static const struct { const char *prefs, *locale; int want; } cases[] = {\n' + rows + '\n};\n'
               'int main(void) {\n    int bad = 0;\n'
               '    for (size_t i = 0; i < sizeof cases / sizeof cases[0]; i++) {\n'
               '        int got = sg_lang_pt(cases[i].prefs, cases[i].locale);\n'
               '        if (got != cases[i].want) { printf("case %zu: got %d want %d\\n", i, got, cases[i].want); bad++; }\n'
               '    }\n    return bad != 0;\n}\n')
        with tempfile.TemporaryDirectory() as tmp:
            c_path, exe = os.path.join(tmp, 't.c'), os.path.join(tmp, 't')
            with open(c_path, 'w', encoding='utf-8') as f:
                f.write(src)
            build = subprocess.run([cc, '-std=c11', '-Wall', '-Wextra', '-Werror', '-o', exe, c_path], capture_output=True, text=True)
            self.assertEqual(build.returncode, 0, build.stderr)
            run = subprocess.run([exe], capture_output=True, text=True)
            self.assertEqual(run.returncode, 0, run.stdout)


if __name__ == '__main__':
    unittest.main()
