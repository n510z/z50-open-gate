#!/usr/bin/env bash
# Second pass: curl-based downloads (Wayback raw + live press releases) with %%EOF check and resume.
OUT="Z:/proshivka/isledovania/2026-11-24-socionext-lcd/a1-github/datasheets"
CDX="Z:/proshivka/isledovania/2026-11-24-socionext-lcd/a6-docs/lists/cdx-socionextus-pdf.txt"
TMP="/c/Users/admin/AppData/Local/Temp/a1ds2"
mkdir -p "$TMP" "$OUT/txt"
UA="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36"
LIST="$OUT/LIST-2.md"
: > "$LIST"

get() {
  local name="$1" url="$2" f="$TMP/$1" ok=0 rc=0 i sz=0 code=""
  rm -f "$f"
  for i in 1 2 3; do
    curl -s -L --retry 1 --retry-delay 3 -m 240 -C - -A "$UA" -H "Accept: application/pdf,*/*" -o "$f" "$url" 2>/dev/null
    rc=$?
    if [ -s "$f" ] && head -c 1024 "$f" | grep -q "%PDF" && tail -c 4096 "$f" | grep -q "%%EOF"; then
      ok=1; break
    fi
    if [ -s "$f" ] && ! head -c 1024 "$f" | grep -q "%PDF"; then
      rm -f "$f"
    else
      sleep 2
    fi
  done
  [ -f "$f" ] && sz=$(stat -c %s "$f")
  if [ $ok -eq 1 ]; then
    if pdftotext -enc UTF-8 "$f" "$TMP/$name.txt" 2>/dev/null && [ -s "$TMP/$name.txt" ]; then
      cp -f "$f" "$OUT/$name"
      cp -f "$TMP/$name.txt" "$OUT/txt/$name.txt"
      echo "| OK | $name | $sz | $(wc -c < "$TMP/$name.txt") | $url | |" >> "$LIST"
      echo "OK      $name $sz"
    else
      echo "| NOTEXT | $name | $sz | 0 | $url | PDF complete, pdftotext gave nothing (image-only?) |" >> "$LIST"
      echo "NOTEXT  $name $sz"
    fi
  else
    code=$(curl -s -L -m 60 -A "$UA" -o /dev/null -w '%{http_code}' "$url" 2>/dev/null | tail -c 3)
    echo "| FAIL | $name | $sz | 0 | $url | curl rc=$rc http=$code, no EOF marker |" >> "$LIST"
    echo "FAIL    $name $sz rc=$rc http=$code"
  fi
}

for name in Socionext_Milbeaut_Final_12-01-15_web.pdf 360_OmniView_AppNote.pdf Socionext_360_Omniview.pdf \
            MB86M24_M25_M26_datasheet.pdf MB86M24_M25_M26_Product_Specifications.pdf \
            MB86M24_M25_M26_Low-delay_Encoding_Specifications.pdf Foxconn-Socionext-Hailo_demo-overview.pdf; do
  line=$(grep -F "/$name " "$CDX" | awk '$3==200' | tail -1)
  ts=$(echo "$line" | awk '{print $2}')
  url=$(echo "$line" | awk '{print $1}')
  if [ -z "$ts" ]; then echo "NO-CDX  $name"; continue; fi
  get "$name" "https://web.archive.org/web/${ts}id_/$url"
done

get sn_pr20171002_01e_Socionext_Collaborates_with_GoPro_on_GP1.pdf "https://www.socionext.com/cn/pr/sn_pr20171002_01e.pdf"
get sn_pr20151022_01e_Milbeaut_MB86S27.pdf "https://www.socionext.com/en/pr/sn_pr20151022_01e.pdf"
get sn_pr20180320_01e.pdf "https://www.socionext.com/en/pr/sn_pr20180320_01e.pdf"
get sn_pr20180928_01e.pdf "https://www.socionext.com/en/pr/sn_pr20180928_01e.pdf"
get sn_pr20190717_01e.pdf "https://www.socionext.com/en/pr/sn_pr20190717_01e.pdf"
get sn_pr20170411_01e_Milbeaut_SC2000_new_Milbeaut_image_processor.pdf "https://www.socionext.com/en/pr/sn_pr20170411_01e.pdf"
get sn_pr20170719_01e_360_degree_camera.pdf "https://www.socionext.com/en/pr/sn_pr20170719_01e.pdf"
echo "PASS2 DONE"
