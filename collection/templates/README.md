# Templates · Шаблоны

Templates for new documents and releases of the collection. Documents are written in Russian, so the templates are Russian.
Do not fill them by hand when a script can: [`tools/new_doc.py`](../tools/new_doc.py) makes a numbered document in the right folder, and
[`tools/new_release.py`](../tools/new_release.py) lays out a release with checksums. The procedure is in [../AGENT-HANDOFF.md](../AGENT-HANDOFF.md).

Шаблоны новых документов и релизов. Заполнять вручную не обязательно: [`tools/new_doc.py`](../tools/new_doc.py) создаёт документ с
очередным номером в нужной папке, [`tools/new_release.py`](../tools/new_release.py) раскладывает релиз с контрольными суммами. Порядок работы —
[../AGENT-HANDOFF.ru.md](../AGENT-HANDOFF.ru.md).

| Template | Used for | Script |
|---|---|---|
| [HANDOFF-RU.md](HANDOFF-RU.md) | handoff / result document `NN-Z50-<TOPIC>-RU.md` (open gate, SD mods, Linux) | `new_doc.py handoff` |
| [STAGE-RU.md](STAGE-RU.md) | emulator stage report `S<NNN>-<TOPIC>-RU.md` | `new_doc.py stage` |
| [CAMERA-TEST-RU.md](CAMERA-TEST-RU.md) | camera test protocol (firmware, Open Gate, Linux) — the only basis for `[CAM]` | `new_doc.py camera-test` |
| [FIRMWARE-RELEASE-RU.md](FIRMWARE-RELEASE-RU.md) | `releases/firmware/EG1630<x>/README-RU.md` | `new_release.py firmware` |
| [LINUX-UPDATE-RU.md](LINUX-UPDATE-RU.md) | `releases/linux/updates/NN-<NAME>-from-<BASE>/README-RU.md` | `new_release.py linux-update` |
| [EMULATOR-RELEASE-RU.md](EMULATOR-RELEASE-RU.md) | notes of a new emulator build (`releases/emulator-windows/CHANGES-RU.md`) | `new_release.py emulator` |
| [ADDON-SET-RU.md](ADDON-SET-RU.md) | a set of card add-ons / LUTs in `releases/luts-and-sd-addons/<name>/` | `new_release.py addons` |

Placeholders look like `{{NAME}}`; the scripts fill the ones they know and leave the rest for you.
