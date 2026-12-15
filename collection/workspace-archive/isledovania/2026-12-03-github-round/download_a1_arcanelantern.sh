#!/bin/bash
# Скачивание репозиториев ArcaneLantern по отчёту A1, раунд 2026-12-03
# Приоритет 1 (4) + приоритет 2 (4) + a7s (маленький, эталон минимального патча).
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

# --- Приоритет 1 ---
clone https://github.com/ArcaneLantern/fx2-open-gate-test.git   "arcanelantern_fx2-open-gate-test"
clone https://github.com/ArcaneLantern/a7iv-open-gate-test.git  "arcanelantern_a7iv-open-gate-test"
clone https://github.com/ArcaneLantern/a6700-open-gate-test.git "arcanelantern_a6700-open-gate-test"
clone https://github.com/ArcaneLantern/fx30-open-gate-test.git  "arcanelantern_fx30-open-gate-test"

# --- Приоритет 2 ---
clone https://github.com/ArcaneLantern/zve1-open-gate-test.git   "arcanelantern_zve1-open-gate-test"
clone https://github.com/ArcaneLantern/a7iii-open-gate-test.git  "arcanelantern_a7iii-open-gate-test"
clone https://github.com/ArcaneLantern/a7siii-open-gate-test.git "arcanelantern_a7siii-open-gate-test"
clone https://github.com/ArcaneLantern/a1ii-open-gate-test.git   "arcanelantern_a1ii-open-gate-test"

# --- Бонус: эталон минимального патча (2 байта -> 3:2) ---
clone https://github.com/ArcaneLantern/a7s-open-gate-test.git    "arcanelantern_a7s-open-gate-test"

log "=== DONE (A1 list) ==="
