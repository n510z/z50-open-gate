# SESSION-S108-NOW — что снимаем с текущей прошивки S108 прямо сейчас

Дата: 2026-11-07. База: на камере S108 (open gate, USB-отладка FEE0/FEE2/FEE3/FEE5/FEE6,
гейт видеорежима 0x158e). Расширения ПК-инструментов (НЕ прошивки):
`calibration` теперь снимает **все 8 блоков blob2**, добавлен профиль **imp-deep**
(IMP +0x000..+0x7ff, out-channel, channel-2) — внутри whitelist.

## Что S108 ДАЁТ без перепрошивки

| Цель | Профиль/команда | Что получаем |
|---|---|---|
| **Сенсорный блоб: 24 режима** | `z50_debug.py capture --profile calibration` | полные 0x50-записи всех режимов [К S22] |
| **Калибровки blob2: все 8 req** | тот же | 8×0x5860 байт поколонч. чёрного уровня |
| **П1 (частично)** | `--profile imp-deep` на 4K-записи и на 3280 | IMP +0x400..+0x7ff, out-channel, channel-2 → поиск финального масштабатора |
| **П4 (проба)** | FEE1/FEE2 в режиме просмотра | открыт ли гейт в playback (неизвестно — дёшево проверить) |
| База/identity | `z50_probe.py info` + FEE1 | 73 операции, SHA, гейт-флаг |

## Чего S108 НЕ даёт (нужны другие сборки)

- Журнал команд сенсора ch8 (П7: 1080p60/100/120) → сборка S48-diag.
- Блоки 0x2020xxxx и кодер 0x2407xxxx (П1-полный) → новая сборка с whitelist.
- FEE7 NOR-дамп → теперь НИЗКИЙ приоритет: режимы и blob2 уже в RAM!

## Сценарий сессии (владелец: подключить камеру USB, MTP/PTP, включена)

```
# 0. identity (фото-режим безопасен)
python tools/z50_usb/z50_probe.py info

# 1. Переключить камеру в видео 4K30 (без записи), дать 3 с
python tools/z50_usb/z50_debug.py capture --profile calibration --label s108-calibration-4k
python tools/z50_usb/z50_debug.py capture --profile imp-deep --label s108-impdeep-4k-idle

# 2. Начать запись 4K 29.97 (~5 с), во время записи:
python tools/z50_usb/z50_debug.py capture --profile imp-deep --label s108-impdeep-4k-rec
# стоп записи

# 3. То же на open-gate 3280 (режим S108): видео → запись → во время:
python tools/z50_usb/z50_debug.py capture --profile imp-deep --label s108-impdeep-3280-rec

# 4. (П4-проба) Режим просмотра wide-клипа → попробовать:
python tools/z50_usb/z50_debug.py capture --profile quick --label s108-playback-probe
#   (если гейт закрыт — увидим отказ в отчёте, это тоже результат)
```

Результаты: `reports/usb-captures/<timestamp>-<label>/` (snapshot.json + .bin + audit).
Артефакты → `hardware-evidence/camera/` + анализ с классом [К].
