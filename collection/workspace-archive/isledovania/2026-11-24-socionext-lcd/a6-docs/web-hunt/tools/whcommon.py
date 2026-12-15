# -*- coding: utf-8 -*-
"""
whcommon.py — общий модуль для скриптов «охотника за документами» (Nikon Z50 / Milbeaut M10V).

Только стандартная библиотека (requests/bs4/lxml в окружении нет).
Запуск скриптов:  python -I tools/<script>.py ...   (изолированный режим).
В изолированном режиме каталог скрипта НЕ попадает в sys.path, поэтому каждый
скрипт сам вставляет свой каталог в sys.path (там лежат только наши скрипты).

Политика вежливости:
  - >= PAUSE секунд между запросами к одному хосту;
  - не более `tries` (по умолчанию 2) попыток на URL;
  - короткие таймауты;
  - лог всех обращений в api/fetch-log.jsonl (url, status, bytes, время).
"""
import sys
import os
import time
import json
import re
import hashlib
import urllib.request
import urllib.error
import urllib.parse
from html.parser import HTMLParser

ROOT = r"Z:\proshivka\isledovania\2026-11-24-socionext-lcd\a6-docs\web-hunt"
if not os.path.isdir(ROOT):
    ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

PAUSE = 1.1
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126.0 Safari/537.36 (compatible; doc-hunt research script)")

_last_hit = {}
_log_path = os.path.join(ROOT, "api", "fetch-log.jsonl")


def setup_stdout():
    """
    Кодировка консоли. В этой среде (Windows, Git Bash) консоль декодирует вывод как OEM-кодовую
    страницу (cp866); UTF-8 и cp1251 читаются кракозябрами. Поэтому stdout/stderr переключаются на
    OEM с backslashreplace (непредставимые символы -> \\uXXXX). Файлы при этом всегда пишутся в UTF-8.
    Проверено исполнением 2026-11-24 (enc_probe: cp866 -> читаемо).
    """
    for s in (sys.stdout, sys.stderr):
        try:
            if os.name == "nt":
                s.reconfigure(encoding="oem", errors="backslashreplace")
            else:
                s.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


def sub(name):
    d = os.path.join(ROOT, name)
    os.makedirs(d, exist_ok=True)
    return d


def _log(entry):
    entry["ts"] = time.strftime("%Y-%m-%d %H:%M:%S")
    try:
        os.makedirs(os.path.dirname(_log_path), exist_ok=True)
        with open(_log_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    except Exception:
        pass


class Resp(object):
    def __init__(self, url, status, data, headers, err=None, final_url=None):
        self.url = url
        self.status = status
        self.data = data or b""
        self.headers = headers or {}
        self.err = err
        self.final_url = final_url or url

    @property
    def ok(self):
        return 200 <= self.status < 300

    def text(self, encoding=None):
        enc = encoding
        if not enc:
            ct = self.headers.get("Content-Type", "")
            m = re.search(r"charset=([\w\-]+)", ct, re.I)
            enc = m.group(1) if m else "utf-8"
        try:
            return self.data.decode(enc, errors="replace")
        except LookupError:
            return self.data.decode("utf-8", errors="replace")

    def json(self):
        return json.loads(self.text("utf-8"))

    def __len__(self):
        return len(self.data)


def get(url, timeout=30, headers=None, tries=2, max_bytes=None, accept=None, data=None, method=None):
    """
    Вежливый GET/POST. Возвращает Resp (status=0 при сетевой ошибке). Никогда не бросает исключений.
    """
    hdrs = {"User-Agent": UA,
            "Accept": accept or "text/html,application/xhtml+xml,application/xml;q=0.9,application/pdf,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9,ja;q=0.5"}
    if headers:
        hdrs.update(headers)
    host = urllib.parse.urlsplit(url).netloc
    resp = None
    for attempt in range(tries):
        wait = _last_hit.get(host, 0) + PAUSE - time.time()
        if wait > 0:
            time.sleep(wait)
        _last_hit[host] = time.time()
        req = urllib.request.Request(url, data=data, headers=hdrs, method=method)
        try:
            r = urllib.request.urlopen(req, timeout=timeout)
            status = r.status
            rh = {k: v for k, v in r.getheaders()}
            body = r.read(max_bytes if max_bytes else None)
            final = r.geturl()
            r.close()
            resp = Resp(url, status, body, rh, None, final)
        except urllib.error.HTTPError as e:
            try:
                body = e.read(200000)
            except Exception:
                body = b""
            resp = Resp(url, e.code, body, {k: v for k, v in e.headers.items()}, None, url)
        except Exception as e:  # URLError, timeout, ...
            resp = Resp(url, 0, b"", {}, "%s: %s" % (type(e).__name__, e), url)
        _log({"url": url, "status": resp.status, "bytes": len(resp.data), "err": resp.err})
        if resp.status in (429,) and attempt + 1 < tries:
            time.sleep(5)
            continue
        if resp.status == 0 and attempt + 1 < tries:
            time.sleep(3)
            continue
        break
    return resp


def head(url, timeout=20, tries=1):
    """Только заголовки (без тела)."""
    return get(url, timeout=timeout, tries=tries, method="HEAD")


def save_bytes(data, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)
    return len(data)


def safe_name(s, maxlen=120):
    s = re.sub(r"[^A-Za-z0-9._\-\u0400-\u04FF]+", "_", s).strip("_")
    return s[:maxlen]


def sha256(data):
    return hashlib.sha256(data).hexdigest()


BLOCK = {"p", "div", "br", "li", "tr", "h1", "h2", "h3", "h4", "h5", "h6", "section", "article",
         "table", "ul", "ol", "header", "footer", "nav", "blockquote", "pre", "dd", "dt", "dl"}


class _MD(HTMLParser):
    """Простой HTML -> Markdown-подобный текст (сохранив заголовки и ссылки)."""
    def __init__(self, base_url=""):
        HTMLParser.__init__(self, convert_charrefs=True)
        self.out = []
        self.skip = 0
        self.base = base_url
        self.href = None
        self.in_pre = False

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "noscript", "svg", "template"):
            self.skip += 1
            return
        if tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            self.out.append("\n\n" + "#" * int(tag[1]) + " ")
        elif tag == "a":
            d = dict(attrs)
            self.href = d.get("href")
            self.out.append("[")
        elif tag == "img":
            d = dict(attrs)
            self.out.append("![%s](%s)" % (d.get("alt", ""), d.get("src", "")))
        elif tag == "pre":
            self.in_pre = True
            self.out.append("\n\n```\n")
        elif tag in BLOCK:
            self.out.append("\n")
            if tag == "li":
                self.out.append("- ")
        elif tag in ("td", "th"):
            self.out.append(" | ")

    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript", "svg", "template"):
            self.skip = max(0, self.skip - 1)
            return
        if tag == "a" and self.href:
            self.out.append("](%s)" % urllib.parse.urljoin(self.base, self.href))
            self.href = None
        elif tag == "pre":
            self.in_pre = False
            self.out.append("\n```\n")
        elif tag in BLOCK:
            self.out.append("\n")

    def handle_data(self, data):
        if self.skip:
            return
        if self.href is not None:
            self.out.append(re.sub(r"\s+", " ", data))
            return
        if self.in_pre:
            self.out.append(data)
        else:
            self.out.append(re.sub(r"\s+", " ", data))

    def result(self):
        t = "".join(self.out)
        t = t.replace("[  ", "[").replace("[](", "[](")
        t = re.sub(r"\n{3,}", "\n\n", t)
        return t.strip() + "\n"


def html_to_md(html_text, base_url=""):
    p = _MD(base_url)
    try:
        p.feed(html_text)
    except Exception as e:
        return "[html_to_md error: %s]\n%s" % (e, re.sub(r"<[^>]+>", " ", html_text)[:50000])
    return p.result()


def html_to_text(html_text):
    """Совсем простой вариант: без ссылок, только текст."""
    p = _MD("")
    p.href = None
    p.feed(html_text)
    t = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", "".join(p.out))
    t = re.sub(r"[ \t]+", " ", t)
    t = re.sub(r"\n{3,}", "\n\n", t)
    return t.strip() + "\n"


def save_page(resp, name, note="", subdir="pages", kind=None):
    """
    Сохраняет ответ как Markdown (для HTML) или как есть (для прочих).
    Возвращает путь.
    """
    ct = resp.headers.get("Content-Type", "")
    if kind is None:
        kind = "md" if "html" in ct else "bin"
    d = sub(subdir)
    ext = "md" if kind == "md" else ("json" if "json" in ct else "bin")
    path = os.path.join(d, safe_name(name) + "." + ext)
    if kind == "md":
        body = html_to_md(resp.text(), resp.final_url)
        head = ("---\nsource_url: %s\nfinal_url: %s\nfetched: %s\nhttp_status: %s\n"
                "note: %s\n---\n\n" % (resp.url, resp.final_url, time.strftime("%Y-%m-%d"), resp.status, note))
        with open(path, "w", encoding="utf-8") as f:
            f.write(head + body)
    else:
        with open(path, "wb") as f:
            f.write(resp.data)
    return path


def grep_urls(html_text, pattern=None):
    """Все href/src в HTML (абсолютные), опционально отфильтрованные regex."""
    urls = re.findall(r'''(?:href|src|data-src|content)=["']([^"'#]+)["']''', html_text, re.I)
    if pattern:
        rx = re.compile(pattern, re.I)
        urls = [u for u in urls if rx.search(u)]
    seen, out = set(), []
    for u in urls:
        if u not in seen:
            seen.add(u)
            out.append(u)
    return out


def load_existing_names():
    """Имена уже скачанных файлов (для защиты от дублей)."""
    names = {}
    for base in (r"Z:\proshivka\mv10\socionext-docs\downloads",
                 r"Z:\proshivka\mv10\socionext-docs\pdf",
                 os.path.join(ROOT, "pdf")):
        try:
            for n in os.listdir(base):
                names[n.lower()] = os.path.join(base, n)
        except Exception:
            pass
    return names


def pdf_to_text(pdf_path, txt_path=None, min_len=20):
    """PDF -> текст через PyMuPDF (fitz). Возвращает (txt_path, n_pages, n_chars) или (None,0,0)."""
    try:
        import fitz
    except Exception as e:
        return None, 0, 0
    try:
        doc = fitz.open(pdf_path)
    except Exception as e:
        return None, 0, 0
    parts = []
    for i, page in enumerate(doc):
        try:
            parts.append("\n\n===== [page %d] =====\n" % (i + 1) + page.get_text("text"))
        except Exception:
            parts.append("\n\n===== [page %d] (text extraction failed) =====\n" % (i + 1))
    n_pages = len(doc)
    doc.close()
    text = "".join(parts)
    if txt_path is None:
        txt_path = os.path.join(sub("pdf"), "txt",
                                os.path.splitext(os.path.basename(pdf_path))[0] + ".txt")
    os.makedirs(os.path.dirname(txt_path), exist_ok=True)
    with open(txt_path, "w", encoding="utf-8") as f:
        f.write(text)
    return txt_path, n_pages, len(text)


def scan_pdfs_for_keywords(txt_dir, keywords, out_path=None):
    """Поиск ключевых слов по всем *.txt в каталоге; возвращает Markdown-таблицу."""
    rows = []
    rx = re.compile("|".join(keywords), re.I)
    for n in sorted(os.listdir(txt_dir)):
        if not n.lower().endswith(".txt"):
            continue
        try:
            t = open(os.path.join(txt_dir, n), encoding="utf-8", errors="replace").read()
        except Exception:
            continue
        hits = {}
        for m in rx.finditer(t):
            k = m.group(0).lower()
            hits[k] = hits.get(k, 0) + 1
        rows.append((n, len(t), hits))
    lines = ["| file | chars | hits |", "|---|---|---|"]
    for n, L, h in rows:
        lines.append("| %s | %d | %s |" % (n, L, ", ".join("%s:%d" % kv for kv in sorted(h.items(), key=lambda kv: -kv[1]))))
    md = "\n".join(lines)
    if out_path:
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(md + "\n")
    return md


def write_json(obj, name, subdir="api"):
    d = sub(subdir)
    path = os.path.join(d, safe_name(name) + ".json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
    return path


def read_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)
