#!/bin/bash
# Скачивание репозиториев по отчёту A3 (nikon-поиск), раунд 2026-12-03
# P1 (5) -> P2 (4) -> P3 (11+2 опц.) + refresh-pull 12 существующих.
set -u
DEST="Z:/proshivka/mv10/sources"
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

# --- Приоритет 1: наша камера / SAPP / контейнер ---
clone https://github.com/Origami-Forever/nikon-z50-3x3-grid.git  "Origami-Forever_nikon-z50-3x3-grid"
clone https://github.com/11ly322/nextz5-fw.git                   "11ly322_nextz5-fw"
clone https://github.com/WonderLantern/z5-sapp-rescue.git        "WonderLantern_z5-sapp-rescue"
clone https://github.com/WonderLantern/z30-sapp.git              "WonderLantern_z30-sapp"
clone https://github.com/Plena258/Plena258-NIKON-Z6-BIN-restore.git "Plena258_Plena258-NIKON-Z6-BIN-restore"

# --- Приоритет 2: эмуляторы / open gate / RAW-видео / битрейт ---
clone https://github.com/WonderLantern/z63-qemu.git              "WonderLantern_z63-qemu"
clone https://github.com/WonderLantern/zr-qemu.git               "WonderLantern_zr-qemu"
clone https://github.com/Anasshlaibi/nikon-zr-opengate-lab.git   "Anasshlaibi_nikon-zr-opengate-lab"
clone https://github.com/papepopa/d7200fw.git                    "papepopa_d7200fw"

# --- Приоритет 3: RE-методы / качество / SDK-образцы ---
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

# --- Опциональные ---
clone https://github.com/FenchylFeng/z7-qemu.git                 "FenchylFeng_z7-qemu"
clone https://github.com/jpereiranet/nef-inject.git              "jpereiranet_nef-inject"

# --- Обновления существующих (крупное с 22.11) ---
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
