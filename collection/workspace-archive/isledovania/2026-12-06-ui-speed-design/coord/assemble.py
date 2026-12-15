# Assemble the design round report: coordinator part 0 + three design reports verbatim.
# Usage: python -I assemble.py <round_dir> <output.md>
import sys
from pathlib import Path

root = Path(sys.argv[1])
out = Path(sys.argv[2])

coord = root / "coord"
parts = [
    ("Часть I. Проект V4L2-интерфейса декодера H.264 — отчёт агента V1 (дословно)", root / "V1-v4l2" / "REPORT-RU.md"),
    ("Часть II. Перенос вызываемого в ОЗУ: чтобы программы открывались быстро — отчёт агента M1 (дословно)", root / "M1-ram" / "REPORT-RU.md"),
    ("Часть III. Максимальное ускорение загрузки камеры и открытия окон — отчёт агента B2 (дословно)", root / "B2-boot-windows" / "REPORT-RU.md"),
]


def text(path):
    raw = path.read_bytes()
    s = raw.decode("utf-8-sig")          # strict on purpose: a bad byte must stop the build
    return s.replace("\r\n", "\n").replace("\r", "\n")


chunks = [text(coord / "PART0-RU.md").rstrip("\n")]
for title, path in parts:
    body = text(path).rstrip("\n")
    chunks.append(f"\n\n---\n\n## {title}\n\n> Приведён дословно; расхождения с проверкой координатора перечислены в §0.4.\n\n{body}\n")

doc = "\n\n".join(c for c in chunks if c.strip()) + "\n"
doc = doc.replace("\u00a0", " ")          # non-breaking spaces from some agents
out.write_text(doc, encoding="utf-8", newline="\n")

lines = doc.split("\n")
print("written", out, "lines", len(lines), "chars", len(doc))
print("h2:", sum(1 for l in lines if l.startswith("## ")))
print("h3:", sum(1 for l in lines if l.startswith("### ")))
for needle in ("### 0.1.", "### 0.4.", "## Часть I.", "## Часть III."):
    print(needle, "->", sum(1 for l in lines if l.startswith(needle)))
