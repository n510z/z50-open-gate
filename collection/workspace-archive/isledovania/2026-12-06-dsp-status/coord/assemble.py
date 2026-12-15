# Assemble the round report: coordinator part 0 + five agent reports verbatim.
# Usage: python -I assemble.py <round_dir> <output.md>
import sys
from pathlib import Path

root = Path(sys.argv[1])
out = Path(sys.argv[2])

coord = root / "coord"
parts = [
    ("Часть I. Текущее состояние: декодер H.264 — отчёт агента ST1 (дословно)", root / "ST1-h264-state" / "REPORT-RU.md"),
    ("Часть II. Текущее состояние: дерево Linux, комплект, рабочий стол, GEVG — отчёт агента ST2 (дословно)", root / "ST2-linux-tree" / "REPORT-RU.md"),
    ("Часть III. DSP в прошивке Nikon и в наших данных — отчёт агента DS1 (дословно)", root / "DS1-stock" / "REPORT-RU.md"),
    ("Часть IV. DSP в исходниках вендоров и SDK Milbeaut — отчёт агента DS2 (дословно)", root / "DS2-vendor" / "REPORT-RU.md"),
    ("Часть V. DSP в Milbeaut: веб-исследование — отчёт агента DS3 (дословно)", root / "DS3-web" / "REPORT-RU.md"),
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
for needle in ("### 0.1.", "### 0.4.", "## Часть I.", "## Часть V."):
    print(needle, "->", sum(1 for l in lines if l.startswith(needle)))
