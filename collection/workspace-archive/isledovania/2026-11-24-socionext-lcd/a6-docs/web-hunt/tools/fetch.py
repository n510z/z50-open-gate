# -*- coding: utf-8 -*-
r"""
fetch.py - polite fetch of one URL with saving.

  python -I fetch.py <URL> --name <file_stem> [--subdir pdf|pages|api] [--raw] [--max-mb 200]
        [--grep <regex>] [--note "comment"]

  --raw    : do not convert HTML to Markdown (save as is)
  --grep   : after saving, print links (href/src) matching regex
PDF goes to subdir and is immediately converted by pdf2txt (text -> subdir\txt\).
Console messages are ASCII on purpose (console here decodes as cp866).
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # каталог только наших скриптов
import whcommon as C  # noqa: E402

C.setup_stdout()


def main():
    a = sys.argv[1:]
    if not a or a[0].startswith("-"):
        print(__doc__)
        return 2
    url = a[0]
    opt = {"--name": None, "--subdir": "pages", "--max-mb": "200", "--grep": None, "--note": ""}
    flags = {"--raw": False}
    i = 1
    while i < len(a):
        if a[i] in opt:
            opt[a[i]] = a[i + 1]
            i += 2
        elif a[i] in flags:
            flags[a[i]] = True
            i += 1
        else:
            i += 1
    r = C.get(url, timeout=90, max_bytes=int(float(opt["--max-mb"]) * 1024 * 1024))
    print("HTTP %s  %d bytes  final=%s  ct=%s" % (r.status, len(r), r.final_url,
                                               r.headers.get("Content-Type", "")))
    if not r.ok:
        print("ERROR: %s" % (r.err or "HTTP %s" % r.status))
        # errors are saved too (for the report: what exactly the site returns)
        p = C.save_page(r, (opt["--name"] or C.safe_name(url)) + ".HTTP%s" % r.status,
                        opt["--note"], "pages", kind="raw" if "html" not in r.headers.get("Content-Type", "") else "md")
        print("error response saved:", p)
        return 1
    ct = r.headers.get("Content-Type", "")
    is_pdf = r.data[:5] == b"%PDF-"
    name = opt["--name"] or C.safe_name(url.split("/")[-1] or url)
    if is_pdf:
        path = os.path.join(C.sub(opt["--subdir"] if opt["--subdir"] != "pages" else "pdf"), name + ".pdf")
        C.save_bytes(r.data, path)
        print("PDF ->", path)
        import pdf2txt
        pdf2txt.one(path, None)
    elif "html" in ct and not flags["--raw"]:
        path = C.save_page(r, name, opt["--note"], opt["--subdir"], kind="md")
        print("MD  ->", path)
    else:
        path = C.save_page(r, name, opt["--note"], opt["--subdir"], kind="raw")
        print("RAW ->", path)
    if opt["--grep"]:
        urls = C.grep_urls(r.text(), opt["--grep"])
        print("--- links matching /%s/: %d" % (opt["--grep"], len(urls)))
        for u in urls[:400]:
            print(u)
    return 0


if __name__ == "__main__":
    sys.exit(main())
