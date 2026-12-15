#!/bin/bash
# Download the ArcaneLantern repositories listed in the A1 report
# (a1-arcanelantern-REPORT.ru.md / .md in this folder), GitHub scan series of 2026-12-03.
# Priority 1 (4) + priority 2 (4) + a7s (small, the minimal-patch reference).
#
# Usage:
#   ./download_a1_arcanelantern.sh <destination-dir>
#   Z50_SOURCES_DIR=<destination-dir> ./download_a1_arcanelantern.sh
#
# The destination directory is REQUIRED: pass it as the first argument or set
# the Z50_SOURCES_DIR environment variable. Repos are cloned shallowly
# (depth 1) into <destination>/<folder>; existing folders are skipped.
set -u

if [ "$#" -ge 1 ]; then
  DEST="$1"
elif [ -n "${Z50_SOURCES_DIR:-}" ]; then
  DEST="$Z50_SOURCES_DIR"
else
  echo "ERROR: no destination directory given." >&2
  echo "Usage: $0 <destination-dir>" >&2
  echo "   or: Z50_SOURCES_DIR=<destination-dir> $0" >&2
  exit 1
fi
if [ ! -d "$DEST" ]; then
  echo "ERROR: destination directory does not exist: $DEST (create it first)" >&2
  exit 1
fi

log() { echo "$(date +%H:%M:%S) $*"; }

clone() {
  url="$1"; dir="$2"
  if [ -d "$DEST/$dir" ]; then log "SKIP (exists): $dir"; return; fi
  log "CLONE: $url -> $dir"
  if git clone --depth 1 --single-branch "$url" "$DEST/$dir" >/dev/null 2>&1; then
    log "OK: $dir"
  else
    log "FAIL: $dir ($url)"
  fi
}

# --- Priority 1 ---
clone https://github.com/ArcaneLantern/fx2-open-gate-test.git   "arcanelantern_fx2-open-gate-test"
clone https://github.com/ArcaneLantern/a7iv-open-gate-test.git  "arcanelantern_a7iv-open-gate-test"
clone https://github.com/ArcaneLantern/a6700-open-gate-test.git "arcanelantern_a6700-open-gate-test"
clone https://github.com/ArcaneLantern/fx30-open-gate-test.git  "arcanelantern_fx30-open-gate-test"

# --- Priority 2 ---
clone https://github.com/ArcaneLantern/zve1-open-gate-test.git   "arcanelantern_zve1-open-gate-test"
clone https://github.com/ArcaneLantern/a7iii-open-gate-test.git  "arcanelantern_a7iii-open-gate-test"
clone https://github.com/ArcaneLantern/a7siii-open-gate-test.git "arcanelantern_a7siii-open-gate-test"
clone https://github.com/ArcaneLantern/a1ii-open-gate-test.git   "arcanelantern_a1ii-open-gate-test"

# --- Bonus: the minimal-patch reference (2 bytes -> 3:2) ---
clone https://github.com/ArcaneLantern/a7s-open-gate-test.git    "arcanelantern_a7s-open-gate-test"

log "=== DONE (A1 list) ==="
