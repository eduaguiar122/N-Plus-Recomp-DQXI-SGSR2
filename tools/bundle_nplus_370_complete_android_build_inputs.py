#!/usr/bin/env python3
"""Build a source-complete review bundle from the official N+ Recomp 3.7.0 ZIP.

Reads the original release archive directly. No extraction and no code execution.
Normalizes paths whether the ZIP stores source under desktop/ or at its root,
verifies key source files against SOURCE-MANIFEST.json, and refuses partial bundles.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import stat
import sys
import zipfile
from pathlib import Path, PurePosixPath

EXPECTED_SHA256 = "7d330c3b780a0c844e2fef2215913bd739e33214234d395a262cfd84b8c80136"

SOURCE_ROOTS = {"nxnative", "porter", "packaging", "gui", "tools", "docs"}
LICENSE_ROOTS = {"licenses", "licencas"}
ROOT_FILES = {
    "readme.md", "creditos.md", "license", "license.txt",
    "notice.txt", "version", "requirements.txt",
}
REQUIRED_CORE = {
    "nxnative/dm/android/build.py",
    "nxnative/dm/android/gfx_vk.h",
    "nxnative/dm/android/gfx_vk_present.c",
    "nxnative/dm/android/gfx_vk_exec.c",
    "nxnative/dm/android/gfx_vk_tex.c",
    "nxnative/dm/android/gfx_vk_framegen.c",
    "nxnative/dm/gfx/nvn/hle_nvn.c",
}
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
    "_internal", "engine-variants", "__pycache__", ".git", ".venv", "venv",
    "site-packages", "node_modules", ".pytest_cache", ".mypy_cache",
    "out", "build", "dist", "cache", "caches",
}
MAX_FILES = 10000
# Measured 3.7.0 source selection: 358,454,986 bytes; retain a hard 400 MiB ceiling.
MAX_TOTAL_BYTES = 400 * 1024 * 1024
MAX_SINGLE_FILE = 64 * 1024 * 1024


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(8 * 1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def safe_parts(name: str):
    if "\\" in name:
        return None
    p = PurePosixPath(name)
    if p.is_absolute() or any(part in ("", "..") for part in p.parts):
        return None
    return list(p.parts)


def normalized_member_path(parts: list[str]) -> str | None:
    """Return a stable repository-relative path, independent of ZIP wrappers."""
    lower = [part.lower() for part in parts]
    if any(part in EXCLUDED_DIRS for part in lower):
        return None

    # Source trees may be rooted directly at nxnative/, porter/, etc., or
    # nested below desktop/ and/or a release wrapper directory.
    roots = SOURCE_ROOTS | LICENSE_ROOTS
    for index, part in enumerate(lower):
        if part in roots:
            return PurePosixPath(*parts[index:]).as_posix()

    # Only the top-level release manifest is accepted. Do not accidentally
    # select engine-variants/v1/source-manifest.json.
    if lower and lower[-1] == "source-manifest.json":
        return "SOURCE-MANIFEST.json"

    if lower:
        name = lower[-1]
        if name in ROOT_FILES and len(parts) <= 2:
            return parts[-1]
    return None


def is_candidate(path: str, size: int) -> bool:
    p = PurePosixPath(path)
    parts = [part.lower() for part in p.parts]
    if any(part in EXCLUDED_DIRS for part in parts):
        return False
    base = p.name.lower()
    ext = p.suffix.lower()
    if base == "fusion-pixel-12px-proportional-zh_tw.nxpf":
        return size <= 2 * 1024 * 1024
    return ext in SOURCE_EXTENSIONS or base in SPECIAL_NAMES


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path, help="verified official N+ Recomp 3.7.0 ZIP")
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
            infos = [info for info in source.infolist() if not info.is_dir()]
            selected = {}
            manifest_member = None
            unsafe_paths = []

            for info in infos:
                parts = safe_parts(info.filename)
                if not parts:
                    unsafe_paths.append(info.filename)
                    continue
                rel = normalized_member_path(parts)
                if rel is None or not is_candidate(rel, info.file_size):
                    continue
                if info.flag_bits & 1:
                    continue
                mode = (info.external_attr >> 16) & 0xFFFF
                if stat.S_ISLNK(mode):
                    continue
                if info.file_size > MAX_SINGLE_FILE:
                    continue
                selected[rel] = info
                if rel == "SOURCE-MANIFEST.json":
                    manifest_member = info

            if manifest_member is None:
                print("ERROR: top-level SOURCE-MANIFEST.json is missing.", file=sys.stderr)
                return 5

            try:
                source_manifest = json.loads(source.read(manifest_member).decode("utf-8"))
                expected_hashes = source_manifest["source_sha256"]
            except (UnicodeDecodeError, json.JSONDecodeError, KeyError, TypeError) as exc:
                print(f"ERROR: invalid SOURCE-MANIFEST.json: {exc}", file=sys.stderr)
                return 6

            missing = sorted(REQUIRED_CORE - set(selected))
            if missing:
                print("ERROR: source bundle is incomplete; required renderer files were not selected:", file=sys.stderr)
                for name in missing:
                    print(f"  {name}", file=sys.stderr)
                return 7

            missing_hashes = sorted(name for name in REQUIRED_CORE if name not in expected_hashes)
            if missing_hashes:
                print("ERROR: SOURCE-MANIFEST.json does not declare hashes for required files:", file=sys.stderr)
                for name in missing_hashes:
                    print(f"  {name}", file=sys.stderr)
                return 8

            total = sum(info.file_size for info in selected.values())
            if len(selected) > MAX_FILES or total > MAX_TOTAL_BYTES:
                print(f"ERROR: selected source exceeds limits: {len(selected)} files / {total} bytes.", file=sys.stderr)
                print(f"Limits: {MAX_FILES} files / {MAX_TOTAL_BYTES} bytes.", file=sys.stderr)
                return 9

            # Verify every selected file covered by the source manifest.
            source_hash_mismatches = []
            for name, info in selected.items():
                expected = expected_hashes.get(name)
                if expected is None:
                    continue
                actual = sha256_bytes(source.read(info))
                if actual.lower() != str(expected).lower():
                    source_hash_mismatches.append((name, expected, actual))
            if source_hash_mismatches:
                print("ERROR: source files do not match SOURCE-MANIFEST.json:", file=sys.stderr)
                for name, expected, actual in source_hash_mismatches[:30]:
                    print(f"  {name}\n    expected {expected}\n    actual   {actual}", file=sys.stderr)
                return 10

            if out.exists():
                print(f"ERROR: output already exists; refusing to overwrite: {out}", file=sys.stderr)
                return 4

            out.parent.mkdir(parents=True, exist_ok=True)
            manifest = [
                f"archive_sha256\t{actual_hash}",
                f"selected_files\t{len(selected)}",
                f"selected_uncompressed_bytes\t{total}",
                f"source_manifest_entries\t{len(expected_hashes)}",
                "path\tbytes\tsha256",
            ]
            with zipfile.ZipFile(out, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=6, allowZip64=True) as target:
                for index, (name, info) in enumerate(sorted(selected.items()), start=1):
                    data = source.read(info)
                    if len(data) != info.file_size:
                        raise RuntimeError(f"length mismatch while reading {name}")
                    digest = sha256_bytes(data)
                    target.writestr(name, data)
                    manifest.append(f"{name}\t{len(data)}\t{digest}")
                    if index % 250 == 0:
                        print(f"Packed {index}/{len(selected)} source files...")
                target.writestr("BUILD_INPUTS_MANIFEST.tsv", "\n".join(manifest) + "\n")

        with zipfile.ZipFile(out, "r") as check:
            bad = check.testzip()
            if bad is not None:
                raise RuntimeError(f"review bundle ZIP CRC failure: {bad}")
            output_names = set(check.namelist())
            missing_output = sorted(REQUIRED_CORE - output_names)
            if missing_output:
                raise RuntimeError(f"output ZIP missing required core files: {missing_output}")

        nxnative_count = sum(1 for name in selected if name.startswith("nxnative/"))
        print("\nANDROID HOST BUILD INPUTS BUNDLE COMPLETE")
        print(f"Original release SHA-256: {actual_hash} (MATCH)")
        print(f"Source manifest entries: {len(expected_hashes)}")
        print(f"Selected files: {len(selected)}")
        print(f"nxnative files: {nxnative_count}")
        print(f"Uncompressed bytes: {total}")
        print(f"Review ZIP bytes: {out.stat().st_size}")
        print(f"Review ZIP SHA-256: {sha256_file(out)}")
        print(f"Output: {out}")
        print("Core renderer paths and manifest hashes verified.")
        print("No source member was extracted to disk or executed.")
        return 0
    except (zipfile.BadZipFile, OSError, RuntimeError, KeyError) as exc:
        print(f"ERROR: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 11


if __name__ == "__main__":
    raise SystemExit(main())
