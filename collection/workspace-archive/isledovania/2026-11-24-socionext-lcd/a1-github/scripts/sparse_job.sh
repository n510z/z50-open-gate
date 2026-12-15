#!/usr/bin/env bash
# Finish tree-only / interrupted clones: do the real work on the local disk (fast), then copy the
# result into the folder already created by us in mv10\sources (robocopy /E, never deletes anything).
# usage: sparse_job.sh LOGFILE
T="/c/Users/admin/AppData/Local/Temp/a1sparse"
S="Z:/proshivka/mv10/sources"
LOG="$1"
RCL="${LOG%.txt}.robocopy.txt"
mkdir -p "$T"
step() { echo "[$(date '+%H:%M:%S')] $*" >> "$LOG"; }

rc_copy() {
  local sw dw rc t0
  sw=$(cygpath -w "$1"); dw=$(cygpath -w "$2")
  t0=$(date +%s)
  MSYS_NO_PATHCONV=1 robocopy "$sw" "$dw" /E /R:2 /W:2 /MT:16 /NFL /NDL /NP /NJH >> "$RCL" 2>&1
  rc=$?
  [ $rc -ge 8 ] && return $rc
  return 0
}

pick() { # $1 = job name; rest = steps already done -> skip
  :
}

# ---- 1) RdWing/Fenestra: three fork-only branches, shallow
if [ ! -f "$T/.done_fenestra" ]; then
  step "Fenestra: clone branches (temp)"
  rm -rf "$T/RdWing_Fenestra"
  git clone --depth 1 --no-tags -b z63-c201-port https://github.com/RdWing/Fenestra.git "$T/RdWing_Fenestra" >> "$LOG" 2>&1
  git -C "$T/RdWing_Fenestra" fetch --depth 1 --no-tags origin \
      wip/z63-video-modules-fork-20261110:refs/heads/wip/z63-video-modules-fork-20261110 \
      codex/zf-c301-link81:refs/heads/codex/zf-c301-link81 >> "$LOG" 2>&1
  step "Fenestra: branches: $(git -C "$T/RdWing_Fenestra" branch -a 2>/dev/null | tr '\n' ' ')"
  if [ ! -e "$S/RdWing_Fenestra" ]; then
    step "Fenestra: robocopy -> sources/RdWing_Fenestra"
    rc_copy "$T/RdWing_Fenestra" "$S/RdWing_Fenestra"; step "Fenestra: robocopy rc=$?"
  else
    step "Fenestra: target already exists, copy skipped"
  fi
  touch "$T/.done_fenestra"
fi

# ---- 2) GRKit: cone sparse checkout without web/ and effects/ (assets)
if [ ! -f "$T/.done_grkit" ]; then
  step "GRKit: blobless sparse clone (temp)"
  rm -rf "$T/ahonn_GRKit"
  git clone --depth 1 --no-tags --filter=blob:none --sparse https://github.com/ahonn/GRKit.git "$T/ahonn_GRKit" >> "$LOG" 2>&1
  git -C "$T/ahonn_GRKit" sparse-checkout set crates docs fastboot modules resources runtime tests scripts >> "$LOG" 2>&1
  step "GRKit: temp files: $(find "$T/ahonn_GRKit" -path '*/.git' -prune -o -type f -print | wc -l)"
  rc_copy "$T/ahonn_GRKit" "$S/ahonn_GRKit"; step "GRKit: robocopy rc=$?"
  touch "$T/.done_grkit"
fi

# ---- 3) OpenGoPro: only protobuf + tools + top-level (no demos)
if [ ! -f "$T/.done_ogp" ]; then
  step "OpenGoPro: blobless sparse clone (temp)"
  rm -rf "$T/gopro_OpenGoPro"
  git clone --depth 1 --no-tags --filter=blob:none --sparse https://github.com/gopro/OpenGoPro.git "$T/gopro_OpenGoPro" >> "$LOG" 2>&1
  git -C "$T/gopro_OpenGoPro" sparse-checkout set protobuf tools >> "$LOG" 2>&1
  rc_copy "$T/gopro_OpenGoPro" "$S/gopro_OpenGoPro"; step "OpenGoPro: robocopy rc=$?"
  touch "$T/.done_ogp"
fi

# ---- 4) PHDK: everything except the bundled gcc-arm-none-eabi toolchain
if [ ! -f "$T/.done_phdk" ]; then
  step "PHDK: blobless sparse clone (temp)"
  rm -rf "$T/i-am-shodan_PHDK"
  git clone --depth 1 --no-tags --filter=blob:none --sparse https://github.com/i-am-shodan/PHDK.git "$T/i-am-shodan_PHDK" >> "$LOG" 2>&1
  git -C "$T/i-am-shodan_PHDK" sparse-checkout set FWPatches include build-scripts tools PHDK firmware >> "$LOG" 2>&1
  rc_copy "$T/i-am-shodan_PHDK" "$S/i-am-shodan_PHDK"; step "PHDK: robocopy rc=$?"
  touch "$T/.done_phdk"
fi

# ---- 5) nikon-firmware-tools: full shallow clone (temp) then copy
if [ ! -f "$T/.done_nft" ]; then
  step "nikon-firmware-tools: shallow clone (temp)"
  rm -rf "$T/simeonpilgrim_nikon-firmware-tools"
  git clone --depth 1 --no-tags https://github.com/simeonpilgrim/nikon-firmware-tools.git "$T/simeonpilgrim_nikon-firmware-tools" >> "$LOG" 2>&1
  step "nikon-firmware-tools: temp size $(du -sm "$T/simeonpilgrim_nikon-firmware-tools" | cut -f1) MB"
  rc_copy "$T/simeonpilgrim_nikon-firmware-tools" "$S/simeonpilgrim_nikon-firmware-tools"; step "nikon-firmware-tools: robocopy rc=$?"
  touch "$T/.done_nft"
fi

# ---- 6) Z5II research: only text dirs (evidence/ has 5516 files, stays out)
if [ ! -f "$T/.done_z5ii" ]; then
  step "Z5II: blobless sparse clone (temp)"
  rm -rf "$T/He0xD4C0_Nikon_Z5_2-firmware-research"
  git clone --depth 1 --no-tags --filter=blob:none --sparse https://github.com/He0xD4C0/Nikon_Z5_2-firmware-research.git "$T/He0xD4C0_Nikon_Z5_2-firmware-research" >> "$LOG" 2>&1
  git -C "$T/He0xD4C0_Nikon_Z5_2-firmware-research" sparse-checkout set research audit labs notes refs tools samples >> "$LOG" 2>&1
  rc_copy "$T/He0xD4C0_Nikon_Z5_2-firmware-research" "$S/He0xD4C0_Nikon_Z5_2-firmware-research"; step "Z5II: robocopy rc=$?"
  touch "$T/.done_z5ii"
fi

# ---- 7) z62_qemu: full checkout (temp) then copy (12.6k files, slowest -> last)
if [ ! -f "$T/.done_z62" ]; then
  step "z62_qemu: shallow clone (temp)"
  rm -rf "$T/Fly-beep-256_z62_qemu"
  git clone --depth 1 --no-tags https://github.com/Fly-beep-256/z62_qemu.git "$T/Fly-beep-256_z62_qemu" >> "$LOG" 2>&1
  step "z62_qemu: temp size $(du -sm "$T/Fly-beep-256_z62_qemu" | cut -f1) MB"
  rc_copy "$T/Fly-beep-256_z62_qemu" "$S/Fly-beep-256_z62_qemu"; step "z62_qemu: robocopy rc=$?"
  touch "$T/.done_z62"
fi
step "SPARSE JOB DONE"
