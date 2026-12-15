# External notes: evidence, scripts, third-party project analyses

[Русская версия](README.ru.md)

The "external world" block: the evidence tables and scripts behind the analyses of other camera
platforms, and three long notes about related projects.

| Folder | What it is |
|---|---|
| [`evidence/`](evidence/) | a pointer page only: the seventeen tables themselves live in the sibling repository [z50-firmware-re/evidence/](https://github.com/n510z/z50-firmware-re/blob/main/evidence/README.md) |
| [`evidence-scripts/`](evidence-scripts/) | the scripts that produced the [`evidence/`](evidence/) tables (static analysis and emulation) |
| [`project-notes/`](project-notes/) | analyses of third-party projects: Pentax K-1 II / Theta, the T-Kernel API from sources, zhaoo/m10v (Russian only for now) |

Dependencies of the [`evidence-scripts/`](evidence-scripts/) scripts: the `capstone`, `unicorn`, `numpy` packages
(external dependencies, not included in the repository; installed via pip).

## Licenses and rights

The tables and scripts are our own; the notes in [`project-notes/`](project-notes/) quote public repositories whose
rights remain with their authors.

## Provenance

workspace: [`mv10/evidence`](https://github.com/n510z/z50-firmware-re/tree/main/mv10-workspace/evidence), [`mv10/notes`](https://github.com/n510z/z50-firmware-re/tree/main/mv10-workspace/notes), 2026-11.
