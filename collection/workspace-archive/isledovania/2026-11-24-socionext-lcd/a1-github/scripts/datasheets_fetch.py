#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Download Socionext datasheet candidates (Wayback + live site) into a1-github\\datasheets.

  python -I datasheets_fetch.py            # download + hash-compare + pdftotext + LIST.md
Temp files go to C:\\Users\\admin\\AppData\\Local\\Temp\\a1ds (fast local disk), results are copied to Z:.
Nothing is ever deleted from Z:. Max 2 attempts per URL, 40 s timeout, browser User-Agent.
"""
import hashlib
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
A1 = r"Z:\proshivka\isledovania\2026-11-24-socionext-lcd\a1-github"
CDX = r"Z:\proshivka\isledovania\2026-11-24-socionext-lcd\a6-docs\lists\cdx-socionextus-pdf.txt"
LOCAL_DIRS = [r"Z:\proshivka\mv10\socionext-docs\pdf", r"Z:\proshivka\mv10\socionext-docs\downloads"]
OUT = os.path.join(A1, "datasheets")
TXT = os.path.join(OUT, "txt")
TMP = r"C:\Users\admin\AppData\Local\Temp\a1ds"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36"

WANT = [  # basenames from the Wayback CDX list
    "Socionext_Milbeaut_Final_12-01-15_web.pdf", "socionext_flyer_M6M2_v1.2.pdf", "socionext_flyer_M7M_v1.2_-eng-2.pdf",
    "360_OmniView_AppNote.pdf", "Socionext_360_Omniview.pdf", "MB86M24_M25_M26_datasheet.pdf",
    "MB86M24_M25_M26_Product_Specifications.pdf", "MB86M24_M25_M26_Low-delay_Encoding_Specifications.pdf",
    "FS_SC2M50_AD04-00117-1E-1.pdf", "SC2002-M11S-Factsheet_2020-.pdf", "MB86M30_factsheet-07_2020.pdf",
    "MB86M30_factsheet_Jun-2018.pdf", "LSI-Line-up_AD04-00082-2E-2020-1-1.pdf", "Socionext_PlatformSoC_Catalog.pdf",
    "AD04-00085-1E.pdf", "AD04-00086-1E.pdf", "AD04-00087-1E.pdf", "AD04-00078-2E.pdf", "AD04-00129-4E-2020.pdf",
    "socionext_flyer_M12MO_v1.2_eng-2.pdf", "MB86M25_FactSheet.pdf", "Socionext_MB86M31_FS-1.pdf",
    "MB86M31-REB-M300_flyer_20160621.pdf", "Foxconn-Socionext-Hailo_demo-overview.pdf", "Socionext_booklet_092017.pdf",
    "8K4K-TV-Demodulator-LSI-FS_SC1501A.pdf",
    "SC1502A-Series-8K4K-TV-Demodulator-LSI-for-Japan-and-Europe-FS.pdf", "factsheet_Socionexte8-1.pdf", "s8-c21_fs.pdf",
]
# press releases and others: (filename, [candidate urls])
LIVE = [
    ("sn_pr20171002_01e_Socionext_Collaborates_with_GoPro_on_GP1.pdf", [
        "https://www.socionext.com/cn/pr/sn_pr20171002_01e.pdf", "https://www.socionext.com/en/pr/sn_pr20171002_01e.pdf",
        "https://www.socionext.com/tw/pr/sn_pr20171002_01e.pdf", "https://www.socionext.com/jp/pr/sn_pr20171002_01e.pdf",
        "https://www.eu.socionext.com/pr/sn_pr20171002_01e.pdf", "https://socionext.com/cn/pr/sn_pr20171002_01e.pdf"]),
    ("sn_pr20151022_01e_Milbeaut_MB86S27.pdf", [
        "https://www.socionext.com/en/pr/sn_pr20151022_01e.pdf", "https://www.socionext.com/cn/pr/sn_pr20151022_01e.pdf",
        "https://www.eu.socionext.com/pr/sn_pr20151022_01e.pdf", "https://socionext.com/en/pr/sn_pr20151022_01e.pdf"]),
    ("pr2017069_Socionext_Develops_New_Milbeaut_Processor_for_Security_Camera.pdf", [
        "https://www.eu.socionext.com/assets/files/pr2017069-socionext-develops-new-milbeaut-processor.pdf"]),
    ("sn_pr20180320_01e.pdf", ["https://www.socionext.com/en/pr/sn_pr20180320_01e.pdf", "https://www.socionext.com/cn/pr/sn_pr20180320_01e.pdf"]),
    ("sn_pr20180928_01e.pdf", ["https://www.socionext.com/en/pr/sn_pr20180928_01e.pdf", "https://www.socionext.com/cn/pr/sn_pr20180928_01e.pdf"]),
    ("sn_pr20190717_01e.pdf", ["https://www.socionext.com/en/pr/sn_pr20190717_01e.pdf", "https://www.socionext.com/cn/pr/sn_pr20190717_01e.pdf"]),
    ("leica_press_information_Collaboration_Leica_Socionext.pdf", [
        "https://leica-camera.com/sites/default/files/downloads/134488/Press%20information_Collaboration%20Leica_Socionext.pdf"]),
    ("sn_pr20170411_01e_Milbeaut_SC2000_new_Milbeaut_image_processor.pdf", [
        "https://www.socionext.com/en/pr/sn_pr20170411_01e.pdf", "https://www.socionext.com/cn/pr/sn_pr20170411_01e.pdf"]),
    ("sn_pr20170719_01e_360_degree_camera.pdf", ["https://www.socionext.com/tw/pr/sn_pr20170719_01e.pdf", "https://www.socionext.com/en/pr/sn_pr20170719_01e.pdf"]),
]


def fetch(url, tries=2, timeout=40):
    last = None
    for attempt in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/pdf,*/*;q=0.8",
                                                       "Accept-Language": "en-US,en;q=0.8"})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read(), resp.geturl()
        except urllib.error.HTTPError as exc:
            last = "HTTP %d" % exc.code
            if exc.code in (400, 401, 403, 404, 410, 451):
                break
        except Exception as exc:
            last = "%s: %s" % (type(exc).__name__, str(exc)[:80])
        if attempt + 1 < tries:
            time.sleep(3)
    raise RuntimeError(last or "failed")


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def local_hashes():
    res = {}
    for d in LOCAL_DIRS:
        if os.path.isdir(d):
            for name in os.listdir(d):
                p = os.path.join(d, name)
                if os.path.isfile(p) and name.lower().endswith(".pdf"):
                    with open(p, "rb") as fh:
                        res.setdefault(sha256(fh.read()), p)
    return res


def cdx_map():
    m = {}
    with open(CDX, "r", encoding="utf-8", errors="replace") as fh:
        for ln in fh:
            parts = ln.split()
            if len(parts) < 4:
                continue
            url, ts, status = parts[0], parts[1], parts[2]
            base = url.rsplit("/", 1)[-1].split("?")[0]
            if status == "200":
                m.setdefault(base, []).append((ts, url))
    return m


def main():
    os.makedirs(TMP, exist_ok=True)
    os.makedirs(TXT, exist_ok=True)
    have = local_hashes()
    cm = cdx_map()
    rows = []

    def handle(fname, data, source, final_url):
        if data is None or not data.lstrip()[:1024].find(b"%PDF") >= 0:
            rows.append(("NOT-PDF", fname, len(data or b""), source, "", ""))
            return
        tmp = os.path.join(TMP, fname)
        with open(tmp, "wb") as fh:
            fh.write(data)
        h = sha256(data)
        dup = have.get(h)
        dst = os.path.join(OUT, fname)
        if dup:
            rows.append(("DUPLICATE", fname, len(data), source, dup, ""))
        else:
            shutil.copyfile(tmp, dst)
            txt = os.path.join(TXT, fname[:-4] + ".txt")
            try:
                subprocess.run(["pdftotext", "-enc", "UTF-8", tmp, txt], timeout=120, check=False)
            except Exception as exc:
                rows.append(("OK", fname, len(data), source, "", "pdftotext failed: %s" % exc))
                return
            with open(txt, "r", encoding="utf-8", errors="replace") as fh:
                text = fh.read()
            nchar = len(text)
            snippet = re.sub(r"\s+", " ", text[:900]).strip()[:420]
            rows.append(("OK", fname, len(data), source, "%d chars text" % nchar, snippet))

    for base in WANT:
        cands = cm.get(base)
        if not cands:
            rows.append(("NO-CDX", base, 0, "", "", ""))
            continue
        ts, url = cands[-1]
        data = None
        errs = []
        for attempt_ts, attempt_url in reversed(cands):
            try:
                data, final = fetch("https://web.archive.org/web/%sid_/%s" % (attempt_ts, attempt_url))
                handle(base, data, "wayback %s %s" % (attempt_ts, attempt_url), final)
                break
            except Exception as exc:
                errs.append(str(exc))
        else:
            rows.append(("FAIL", base, 0, url, "", "; ".join(errs)[:200]))

    for fname, urls in LIVE:
        for u in urls:
            try:
                data, final = fetch(u)
                handle(fname, data, u, final)
                break
            except Exception as exc:
                errs = str(exc)
        else:
            rows.append(("FAIL", fname, 0, urls[0], "", errs))

    with open(os.path.join(OUT, "LIST.md"), "w", encoding="utf-8") as fh:
        fh.write("# Даташиты Socionext, скачанные 2026-11-24 (A1) — сырой список\n\n")
        fh.write("Источник: Wayback CDX по `socionextus.com` (без панели Wayback, `id_`) и живые пресс-релизы. ")
        fh.write("Дубликат = побайтно совпадает (SHA-256) с файлом в `mv10\\socionext-docs\\{pdf,downloads}`.\n\n")
        fh.write("| Статус | Файл | Байт | Источник | Примечание | Начало текста |\n|---|---|---|---|---|---|\n")
        for st, fn, n, src, note, snip in rows:
            fh.write("| %s | %s | %d | %s | %s | %s |\n" % (st, fn, n, src, note.replace("|", "/"), snip.replace("|", "/")))
    for st, fn, n, src, note, snip in rows:
        print("%-9s %-78s %9d %s" % (st, fn[:78], n, note[:90]))
    cnt = {}
    for r in rows:
        cnt[r[0]] = cnt.get(r[0], 0) + 1
    print("SUMMARY", cnt)


if __name__ == "__main__":
    main()
