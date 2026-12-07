#!/usr/bin/env python3
"""Build a source-complete review bundle from the official N+ Recomp 3.7.0 ZIP.

Reads the original release archive directly. No extraction and no code execution.
Includes the complete nxnative/dm source tree (including games, tools, shaders,
assembly and third-party source dependencies required by build.py), plus porter,
packaging, GUI, tools, docs and SOURCE-MANIFEST.json.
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

SOURCE_EXTENSIONS = {
    ".c", ".h", ".cc", ".cpp", ".cxx", ".hpp", ".hh", ".S", ".s",
    ".asm", ".inc", ".inl", ".def", ".py", ".pyi", ".pyx", ".pxd",
    ".pxi", ".cs", ".csproj", ".props", ".targets", ".sln", ".qml",
    ".js", ".ts", ".java", ".kt", ".kts", ".gradle", ".properties",
    ".sh", ".bat", ".cmd", ".ps1", ".cmake", ".mk", ".in", ".patch",
    ".ui", ".qrc", ".pro", ".pri", ".rc", ".manifest", ".json",
    ".toml", ".xml", ".yml", ".yaml", ".md", ".rst", ".txt",
    ".html", ".css", ".sql", ".tsv", ".ini", ".cfg", ".proto",
    ".vert", ".frag", ".comp", ".glsl", ".geom", ".tesc", ".tese",
}
SPECIAL_NAMES = {
    "cmakelists.txt", "makefile", "meson.build", "build.ninja",
    ".gitignore", ".gitattributes", "license", "license.txt",
    "copying", "copying.txt", "notice", "notice.txt", "authors",
    "contributors", "version",
}
EXCLUDED_DIRS = {
    "__pycache__", ".git", ".venv", "venv", "site-packages",
    "node_modules", ".pytest_cache", ".mypy_cache",
}
MAX_FILES = 10000
MAX_TOTAL_BYTES = 300 * 1024 * 1024
MAX_SINGLE_FILE = 64 * 1024 * 1024


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while True:
            block = handle.read(8 * 1024 * 1024)
            if not block:
                break
            digest.update(block)
    return digest.hexdigest()


def safe_parts(name: str):
    if "\\" in name:
        return None
    p = PurePosixPath(name)
    if p.is_absolute() or any(part in ("", "..") for part in p.parts):
        return None
    return list(p.parts)


def archive_relative_path(parts: list[str], desktop_index: int | None):
    """Keep desktop/ as the build root, but remove release wrapper directory."""
    if desktop_index is not None:
        return PurePosixPath(*parts[desktop_index:]).as_posix()
    # Release-level material (manifest, docs, notices).
    if parts and parts[0].lower() == "n-plus-recomp":
        parts = parts[1:]
    return PurePosixPath(*parts).as_posix()


def is_candidate(path: str, size: int):
    p = PurePosixPath(path)
    parts = [x.lower() for x in p.parts]
    if any(x in EXCLUDED_DIRS for x in parts):
        return False
    # Generated build trees/caches are not source inputs.
    if any(x in {"out", "build", "dist", "cache", "caches"} for x in parts):
        return False
    base = p.name.lower()
    ext = p.suffix.lower()
    if base == "fusion-pixel-12px-proportional-zh_tw.nxpf":
        return size <= 2 * 1024 * 1024
    return ext in SOURCE_EXTENSIONS or base in SPECIAL_NAMES


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path, help="verified official N+ Recomp 3.7.0 Windows ZIP")
    parser.add_argument("--out", type=Path, required=True, help="new review ZIP path")
    args = parser.parse_args()

    archive = args.archive.expanduser()
    out = args.out.expanduser()
    if not archive.is_file():
        print(f"ERROR: archive not found: {archive}", file=sys.stderr)
        return 2
    actual_hash = sha256_file(archive)
    if actual_hash != EXPECTED_SHA256:
        print("ERROR: release ZIP SHA-256 does not match the official 3.7.0 digest.", file=sys.stderr)
        print(f"Expected: {EXPECTED_SHA256}\nActual:   {actual_hash}", file=sys.stderr)
        return 3
    if out.exists():
        print(f"ERROR: output already exists; refusing to overwrite: {out}", file=sys.stderr)
        return 4

    try:
        with zipfile.ZipFile(archive, "r") as source:
            infos = [i for i in source.infolist() if not i.is_dir()]
            build_member = None
            manifest_member = None
            for info in infos:
                parts = safe_parts(info.filename)
                if not parts:
                    continue
                lower = [x.lower() for x in parts]
                if len(lower) >= 5 and lower[-4:] == ["nxnative", "dm", "android", "build.py"]:
                    build_member = (info, parts, len(parts) - 5)
                if PurePosixPath(info.filename).name.lower() == "source-manifest.json":
                    manifest_member = info
            if build_member is None:
                print("ERROR: could not locate desktop/nxnative/dm/android/build.py in the release ZIP.", file=sys.stderr)
                return 5

            _, _, desktop_index = build_member
            selected = {}
            rejected_unsafe = []
            for info in infos:
                parts = safe_parts(info.filename)
                if not parts:
                    rejected_unsafe.append(info.filename)
                    continue
                lower = [x.lower() for x in parts]
                # Match the source roots beneath the desktop/ folder.
                desktop_pos = None
                for i in range(len(lower)):
                    if lower[i] == "desktop":
                        desktop_pos = i
                        break
                rel = archive_relative_path(parts, desktop_pos)
                rel_parts = PurePosixPath(rel).parts
                if desktop_pos is not None:
                    if len(rel_parts) < 2:
                        continue
                    root = rel_parts[1].lower()
                    if root not in {"nxnative", "porter", "packaging", "gui", "tools", "docs"}:
                        continue
                else:
                    # Include release-level build docs/manifest/licensing only.
                    name = PurePosixPath(rel).name.lower()
                    is_release_manifest = name == "source-manifest.json"
                    in_docs = len(rel_parts) >= 2 and rel_parts[0].lower() == "docs"
                    in_licenses = any(x.lower() in {"licenses", "licencas", "license"} for x in rel_parts)
                    is_root_readme = len(rel_parts) == 1 and name in {
                        "readme.md", "creditos.md", "license", "license.txt",
                        "notice.txt", "version", "requirements.txt",
                    }
                    if not (is_release_manifest or in_docs or in_licenses or is_root_readme):
                        continue
                if info.flag_bits & 1:
                    continue
                mode = (info.external_attr >> 16) & 0xFFFF
                if stat.S_ISLNK(mode):
                    continue
                if not is_candidate(rel, info.file_size):
                    continue
                if info.file_size > MAX_SINGLE_FILE:
                    continue
                selected[rel] = info

            # Always include SOURCE-MANIFEST.json, even if its suffix is the only candidate reason.
            if manifest_member is not None:
                parts = safe_parts(manifest_member.filename)
                if parts:
                    rel = archive_relative_path(parts, None)
                    selected[rel] = manifest_member

            total = sum(info.file_size for info in selected.values())
            if not selected:
                print("ERROR: source selection is empty.", file=sys.stderr)
                return 6
            if len(selected) > MAX_FILES or total > MAX_TOTAL_BYTES:
                print(f"ERROR: selected source exceeds limits: {len(selected)} files / {total} bytes.", file=sys.stderr)
                print(f"Limits: {MAX_FILES} files / {MAX_TOTAL_BYTES} bytes.", file=sys.stderr)
                return 7
            if out.exists():
                print(f"ERROR: output exists: {out}", file=sys.stderr)
                return 4

            out.parent.mkdir(parents=True, exist_ok=True)
            manifest = [
                f"archive_sha256\t{actual_hash}",
                f"selected_files\t{len(selected)}",
                f"selected_uncompressed_bytes\t{total}",
                "path\tbytes\tsha256",
            ]
            with zipfile.ZipFile(out, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=6, allowZip64=True) as target:
                for index, (name, info) in enumerate(sorted(selected.items()), start=1):
                    data = source.read(info)
                    if len(data) != info.file_size:
                        raise RuntimeError(f"length mismatch while reading {name}")
                    digest = hashlib.sha256(data).hexdigest()
                    target.writestr(name, data)
                    manifest.append(f"{name}\t{len(data)}\t{digest}")
                    if index % 250 == 0:
                        print(f"Packed {index}/{len(selected)} source files...")
                target.writestr("BUILD_INPUTS_MANIFEST.tsv", "\n".join(manifest) + "\n")

        with zipfile.ZipFile(out, "r") as check:
            bad = check.testzip()
            if bad is not None:
                raise RuntimeError(f"review bundle ZIP CRC failure: {bad}")
        print("\nANDROID HOST BUILD INPUTS BUNDLE COMPLETE")
        print(f"Original release SHA-256: {actual_hash} (MATCH)")
        print(f"Selected files: {len(selected)}")
        print(f"Uncompressed bytes: {total}")
        print(f"Review ZIP bytes: {out.stat().st_size}")
        print(f"Review ZIP SHA-256: {sha256_file(out)}")
        print(f"Output: {out}")
        print("Included: nxnative/dm (including games, tools, shaders and third-party source), porter, packaging, gui, tools, docs and source manifest.")
        print("Excluded: _internal, engine-variants, executable/runtime binaries, game data, keys, APKs and archives.")
        print("No source member was extracted to disk or executed.")
        return 0
    except (zipfile.BadZipFile, OSError, RuntimeError, KeyError) as exc:
        print(f"ERROR: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 8


if __name__ == "__main__":
    raise SystemExit(main())
