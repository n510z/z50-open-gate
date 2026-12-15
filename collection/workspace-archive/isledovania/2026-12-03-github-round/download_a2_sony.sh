#!/bin/bash
# Скачивание репозиторий по отчёту A2 (Sony/Sigma/Fujifilm), раунд 2026-12-03
# Приоритеты A (11) -> B (10) -> C (3). depth=1, последовательно.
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

# --- Приоритет A ---
clone https://github.com/Erlla/sony-a7m4-custom-firmware.git            "Erlla_--_sony-a7m4-custom-firmware"
clone https://github.com/Hearts-Ace/sony-a7r5-custom-firmware.git       "Hearts-Ace_--_sony-a7r5-custom-firmware"
clone https://github.com/DavidBuchanan314/ILCE-7M4-RE.git               "DavidBuchanan314_--_ILCE-7M4-RE"
clone https://github.com/DavidBuchanan314/Sony-ILCE-7M4-Linux.git       "DavidBuchanan314_--_Sony-ILCE-7M4-Linux"
clone https://github.com/jeromykovatana/opengate-studio.git             "jeromykovatana_opengate-studio"
clone https://github.com/leogenot/sony-a7m4-custom-firmware-open-gate.git "leogenot_--_sony-a7m4-custom-firmware-open-gate"
clone https://github.com/matheusbgodoi/sony-a6700-open-suite.git        "matheusbgodoi_--_sony-a6700-open-suite"
clone https://github.com/RebornTGW/Sony-Open-Gate-Lab.git               "RebornTGW_--_Sony-Open-Gate-Lab"
clone https://github.com/ma1co/OpenMemories-Docs.git                    "ma1co_OpenMemories-Docs"
clone https://github.com/ma1co/Sony-PMCA-RE.git                         "ma1co_Sony-PMCA-RE"
clone https://github.com/masterflai/pmca-re-reloaded.git                "masterflai_pmca-re-reloaded"

# --- Приоритет B ---
clone https://github.com/t2r05/fx30-senser-map.git                      "t2r05_fx30-senser-map"
clone https://github.com/Lincan19540/fx30-firmware-research.git         "Lincan19540_--_fx30-firmware-research"
clone https://github.com/Lost-week-1025/CXD90057-CST.git                "Lost-week-1025_CXD90057-CST"
clone https://github.com/PrintStructor/sony-cxd90014-swd-recovery.git   "PrintStructor_--_sony-cxd90014-swd-recovery"
clone https://github.com/knowXD/nex7-firmware-research.git              "knowXD_--_nex7-firmware-research"
clone https://github.com/Kagander/a6000-Mods.git                        "Kagander_a6000-Mods"
clone https://github.com/1219864497a-tech/A7R3A-Expanded-Menu-P5.git    "1219864497a-tech_A7R3A-Expanded-Menu-P5"
clone https://github.com/3376135811-prog/A7R3-BionzX-cRAW-Research.git  "3376135811-prog_A7R3-BionzX-cRAW-Research"
clone https://github.com/Itinerary200/a7m4-lut.git                      "Itinerary200_a7m4-lut"
clone https://github.com/soralis0912/sony-a7cii-open-gate-test.git      "soralis0912_--_sony-a7cii-open-gate-test"

# --- Приоритет C (Sigma/Fujifilm) ---
clone https://github.com/gueipul/sigma-fp-l-opengate-cinemod.git        "gueipul_--_sigma-fp-l-opengate-cinemod"
clone https://github.com/jhihhe/Jhih-FilmLab.git                        "jhihhe_Jhih-FilmLab"
clone https://github.com/fujihack/fujihack.git                          "fujihack_fujihack"

log "=== DONE (A2 list) ==="
