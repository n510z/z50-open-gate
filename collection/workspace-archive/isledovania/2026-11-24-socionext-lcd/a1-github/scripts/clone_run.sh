#!/usr/bin/env bash
# Shallow-clone runner. usage: clone_run.sh LIST LOG
# LIST lines:  full|Owner/repo        -> git clone --depth 1 --no-tags
#              tree|Owner/repo        -> blobless, no checkout (tree listing only)
# Existing target dirs are skipped (never modified). Nothing is ever deleted.
SRC="Z:/proshivka/mv10/sources"
G="git -c safe.directory=*"
LIST="$1"; LOG="$2"
while IFS= read -r line; do
  line="${line%$'\r'}"
  [ -z "$line" ] && continue
  case "$line" in \#*) continue;; esac
  mode="${line%%|*}"; rest="${line#*|}"
  repo="${rest%%|*}"
  dir="$SRC/${repo//\//_}"
  if [ -e "$dir" ]; then
    echo "EXISTS|$repo|$dir" >> "$LOG"; continue
  fi
  url="https://github.com/$repo.git"
  t0=$(date +%s)
  case "$mode" in
    full)  timeout 480 $G clone --depth 1 --no-tags "$url" "$dir" >/dev/null 2>"$LOG.$$.err"; rc=$? ;;
    tree)  timeout 300 $G clone --depth 1 --no-tags --filter=blob:none --no-checkout "$url" "$dir" >/dev/null 2>"$LOG.$$.err"; rc=$? ;;
    *) rc=99 ;;
  esac
  t1=$(date +%s)
  if [ $rc -eq 0 ]; then
    sz=$(du -sk "$dir" 2>/dev/null | cut -f1)
    head=$(GIT_DIR="$dir/.git" $G log -1 --format='%h %cd' --date=short 2>/dev/null)
    echo "OK|$mode|$repo|$dir|${sz}KB|$((t1-t0))s|$head" >> "$LOG"
  else
    msg=$(tail -c 300 "$LOG.$$.err" 2>/dev/null | tr '\n' ' ')
    echo "FAIL|$mode|$repo|$dir|rc=$rc|$((t1-t0))s|$msg" >> "$LOG"
    [ -e "$dir" ] && echo "LEFTOVER|$dir" >> "$LOG"
  fi
  rm -f "$LOG.$$.err"
done < "$LIST"
echo "CLONE RUN DONE" >> "$LOG"
