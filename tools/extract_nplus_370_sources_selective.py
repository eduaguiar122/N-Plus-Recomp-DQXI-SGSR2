#!/usr/bin/env python3
"""Plan or selectively extract N+ Recomp 3.7.0 source trees from the verified ZIP.

Default is PLAN ONLY. Extraction includes source/config/license files under
nxnative, porter, packaging, gui, tools and docs; excludes _internal and
engine-variants and all binary/runtime extensions. No member is executed.
"""
from __future__ import annotations
import argparse
import hashlib
import os
import stat
import sys
import zipfile
from pathlib import Path, PurePosixPath

EXPECTED_SHA256 = "7d330c3b780a0c844e2fef2215913bd739e33214234d395a262cfd84b8c80136"
ROOTS = {"nxnative", "porter", "packaging", "gui", "tools", "docs"}
EXCLUDE_DIRS = {"_internal", "engine-variants", "__pycache__", ".git", "site-packages"}
TEXT_EXTS = {
    ".py", ".pyi", ".pyx", ".pxd", ".pxi", ".c", ".h", ".cc", ".cpp",
    ".cxx", ".hpp", ".hh", ".cs", ".qml", ".js", ".ts", ".sh", ".bat",
    ".ps1", ".cmd", ".cmake", ".mk", ".in", ".patch", ".ui", ".qrc",
    ".pro", ".pri", ".rc", ".manifest", ".json", ".toml", ".xml",
    ".yml", ".yaml", ".md", ".rst", ".txt", ".html", ".css", ".sql",
}
SPECIAL_NAMES = {
    "license", "license.txt", "copying", "copying.txt", "notice",
    "notice.txt", "authors", "authors.txt", "contributors", ".gitignore",
    ".gitattributes", "makefile", "meson.build", "cmakelists.txt",
}
MAX_FILES = 6000
MAX_TOTAL_BYTES = 1_200_000_000
MAX_SINGLE_FILE = 32_000_000


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(8 * 1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def safe_parts(name: str):
    # ZIP member separators should be '/', but reject backslashes instead of
    # allowing platform-specific path interpretation.
    if "\\" in name:
        return None
    p = PurePosixPath(name)
    if p.is_absolute() or any(x in ("..", "") for x in p.parts):
        return None
    parts = list(p.parts)
    if parts and parts[0].lower() == "n-plus-recomp":
        parts = parts[1:]
    return parts or None


def selected(info: zipfile.ZipInfo):
    parts = safe_parts(info.filename)
    if not parts:
        return False, None, "unsafe-path"
    low = [x.lower() for x in parts]
    if any(x in EXCLUDE_DIRS for x in low):
        return False, parts, "excluded-runtime-or-generated"
    root_indices = [i for i, x in enumerate(low) if x in ROOTS]
    if not root_indices:
        return False, parts, "outside-source-roots"
    root_i = root_indices[0]
    root = low[root_i]
    suffix = PurePosixPath(parts[-1]).suffix.lower()
    base = parts[-1].lower()
    if suffix not in TEXT_EXTS and base not in SPECIAL_NAMES:
        return False, parts, "non-text-extension"
    if info.file_size > MAX_SINGLE_FILE:
        return False, parts, "single-file-size-limit"
    if info.flag_bits & 1:
        return False, parts, "encrypted-member"
    mode = (info.external_attr >> 16) & 0xFFFF
    if stat.S_ISLNK(mode):
        return False, parts, "symlink"
    # Preserve subpath starting at the source root, avoiding arbitrary wrapper dirs.
    return True, parts[root_i:], root


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("archive", type=Path)
    ap.add_argument("--plan", type=Path, default=Path("NPLUS_370_SOURCE_EXTRACT_PLAN.txt"))
    ap.add_argument("--extract", action="store_true", help="perform extraction after safe preflight")
    ap.add_argument("--destination", type=Path, help="new, non-existing destination directory; required with --extract")
    a = ap.parse_args()

    archive = a.archive.expanduser()
    if not archive.is_file():
        print(f"ERROR: archive not found: {archive}", file=sys.stderr)
        return 2
    digest = sha256_file(archive)
    if digest != EXPECTED_SHA256:
        print(f"SHA-256 MISMATCH: {digest}", file=sys.stderr)
        return 3

    selected_items = []
    reasons = {}
    root_stats = {}
    unsafe = []
    with zipfile.ZipFile(archive) as z:
        for info in z.infolist():
            if info.is_dir():
                continue
            ok, rel, reason = selected(info)
            reasons[reason] = reasons.get(reason, 0) + 1
            if reason == "unsafe-path":
                unsafe.append(info.filename)
            if ok:
                root = reason
                selected_items.append((info, rel, root))
                v = root_stats.setdefault(root, [0, 0])
                v[0] += 1
                v[1] += info.file_size

        total = sum(i.file_size for i, _, _ in selected_items)
        lines = [
            "N+ RECOMP 3.7.0 — SELECTIVE SOURCE EXTRACTION PLAN",
            f"ZIP: {archive}",
            f"SHA-256: {digest} MATCH",
            f"Selected files: {len(selected_items)}",
            f"Selected uncompressed bytes: {total}",
            f"Safety limits: {MAX_FILES} files / {MAX_TOTAL_BYTES} bytes / {MAX_SINGLE_FILE} bytes per file",
            "Excluded: _internal, engine-variants, binary runtime files, encrypted entries, symlinks",
            "",
            "SELECTED BY SOURCE ROOT:",
        ]
        for root, (count, size) in sorted(root_stats.items()):
            lines.append(f"  {root}: {count} files, {size} bytes")
        lines += ["", "CLASSIFICATION COUNTS:"]
        for reason, count in sorted(reasons.items()):
            lines.append(f"  {reason}: {count}")
        lines += ["", "FIRST 200 SELECTED PATHS:"]
        for info, rel, root in sorted(selected_items, key=lambda x: x[0].filename)[:200]:
            lines.append(f"  {info.file_size:>12}  {'/'.join(rel)}")
        if unsafe:
            lines += ["", "UNSAFE PATHS (extraction blocked):"] + [f"  {x}" for x in unsafe]
        if len(selected_items) > MAX_FILES or total > MAX_TOTAL_BYTES:
            lines += ["", "RESULT: LIMIT EXCEEDED — extraction prohibited."]
        else:
            lines += ["", "RESULT: preflight within limits."]
        plan_path = a.plan.expanduser()
        plan_path.parent.mkdir(parents=True, exist_ok=True)
        plan_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        print("\n".join(lines[:35]))
        print(f"\nFull plan: {plan_path}")

        if not a.extract:
            print("\nPLAN ONLY: no archive members extracted.")
            return 0
        if not a.destination:
            print("ERROR: --destination required with --extract.", file=sys.stderr)
            return 4
        if unsafe or len(selected_items) > MAX_FILES or total > MAX_TOTAL_BYTES:
            print("ERROR: safety preflight failed; extraction blocked.", file=sys.stderr)
            return 5

        dest = a.destination.expanduser()
        if dest.exists():
            print(f"ERROR: destination already exists; refusing to overwrite: {dest}", file=sys.stderr)
            return 6
        dest.mkdir(parents=True, exist_ok=False)
        manifest_lines = [f"archive_sha256\t{digest}", "member\tbytes\tcrc32"]
        written = 0
        try:
            for info, rel, root in selected_items:
                target = dest.joinpath(*rel)
                target.parent.mkdir(parents=True, exist_ok=True)
                with z.open(info, "r") as src, target.open("xb") as out:
                    while True:
                        block = src.read(1024 * 1024)
                        if not block:
                            break
                        out.write(block)
                manifest_lines.append(f"{'/'.join(rel)}\t{info.file_size}\t{info.CRC:08x}")
                written += 1
                if written % 100 == 0:
                    print(f"Extracted {written}/{len(selected_items)} source files...")
            (dest / "EXTRACTION_MANIFEST.tsv").write_text(
                "\n".join(manifest_lines) + "\n", encoding="utf-8"
            )
        except Exception as e:
            print(f"EXTRACTION STOPPED: {type(e).__name__}: {e}", file=sys.stderr)
            print(f"Partial extraction preserved at: {dest}", file=sys.stderr)
            return 7
        print(f"\nEXTRACTION COMPLETE: {written} files")
        print(f"Destination: {dest}")
        print("ZIP remains unchanged; no member was executed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
