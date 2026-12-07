#!/data/data/com.termux/files/usr/bin/bash
set -Eeuo pipefail

RELEASE_URL="https://github.com/sinxzinho97/N-Plus-Recomp/releases/download/v3.7.0/N-Plus-Recomp-3.7.0-windows-x64.zip"
EXPECTED_SHA256="7d330c3b780a0c844e2fef2215913bd739e33214234d395a262cfd84b8c80136"
AUDIT_TOOL_URL="https://raw.githubusercontent.com/eduaguiar122/N-Plus-Recomp-DQXI-SGSR2/d87662d3a58c8eeda88c0228253f920f6b6377b7/tools/audit_nplus_370_windows_zip.py"

DOWNLOAD_ROOT="$HOME/storage/shared/Download"
WORK="$DOWNLOAD_ROOT/NPLUS_370_AUDIT"
ZIP="$WORK/N-Plus-Recomp-3.7.0-windows-x64.zip"
PART="$ZIP.part"
AUDIT_TOOL="$WORK/audit_nplus_370_windows_zip.py"
REPORT="$WORK/NPLUS_370_WINDOWS_INVENTORY.txt"

fail() {
  printf '\nSTOP: %s\n' "$*" >&2
  exit 1
}

if [[ ! -d "$DOWNLOAD_ROOT" ]]; then
  fail "shared Download folder missing. Run termux-setup-storage, grant Files permission, then rerun this script."
fi

if ! command -v pkg >/dev/null 2>&1; then
  fail "Termux package manager not found."
fi
if ! command -v curl >/dev/null 2>&1; then
  pkg install curl -y
fi
if ! command -v python3 >/dev/null 2>&1; then
  pkg install python -y
fi
command -v sha256sum >/dev/null 2>&1 || fail "sha256sum not found."

mkdir -p "$WORK"

if [[ -f "$ZIP" ]]; then
  ACTUAL="$(sha256sum "$ZIP" | awk '{print $1}')"
  [[ "$ACTUAL" == "$EXPECTED_SHA256" ]] || fail "existing ZIP has an unexpected hash; preserved at $ZIP"
  printf 'Existing ZIP already verified: %s\n' "$ZIP"
else
  FREE_KB="$(df -Pk "$WORK" | awk 'NR==2 {print $4}')"
  [[ "$FREE_KB" =~ ^[0-9]+$ ]] || fail "could not determine free storage."
  (( FREE_KB >= 750000 )) || fail "less than 750 MB free in shared storage; no download started."
  printf 'Downloading official Windows 3.7.0 ZIP (about 638 MB)...\n'
  curl --fail --location --retry 3 --retry-delay 2 --connect-timeout 30 \
    --progress-bar --output "$PART" "$RELEASE_URL"
  ACTUAL="$(sha256sum "$PART" | awk '{print $1}')"
  [[ "$ACTUAL" == "$EXPECTED_SHA256" ]] || fail "download SHA-256 mismatch; partial file preserved at $PART"
  mv "$PART" "$ZIP"
  printf 'ZIP SHA-256 verified.\n'
fi

printf 'Downloading read-only inventory tool...\n'
curl --fail --location --retry 3 --retry-delay 2 --connect-timeout 30 \
  --silent --show-error --output "$AUDIT_TOOL" "$AUDIT_TOOL_URL"
python3 "$AUDIT_TOOL" "$ZIP" --report "$REPORT"

printf '\nINVENTORY COMPLETE\nZIP: %s\nREPORT: %s\n' "$ZIP" "$REPORT"
printf 'No archive member was extracted or executed.\n'
