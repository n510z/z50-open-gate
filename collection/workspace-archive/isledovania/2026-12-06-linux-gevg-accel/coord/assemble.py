# Assemble the round report: coordinator part 0 (three files) + seven agent reports verbatim.
# Usage: python -I assemble.py <round_dir> <output.md>
import sys
from pathlib import Path

root = Path(sys.argv[1])
out = Path(sys.argv[2])

coord = root / "coord"
parts = [
    ("Часть I. Состояние Linux на Nikon Z50 и все наработки — отчёт агента L1 (дословно)", root / "L1-linux-state" / "REPORT-RU.md"),
    ("Часть II. GEVG: разбор блока и карта внедрения — отчёт агента G1 (дословно)", root / "G1-gevg" / "REPORT-RU.md"),
    ("Часть III. Инвентарь аппаратных блоков SoC — отчёт агента H1 (дословно)", root / "H1-hw-blocks" / "REPORT-RU.md"),
    ("Часть IV. Ускорение загрузки Linux и запуска программ — отчёт агента B1 (дословно)", root / "B1-boot-speed" / "REPORT-RU.md"),
    ("Часть V. Linux в прошивках GoPro (GP1/GP2/GP3) — отчёт агента X1 (дословно)", root / "X1-gopro" / "REPORT-RU.md"),
    ("Часть VI. Ricoh, Sony, mainline и другие камеры на Milbeaut — отчёт агента X2 (дословно)", root / "X2-others-milbeaut" / "REPORT-RU.md"),
    ("Часть VII. Веб-исследование: камеры на Milbeaut, шаблоны драйверов, быстрый старт — отчёт агента W1 (дословно)", root / "W1-web" / "REPORT-RU.md"),
]


def text(path):
    raw = path.read_bytes()
    s = raw.decode("utf-8-sig")          # strict on purpose: a bad byte must stop the build
    return s.replace("\r\n", "\n").replace("\r", "\n")


chunks = []
for name in ("PART0-A-RU.md", "PART0-B-RU.md", "PART0-C-RU.md"):
    chunks.append(text(coord / name).rstrip("\n"))
for title, path in parts:
    body = text(path).rstrip("\n")
    chunks.append(f"\n\n---\n\n## {title}\n\n> Приведён дословно; расхождения с проверкой координатора перечислены в §0.10.\n\n{body}\n")

doc = "\n\n".join(c for c in chunks if c.strip()) + "\n"
doc = doc.replace("\u00a0", " ")          # non-breaking spaces from some agents
out.write_text(doc, encoding="utf-8", newline="\n")

lines = doc.split("\n")
print("written", out, "lines", len(lines), "chars", len(doc))
print("h2:", sum(1 for l in lines if l.startswith("## ")))
print("h3:", sum(1 for l in lines if l.startswith("### ")))
for needle in ("### 0.1.", "### 0.11.", "## Часть I.", "## Часть VII."):
    print(needle, "->", sum(1 for l in lines if l.startswith(needle)))
