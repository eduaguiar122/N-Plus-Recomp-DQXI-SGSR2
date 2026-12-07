#!/usr/bin/env python3
"""Create a bounded, source-only review bundle from the extracted N+ Recomp 3.7.0 ZIP.

This only copies text source/config/license files into a ZIP for code review.
It never executes project code and never includes _internal, engine-variants,
third_party vendor trees, APKs, game data, signing keys, or compiled binaries.
"""
from __future__ import annotations
import argparse
import hashlib
import os
import stat
import sys
import zipfile
from pathlib import Path, PurePosixPath

ROOTS = (
    "nxnative/dm/android",
    "nxnative/dm/gfx",
    "nxnative/dm/host",
    "nxnative/scripts",
    "porter",
    "packaging",
    "gui",
    "tools",
    "docs",
)
META_FILES = {
    "SOURCE-MANIFEST.json", "EXTRACTION_MANIFEST.tsv", "VERSION",
    "README.md", "CREDITOS.md", "INSTALL.md", "requirements.txt",
    "LICENSE", "LICENSE.txt", "NOTICE", "NOTICE.txt",
}
TEXT_EXTS = {
    ".c", ".h", ".cc", ".cpp", ".cxx", ".hpp", ".hh", ".py", ".pyi",
    ".pyx", ".pxd", ".pxi", ".cs", ".qml", ".js", ".ts", ".sh",
    ".bat", ".cmd", ".ps1", ".cmake", ".mk", ".in", ".patch",
    ".ui", ".qrc", ".pro", ".pri", ".rc", ".manifest", ".json",
    ".toml", ".xml", ".yml", ".yaml", ".md", ".rst", ".txt",
    ".html", ".css", ".sql",
}
SPECIAL = {
    "cmakelists.txt", "makefile", "meson.build", "build.ninja",
    ".gitignore", ".gitattributes",
}
EXCLUDED_COMPONENTS = {
    "_internal", "engine-variants", "third_party", "third-parties",
    "site-packages", "__pycache__", ".git", "node_modules",
}
MAX_FILES = 1800
MAX_TOTAL = 96 * 1024 * 1024
MAX_ONE = 16 * 1024 * 1024


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def is_text_candidate(path: Path) -> bool:
    return path.suffix.lower() in TEXT_EXTS or path.name.lower() in SPECIAL


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("source_root", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()

    root = args.source_root.expanduser().resolve()
    out = args.out.expanduser()
    if not root.is_dir():
        print(f"ERROR: source directory not found: {root}", file=sys.stderr)
        return 2
    required = [
        root / "nxnative/dm/android/gfx_vk_exec.c",
        root / "nxnative/dm/android/gfx_vk_tex.c",
        root / "nxnative/dm/android/gfx_vk.h",
        root / "nxnative/dm/android/front_android.c",
    ]
    missing = [str(p.relative_to(root)) for p in required if not p.is_file()]
    if missing:
        print("ERROR: expected renderer source files missing:", file=sys.stderr)
        for name in missing:
            print(f"  {name}", file=sys.stderr)
        return 3
    if out.exists():
        print(f"ERROR: output already exists; refusing to overwrite: {out}", file=sys.stderr)
        return 4

    selected: dict[str, Path] = {}
    for relroot in ROOTS:
        base = root / relroot
        if not base.exists():
            continue
        for dirpath, dirnames, filenames in os.walk(base, followlinks=False):
            dp = Path(dirpath)
            dirnames[:] = [
                d for d in dirnames
                if d.lower() not in EXCLUDED_COMPONENTS and not (dp / d).is_symlink()
            ]
            for filename in filenames:
                path = dp / filename
                if path.is_symlink() or not path.is_file() or not is_text_candidate(path):
                    continue
                try:
                    rel = path.relative_to(root).as_posix()
                    size = path.stat().st_size
                except OSError:
                    continue
                if size > MAX_ONE:
                    continue
                selected[rel] = path

    for name in META_FILES:
        path = root / name
        if path.is_file() and not path.is_symlink() and path.stat().st_size <= MAX_ONE:
            selected[path.relative_to(root).as_posix()] = path

    total = sum(p.stat().st_size for p in selected.values())
    if not selected:
        print("ERROR: no source files selected.", file=sys.stderr)
        return 5
    if len(selected) > MAX_FILES or total > MAX_TOTAL:
        print(f"ERROR: selection exceeds bounds: {len(selected)} files / {total} bytes.", file=sys.stderr)
        return 6

    # Refuse output inside the source tree, so the archive cannot recursively include itself.
    try:
        out.resolve().relative_to(root)
        print("ERROR: output must be outside the source tree.", file=sys.stderr)
        return 7
    except ValueError:
        pass

    out.parent.mkdir(parents=True, exist_ok=True)
    manifest = ["path\tbytes\tsha256"]
    try:
        with zipfile.ZipFile(out, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=6, allowZip64=True) as z:
            for index, (name, path) in enumerate(sorted(selected.items()), start=1):
                # Add files as regular archive members; preserve repository-relative paths.
                data = path.read_bytes()
                digest = hashlib.sha256(data).hexdigest()
                z.writestr(name, data)
                manifest.append(f"{name}\t{len(data)}\t{digest}")
                if index % 100 == 0:
                    print(f"Packed {index}/{len(selected)} source files...")
            z.writestr("REVIEW_BUNDLE_MANIFEST.tsv", "\n".join(manifest) + "\n")
        with zipfile.ZipFile(out, "r") as check:
            bad = check.testzip()
            if bad is not None:
                raise RuntimeError(f"ZIP CRC failure at {bad}")
            if len(check.namelist()) != len(selected) + 1:
                raise RuntimeError("ZIP member count does not match selected files")
    except Exception as exc:
        print(f"ERROR creating review bundle: {type(exc).__name__}: {exc}", file=sys.stderr)
        print(f"Partial output preserved at: {out}", file=sys.stderr)
        return 8

    print("\nSOURCE REVIEW BUNDLE COMPLETE")
    print(f"Files: {len(selected)}")
    print(f"Input bytes: {total}")
    print(f"ZIP bytes: {out.stat().st_size}")
    print(f"ZIP SHA-256: {sha256_file(out)}")
    print(f"Output: {out}")
    print("Excluded: _internal, engine-variants, third_party, binaries, game data, signing keys.")
    print("No source file was executed or modified.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
