#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Fetch URL -> text (markdown-ish) or raw file. stdlib only.

  python -I fetch.py page  --url URL --out OUT.md [--raw-dir DIR]   # HTML -> text, links listed at the end
  python -I fetch.py file  --url URL --out OUT.bin                  # save raw (pdf etc.)
  python -I fetch.py wiki  --page NAME --out OUT.md [--lang en]     # wikitext + plain extract via API
  python -I fetch.py batch --list FILE --outdir DIR [--raw-dir DIR] # lines: kind|name|url

Timeouts 25 s, max 2 attempts per URL. Nothing is executed from downloaded data.
"""
import argparse
import html
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36"
BLOCK = {"p", "div", "br", "li", "tr", "h1", "h2", "h3", "h4", "h5", "h6", "section", "article", "table",
         "ul", "ol", "blockquote", "pre", "figure", "figcaption", "header", "footer", "dd", "dt", "hr", "aside"}
SKIP = {"script", "style", "noscript", "svg", "template", "iframe"}
HEAD = {"h1": "# ", "h2": "## ", "h3": "### ", "h4": "#### ", "h5": "##### ", "h6": "###### "}


class TextExtractor(HTMLParser):
    def __init__(self, base):
        super().__init__(convert_charrefs=True)
        self.base = base
        self.out = []
        self.links = []
        self._skip = 0
        self._href = None
        self._atext = []
        self._pre = 0
        self._title = ""
        self._in_title = False
        self._img_alt = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "title":
            self._in_title = True
        if tag in SKIP:
            self._skip += 1
            return
        if tag in BLOCK:
            self.out.append("\n")
        if tag in HEAD:
            self.out.append("\n\n" + HEAD[tag])
        if tag == "li":
            self.out.append("- ")
        if tag in ("td", "th"):
            self.out.append(" | ")
        if tag == "pre":
            self._pre += 1
            self.out.append("\n```\n")
        if tag == "a" and a.get("href"):
            self._href = urllib.parse.urljoin(self.base, a["href"])
            self._atext = []
        if tag == "img":
            alt = a.get("alt") or ""
            src = urllib.parse.urljoin(self.base, a.get("src") or a.get("data-src") or "")
            self.out.append("[IMG: %s]" % (alt or src))
            self._img_alt.append((alt, src))

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False
        if tag in SKIP:
            self._skip = max(0, self._skip - 1)
            return
        if tag == "a" and self._href is not None:
            txt = " ".join("".join(self._atext).split())
            if txt:
                self.links.append((txt, self._href))
                self.out.append(" [%s](%s)" % (txt, self._href) if len(txt) > 3 else " <%s>" % self._href)
            self._href = None
        if tag == "pre":
            self._pre = max(0, self._pre - 1)
            self.out.append("\n```\n")
        if tag in BLOCK or tag in HEAD:
            self.out.append("\n")

    def handle_data(self, data):
        if self._in_title:
            self._title += data
        if self._skip:
            return
        if self._href is not None:
            self._atext.append(data)
        self.out.append(data if self._pre else re.sub(r"\s+", " ", data))


def html_to_text(raw, url):
    enc = "utf-8"
    m = re.search(rb'charset=["\']?([A-Za-z0-9_\-]+)', raw[:4096])
    if m:
        enc = m.group(1).decode("ascii", "replace")
    try:
        text = raw.decode(enc, "replace")
    except LookupError:
        text = raw.decode("utf-8", "replace")
    p = TextExtractor(url)
    p.feed(text)
    body = "".join(p.out)
    body = re.sub(r"[ \t]+\n", "\n", body)
    body = re.sub(r"\n[ \t]+", "\n", body)
    body = re.sub(r"\n{3,}", "\n\n", body)
    return p._title.strip(), body.strip(), p.links, p._img_alt


def http(url, tries=2, timeout=25):
    last = None
    for attempt in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*",
                                                       "Accept-Language": "en-US,en;q=0.8,ru;q=0.5"})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read(), resp.geturl(), resp.headers.get("Content-Type", "")
        except urllib.error.HTTPError as exc:
            last = "HTTP %d" % exc.code
            if exc.code in (401, 403, 404, 410, 451):
                break
        except Exception as exc:
            last = "%s: %s" % (type(exc).__name__, exc)
        if attempt + 1 < tries:
            time.sleep(2)
    raise RuntimeError(last or "failed")


def fetch_page(url, out, raw_dir, title_hint=""):
    raw, final, ctype = http(url)
    if raw_dir:
        os.makedirs(raw_dir, exist_ok=True)
        with open(os.path.join(raw_dir, re.sub(r"[^A-Za-z0-9._-]+", "_", os.path.basename(out)) + ".html"), "wb") as fh:
            fh.write(raw)
    title, body, links, imgs = html_to_text(raw, final)
    with open(out, "w", encoding="utf-8") as fh:
        fh.write("<!-- source: %s\n     final:  %s\n     fetched: %s\n     content-type: %s\n     bytes: %d -->\n\n" % (
            url, final, time.strftime("%Y-%m-%d %H:%M:%S"), ctype, len(raw)))
        fh.write("# %s\n\n" % (title_hint or title or url))
        fh.write(body)
        fh.write("\n\n")
        seen = set()
        fh.write("\n---\n## Links (%d)\n" % len(links))
        for txt, href in links:
            if href in seen:
                continue
            seen.add(href)
            fh.write("- %s\n" % html.unescape(href) if txt else "- %s" % href)
            if txt:
                fh.write("  - %s\n" % txt)
    print("OK  %s | %d bytes raw | %d chars text | %d links | title=%r" % (os.path.basename(out), len(raw), len(body), len(links), title[:80]))
    return True


def fetch_file(url, out):
    raw, final, ctype = http(url)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    with open(out, "wb") as fh:
        fh.write(raw)
    print("OK  %s | %d bytes | %s" % (os.path.basename(out), len(raw), ctype))
    return True


def fetch_wiki(page, out, lang):
    api = "https://%s.wikipedia.org/w/api.php?" % lang
    q = urllib.parse.urlencode({"action": "parse", "page": page, "prop": "wikitext", "format": "json",
                                "redirects": 1})
    raw, final, _ = http(api + q)
    js = json.loads(raw.decode("utf-8"))
    if "error" in js:
        raise RuntimeError("wiki error: %s" % js["error"].get("info"))
    wikitext = js["parse"]["wikitext"]["*"]
    title = js["parse"]["title"]
    q2 = urllib.parse.urlencode({"action": "query", "prop": "extracts", "explaintext": 1, "titles": page,
                                 "format": "json", "redirects": 1})
    raw2, _, _ = http(api + q2)
    js2 = json.loads(raw2.decode("utf-8"))
    pages = list(js2["query"]["pages"].values())
    extract = pages[0].get("extract", "") if pages else ""
    with open(out, "w", encoding="utf-8") as fh:
        fh.write("<!-- source: https://%s.wikipedia.org/wiki/%s\n     fetched: %s -->\n\n" % (
            lang, urllib.parse.quote(page.replace(" ", "_")), time.strftime("%Y-%m-%d %H:%M:%S")))
        fh.write("# %s\n\n" % title)
        fh.write("## Plain-text extract\n\n%s\n\n" % extract)
        fh.write("---\n\n## Wikitext (source)\n\n```\n%s\n```\n" % wikitext)
    print("OK  %s | title=%r | wikitext %d chars | extract %d chars" % (os.path.basename(out), title, len(wikitext), len(extract)))
    return True


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("page")
    p.add_argument("--url", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--raw-dir")
    p.add_argument("--title", default="")
    f = sub.add_parser("file")
    f.add_argument("--url", required=True)
    f.add_argument("--out", required=True)
    w = sub.add_parser("wiki")
    w.add_argument("--page", required=True)
    w.add_argument("--out", required=True)
    w.add_argument("--lang", default="en")
    b = sub.add_parser("batch")
    b.add_argument("--list", required=True)
    b.add_argument("--outdir", required=True)
    b.add_argument("--raw-dir")
    b.add_argument("--only", default="")
    a = ap.parse_args()
    if a.cmd == "page":
        fetch_page(a.url, a.out, a.raw_dir, a.title)
    elif a.cmd == "file":
        fetch_file(a.url, a.out)
    elif a.cmd == "wiki":
        fetch_wiki(a.page, a.out, a.lang)
    elif a.cmd == "batch":
        with open(a.list, "r", encoding="utf-8") as fh:
            lines = [ln.rstrip("\n") for ln in fh if ln.strip() and not ln.lstrip().startswith("#")]
        only = [x.strip() for x in a.only.split(",") if x.strip()]
        ok = fail = 0
        for ln in lines:
            parts = ln.split("|", 2)
            kind, name, url = (parts + ["", ""])[:3]
            kind, name, url = kind.strip(), name.strip(), url.strip()
            if only and name not in only:
                continue
            out = os.path.join(a.outdir, name + (".md" if kind in ("page", "wiki") else ""))
            try:
                if os.path.exists(out) and os.path.getsize(out) > 200:
                    print("SKIP exists %s" % os.path.basename(out))
                    continue
                if kind == "page":
                    fetch_page(url, out, a.raw_dir)
                elif kind == "wiki":
                    fetch_wiki(url, out, "en")
                elif kind == "file":
                    fetch_file(url, out)
                else:
                    print("?? unknown kind %s" % kind)
                    continue
                ok += 1
            except Exception as exc:
                fail += 1
                print("FAIL %s | %s | %s" % (name, url, exc))
        print("== batch done: ok=%d fail=%d ==" % (ok, fail))


if __name__ == "__main__":
    main()
