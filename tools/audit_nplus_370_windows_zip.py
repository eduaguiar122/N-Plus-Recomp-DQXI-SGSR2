#!/usr/bin/env python3
"""Read-only inventory for the official N+ Recomp 3.7.0 Windows release ZIP.

Verifies the published SHA-256 before reading the ZIP central directory.
Does not extract or modify archive contents.
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import sys
import zipfile
from pathlib import Path, PurePosixPath

EXPECTED_SHA256 = "7d330c3b780a0c844e2fef2215913bd739e33214234d395a262cfd84b8c80136"
SOURCE_EXTENSIONS = {
    ".c", ".h", ".cc", ".cpp", ".cxx", ".hpp", ".py", ".pyi", ".cs",
    ".qml", ".js", ".ts", ".json", ".toml", ".xml", ".sh", ".bat",
    ".ps1", ".cmake", ".mk", ".in", ".patch", ".md", ".txt", ".yml",
    ".yaml", ".ui", ".qrc", ".pro", ".pri", ".rc", ".manifest",
}
SENSITIVE_NAMES = {
    "prod.keys", "title.keys", "keys.dat", "id_rsa", "id_ed25519",
    ".env", "secrets.json",
}
SOURCE_ROOTS = {"gui", "porter", "packaging", "nxnative"}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while True:
            block = handle.read(8 * 1024 * 1024)
            if not block:
                break
            digest.update(block)
    return digest.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path, help="Windows 3.7.0 ZIP already downloaded")
    parser.add_argument("--report", type=Path, help="output report path")
    args = parser.parse_args()

    archive = args.archive.expanduser()
    if not archive.is_file():
        print(f"ERROR: archive not found: {archive}", file=sys.stderr)
        return 2

    actual = sha256_file(archive)
    if actual.lower() != EXPECTED_SHA256:
        print("HASH MISMATCH — stopping; archive will not be inspected.")
        print(f"Expected: {EXPECTED_SHA256}")
        print(f"Actual:   {actual}")
        return 3

    lines: list[str] = []
    lines.append("N+ RECOMP 3.7.0 — WINDOWS RELEASE ZIP INVENTORY")
    lines.append(f"Archive: {archive.name}")
    lines.append(f"Archive bytes: {archive.stat().st_size}")
    lines.append(f"SHA-256: {actual} (MATCH)")
    lines.append("Extraction: NOT PERFORMED")
    lines.append("")

    try:
        with zipfile.ZipFile(archive, "r") as zf:
            infos = zf.infolist()
            files = [i for i in infos if not i.is_dir()]
            total_uncompressed = sum(i.file_size for i in files)

            unsafe_paths: list[str] = []
            roots = collections.Counter()
            extensions = collections.Counter()
            root_extensions: dict[str, collections.Counter[str]] = {
                root: collections.Counter() for root in SOURCE_ROOTS
            }
            source_paths: list[tuple[str, int]] = []
            renderer_paths: list[tuple[str, int]] = []
            license_paths: list[str] = []
            sensitive_paths: list[str] = []

            for info in files:
                name = info.filename.replace("\\", "/")
                p = PurePosixPath(name)
                if p.is_absolute() or ".." in p.parts:
                    unsafe_paths.append(name)
                parts = [part for part in p.parts if part not in ("", ".")]
                if not parts:
                    continue

                root = parts[1] if parts[0].lower() == "n-plus-recomp" and len(parts) > 1 else parts[0]
                roots[root] += 1
                suffix = Path(parts[-1]).suffix.lower()
                extensions[suffix or "[no extension]"] += 1

                if root in SOURCE_ROOTS:
                    root_extensions[root][suffix or "[no extension]"] += 1
                    if suffix in SOURCE_EXTENSIONS:
                        source_paths.append((name, info.file_size))
                    if root == "nxnative" and any("dm" == x.lower() for x in parts):
                        renderer_paths.append((name, info.file_size))

                basename = parts[-1].lower()
                if basename in SENSITIVE_NAMES or basename.endswith((".jks", ".keystore", ".p12", ".pfx")):
                    sensitive_paths.append(name)
                if "license" in basename or basename.startswith("copying") or basename.startswith("notice"):
                    license_paths.append(name)

            lines.extend([
                f"Entries total: {len(infos)}",
                f"Files: {len(files)}",
                f"Directories: {len(infos) - len(files)}",
                f"Uncompressed file bytes: {total_uncompressed}",
                "",
                "FILE COUNTS BY TOP-LEVEL ROOT:",
            ])
            for name, count in sorted(roots.items()):
                lines.append(f"  {name}: {count}")

            lines.append("")
            lines.append("SOURCE-ROOT EXTENSION COUNTS:")
            for root in sorted(SOURCE_ROOTS):
                counts = root_extensions[root]
                lines.append(f"  [{root}] files={sum(counts.values())}")
                for ext, count in counts.most_common():
                    lines.append(f"    {ext}: {count}")

            lines.append("")
            lines.append(f"Source-like files in declared roots: {len(source_paths)}")
            lines.append("SOURCE FILE PATHS:")
            for name, size in sorted(source_paths):
                lines.append(f"  {size:>12}  {name}")

            lines.append("")
            lines.append(f"nxnative/dm-related files: {len(renderer_paths)}")
            lines.append("NATIVE RENDERER PATHS:")
            for name, size in sorted(renderer_paths):
                lines.append(f"  {size:>12}  {name}")

            lines.append("")
            lines.append(f"License/notice files: {len(license_paths)}")
            for name in sorted(license_paths):
                lines.append(f"  {name}")

            lines.append("")
            lines.append(f"Potentially sensitive filenames: {len(sensitive_paths)}")
            for name in sorted(sensitive_paths):
                lines.append(f"  REVIEW ONLY — {name}")

            lines.append("")
            lines.append(f"Unsafe archive paths: {len(unsafe_paths)}")
            for name in sorted(unsafe_paths):
                lines.append(f"  REJECT FOR EXTRACTION — {name}")

            lines.append("")
            lines.append("LARGEST 30 FILES:")
            for info in sorted(files, key=lambda x: x.file_size, reverse=True)[:30]:
                lines.append(f"  {info.file_size:>12}  {info.filename}")

            lines.append("")
            lines.append("This report inventories archive metadata only.")
            lines.append("No files were extracted, executed, or modified.")
            if unsafe_paths:
                lines.append("RESULT: STOP before extraction; archive contains unsafe paths.")
            else:
                lines.append("RESULT: HASH VERIFIED; inventory completed; extraction still requires review.")

    except (zipfile.BadZipFile, OSError, RuntimeError) as exc:
        print(f"ZIP INSPECTION ERROR: {exc}", file=sys.stderr)
        return 4

    report = args.report.expanduser() if args.report else archive.with_name(archive.name + ".inventory.txt")
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines[:24]))
    print("")
    print(f"Full inventory written to: {report}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
