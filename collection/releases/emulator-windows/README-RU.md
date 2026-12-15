# Эмулятор Nikon Z50 для Windows x64 (сборка 15.12.2026)

> Архивная документация. Ссылки на неопубликованные сборки заменены именами файлов.

QEMU 10.2.4 с моделью Z50 (EXPEED 6 / Milbeaut M-10V), собранный MSYS2 mingw64 gcc. Загружает настоящую
прошивку Z50 C2.60 (стоковую или нашу модифицированную), показывает живой LCD, принимает кнопки, пишет
MOV на виртуальную SD. Хронология сборок — S158…S239 в
[z50-qemu-emulator/workspace-2026-12-16](https://github.com/n510z/z50-qemu-emulator/tree/main/workspace-2026-12-16) (`S*-STATUS-RU.md`).

## Состав

| Путь | Что |
|---|---|
| `emulator\.build\build\qemu-system-arm.exe` + 8 DLL | бинарник (SHA-256 в `QEMU-SHA256.txt`), зависимости проверены по таблице импорта: glib, intl, iconv, pcre2, zlib, winpthread, gcc_s |
| `emulator\*.py` | весь Python-код: `live_camera.py` (окно LCD и кнопки), `boot_z50.py`, `create_sd.py`, [`session_z50.py`](../../workspace-archive/from-c-desktop/emulator/emulator/session_z50.py), `z50_input.py`, `video_source.py`, лаборатории и тесты |
| [`emulator\qemu\`](https://github.com/n510z/z50-qemu-emulator/tree/main/workspace-2026-12-16/emulator/qemu), [`emulator\models\`](https://github.com/n510z/z50-qemu-emulator/tree/main/workspace-2026-12-16/emulator/models) | исходники устройств Z50 (`nikon-z50-display.c`, модели IIP-video, H.264, JPEG, MIPU-LUT, объектив, FTZ, M3-IPCU…) и генератор оверлея [`prepare_z50.py`](../../workspace-archive/from-c-desktop/emulator/emulator/prepare_z50.py) |
| `run-live-camera.ps1` | запуск живой камеры |
| [`AGENTS-emulator-journal.md`](AGENTS-emulator-journal.md) | журнал правил и результатов S5…S77 (что доказано на камере, что нет) |
| `firmware\` | пусто: сюда кладёте образ |

## Что нужно на ПК

- Python 3.12 (x64) с `numpy`, `Pillow`; для подачи настоящего видео в сенсор — `av` (PyAV) или `ffmpeg` в PATH.
- Образ прошивки: любой `EG1630*.BIN` из [../firmware/](../firmware) (например `EG1630WO.BIN` или
  последний `EG1630XM.BIN`) или стоковый EG, извлечённый из официального `Z_50_0260.bin`
  (`py z50fw.py extract --package Z_50_0260.bin` — [FIRMWARE-BUILD](https://github.com/n510z/z50-sd-mods/blob/main/FIRMWARE-BUILD.ru.md)). Стоковой прошивки в коллекции нет.

## Запуск

```powershell
cd <папка emulator-windows>
.\run-live-camera.ps1 -Firmware ..\firmware\base-WO-WI-for-emulator\EG1630WO.BIN
.\run-live-camera.ps1 -Firmware ..\firmware\EG1630XM-latest\EG1630XM.BIN -LiveView
.\run-live-camera.ps1 -Firmware <BIN> -VideoFile C:\Videos\sample.mp4
```

Без `-SdImage` скрипт сам создаёт 4 ГиБ FAT32 (`create_sd.py`). Чтобы проверить SD-дополнения, скопируйте
файлы из [../luts-and-sd-addons/card-addons-XL/](../luts-and-sd-addons/card-addons-XL) в образ карты
([`emulator\fat_list.py`](https://github.com/n510z/z50-qemu-emulator/blob/main/workspace-2026-12-16/emulator/fat_list.py) показывает содержимое). Окно закрывается — QEMU останавливается. Сеансы пишутся в
`C:\tmp\z50-sessions` (переменная `Z50_SESSION_DIR`).

## Границы модели (честно)

Результат эмулятора — не результат камеры. Live View, запись 1080p/4K/Open Gate (вплоть до 4176×2784 25p) и
меню исполняются настоящим кодом прошивки, но сенсор, ISP-пиксели, звук и тайминги — модели; таблица
«что доказано» — в [z50-qemu-emulator/workspace-2026-12-16/docs](https://github.com/n510z/z50-qemu-emulator/tree/main/workspace-2026-12-16/docs)
([`EMULATOR-COVERAGE-2026-12-11-RU.md`](https://github.com/n510z/z50-qemu-emulator/blob/main/workspace-2026-12-16/docs/EMULATOR-COVERAGE-2026-12-11-RU.md)) и в [`S230-STATUS-RU.md`](https://github.com/n510z/z50-qemu-emulator/blob/main/workspace-2026-12-16/S230-STATUS-RU.md). Лицензия кода эмулятора — GNU GPL v2.0 или новее
([`emulator\COPYING`](https://github.com/n510z/z50-qemu-emulator/blob/main/workspace-2026-12-16/emulator/COPYING)).
