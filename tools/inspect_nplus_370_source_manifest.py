#!/usr/bin/env python3
"""Inspect the N+ Recomp 3.7.0 Windows ZIP source manifest and source-like members.

Read-only: validates the published SHA-256, reads ZIP metadata and selected small
text manifests directly from the archive. Does not extract or execute members.
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import sys
import zipfile
from pathlib import PurePosixPath

EXPECTED = "7d330c3b780a0c844e2fef2215913bd739e33214234d395a262cfd84b8c80136"
SOURCE_EXT = {
    ".c", ".h", ".cc", ".cpp", ".cxx", ".hpp", ".py", ".pyi", ".cs",
    ".qml", ".js", ".ts", ".json", ".toml", ".xml", ".sh", ".bat",
    ".ps1", ".cmake", ".mk", ".in", ".patch", ".md", ".txt", ".yml",
    ".yaml", ".ui", ".qrc", ".pro", ".pri", ".rc", ".manifest",
}
TEXT_LIMIT = 512 * 1024


def sha256(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(8 * 1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("archive")
    ap.add_argument("--out", default="NPLUS_370_SOURCE_SCAN.txt")
    args = ap.parse_args()

    from pathlib import Path
    archive = Path(args.archive).expanduser()
    if not archive.is_file():
        print(f"ERROR: not found: {archive}", file=sys.stderr)
        return 2

    actual = sha256(archive)
    if actual != EXPECTED:
        print(f"SHA-256 MISMATCH\nexpected {EXPECTED}\nactual   {actual}")
        return 3

    lines = [
        "N+ RECOMP 3.7.0 SOURCE MANIFEST SCAN",
        f"Archive: {archive.name}",
        f"SHA-256: {actual} (MATCH)",
        "Operation: read-only, no extraction, no execution",
        "",
    ]

    try:
        with zipfile.ZipFile(archive) as z:
            infos = [i for i in z.infolist() if not i.is_dir()]
            roots = collections.Counter()
            exts = collections.Counter()
            source_candidates = []
            named_candidates = []
            nested_archives = []
            manifests = []
            all_paths = []

            for i in infos:
                name = i.filename.replace("\\", "/")
                parts = [p for p in PurePosixPath(name).parts if p not in ("", ".")]
                if not parts:
                    continue
                root = parts[0]
                roots[root] += 1
                suffix = PurePosixPath(name).suffix.lower()
                exts[suffix or "[no extension]"] += 1
                all_paths.append((name, i.file_size))

                if suffix in SOURCE_EXT:
                    source_candidates.append((name, i.file_size))
                low = name.lower()
                if any(token in low for token in ("porter", "nxnative", "packaging", "source-manifest", "source manifest")):
                    named_candidates.append((name, i.file_size))
                if suffix in {".zip", ".whl", ".egg", ".pyz", ".7z", ".tar", ".gz", ".xz"}:
                    nested_archives.append((name, i.file_size))
                if PurePosixPath(name).name.lower() in {"source-manifest.json", "source_manifest.json"}:
                    manifests.append((name, i.file_size))

            lines += [
                f"Files: {len(infos)}",
                f"Uncompressed bytes: {sum(i.file_size for i in infos)}",
                "",
                "ROOT COUNTS:",
            ]
            for k, v in sorted(roots.items()):
                lines.append(f"  {k}: {v}")

            lines += ["", "EXTENSION COUNTS:"]
            for k, v in exts.most_common():
                lines.append(f"  {k}: {v}")

            lines += ["", f"SOURCE-LIKE FILES ({len(source_candidates)}):"]
            for name, size in sorted(source_candidates):
                lines.append(f"  {size:>12}  {name}")

            lines += ["", f"SOURCE/PORTER/PACKAGING/NXNATIVE NAME MATCHES ({len(named_candidates)}):"]
            for name, size in sorted(named_candidates):
                lines.append(f"  {size:>12}  {name}")

            lines += ["", f"NESTED ARCHIVES ({len(nested_archives)}):"]
            for name, size in sorted(nested_archives):
                lines.append(f"  {size:>12}  {name}")

            lines += ["", f"SOURCE MANIFESTS ({len(manifests)}):"]
            for name, size in manifests:
                lines.append(f"  {size:>12}  {name}")
                if size <= TEXT_LIMIT:
                    lines.append("  ----- MANIFEST CONTENT BEGIN -----")
                    raw = z.read(name)
                    try:
                        text = raw.decode("utf-8")
                    except UnicodeDecodeError:
                        text = raw.decode("utf-8", errors="replace")
                    lines.extend("  " + line for line in text.splitlines())
                    lines.append("  ----- MANIFEST CONTENT END -----")
                else:
                    lines.append(f"  Manifest too large to print ({size} bytes); metadata only.")

            lines += ["", "FIRST 250 ARCHIVE PATHS:"]
            for name, size in sorted(all_paths)[:250]:
                lines.append(f"  {size:>12}  {name}")

    except (zipfile.BadZipFile, OSError, RuntimeError, KeyError) as e:
        print(f"ZIP READ ERROR: {e}", file=sys.stderr)
        return 4

    out = Path(args.out).expanduser()
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines[:35]))
    print(f"\nFull scan report: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
