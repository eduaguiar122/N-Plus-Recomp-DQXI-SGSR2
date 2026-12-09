#!/usr/bin/env python3
"""Strict reader and minimal editor of Android binary XML manifests (AXML), with the Python standard library only.

Used by dqxi_sgsr2_apk.py to read and set android:debuggable on <application> without rebuilding classes.dex or anything else.

Format (frameworks/base/libs/androidfw/include/androidfw/ResourceTypes.h): a RES_XML_TYPE chunk holding one string pool, an optional
resource map (one attribute resource ID per string index, for the first N strings) and the XML node chunks. An android: attribute is
identified by the resource ID of its name (android:debuggable = 0x0101000f), never by the name text alone: that is what Android does.

Editing rules (fail-closed):
  - every chunk, offset, size, string and index is checked; anything unknown, truncated or non-canonical raises AxmlError;
  - an existing android:debuggable boolean only gets its value changed (4 bytes);
  - a missing one is inserted on <application>, in the resource-ID order that aapt/aapt2 write and Android's attribute lookup
    (libandroidfw AttributeFinder) relies on. When the string pool has no string mapped to 0x0101000f, the string "debuggable" is
    inserted right after the resource-mapped strings, the resource map gets 0x0101000f, and every later string index in the nodes is
    moved by one;
  - after an edit the result is parsed again and compared with the original, event by event: only the debuggable attribute may differ.
"""
import struct

RES_STRING_POOL = 0x0001
RES_XML = 0x0003
RES_XML_START_NS = 0x0100
RES_XML_END_NS = 0x0101
RES_XML_START_EL = 0x0102
RES_XML_END_EL = 0x0103
RES_XML_CDATA = 0x0104
RES_XML_RESMAP = 0x0180
NO_INDEX = 0xffffffff
ANDROID_NS = 'http://schemas.android.com/apk/res/android'
ATTR = {'debuggable': 0x0101000f, 'name': 0x01010003, 'value': 0x01010024, 'label': 0x01010001,
        'versionCode': 0x0101021b, 'versionName': 0x0101021c, 'authorities': 0x01010018}
TYPE_REFERENCE, TYPE_STRING, TYPE_INT_DEC, TYPE_INT_HEX, TYPE_INT_BOOLEAN = 0x01, 0x03, 0x10, 0x11, 0x12
UTF8_FLAG, SORTED_FLAG = 0x100, 0x1
COMPONENTS = ('activity', 'activity-alias', 'service', 'receiver', 'provider')


class AxmlError(ValueError):
    pass


def _need(cond, msg):
    if not cond:
        raise AxmlError(msg)


# ---------------- string pool ----------------
def _str_extent(blob, off, utf8):
    """(text, end offset) of the string starting at blob[off]; checks lengths and the terminator."""
    def take(n):
        _need(off + n <= len(blob), 'string pool: string past the end')
    if utf8:
        p = off
        for _ in range(2):   # character count, then byte count; each 1 or 2 bytes
            take(p - off + 1)
            b0 = blob[p]
            if b0 & 0x80:
                take(p - off + 2)
                n = ((b0 & 0x7f) << 8) | blob[p + 1]
                p += 2
            else:
                n = b0
                p += 1
        nbytes = n
        _need(p + nbytes + 1 <= len(blob), 'string pool: UTF-8 string past the end')
        _need(blob[p + nbytes] == 0, 'string pool: UTF-8 string without its terminator')
        try:
            text = blob[p:p + nbytes].decode('utf-8')
        except UnicodeDecodeError:
            raise AxmlError('string pool: invalid UTF-8')
        return text, p + nbytes + 1
    _need(off + 2 <= len(blob), 'string pool: string past the end')
    n = struct.unpack_from('<H', blob, off)[0]
    p = off + 2
    if n & 0x8000:
        _need(p + 2 <= len(blob), 'string pool: string past the end')
        n = ((n & 0x7fff) << 16) | struct.unpack_from('<H', blob, p)[0]
        p += 2
    _need(p + 2 * n + 2 <= len(blob), 'string pool: UTF-16 string past the end')
    _need(blob[p + 2 * n:p + 2 * n + 2] == b'\0\0', 'string pool: UTF-16 string without its terminator')
    try:
        text = blob[p:p + 2 * n].decode('utf-16-le')
    except UnicodeDecodeError:
        raise AxmlError('string pool: invalid UTF-16')
    return text, p + 2 * n + 2


def _encode_str(text, utf8):
    if utf8:
        b = text.encode('utf-8')
        _need(len(text) < 0x80 and len(b) < 0x80, 'string too long to insert')
        return bytes([len(text), len(b)]) + b + b'\0'
    u = text.encode('utf-16-le')
    _need(len(u) // 2 < 0x8000, 'string too long to insert')
    return struct.pack('<H', len(u) // 2) + u + b'\0\0'


class _Pool:
    def __init__(self, raw, off):
        ctype, hsize, size = struct.unpack_from('<HHI', raw, off)
        _need(ctype == RES_STRING_POOL and hsize == 28 and size >= 28, 'string pool: bad header')
        count, styles, flags, s_start, st_start = struct.unpack_from('<IIIII', raw, off + 8)
        _need(count < 0x100000 and styles <= count, 'string pool: bad counts')
        _need(28 + 4 * (count + styles) <= s_start <= size if count else True, 'string pool: offsets overlap the strings')
        _need(styles == 0 or s_start < st_start <= size, 'string pool: bad style area')
        self.flags, self.utf8, self.styles = flags, bool(flags & UTF8_FLAG), styles
        self.offsets = list(struct.unpack_from(f'<{count}I', raw, off + 28))
        end = st_start if styles else size
        self.blob = bytes(raw[off + s_start:off + end]) if count else b''
        self.strings = []
        for o in self.offsets:
            _need(o < len(self.blob), 'string pool: string offset out of range')
            self.strings.append(_str_extent(self.blob, o, self.utf8)[0])
        self.raw = bytes(raw[off:off + size])

    def insert(self, index, text):
        """A new pool chunk with `text` at `index` (the original string bytes are kept as they are, the new one appended)."""
        _need(self.styles == 0, 'string pool with styles: insertion not supported')
        _need(0 <= index <= len(self.offsets), 'string pool: bad insertion index')
        blob = bytearray(self.blob)
        new_off = len(blob)
        blob += _encode_str(text, self.utf8)
        blob += b'\0' * (-len(blob) % 4)
        offs = self.offsets[:index] + [new_off] + self.offsets[index:]
        count = len(offs)
        s_start = 28 + 4 * count
        body = struct.pack('<IIIII', count, 0, self.flags & ~SORTED_FLAG, s_start, 0) + struct.pack(f'<{count}I', *offs) + bytes(blob)
        return struct.pack('<HHI', RES_STRING_POOL, 28, 8 + len(body)) + body


# ---------------- document ----------------
class Node:
    __slots__ = ('type', 'off', 'size', 'line', 'comment', 'f', 'attrs', 'attr_start', 'attr_size', 'depth')


class Axml:
    """Parsed manifest: .pool (strings), .resmap (attribute IDs), .nodes (in file order)."""

    def __init__(self, raw):
        raw = bytes(raw)
        _need(len(raw) >= 8, 'manifest: too short')
        ctype, hsize, size = struct.unpack_from('<HHI', raw, 0)
        _need(ctype == RES_XML and hsize == 8, 'manifest: not a binary XML document')
        _need(size == len(raw), 'manifest: truncated or with trailing data (size %d, file %d)' % (size, len(raw)))
        self.raw = raw
        pos = 8
        self.pool = None
        self.resmap = []
        self.pool_span = self.resmap_span = None
        self.nodes = []
        stack, ns_stack, roots = [], [], 0
        while pos < size:
            _need(pos + 8 <= size, 'manifest: truncated chunk header')
            ctype, hsize, csize = struct.unpack_from('<HHI', raw, pos)
            _need(hsize >= 8 and csize >= hsize and pos + csize <= size and csize % 4 == 0, 'manifest: bad chunk at %d' % pos)
            if ctype == RES_STRING_POOL:
                _need(self.pool is None and not self.nodes, 'manifest: unexpected string pool')
                self.pool = _Pool(raw, pos)
                self.pool_span = (pos, pos + csize)
            elif ctype == RES_XML_RESMAP:
                _need(self.pool is not None and not self.resmap and not self.nodes and hsize == 8, 'manifest: unexpected resource map')
                self.resmap = list(struct.unpack_from(f'<{(csize - 8) // 4}I', raw, pos + 8))
                _need(len(self.resmap) <= len(self.pool.strings), 'manifest: resource map longer than the string pool')
                self.resmap_span = (pos, pos + csize)
            elif RES_XML_START_NS <= ctype <= RES_XML_CDATA:
                _need(self.pool is not None, 'manifest: XML node before the string pool')
                _need(hsize == 16, 'manifest: XML node with an unexpected header size')
                n = Node()
                n.type, n.off, n.size = ctype, pos, csize
                n.line, n.comment = struct.unpack_from('<II', raw, pos + 8)
                n.attrs = []
                ext = pos + 16
                if ctype in (RES_XML_START_NS, RES_XML_END_NS):
                    _need(csize == 24, 'manifest: bad namespace node')
                    n.f = list(struct.unpack_from('<II', raw, ext))   # prefix, uri
                    if ctype == RES_XML_START_NS:
                        ns_stack.append(n.f[1])
                    else:
                        _need(ns_stack and ns_stack[-1] == n.f[1], 'manifest: unbalanced namespaces')
                        ns_stack.pop()
                elif ctype == RES_XML_START_EL:
                    _need(csize >= 36, 'manifest: bad element node')
                    ns, name, a_start, a_size, a_count, id_i, cls_i, sty_i = struct.unpack_from('<IIHHHHHH', raw, ext)
                    _need(a_start >= 20 and a_size >= 20, 'manifest: bad attribute layout')
                    _need(16 + a_start + a_count * a_size <= csize, 'manifest: attributes past the element')
                    _need(max(id_i, cls_i, sty_i) <= a_count, 'manifest: bad id/class/style index')
                    n.f = [ns, name, id_i, cls_i, sty_i]
                    n.attr_start, n.attr_size = a_start, a_size
                    for i in range(a_count):
                        ap = ext + a_start + i * a_size
                        a_ns, a_name, a_raw, v_size, v_res0, v_type, v_data = struct.unpack_from('<IIIHBBI', raw, ap)
                        _need(v_size == 8 and v_res0 == 0, 'manifest: bad typed value')
                        n.attrs.append([a_ns, a_name, a_raw, v_type, v_data])
                    n.depth = len(stack)
                    if not stack:
                        roots += 1
                    stack.append(name)
                elif ctype == RES_XML_END_EL:
                    _need(csize == 24, 'manifest: bad end element node')
                    n.f = list(struct.unpack_from('<II', raw, ext))
                    _need(stack and stack[-1] == n.f[1], 'manifest: unbalanced elements')
                    stack.pop()
                else:
                    _need(csize == 28, 'manifest: bad text node')
                    d, v_size, v_res0, v_type, v_data = struct.unpack_from('<IHBBI', raw, ext)
                    _need(v_size == 8 and v_res0 == 0, 'manifest: bad typed value')
                    n.f = [d, v_type, v_data]
                self.nodes.append(n)
            else:
                raise AxmlError('manifest: unknown chunk type %#x' % ctype)
            pos += csize
        _need(self.pool is not None, 'manifest: no string pool')
        _need(not stack and not ns_stack and roots == 1, 'manifest: unbalanced or multiple root elements')
        for n in self.nodes:
            for idx in self._string_refs(n):
                _need(idx == NO_INDEX or idx < len(self.pool.strings), 'manifest: string index out of range')
        root = next(n for n in self.nodes if n.type == RES_XML_START_EL)
        _need(self.s(root.f[1]) == 'manifest' and root.f[0] == NO_INDEX, 'manifest: the root element is not <manifest>')

    # string helpers
    def s(self, idx):
        return None if idx == NO_INDEX else self.pool.strings[idx]

    def resid(self, name_idx):
        return self.resmap[name_idx] if name_idx < len(self.resmap) else 0

    @staticmethod
    def _string_refs(n):
        refs = [n.comment]
        if n.type in (RES_XML_START_NS, RES_XML_END_NS, RES_XML_END_EL):
            refs += n.f
        elif n.type == RES_XML_START_EL:
            refs += n.f[:2]
            for a in n.attrs:
                refs += [a[0], a[1], a[2]] + ([a[4]] if a[3] == TYPE_STRING else [])
        else:
            refs += [n.f[0]] + ([n.f[2]] if n.f[1] == TYPE_STRING else [])
        return refs

    def elements(self, name, depth=None):
        return [n for n in self.nodes if n.type == RES_XML_START_EL and self.s(n.f[1]) == name and n.f[0] == NO_INDEX
                and (depth is None or n.depth == depth)]

    def application(self):
        apps = self.elements('application')
        _need(len(apps) == 1 and apps[0].depth == 1, 'manifest: expected exactly one <application> under <manifest>')
        return apps[0]

    def attr(self, el, attr_name):
        """The android: attribute (by resource ID) of element el, or None; refuses look-alikes."""
        want = ATTR[attr_name]
        hits = [a for a in el.attrs if self.resid(a[1]) == want]
        fakes = [a for a in el.attrs if self.s(a[1]) == attr_name and self.resid(a[1]) != want]
        _need(not fakes, 'manifest: attribute "%s" without its android resource ID' % attr_name)
        _need(len(hits) <= 1, 'manifest: attribute "%s" repeated' % attr_name)
        if hits:
            _need(self.s(hits[0][0]) == ANDROID_NS, 'manifest: attribute "%s" outside the android namespace' % attr_name)
            return hits[0]
        return None

    def value(self, a):
        """A Python value of a typed attribute value (strings resolved)."""
        if a is None:
            return None
        if a[3] == TYPE_STRING:
            return self.s(a[4])
        if a[3] == TYPE_INT_BOOLEAN:
            return a[4] != 0
        return (a[3], a[4])

    def events(self):
        """The document as comparable events, string indices resolved (what a re-encoding must keep)."""
        out = []
        for n in self.nodes:
            if n.type in (RES_XML_START_NS, RES_XML_END_NS):
                out.append((n.type, n.line, self.s(n.comment), self.s(n.f[0]), self.s(n.f[1])))
            elif n.type == RES_XML_START_EL:
                attrs = tuple((self.s(a[0]), self.s(a[1]), self.resid(a[1]), self.s(a[2]), a[3], self.s(a[4]) if a[3] == TYPE_STRING else a[4])
                              for a in n.attrs)
                special = tuple(attrs[i - 1][1:3] if i else None for i in n.f[2:5])
                out.append((n.type, n.line, self.s(n.comment), self.s(n.f[0]), self.s(n.f[1]), attrs, special))
            elif n.type == RES_XML_END_EL:
                out.append((n.type, n.line, self.s(n.comment), self.s(n.f[0]), self.s(n.f[1])))
            else:
                out.append((n.type, n.line, self.s(n.comment), self.s(n.f[0]), n.f[1], self.s(n.f[2]) if n.f[1] == TYPE_STRING else n.f[2]))
        return out


# ---------------- reading ----------------
def debuggable(raw):
    """None when <application> has no android:debuggable, else its boolean value."""
    doc = Axml(raw)
    a = doc.attr(doc.application(), 'debuggable')
    if a is None:
        return None
    _need(a[3] == TYPE_INT_BOOLEAN, 'manifest: android:debuggable is not a plain boolean (type %#x)' % a[3])
    return a[4] != 0


def summary(raw):
    """Identity and structure of a manifest, for checks and receipts (no values that could hold secrets)."""
    doc = Axml(raw)
    root = doc.elements('manifest', 0)[0]
    pkg = next((doc.s(a[4]) for a in root.attrs if doc.s(a[1]) == 'package' and a[0] == NO_INDEX and a[3] == TYPE_STRING), None)
    vc = doc.attr(root, 'versionCode')
    vn = doc.attr(root, 'versionName')
    app = doc.application()

    def name_of(el):   # android:name of a component, permission or meta-data: a plain string (or absent), nothing else
        a = doc.attr(el, 'name')
        _need(a is None or a[3] == TYPE_STRING, 'manifest: android:name of <%s> is not a string' % doc.s(el.f[1]))
        return doc.value(a)
    meta = {}
    for el in doc.elements('meta-data'):
        name = name_of(el)
        val = doc.attr(el, 'value')
        if name:
            meta.setdefault(name, []).append(doc.value(val))
    comps = []
    for kind in COMPONENTS:
        for el in doc.elements(kind):
            comps.append((kind, name_of(el)))
    perms = [name_of(el) for el in doc.elements('uses-permission')]
    title = meta.get('org.nx2a.title_id', [None])
    return {'package': pkg, 'version_code': vc[4] if vc and vc[3] in (TYPE_INT_DEC, TYPE_INT_HEX) else None,
            'version_name': doc.value(vn), 'title_id': (title[0] or '').upper() if isinstance(title[0], str) else None,
            'debuggable': debuggable(raw), 'label': doc.value(doc.attr(app, 'label')),
            'permissions': perms, 'components': comps, 'meta_data': sorted(meta)}


# ---------------- editing ----------------
def _attr_bytes(a):
    return struct.pack('<IIIHBBI', a[0], a[1], a[2], 8, 0, a[3], a[4])


def set_debuggable(raw, value):
    """The manifest with <application android:debuggable> = value (bool). Raises AxmlError when it cannot be done exactly."""
    value = bool(value)
    summary(raw)   # everything the packager reads later (identity, components, meta-data) must already be readable strictly
    doc = Axml(raw)
    app = doc.application()
    a = doc.attr(app, 'debuggable')
    if a is not None:
        _need(a[3] == TYPE_INT_BOOLEAN, 'manifest: android:debuggable is not a plain boolean: not changed')
        i = app.attrs.index(a)
        out = bytearray(raw)
        struct.pack_into('<I', out, app.off + 16 + app.attr_start + i * app.attr_size + 16, 0xffffffff if value else 0)
        out = bytes(out)
    else:
        out = _insert_debuggable(doc, app, value)
    _check_edit(raw, out, value)
    return out


def _insert_debuggable(doc, app, value):
    # every element is written again (string indices may move): only the standard 20-byte layout aapt and mkapk.py write is accepted
    _need(all(n.attr_start == 20 and n.attr_size == 20 for n in doc.nodes if n.type == RES_XML_START_EL),
          'manifest: non-standard attribute layout; refusing to insert')
    # the attributes must already be in aapt's order, or Android itself would miss some of them
    ids = [doc.resid(a[1]) for a in app.attrs]
    mapped = [r for r in ids if r]
    _need(mapped == sorted(mapped) and len(set(mapped)) == len(mapped) and ids[:len(mapped)] == mapped,
          'manifest: <application> attributes are not in resource-ID order; refusing to insert')
    android_uris = [n.f[1] for n in doc.nodes if n.type == RES_XML_START_NS and doc.s(n.f[1]) == ANDROID_NS]
    _need(android_uris, 'manifest: no android namespace declaration')
    shift_from = None
    name_idx = next((i for i, r in enumerate(doc.resmap) if r == ATTR['debuggable']), None)
    if name_idx is None:
        name_idx = shift_from = len(doc.resmap)
    def remap(idx):
        return idx + 1 if shift_from is not None and idx != NO_INDEX and idx >= shift_from else idx
    uri_idx = remap(android_uris[0])
    out = bytearray(doc.raw[:8])
    if shift_from is not None:
        out += doc.pool.insert(shift_from, 'debuggable')
        resmap = doc.resmap + [ATTR['debuggable']]
        out += struct.pack('<HHI', RES_XML_RESMAP, 8, 8 + 4 * len(resmap)) + struct.pack(f'<{len(resmap)}I', *resmap)
    else:
        out += doc.raw[doc.pool_span[0]:doc.pool_span[1]]
        if doc.resmap_span:
            out += doc.raw[doc.resmap_span[0]:doc.resmap_span[1]]
    _need(doc.nodes[0].off >= max(doc.pool_span[1], doc.resmap_span[1] if doc.resmap_span else 0), 'manifest: unexpected chunk order')
    for n in doc.nodes:
        if n.type in (RES_XML_START_NS, RES_XML_END_NS, RES_XML_END_EL):
            out += struct.pack('<HHIII', n.type, 16, 24, n.line, remap(n.comment)) + struct.pack('<II', *[remap(x) for x in n.f])
        elif n.type == RES_XML_CDATA:
            d, t, v = n.f
            out += struct.pack('<HHIII', n.type, 16, 28, n.line, remap(n.comment)) + struct.pack('<IHBBI', remap(d), 8, 0, t, remap(v) if t == TYPE_STRING else v)
        else:
            attrs = [[remap(a[0]), remap(a[1]), remap(a[2]), a[3], remap(a[4]) if a[3] == TYPE_STRING else a[4]] for a in n.attrs]
            id_i, cls_i, sty_i = n.f[2:5]
            if n is app:
                pos = next((i for i, a in enumerate(n.attrs) if not doc.resid(a[1]) or doc.resid(a[1]) > ATTR['debuggable']), len(n.attrs))
                attrs.insert(pos, [uri_idx, name_idx, NO_INDEX, TYPE_INT_BOOLEAN, 0xffffffff if value else 0])
                id_i, cls_i, sty_i = [x + 1 if x and x > pos else x for x in (id_i, cls_i, sty_i)]
            body = b''.join(_attr_bytes(a) for a in attrs)
            _need(n.size == 16 + 20 + 20 * len(n.attrs), 'manifest: data after the attributes of an element')
            ext = struct.pack('<IIHHHHHH', remap(n.f[0]), remap(n.f[1]), 20, 20, len(attrs), id_i, cls_i, sty_i)
            out += struct.pack('<HHIII', n.type, 16, 16 + len(ext) + len(body), n.line, remap(n.comment)) + ext + body
    struct.pack_into('<I', out, 4, len(out))
    return bytes(out)


def _check_edit(old, new, value):
    """Parse the edited manifest again: it must equal the original except for <application android:debuggable>."""
    a, b = Axml(old), Axml(new)
    _need(debuggable(new) is value, 'edit check: android:debuggable is not %s in the result' % value)
    ea, eb = a.events(), b.events()
    _need(len(ea) == len(eb), 'edit check: the document structure changed')
    app_i = a.nodes.index(a.application())
    for i, (x, y) in enumerate(zip(ea, eb)):
        if i == app_i:
            strip = lambda ev: (ev[:5], tuple(t for t in ev[5] if t[2] != ATTR['debuggable']), ev[6])
            _need(strip(x) == strip(y), 'edit check: <application> changed beyond android:debuggable')
        else:
            _need(x == y, 'edit check: unexpected change in node %d' % i)
    # every string the original had keeps its text; only "debuggable" may be new
    _need(set(a.pool.strings) <= set(b.pool.strings) and set(b.pool.strings) - set(a.pool.strings) <= {'debuggable'},
          'edit check: unexpected strings changed')


def check_changes(old, new, *, version_code=None, debuggable_to=None):
    """Raise unless `new` equals `old` except: versionCode (and N+'s org.nx2a.pack_version_code) = version_code, and, when
    debuggable_to is not None, <application android:debuggable> = debuggable_to. With debuggable_to None the attribute must be unchanged."""
    a, b = Axml(old), Axml(new)
    want_dbg = debuggable(old) if debuggable_to is None else bool(debuggable_to)
    _need(debuggable(new) == want_dbg, 'manifest check: android:debuggable is %s, expected %s' % (debuggable(new), want_dbg))
    ea, eb = a.events(), b.events()
    _need(len(ea) == len(eb), 'manifest check: the document structure changed')
    root_i = a.nodes.index(a.elements('manifest', 0)[0])
    app_i = a.nodes.index(a.application())
    pvc = [a.nodes.index(el) for el in a.elements('meta-data') if a.value(a.attr(el, 'name')) == 'org.nx2a.pack_version_code']
    for i, (x, y) in enumerate(zip(ea, eb)):
        if i == root_i or i in pvc:
            key = ATTR['versionCode'] if i == root_i else ATTR['value']
            fix = lambda ev: (ev[:5], tuple(t if t[2] != key else t[:5] for t in ev[5]), ev[6])
            _need(fix(x) == fix(y), 'manifest check: <manifest> or pack_version_code changed beyond the version code')
            if version_code is not None:
                got = [t[5] for t in y[5] if t[2] == key]
                _need(got == [version_code], 'manifest check: version code %s, expected %s' % (got, version_code))
        elif i == app_i and debuggable_to is not None:
            strip = lambda ev: (ev[:5], tuple(t for t in ev[5] if t[2] != ATTR['debuggable']), ev[6])
            _need(strip(x) == strip(y), 'manifest check: <application> changed beyond android:debuggable')
        else:
            _need(x == y, 'manifest check: unexpected change in node %d (%s)' % (i, x[4] if len(x) > 4 else ''))
    return summary(new)


if __name__ == '__main__':
    import json
    import sys
    import zipfile
    with zipfile.ZipFile(sys.argv[1]) as z:
        print(json.dumps(summary(z.read('AndroidManifest.xml')), indent=1, ensure_ascii=False))
