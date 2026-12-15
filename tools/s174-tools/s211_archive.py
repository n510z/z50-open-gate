"""Local stage concordance. Count explicit references, not experimental successes."""

import re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "open+lut/11-Z50-STAGES-RU.md"
PAT = re.compile(r"(?<![A-Za-z0-9])S([1-9]\d{0,2})(?!\d)")


def build():
    refs = defaultdict(list)
    files = [
        ROOT / p
        for p in (
            "emulator/docs/EXPERIMENTS-S1-S108-RU.md",
            "emulator/docs/AGENTS.md",
            "emulator/AGENTS.md",
            "emulator/docs/README-RU.md",
            "emulator/output/install-safe/INSTALL-RU.md",
            "emulator/emulator/README-RU.md",
        )
    ]
    for folder, pattern in (
        ("emulator", "S*-STATUS-RU.md"),
        ("open+lut", "0*.md"),
        ("mv10/docs", "*.md"),
        ("emulator/docs", "*.md"),
    ):
        files.extend(sorted((ROOT / folder).glob(pattern)))
    files = [f for f in files if f.name != "S211-STATUS-RU.md"]
    files = list(dict.fromkeys(files))
    for f in files:
        path = f.relative_to(ROOT).as_posix()
        seen = set()
        for lineno, line in enumerate(f.read_text("utf-8-sig").splitlines(), 1):
            for m in PAT.finditer(line):
                n = int(m[1])
                own = f.name.startswith(f"S{n}-")
                if n > 210 or n in seen or (lineno == 1 and not own):
                    continue
                seen.add(n)
                title = re.sub(r"\[([^\]]*)\]\([^)]+\)", r"\1", line)
                title = re.sub(r"[\[\]<>|*_\x60]", " ", title).strip(" #-")
                refs[n].append((not own, path, lineno, title))
    named = {
        113: ("emulator/emulator/lv_step45_runner.py", "Live View, проверка ошибки 5"),
        135: ("emulator/tools/build_open_gate_s135.py", "Сценарий сборки Open Gate"),
        137: (
            "emulator/tools/build_open_gate_s137.py",
            "Сценарий сборки Open Gate и исследование STOP",
        ),
        141: (
            "emulator/reports/s141/audio-idle/audio.jsonl",
            "Состояние аудиослужбы в простое",
        ),
        142: ("emulator/reports/s142/dir-probe.json", "Проверка каталога приложений"),
        163: (
            "emulator/reports/boot-health-s163-vsmoke.json",
            "Проверка загрузки, passed=false",
        ),
        166: ("emulator/reports/s166-pdaf-gen-probe.json", "Проверка генератора PDAF"),
    }
    count = len(refs)
    for n, (path, note) in named.items():
        if not (ROOT / path).is_file():
            raise FileNotFoundError(path)
        refs[n].append((True, path, 1, "Дополнительный файл. " + note))
    missing = [f"S{n}" for n in range(1, 211) if not refs.get(n)]
    rows = [
        "# Nikon Z50. Указатель S1–S210",
        "",
        "[Сводка и выводы](10-Z50-EXPERIMENTS-MEMORY-RU.md)",
        "",
        (
            f"Проверено документов — {len(files)}. Явные упоминания найдены для {count} номеров. "
            f"Добавлено файлов вручную — {len(named)}. Всего номеров со ссылками — {len(refs)}. "
            "Учитываются диапазоны, планы и варианты с суффиксом. "
            "Число опытов и число успешных запусков по этому указателю считать нельзя. "
            "Для каждого документа указана первая строка с совпадением после заголовка или сам заголовок этапа. "
            "Цитаты сокращены. Поздние проверки могут менять вывод."
        ),
        "",
        "Без отдельного совпадения в выборке — " + (", ".join(missing) or "нет") + ".",
        "",
        "| Этап | Фрагмент | Источники |",
        "|---|---|---|",
    ]
    for n, hits in sorted(refs.items()):
        hits.sort(key=lambda hit: hit[0])
        links = [
            f"[{path.replace('emulator/', '', 1).removesuffix('.md')} L{line}](../{path.replace(' ', '%20')})"
            for _, path, line, _ in hits
        ]
        snippet = hits[0][-1]
        rows.append(
            f"| S{n} | {snippet[:130]}{'…' if len(snippet) > 130 else ''} | {' · '.join(links)} |"
        )
    OUT.write_text("\n".join(rows) + "\n", "utf8")
    print(rows[4], rows[6])


if __name__ == "__main__":
    build()
