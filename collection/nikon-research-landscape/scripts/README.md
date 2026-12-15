# Repository maintenance scripts

[Русская версия](README.ru.md)

| File | Purpose | Run | Dependencies |
|---|---|---|---|
| [build_sources_index.py](build_sources_index.py) | generates [docs/sources-mirror-index.md](../docs/sources-mirror-index.md) and `.ru.md` from the ROWS table inside the script (a mirror entry, a topic tag, the RU/EN rationale) | `python -I scripts/build_sources_index.py` | standard library only |

After growing the mirror: extend ROWS and regenerate the pair. The growth methodology —
[docs/methodology.md](../docs/methodology.md) §2.

## Provenance

workspace: [Source index (`sources`)](../docs/sources-mirror-index.md) (the snapshot of 247 entries, 2026-12-03).
