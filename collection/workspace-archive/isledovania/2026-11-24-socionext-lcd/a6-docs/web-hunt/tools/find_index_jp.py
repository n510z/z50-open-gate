# -*- coding: utf-8 -*-
r"""
find_index_jp.py - keyword index of the Japanese-only Fujitsu FIND texts (Wayback archive).

  python -I find_index_jp.py <txt_dir> --out <api_name> [--failed "a.pdf,b.pdf"]

Writes api\<api_name>.md and api\<api_name>.json. Console output is ASCII (console here decodes as cp866).
Keywords: Latin part numbers (reliable even in old PDFs) + a few Japanese terms.
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # only our own scripts live here
import whcommon as C  # noqa: E402

C.setup_stdout()

KW = [(r"milbeaut", "Milbeaut"), (r"MB9168[0-9]", "MB9168x"), (r"MB9158[0-9]|MB91696", "MB9158x/696"),
      (r"MB9138[0-9]|MB9118[0-9]", "MB9138x/MB9118x"), (r"MB913[0-9]{2}", "MB913xx"), (r"MB86[SV][0-9A-Z]+", "MB86S/V"),
      (r"MB862[0-9]{2}", "MB862xx GDC"), (r"FR80", "FR80"), (r"FR-V", "FR-V"), (r"FR7[0-9]", "FR7x"),
      (r"ITRON|REALOS", "ITRON/REALOS"), (r"Linux", "Linux"), (r"LVDS", "LVDS"), (r"USB\s?2", "USB2"),
      (u"\u30c7\u30b8\u30bf\u30eb\u30ab\u30e1\u30e9", "DSC(ja)"),
      (u"\u30a4\u30e1\u30fc\u30b8\u30bb\u30f3\u30b5", "image sensor(ja)"),
      (u"\u30c7\u30a3\u30b9\u30d7\u30ec\u30a4\u30b3\u30f3\u30c8\u30ed\u30fc\u30e9", "display ctrl(ja)")]


def main():
    a = sys.argv[1:]
    d = a[0]
    out = "fujitsu_FIND_jp_only_index"
    failed = ""
    if "--out" in a:
        out = a[a.index("--out") + 1]
    if "--failed" in a:
        failed = a[a.index("--failed") + 1]
    rows = []
    for n in sorted(os.listdir(d)):
        if not n.endswith(".txt"):
            continue
        t = open(os.path.join(d, n), encoding="utf-8", errors="replace").read()
        hits = []
        for rx, lab in KW:
            c = len(re.findall(rx, t))
            if c:
                hits.append("%s:%d" % (lab, c))
        rows.append({"file": n[:-4], "chars": len(t), "hits": hits})
    md = [u"# Fujitsu FIND \u2014 \u0442\u043e\u043b\u044c\u043a\u043e-\u044f\u043f\u043e\u043d\u0441\u043a\u0438\u0435 \u0441\u0442\u0430\u0442\u044c\u0438 (\u0442\u043e\u043c 18; \u0432\u044b\u043f\u0443\u0441\u043a\u0438 \u21165\u20136 \u0442\u043e\u043c\u043e\u0432 19\u201324): \u0438\u043d\u0434\u0435\u043a\u0441", "",
          u"\u0418\u0441\u0442\u043e\u0447\u043d\u0438\u043a: Wayback, `edevice.fujitsu.com/jp/catalog/find/<\u0442\u043e\u043c>-<\u043d\u043e\u043c\u0435\u0440>j/pdf/\u2026` \u0438 `/fj/MARCOM/find/\u2026`.",
          u"\u0421\u043a\u0447\u0430\u043d\u043e %d \u0442\u0435\u043a\u0441\u0442\u043e\u0432 \u0438\u0437 192 \u0443\u043d\u0438\u043a\u0430\u043b\u044c\u043d\u044b\u0445 \u0444\u0430\u0439\u043b\u043e\u0432 (\u043e\u0441\u0442\u0430\u043b\u044c\u043d\u044b\u0435 \u043d\u0435 \u043e\u0442\u0434\u0430\u043b\u0438\u0441\u044c \u2014 \u0441\u0435\u0442\u0435\u0432\u044b\u0435 \u043e\u0448\u0438\u0431\u043a\u0438/\u043d\u0435-PDF; \u0441\u043c. \u043d\u0438\u0436\u0435)." % len(rows),
          u"\u0421\u044b\u0440\u044c\u0451: `C:/Users/admin/AppData/Local/Temp/wh-find/jp/` (\u0432\u0440\u0435\u043c\u0435\u043d\u043d\u0430\u044f \u043f\u0430\u043f\u043a\u0430; \u043d\u0430 Z: \u043d\u0435 \u043a\u043e\u043f\u0438\u0440\u043e\u0432\u0430\u043b\u043e\u0441\u044c \u2014 \u0446\u0435\u043d\u043d\u043e\u0441\u0442\u044c \u043d\u0438\u0437\u043a\u0430\u044f).", "",
          u"**\u0412\u044b\u0432\u043e\u0434: \u0443\u043f\u043e\u043c\u0438\u043d\u0430\u043d\u0438\u0439 Milbeaut, Millennia, MB9168x, MB9158x/MB91696 \u043d\u0435\u0442 \u043d\u0438 \u0432 \u043e\u0434\u043d\u043e\u043c \u0442\u0435\u043a\u0441\u0442\u0435.**", "",
          u"| \u0444\u0430\u0439\u043b | \u0441\u0438\u043c\u0432. | hits |", "|---|---|---|"]
    for r in rows:
        if r["hits"]:
            md.append("| %s | %d | %s |" % (r["file"], r["chars"], ", ".join(r["hits"])))
    md.append("")
    md.append(u"\u0421\u0442\u0430\u0442\u0435\u0439 \u0432 \u0438\u043d\u0434\u0435\u043a\u0441\u0435: %d; \u0441 \u043f\u043e\u043f\u0430\u0434\u0435\u043d\u0438\u044f\u043c\u0438: %d." % (len(rows), sum(1 for r in rows if r["hits"])))
    if failed:
        md.append("")
        md.append(u"\u041d\u0435 \u0441\u043a\u0430\u0447\u0430\u043b\u0438\u0441\u044c (\u043d\u0435 \u043f\u043e\u0432\u0442\u043e\u0440\u044f\u043b\u043e\u0441\u044c): " + failed)
    open(os.path.join(C.sub("api"), out + ".md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    C.write_json(rows, out)
    print("rows", len(rows), "with hits", sum(1 for r in rows if r["hits"]), "->", out)


if __name__ == "__main__":
    main()
