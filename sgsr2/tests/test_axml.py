#!/usr/bin/env python3
"""Tests for sgsr2/device/axml_edit.py (strict binary-manifest reader and the android:debuggable editor).

The manifests come from tests/axml_fixtures.py, a second AXML writer written from the format itself, so the reader is not only
checked against N+'s mkapk.py. When the Android SDK's aapt2 is found (ANDROID_BUILD_TOOLS, ANDROID_HOME, ANDROID_SDK_ROOT or PATH),
every edited manifest is also read back by it, an independent implementation; those checks are skipped otherwise.
Run: python3 -m unittest discover -s sgsr2/tests -p 'test_axml.py'"""
import importlib.util
import random
import struct
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

TESTS = Path(__file__).resolve().parent
sys.path.insert(0, str(TESTS))
import axml_fixtures as fx  # noqa: E402

spec = importlib.util.spec_from_file_location('axml_edit', TESTS.parent / 'device' / 'axml_edit.py')
ax = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ax)
AAPT2 = fx.build_tool('aapt2')
DBG = 0x0101000f


def m(debuggable=None, utf8=False, extra=(), order='aapt', map_extra=(), comments=False, **kw):
    return fx.manifest(fx.tree(fx.app_attrs(debuggable, extra), **kw), utf8=utf8, order=order, map_extra=map_extra, comments=comments)


def app_attr_ids(raw):
    doc = ax.Axml(raw)
    return [doc.resid(a[1]) for a in doc.application().attrs]


def diff_positions(a, b):
    return [i for i, (x, y) in enumerate(zip(a, b)) if x != y]


def patch_u32(raw, off, value):
    out = bytearray(raw)
    struct.pack_into('<I', out, off, value)
    return bytes(out)


class Aapt2Mixin:
    """Read a manifest back with the official aapt2 (independent of the code under test)."""
    def aapt2(self, raw, extra_entries=()):
        if not AAPT2:
            return None
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'm.apk'
            with zipfile.ZipFile(p, 'w') as z:
                z.writestr('AndroidManifest.xml', raw)
                for n, b in extra_entries:
                    z.writestr(n, b)
            return fx.aapt2_xmltree(p), fx.aapt2_badging(p)

    def application_block(self, xmltree):
        lines = xmltree.splitlines()
        start = next(i for i, ln in enumerate(lines) if ln.strip().startswith('E: application '))
        indent = len(lines[start]) - len(lines[start].lstrip())
        out = []
        for ln in lines[start + 1:]:
            if ln.strip().startswith('A: ') and len(ln) - len(ln.lstrip()) == indent + 2:
                out.append(ln.strip())
            elif ln.strip().startswith('E: '):
                break
        return out


class Reading(unittest.TestCase):
    def test_case1_2_3_states_utf16_and_utf8(self):
        for utf8 in (False, True):
            self.assertIs(ax.debuggable(m(False, utf8)), False)
            self.assertIs(ax.debuggable(m(True, utf8)), True)
            self.assertIsNone(ax.debuggable(m(None, utf8)))

    def test_summary(self):
        s = ax.summary(m(False))
        self.assertEqual((s['package'], s['version_code'], s['version_name'], s['title_id']), (fx.PKG, 262145, '1.0.4', fx.TITLE))
        self.assertEqual(s['permissions'], ['android.permission.VIBRATE', 'android.permission.INTERNET'])
        self.assertIn(('provider', 'org.nx2a.GameBaseProvider'), s['components'])
        self.assertIn('org.nx2a.pack_version_code', s['meta_data'])

    def test_case4_identified_by_resource_id_not_by_name(self):
        # a plain (no namespace, no resource ID) attribute called "debuggable" on <application> is refused, never taken as the real one
        raw = m(None, extra=[(False, 'debuggable', True)])
        with self.assertRaises(ax.AxmlError):
            ax.debuggable(raw)
        with self.assertRaises(ax.AxmlError):
            ax.set_debuggable(raw, True)
        # the string "debuggable" elsewhere (a meta-data value) is just data
        self.assertIsNone(ax.debuggable(m(None, note='debuggable')))

    def test_case4_wrong_namespace_refused(self):
        raw = m(False)
        doc = ax.Axml(raw)
        app = doc.application()
        i = next(i for i, a in enumerate(app.attrs) if doc.resid(a[1]) == DBG)
        prefix_idx = doc.pool.strings.index('android')   # the prefix string, not the namespace URI
        bad = patch_u32(raw, app.off + 16 + app.attr_start + i * app.attr_size, prefix_idx)
        with self.assertRaises(ax.AxmlError):
            ax.debuggable(bad)
        with self.assertRaises(ax.AxmlError):
            ax.set_debuggable(bad, True)

    def test_non_boolean_debuggable_refused(self):
        raw = fx.manifest(fx.tree(fx.app_attrs(None, [(True, 'debuggable', 1)])))
        with self.assertRaises(ax.AxmlError):
            ax.debuggable(raw)
        with self.assertRaises(ax.AxmlError):
            ax.set_debuggable(raw, True)

    def test_repeated_debuggable_refused(self):
        raw = fx.manifest(fx.tree(fx.app_attrs(False, [(True, 'debuggable', True)])))
        with self.assertRaises(ax.AxmlError):
            ax.debuggable(raw)


class Editing(Aapt2Mixin, unittest.TestCase):
    def assert_only_debuggable_changed(self, old, new, value):
        a, b = ax.Axml(old), ax.Axml(new)
        self.assertIs(ax.debuggable(new), value)
        sa, sb = ax.summary(old), ax.summary(new)
        sa.pop('debuggable')
        sb.pop('debuggable')
        self.assertEqual(sa, sb)
        ids = app_attr_ids(new)
        mapped = [r for r in ids if r]
        self.assertEqual(mapped, sorted(mapped), 'attributes must stay in resource-ID order')
        self.assertEqual(ids[:len(mapped)], mapped)
        self.assertEqual(len(a.events()), len(b.events()))
        ax.check_changes(old, new, debuggable_to=value)   # the module's own strict comparison agrees

    def assert_aapt2_debuggable(self, raw, value):
        r = self.aapt2(raw)
        if r is None:
            return
        tree, badging = r
        attrs = self.application_block(tree)
        dbg = [a for a in attrs if ':debuggable(0x0101000f)=' in a]
        if value is None:
            self.assertEqual(dbg, [])
        else:
            self.assertEqual(dbg, ['A: http://schemas.android.com/apk/res/android:debuggable(0x0101000f)=%s' % ('true' if value else 'false')])
        self.assertEqual('application-debuggable' in badging.splitlines(), value is True)
        self.assertIn("package: name='%s' versionCode='262145' versionName='1.0.4'" % fx.PKG, badging)

    def test_case1_false_to_true_is_a_four_byte_change(self):
        for utf8 in (False, True):
            old = m(False, utf8)
            new = ax.set_debuggable(old, True)
            self.assertEqual(len(new), len(old))
            d = diff_positions(old, new)
            self.assertEqual(len(d), 4)
            self.assertEqual(d, list(range(d[0], d[0] + 4)))
            self.assert_only_debuggable_changed(old, new, True)
            self.assert_aapt2_debuggable(old, False)
            self.assert_aapt2_debuggable(new, True)

    def test_case2_true_stays_true_and_can_go_back(self):
        old = m(True)
        self.assertEqual(ax.set_debuggable(old, True), old)
        off = ax.set_debuggable(old, False)
        self.assert_only_debuggable_changed(old, off, False)
        self.assertEqual(ax.set_debuggable(off, True), old)

    def test_case3_absent_is_inserted(self):
        for utf8 in (False, True):
            old = m(None, utf8)
            new = ax.set_debuggable(old, True)
            self.assert_only_debuggable_changed(old, new, True)
            a, b = ax.Axml(old), ax.Axml(new)
            self.assertEqual(len(b.pool.strings), len(a.pool.strings) + 1)
            self.assertEqual(b.resmap, a.resmap + [DBG])
            self.assertEqual(b.pool.strings[len(a.resmap)], 'debuggable')
            self.assertFalse(b.pool.flags & ax.SORTED_FLAG)
            self.assert_aapt2_debuggable(old, None)
            self.assert_aapt2_debuggable(new, True)
            # inserting false is also exact (not used by the tool, but the editor must not guess)
            self.assert_only_debuggable_changed(old, ax.set_debuggable(old, False), False)

    def test_case3_reuses_an_existing_mapped_string(self):
        old = m(None, map_extra=['debuggable'])
        a = ax.Axml(old)
        self.assertIn(DBG, a.resmap)
        new = ax.set_debuggable(old, True)
        b = ax.Axml(new)
        self.assertEqual(b.pool.strings, a.pool.strings)
        self.assertEqual(b.resmap, a.resmap)
        self.assert_only_debuggable_changed(old, new, True)
        self.assert_aapt2_debuggable(new, True)

    def test_case3_unmapped_debuggable_string_elsewhere(self):
        old = m(None, note='debuggable')
        new = ax.set_debuggable(old, True)
        self.assert_only_debuggable_changed(old, new, True)
        b = ax.Axml(new)
        self.assertEqual(b.pool.strings.count('debuggable'), 2)   # the mapped name and the untouched meta-data value
        self.assert_aapt2_debuggable(new, True)

    def test_case4_inserted_attribute_has_android_namespace_and_resid(self):
        new = ax.set_debuggable(m(None), True)
        doc = ax.Axml(new)
        a = doc.attr(doc.application(), 'debuggable')
        self.assertEqual(doc.s(a[0]), ax.ANDROID_NS)
        self.assertEqual(doc.resid(a[1]), DBG)
        self.assertEqual(doc.s(a[1]), 'debuggable')
        self.assertEqual((a[2], a[3], a[4]), (ax.NO_INDEX, ax.TYPE_INT_BOOLEAN, 0xffffffff))

    def test_case5_extra_attributes_on_application(self):
        extra = [(True, 'theme', ('ref', 0x01030010)), (True, 'allowBackup', False), (True, 'usesCleartextTraffic', True),
                 (False, 'style', 'plain style'), (False, 'tools-note', 'kept')]
        for dbg in (None, False):
            old = m(dbg, extra=extra)
            new = ax.set_debuggable(old, True)
            self.assert_only_debuggable_changed(old, new, True)
            doc = ax.Axml(new)
            app = doc.application()
            self.assertEqual([doc.s(a[1]) for a in app.attrs][-2:], ['style', 'tools-note'])
            sty = app.f[4]
            self.assertEqual(doc.s(app.attrs[sty - 1][1]), 'style')   # the style index follows its attribute
            self.assert_aapt2_debuggable(new, True)

    def test_case6_attribute_orders(self):
        # debuggable goes first, last, or between, following the resource IDs
        only_after = [(True, 'isGame', True), (True, 'extractNativeLibs', True)]
        only_before = [(True, 'label', 'L'), (True, 'icon', ('ref', 0x7f010000))]
        for attrs, pos in ((only_after, 0), (only_before, 2), (only_before + only_after, 2), ([], 0)):
            old = fx.manifest(fx.tree(attrs))
            new = ax.set_debuggable(old, True)
            self.assertEqual(app_attr_ids(new).index(DBG), pos)
            self.assert_only_debuggable_changed(old, new, True)
            self.assert_aapt2_debuggable(new, True)
        # an <application> whose attributes are not in resource-ID order: inserting would be a guess, so it is refused;
        # changing the value of an attribute that is there is still exact
        unsorted = list(reversed(fx.app_attrs(None)))
        old = fx.manifest(fx.tree(unsorted), order='as-given')
        with self.assertRaises(ax.AxmlError):
            ax.set_debuggable(old, True)
        old = fx.manifest(fx.tree(list(reversed(fx.app_attrs(False)))), order='as-given')
        new = ax.set_debuggable(old, True)
        self.assertEqual(len(diff_positions(old, new)), 4)

    def test_case6_other_element_order(self):
        root = fx.tree(fx.app_attrs(None))
        tag, attrs, kids = root
        root = (tag, attrs, [kids[3], kids[0], kids[2], kids[1]])   # <application> before uses-sdk/permissions
        old = fx.manifest(root)
        new = ax.set_debuggable(old, True)
        self.assert_only_debuggable_changed(old, new, True)
        self.assert_aapt2_debuggable(new, True)

    def test_comments_and_long_strings_are_kept(self):
        for utf8 in (False, True):
            old = m(None, utf8, comments=True, title=fx.TITLE, note='x' * 300 + 'ç' * 40)
            new = ax.set_debuggable(old, True)
            self.assert_only_debuggable_changed(old, new, True)
            self.assertEqual(ax.Axml(new).events()[2][2], ax.Axml(old).events()[2][2])   # a comment string
            self.assert_aapt2_debuggable(new, True)

    def test_no_android_namespace_declaration_refused_for_insert(self):
        raw = m(None)
        doc = ax.Axml(raw)
        prefix_idx = doc.pool.strings.index('android')
        for n in doc.nodes:
            if n.type in (ax.RES_XML_START_NS, ax.RES_XML_END_NS):
                raw = patch_u32(raw, n.off + 20, prefix_idx)   # namespace URI -> some other string
        ax.Axml(raw)
        with self.assertRaises(ax.AxmlError):
            ax.set_debuggable(raw, True)

    def test_nonstandard_attribute_layout_refused_for_insert(self):
        raw = m(None)
        doc = ax.Axml(raw)
        el = doc.elements('uses-sdk')[0]
        bad = bytearray(raw)
        struct.pack_into('<H', bad, el.off + 16 + 10, 24)   # attributeSize 24 instead of 20 (does not fit: refused at parse)
        with self.assertRaises(ax.AxmlError):
            ax.set_debuggable(bytes(bad), True)


class Corrupt(unittest.TestCase):
    """Case 7: invalid or truncated manifests are refused with AxmlError (never another exception, never a silent result)."""

    def corruptions(self):
        good = m(None)
        doc = ax.Axml(good)
        app = doc.application()
        end_el = next(n for n in doc.nodes if n.type == ax.RES_XML_END_EL)
        pool_off = doc.pool_span[0]
        yield 'empty', b''
        yield 'truncated by 4', good[:-4]
        yield 'truncated header', good[:6]
        yield 'trailing data', good + b'\0' * 4
        yield 'not AXML', patch_u32(good, 0, 0x00080002)
        yield 'size field', patch_u32(good, 4, len(good) + 4)
        yield 'string offset out of range', patch_u32(good, pool_off + 28, 0xfffff)
        yield 'string count past the chunk', patch_u32(good, pool_off + 8, 0xfffff)
        yield 'attribute name index out of range', patch_u32(good, app.off + 16 + app.attr_start + 4, 9999)
        yield 'unbalanced element', patch_u32(good, end_el.off + 20, doc.pool.strings.index('activity'))
        bad = bytearray(good)
        struct.pack_into('<H', bad, app.off + 16 + app.attr_start + 12, 7)
        yield 'typed value size', bytes(bad)
        bad = bytearray(good)
        struct.pack_into('<H', bad, end_el.off, 0x0177)
        yield 'unknown chunk type', bytes(bad)
        bad = bytearray(good)
        struct.pack_into('<H', bad, app.off + 16 + 12, 50)
        yield 'attribute count past the element', bytes(bad)
        two = fx.tree(fx.app_attrs(None))
        yield 'two applications', fx.manifest((two[0], two[1], two[2] + [two[2][3]]))
        yield 'root not manifest', fx.manifest(('application', [], []))
        yield 'no string pool', struct.pack('<HHI', 3, 8, 8)
        utf8 = m(None, utf8=True)
        d8 = ax.Axml(utf8)
        so = d8.pool_span[0] + struct.unpack_from('<I', utf8, d8.pool_span[0] + 20)[0]
        bad = bytearray(utf8)
        bad[so + d8.pool.offsets[0] + 2] = 0xff   # invalid UTF-8 byte
        yield 'invalid utf-8', bytes(bad)

    def test_case7_known_corruptions(self):
        for name, raw in self.corruptions():
            with self.subTest(name):
                for fn in (ax.summary, ax.debuggable, lambda r: ax.set_debuggable(r, True)):
                    with self.assertRaises(ax.AxmlError):
                        fn(raw)

    def test_case7_fuzz_single_byte_flips(self):
        """Every byte of two manifests flipped in turn: the editor either refuses (AxmlError) or returns a manifest that its own
        strict re-read accepts with debuggable=true and nothing else changed versus the corrupted input."""
        for raw in (m(None), m(False, utf8=True)):
            rng = random.Random(1209)
            for pos in range(len(raw)):
                bad = bytearray(raw)
                bad[pos] ^= 1 << rng.randrange(8)
                bad = bytes(bad)
                try:
                    out = ax.set_debuggable(bad, True)
                except ax.AxmlError:
                    continue
                self.assertIs(ax.debuggable(out), True)
                ax.check_changes(bad, out, debuggable_to=True)


class CheckChanges(unittest.TestCase):
    """Case 8: anything but versionCode (and N+'s pack_version_code) and, when asked, android:debuggable is a refusal."""

    def test_version_code_only(self):
        old, new = m(False), m(False, version_code=262146)
        s = ax.check_changes(old, new, version_code=262146)
        self.assertEqual(s['version_code'], 262146)
        with self.assertRaises(ax.AxmlError):
            ax.check_changes(old, new, version_code=262147)

    def test_debuggable_needs_the_flag(self):
        old, new = m(False), m(True, version_code=262146)
        with self.assertRaises(ax.AxmlError):
            ax.check_changes(old, new, version_code=262146)
        ax.check_changes(old, new, version_code=262146, debuggable_to=True)
        with self.assertRaises(ax.AxmlError):
            ax.check_changes(old, m(False, version_code=262146), version_code=262146, debuggable_to=True)

    def test_unexpected_changes(self):
        old = m(False)
        changed = {
            'package': m(False, package=fx.PKG + '.x'),
            'title id': m(False, title='0100000000010000'),
            'version name': m(False, version_name='1.0.5'),
            'permission added': m(False, perms=('android.permission.VIBRATE', 'android.permission.INTERNET', 'android.permission.CAMERA')),
            'permission renamed': m(False, perms=('android.permission.VIBRATE', 'android.permission.RECORD_AUDIO')),
            'label': fx.manifest(fx.tree([(True, 'label', 'Other')] + fx.app_attrs(False)[1:])),
            'extra application attribute': m(False, extra=[(True, 'allowBackup', True)]),
            'meta-data added': m(False, note='x'),
        }
        root = fx.tree(fx.app_attrs(False))
        comp = root[2][3][2][2]   # the service
        renamed = (comp[0], [(True, 'name', 'org.nx2a.Other')] + comp[1][1:], comp[2])
        app = root[2][3]
        changed['component renamed'] = fx.manifest((root[0], root[1], root[2][:3] + [(app[0], app[1], app[2][:2] + [renamed] + app[2][3:])]))
        exported = (comp[0], [comp[1][0], (True, 'exported', True)], comp[2])
        changed['exported flipped'] = fx.manifest((root[0], root[1], root[2][:3] + [(app[0], app[1], app[2][:2] + [exported] + app[2][3:])]))
        for name, new in changed.items():
            for dbg in (None, True):
                with self.subTest(name, debuggable_to=dbg):
                    if dbg:
                        new = ax.set_debuggable(new, True)
                    with self.assertRaises(ax.AxmlError):
                        ax.check_changes(old, new, debuggable_to=dbg)


if __name__ == '__main__':
    unittest.main()
