#!/bin/bash
# Download the repositories listed in the A3 report (the "nikon" search;
# a3-nikon-search-REPORT.ru.md / .md in this folder), GitHub scan series of 2026-12-03.
# P1 (5) -> P2 (4) -> P3 (11+2 optional) + refresh-pull of 12 existing clones.
#
# Usage:
#   ./download_a3_nikon.sh <destination-dir>
#   Z50_SOURCES_DIR=<destination-dir> ./download_a3_nikon.sh
#
# The destination directory is REQUIRED: pass it as the first argument or set
# the Z50_SOURCES_DIR environment variable. New repos are cloned shallowly
# (depth 1) into <destination>/<folder>; existing folders are skipped.
# Existing clones listed at the bottom get a fast-forward pull instead.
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

refresh() {
  d="$DEST/$1"
  if [ ! -d "$d/.git" ]; then log "SKIP (no git): $1"; return; fi
  log "PULL: $1"
  if git -C "$d" pull --ff-only >/dev/null 2>&1; then
    log "OK-PULL: $1"
  else
    log "FAIL-PULL: $1"
  fi
}

# --- Priority 1: our camera / SAPP / container ---
clone https://github.com/Origami-Forever/nikon-z50-3x3-grid.git  "Origami-Forever_nikon-z50-3x3-grid"
clone https://github.com/11ly322/nextz5-fw.git                   "11ly322_nextz5-fw"
clone https://github.com/WonderLantern/z5-sapp-rescue.git        "WonderLantern_z5-sapp-rescue"
clone https://github.com/WonderLantern/z30-sapp.git              "WonderLantern_z30-sapp"
clone https://github.com/Plena258/Plena258-NIKON-Z6-BIN-restore.git "Plena258_Plena258-NIKON-Z6-BIN-restore"

# --- Priority 2: emulators / open gate / RAW video / bitrate ---
clone https://github.com/WonderLantern/z63-qemu.git              "WonderLantern_z63-qemu"
clone https://github.com/WonderLantern/zr-qemu.git               "WonderLantern_zr-qemu"
clone https://github.com/Anasshlaibi/nikon-zr-opengate-lab.git   "Anasshlaibi_nikon-zr-opengate-lab"
clone https://github.com/papepopa/d7200fw.git                    "papepopa_d7200fw"

# --- Priority 3: RE methods / quality / SDK samples ---
clone https://github.com/Narrowcat/FReLIT-CMOS.git               "Narrowcat_FReLIT-CMOS"
clone https://github.com/cskx097986/nikon-d5300-firmware-patch.git "cskx097986_nikon-d5300-firmware-patch"
clone https://github.com/aiaadikari-glitch/coolpix-p600-re.git   "aiaadikari-glitch_coolpix-p600-re"
clone https://github.com/South-Bridge/z8-single-point-subject-detection.git "South-Bridge_z8-single-point-subject-detection"
clone https://github.com/mouseos/nikon-coolpix-b500-research.git "mouseos_nikon-coolpix-b500-research"
clone https://github.com/iampaulc/open-camera-firmware.git       "iampaulc_open-camera-firmware"
clone https://github.com/Ackermancxy/z8-negative-auto.git       "Ackermancxy_z8-negative-auto"
clone https://github.com/WonderLantern/wonder-lantern-z7.git     "WonderLantern_wonder-lantern-z7"
clone https://github.com/tylermcm/nikon-z7-extensions.git        "tylermcm_nikon-z7-extensions"
clone https://github.com/andreasmalataras/D700-Manual-focus-Trap.git "andreasmalataras_D700-Manual-focus-Trap"
clone https://github.com/PuzzleFF/zfc-shutter-converter.git      "PuzzleFF_zfc-shutter-converter"
clone https://github.com/daqwankoenig/nikon-coolpix-research.git "daqwankoenig_nikon-coolpix-research"

# --- Optional ---
clone https://github.com/FenchylFeng/z7-qemu.git                 "FenchylFeng_z7-qemu"
clone https://github.com/jpereiranet/nef-inject.git              "jpereiranet_nef-inject"

# --- Updates of existing clones (major changes since 2026-11-22) ---
refresh "JKWTCN_z7ii-extensions"
refresh "XinmiaoZhao_NikonFirmwarePatch"
refresh "WonderLantern_wonder-lantern-z30"
refresh "WonderLantern_wonder-lantern-z5"
refresh "WonderLantern_z5-qemu"
refresh "abaeyens_qemu-expeed"
refresh "LuoStickmin_D780-QEMU"
refresh "LuoStickmin_D850-QEMU"
refresh "PuzzleFF_zfc-patchkit"
refresh "Findefor_Z6ModKit"
refresh "PIPA12344_Fenestra-Z8-C311-source"
refresh "YCX81_z8-qemu"

log "=== DONE (A3 list) ==="
