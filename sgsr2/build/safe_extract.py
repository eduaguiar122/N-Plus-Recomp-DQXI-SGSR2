#!/usr/bin/env python3
"""Extract only the members under the given prefixes from a ZIP, refusing absolute paths, '..', backslashes,
links and oversized members. Nothing from the archive is executed.
    safe_extract.py <archive.zip> <out dir> <prefix> [<prefix> ...]"""
import os
import posixpath
import stat
import sys
import zipfile

LIMIT = 64 << 20   # largest single member accepted (the biggest nxnative file is ~7 MB)


def main(zip_path, out, prefixes):
    count = 0
    with zipfile.ZipFile(zip_path) as z:
        for info in z.infolist():
            name = info.filename
            if not any(name.startswith(p) for p in prefixes) or name.endswith('/'):
                continue
            norm = posixpath.normpath(name)
            if '\\' in name or norm.startswith(('/', '../')) or norm == '..' or '/../' in '/' + name + '/':
                raise SystemExit('unsafe member: %r' % name)
            if stat.S_ISLNK(info.external_attr >> 16):
                raise SystemExit('link member refused: %r' % name)
            if info.file_size > LIMIT:
                raise SystemExit('member too large: %r' % name)
            dst = os.path.join(out, norm)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            with z.open(info) as src, open(dst, 'wb') as f:
                f.write(src.read(LIMIT + 1))
            count += 1
    if not count:
        raise SystemExit('nothing matched %s' % prefixes)
    print('extracted %d files' % count)


if __name__ == '__main__':
    if len(sys.argv) < 4:
        raise SystemExit(__doc__)
    main(sys.argv[1], sys.argv[2], sys.argv[3:])
