# -*- coding: utf-8 -*-
r"""
pdf2txt.py - PDF -> text (PyMuPDF/fitz; fallback: pdftotext from PATH).

  python -I pdf2txt.py <in.pdf | dir> [--out <out.txt | dir>]
Output: plain UTF-8 text, marker "===== [page N] =====" before each page
(same layout as mv10\socionext-docs\extracts\*.txt).
Console messages are ASCII on purpose (console here decodes as cp866).
"""
import os
import sys
import subprocess

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # каталог только наших скриптов
import whcommon as C  # noqa: E402

C.setup_stdout()


def one(pdf, out):
    txt, n, L = C.pdf_to_text(pdf, out)
    if txt is None:
        # запасной путь: pdftotext
        try:
            exe = "pdftotext"
            if not out:
                out = os.path.join(os.path.dirname(pdf), "txt",
                                   os.path.splitext(os.path.basename(pdf))[0] + ".txt")
            os.makedirs(os.path.dirname(out), exist_ok=True)
            subprocess.run([exe, "-layout", "-enc", "UTF-8", pdf, out], check=True, timeout=300)
            L = os.path.getsize(out)
            print("OK(pdftotext) %s -> %s (%d bytes) TEXT EXTRACTED" % (os.path.basename(pdf), out, L))
            return True
        except Exception as e:
            print("FAIL %s : text NOT extracted (%s)" % (os.path.basename(pdf), e))
            return False
    print("OK %s -> %s (%d pages, %d chars)" % (os.path.basename(pdf), txt, n, L))
    return True


def main():
    a = sys.argv[1:]
    if not a:
        print(__doc__)
        return
    src = a[0]
    out = None
    if "--out" in a:
        out = a[a.index("--out") + 1]
    if os.path.isdir(src):
        od = out or os.path.join(src, "txt")
        for n in sorted(os.listdir(src)):
            if n.lower().endswith(".pdf"):
                one(os.path.join(src, n), os.path.join(od, os.path.splitext(n)[0] + ".txt"))
    else:
        one(src, out)


if __name__ == "__main__":
    main()
