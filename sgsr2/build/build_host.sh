#!/usr/bin/env bash
# Reproducible build of the DQXI S SGSR 2 engine (libdmhost.so) from the official N+ Recomp release + this patch.
#
#   sgsr2/build/build_host.sh [3.7.6|3.7.0] [--symbols|--debug]
#
#   (none)     release: optimized, stripped, DM_RELEASE (the rev .3 release engine, sha256 3e7eeec9... for 3.7.6)
#   --symbols  the same release build compiled with -g as well: libdmhost.so stripped + libdmhost.so.debug (same GNU build ID; 3.7.6 only).
#              The installed library is optimized like the release; the .debug file stays on the PC / in the Actions artifact for LLDB.
#   --debug    -O2 with debug information inside, no DM_RELEASE (DM_CTL works). Never for performance measurements.
#
# 1. downloads the official N+ Windows release ZIP (public GitHub release) and checks its SHA-256;
# 2. extracts ONLY N-Plus-Recomp/nxnative/ (sources; nothing from the ZIP is executed except N+'s own build.py);
# 3. applies sgsr2/patches/nplus-<version>-sgsr2.patch;
# 4. builds with Android NDK r27c (the revision N+ pins in porter/toolchain.py), downloading it if NDK is unset;
# 5. prints the hashes and checks that game_profile.h equals the profile_h of the official DQXI template.
#
# Output: $WORK/out-<version>-<release|release-symbols|debug>/libdmhost.so (default WORK=./_sgsr2_build). Never commit it.
# Needs: bash, curl, unzip, python3, git (for git apply). Linux x86-64 or ARM64 with an NDK for it.
set -Eeuo pipefail
VERSION="${1:-3.7.6}"; MODE=release
case "${2:-}" in
  '') ;;
  --debug) MODE=debug ;;
  --symbols) MODE=release-symbols; [[ "$VERSION" == 3.7.6 ]] || { echo "--symbols needs the 3.7.6 patch" >&2; exit 2; } ;;
  *) echo "unknown option: $2 (use --symbols or --debug)" >&2; exit 2 ;;
esac
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORK="${WORK:-$PWD/_sgsr2_build}"
case "$VERSION" in
  3.7.6) ZIP_SHA=435c21c4c413f0c47077e53d8728d28e00c509ce2a6f5d7e78daab676a2ecf77 ;;
  3.7.0) ZIP_SHA=7d330c3b780a0c844e2fef2215913bd739e33214234d395a262cfd84b8c80136 ;;
  *) echo "unsupported N+ version: $VERSION" >&2; exit 2 ;;
esac
PROFILE_H=44f87aee257569aabde9cb40d35024b083148b8e7ae7619cfc73af5682089bf1   # catalog.json profile_h of 01006C300E9F0000 (3.7.0 and 3.7.6)
NDK_ZIP_SHA1=090e8083a715fdb1a3e402d0763c388abb03fb4e                       # android-ndk-r27c-linux.zip (repository2-3.xml)
ZIP="N-Plus-Recomp-${VERSION}-windows-x64.zip"
URL="https://github.com/sinxzinho97/N-Plus-Recomp/releases/download/v${VERSION}/${ZIP}"
PATCH="$HERE/../patches/nplus-${VERSION}-sgsr2.patch"
mkdir -p "$WORK"

if [[ ! -f "$WORK/$ZIP" ]] || ! echo "$ZIP_SHA  $WORK/$ZIP" | sha256sum -c --quiet - 2>/dev/null; then
  echo "downloading $URL"
  curl -fL --retry 4 -o "$WORK/$ZIP.partial" "$URL"
  mv "$WORK/$ZIP.partial" "$WORK/$ZIP"
fi
echo "$ZIP_SHA  $WORK/$ZIP" | sha256sum -c - || { echo "release ZIP hash mismatch" >&2; exit 1; }

SRC="$WORK/src-$VERSION"
rm -rf "$SRC"; mkdir -p "$SRC"
python3 -I "$HERE/safe_extract.py" "$WORK/$ZIP" "$SRC" N-Plus-Recomp/nxnative/
(cd "$SRC/N-Plus-Recomp" && git apply --whitespace=nowarn "$PATCH")
echo "patch applied: $(sha256sum "$PATCH" | cut -d' ' -f1)  $(basename "$PATCH")"

if [[ -z "${NDK:-}" ]]; then
  NDK="$WORK/android-ndk-r27c"
  if [[ ! -f "$NDK/source.properties" ]]; then
    curl -fL --retry 4 -o "$WORK/ndk.zip.partial" https://dl.google.com/android/repository/android-ndk-r27c-linux.zip
    echo "$NDK_ZIP_SHA1  $WORK/ndk.zip.partial" | sha1sum -c - || { echo "NDK hash mismatch" >&2; exit 1; }
    (cd "$WORK" && unzip -q ndk.zip.partial && rm -f ndk.zip.partial)
  fi
fi
grep -q 'Pkg.Revision = 27.2.12479018' "$NDK/source.properties" || echo "WARNING: not NDK r27c (27.2.12479018); the build may differ" >&2

OUT="$WORK/out-$VERSION-$MODE"
ARGS=(--game 01006C300E9F0000 --lib --ndk "$NDK" --out "$OUT")
[[ "$MODE" == release ]] && ARGS+=(--release)
[[ "$MODE" == release-symbols ]] && ARGS+=(--release --symbols)
(cd "$SRC/N-Plus-Recomp/nxnative/dm/android" && python3 build.py "${ARGS[@]}")

GOT_PROFILE="$(sha256sum "$OUT/gen/01006C300E9F0000/game_profile.h" | cut -d' ' -f1)"
echo "libdmhost.so  $(sha256sum "$OUT/libdmhost.so" | cut -d' ' -f1)  $(stat -c %s "$OUT/libdmhost.so") bytes"
echo "game_profile.h $GOT_PROFILE"
if [[ "$GOT_PROFILE" != "$PROFILE_H" ]]; then echo "profile_h differs from the official DQXI template: do not install" >&2; exit 1; fi
grep -q 'DM_ANDROID_SGSR2 "fs=' "$OUT/gen/01006C300E9F0000/android_profile.h" || { echo "SGSR 2 profile row missing" >&2; exit 1; }
python3 -I "$HERE/../device/dqxi_sgsr2_apk.py" check-host --host "$OUT/libdmhost.so" || { echo "the engine lacks the SGSR 2 / DQXI profile markers" >&2; exit 1; }
if [[ "$MODE" == release-symbols ]]; then
  python3 -I "$HERE/elf_check.py" pair "$OUT/libdmhost.so" "$OUT/libdmhost.so.debug" || { echo "libdmhost.so.debug does not pair with libdmhost.so" >&2; exit 1; }
  echo "libdmhost.so.debug  $(sha256sum "$OUT/libdmhost.so.debug" | cut -d' ' -f1)  $(stat -c %s "$OUT/libdmhost.so.debug") bytes"
fi
echo "OK: $OUT/libdmhost.so"
