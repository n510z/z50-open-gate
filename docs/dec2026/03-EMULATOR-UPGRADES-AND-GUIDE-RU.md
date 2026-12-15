# Эмулятор Nikon Z50 (`Z:\proshivka\emulator`): внедрённые улучшения, верификация и инструкция

**Дата:** 10.12.2026 | **Репозиторий:** [`Z:\proshivka\emulator`](https://github.com/n510z/z50-qemu-emulator/tree/main/workspace-2026-12-16) | **Этап:** S168–S169 (пересобрано и верифицировано на Windows-хосте)

---

## 1. Что установлено и пересобрано на рабочей машине

На хосте развёрнут полный сборочный и тестовый тулчейн (прописан в постоянный User `PATH`):
- **MSYS2 + MinGW64** (`C:\msys64\mingw64\bin`): `gcc 16.2.0`, `ninja 1.13.2`, `glib2 2.90.2`, `pixman`, `pkgconf`, `tk 8.6.18` (`wish.exe`), `zlib`, `zstd`, `make`.
- **Python 3.12.10** (`%USERPROFILE%\AppData\Local\Programs\Python\Python312\python.exe`): `pillow 13.0.0`, `numpy 2.5.5`, `unicorn 2.1.4`, `capstone 5.0.9`, `keystone-engine 0.9.2`, `pyelftools 0.33`.
- **FFmpeg 9.1** (`ffmpeg`, `ffprobe`, `ffplay`).
- **Пересобран `qemu-system-arm.exe`** (быстрый инкрементальный сборщик [`emulator/rebuild_fast.py`](https://github.com/n510z/z50-qemu-emulator/blob/main/workspace-2026-12-16/emulator/rebuild_fast.py), ~50 с):
  - SHA-256 (S169): `9ed10b3fb1db7a92f6929e4345cd7d3a527d99780d1c47fe37a6149cdb09f040`
  - Манифест `emulator/.build/build/z50-build.json`: `source_matches_build_manifest: true`, `binary_matches_build_manifest: true`.
  - Предыдущий бинарник S167 сохранён как `emulator/.build/build/qemu-system-arm-s167-backup.exe`.

---

## 2. Четыре реальных блокера, найденных и снятых в S168

### 2.1 Красный пустой аккумулятор (0 делений) → штатное сетевое питание AC (9000 мВ / 4 деления)
- **Причина:** без NOR-таблиц батареи (`0x30` / `0x1a`) функция `0x101f9850` при `DAT_c235833c == 0` возвращала 0 делений и 0 мВ, из-за чего в углу горел красный разряженный аккумулятор.
- **Решение (`z50_input.py`, `full_battery=True`):** в кадре MCU канала 4 типа 3 выставлены `body[4]=2, body[6]=1`. Штатный декодер `0x102428e2` переводит `0x101f9850` в ветку AC (`4` деления / `9000` мВ) без единой правки RAM.
- **Результат:** на реальном экране Z50 горит **значок вилки сетевого питания (AC)**, предупреждение об АКБ исчезло.

### 2.2 «Err», перечёркнутый `REC` и `[--m--s]` → `[🎥 17m16s]` и разрешение записи
- **Причина:** на 512 МиБ карте и без активной модели захвата рекордер получал нулевую длительность записи.
- **Решение:** локальная 4 ГиБ FAT32 SDHC-карта (`C:\tmp\sd-4gb.img`, создаётся `create_sd.py --size-mb 4096`) + `Z50_V6_SENSOR/FRAME/RESIZER_MODEL`.
- **Результат:** прошивка сама вычисляет остаток **`[🎥 17m16s]`** (`0xfcee0 = 1 036 000 мс` в `0xc288fc70+0xbc`), `0xc18e70c0 = 1`, `0xc18e70c4 = 0`, «Err» и перечёркнутые значки `REC`/камеры полностью исчезли.

### 2.3 Главное открытие S168: камера загружалась в режим селфи (откинутый на 180° экран)!
- **Наблюдение:** экран был горизонтально отзеркален (`[s61m71 🎥]`, `FA`, `--F`, `[S]`), отображались только минимальные иконки селфи (`[+/- 0.0]`, `[hand AF]`, `[O]`), а кнопки `MENU` и `i` игнорировались.
- **Первопричина в прошивке C2.60:** задача **`TFTTILT`** (`0x10252722` → `0x102526ac` → `0x10252760`) читает датчик Холла шарнира экрана — **GPIO ресурс `0x5F` = регистр `0x04282018`, бит 2 (`0x0004`)**. Уровень **`0`** означает «экран откинут вниз на 180° (автопортрет)», уровень **`1`** — «обычное положение». В QEMU несмоделированный пин читал `0`!
- **Решение (`prepare_z50.py`, опция `Z50_TFT_TILT_NORMAL=1`):** при включении флага чтение `0x04282018` выставляет бит 2 = `1` (включено по умолчанию в `z50_input.shooting_env()`).
- **Результат:** прошивка переключила аппаратную команду панели LCD с `Z50_PANEL_TX 1c02` (зеркало) на **`1c00`** (норма) и вывела **полный штатный интерфейс видеосъёмки Nikon Z50** (`M`, `MF`, `1080p60 [🎥 17m16s]`, `Active D-Lighting OFF`, `PicCtrl A`, `WB A1`, стерео-индикатор звука L/R, `[hand AF]`, `[i]`, `WIDE`, `MIC A`, вилка `AC`, `F--`, `[camera][S]`)!

### 2.4 Стабилизация `z50_input.shooting_env()`
- Исправлена ошибка, из-за которой `shooting_env()` удалял `Z50_EXMCU_SYSTEM_PUSH` и уводил `SVCLENS` в бесконечный цикл повторов (`channel 13 cmd 4`, питание 0). Теперь `live_camera.py` стабильно загружается до **питания 4**.

---

## 3. Все внедрённые подсистемы в `Z:\proshivka\emulator`

Все новые устройства реализованы строго по [`TZ-EMULATOR-RU.md`](https://github.com/n510z/z50-qemu-emulator/blob/main/workspace-2026-12-16/TZ-EMULATOR-RU.md) (**100 % opt-in через `Z50_*`**, без флагов поведение побайтно прежнее).

1. **Кодер H.264 EXPEED 6 — [`emulator/models/nikon-z50-h264.h`](https://github.com/n510z/z50-qemu-emulator/blob/main/workspace-2026-12-16/emulator/models/nikon-z50-h264.h) (`Z50_H264_MODEL=1`):**
   - База `0x24070000`, **исправлен GIC IRQ `106 → 110`** (`0x6E`).
   - Динамическая геометрия SPS/PPS/slice из `0xE00`/`0xE04` с точным `frame_cropping_flag` (1080p, 4K, 3840×2560 Open Gate, 2070×1380, 5K), отражение макроблоков в `0xD08`, fallback банка 1 на `0x498`, защита от переполнения банка (`IDR_PCM` либо бит-точный `IDR_DC` с CAVLC `Intra16x16DCLevel = '1'`), опция `Z50_H264_ALL_INTRA=1`, контроль кремниевого бюджета EXPEED 6 (`1.31M MB/s` и `width > 3840`).
   - **Верифицировано `ffprobe -v error` (0 ошибок/предупреждений):** 1920×1080, 3840×2160 и 3840×2560 Open Gate.
2. **Движущееся видео на виртуальную матрицу — [`emulator/models/nikon-z50-frame-device.h`](https://github.com/n510z/z50-qemu-emulator/blob/main/workspace-2026-12-16/emulator/models/nikon-z50-frame-device.h) + [`emulator/video_source.py`](https://github.com/n510z/z50-qemu-emulator/blob/main/workspace-2026-12-16/emulator/video_source.py) (`Z50_FRAME_VIDEO`, `Z50_LCD_LIVE_BRIDGE=1`):**
   - Формат `.z50vid` (32 Б заголовок `Z50V` + кадры RGGB12 LE16) из любого `.mp4`/`.mov`/`.mkv` (через `ffmpeg`), папки PNG/JPG или встроенной анимированной таблицы **`synthetic`** (с контрастными верхними/нижними полосами зоны 3:2 Open Gate и серой шкалой для оценки LUT).
   - Поддержка полноэкранного **3:2 `720×480` NV16/NV12** и 16:9 `720×404` в `z50_lcd_present_camera` + прямой мост `Z50_LCD_LIVE_BRIDGE=1` в видеослой ЖК с автоматическим кропом `3:2` vs `16:9` под реальным OSD.
3. **Аппаратный View-LUT JDSDISP3A — [`emulator/prepare_z50.py`](https://github.com/n510z/z50-qemu-emulator/blob/main/workspace-2026-12-16/emulator/prepare_z50.py) (`Z50_DISP_LUT_MODEL=1`):**
   - Читает реальную 3×32 12-битную SRAM дисплея `0x24052000` (GTBLA) / `0x24052100` (GTBLB), управляемую `LTBLASET` (`0x201444C0`, биты `GMEN=0x200`, `GMTSL=0x400`), и применяет кривую **только к видеослою ДО альфа-композитинга OSD**.
   - **Визуально доказано в живом QEMU** (`reports/s168-evidence/01-stock-before-lut.png` → `02-stock-after-viewlut.png`): видеослой перекрасился в тёплый киношный LUT (голубой `(1,212,212) → (3,151,65)`), а весь интерфейс Nikon Z50 остался чисто белым!
4. **Проверка Open Gate прошивки (`output/open-gate-s144/EG1630WE.BIN`):**
   - Успешно загружена до питания 4, маски `0x4000`, `720×480` NV16 и штатного OSD поверх движущегося 3:2 видео (`reports/s168-evidence/03-opengate-s144.png`).
5. **Пульт и однокомандный запуск — `lcd_window.tcl`, `live_camera.py`, `rec_ui_probe.py`, `run-live-camera.ps1`:**
   - Полный набор кнопок Z50 (MENU, i, стрелки, OK, Del, Fn1, Fn2, ISO, Main-/+, Sub-/+, Shutter, REC, тачскрин, хоткеи) + живая строка телеметрии.

---

## 4. Как запускать сейчас (в один клик)

### Способ 1 — Готовый PowerShell-лаунчер (рекомендуется)
```powershell
# 1. Штатная прошивка C2.60 + встроенная движущаяся таблица 3:2 Open Gate + View-LUT + H.264:
powershell -ExecutionPolicy Bypass -File Z:\proshivka\emulator\run-live-camera.ps1

# 2. Подача СВОЕГО видеофайла (.mp4 / .mov) на виртуальную матрицу Z50:
powershell -ExecutionPolicy Bypass -File Z:\proshivka\emulator\run-live-camera.ps1 -VideoFile "C:\path\to\video.mp4"

# 3. Запуск с Open Gate прошивкой (S144):
powershell -ExecutionPolicy Bypass -File Z:\proshivka\emulator\run-live-camera.ps1 `
  -Firmware "Z:\proshivka\emulator\output\open-gate-s144\EG1630WE.BIN"
```
Лаунчер сам добавляет `MSYS2/Python/FFmpeg` в `PATH`, переносит временные файлы сессии на быстрый локальный диск (`C:\tmp\z50-sessions`), автоматически создаёт 4 ГиБ SDHC-карту (`C:\tmp\sd-4gb.img`) и открывает окно ЖК-экрана Z50.

### Способ 2 — Пересборка QEMU после правки C-моделей (~50 с)
```powershell
python Z:\proshivka\emulator\emulator\prepare_z50.py
python Z:\proshivka\emulator\emulator\rebuild_fast.py
```

### Способ 3 — Прогон верификационных тестов и запись `.MOV` прошивкой
```powershell
python Z:\proshivka\emulator\emulator\test_s168_upgrades.py
python Z:\proshivka\emulator\emulator\test_s169_upgrades.py
python Z:\proshivka\emulator\emulator\test_z50_c_models.py
python Z:\proshivka\emulator\emulator\test_lcd_camera_layout.py

# Запись реального .MOV силами прошивки Nikon Z50 на виртуальную FAT32 SD-карту:
python Z:\proshivka\emulator\emulator\record_mov_demo.py --preset 1080p-colorbars --output C:\tmp\demo_1080p.MOV
python Z:\proshivka\emulator\emulator\record_mov_demo.py --preset 4k-compact --output C:\tmp\demo_4k.MOV
python Z:\proshivka\emulator\emulator\record_mov_demo.py --preset opengate-s144 --output C:\tmp\demo_og.MOV
```

---

## 5. Результаты тестирования и честный статус (S168–S169)

**Пройдено 48/48 автотестов без ошибок:**
- `test_s168_upgrades.py` (4/4), `test_s169_upgrades.py` (4/4), `test_z50_c_models.py` (11/11, `gcc -Werror`), `test_lcd_camera_layout.py` (4/4), `test_boot_battery.py` (2/2), `test_boot_lens.py` (2/2), `test_boot_health.py` (3/3), `test_boot_calibration.py` (4/4), `test_camera_input.py` (6/6), `test_camera_console.py` (4/4), `test_orientation_device.py` (1/1), `test_orientation_variant.py` (1/1), `test_z50_device_dispatch.py` (1/1), `test_frame_device.py` (1/1).

**Сохранённые доказательства (реальные кадры и `.MOV` из QEMU):**
- [`Z:\proshivka\emulator\reports\s168-evidence\01-stock-before-lut.png`](https://github.com/n510z/z50-qemu-emulator/blob/main/workspace-2026-12-16/reports/s168-evidence/01-stock-before-lut.png) / `02-stock-after-viewlut.png` / `03-opengate-s144.png` — штатный Live View, аппаратный View-LUT `LTBLASET=0x200` + `0x24052000` (видео перекрашено, OSD не тронут) и Open Gate S144 Live View.
- [`Z:\proshivka\emulator\reports\s169-evidence\02-menu-playback-clean.png`](https://github.com/n510z/z50-qemu-emulator/blob/main/workspace-2026-12-16/reports/s169-evidence/02-menu-playback-clean.png) и `03-menu-photo-shooting-clean.png` — реальное интерактивное меню Nikon Z50 (`PLAYBACK MENU`, `PHOTO SHOOTING MENU`, переключение кнопками `MENU`/`LEFT`/`DOWN`/`RIGHT`, **нулевое** просвечивание Live View).
- `Z:\proshivka\emulator\reports\s169-evidence\DSC_0001_1080p_colorbars.MOV` (**3.18 МБ**, `1920×1080`, `29.97p`, `IDR_PCM`, `qt  niko`, `ffprobe -v error`: 0 ошибок) + декодированный `04-mov-1080p-colorbars-frame0.png` (чёткие SMPTE-полосы из DRAM).
- `Z:\proshivka\emulator\reports\s169-evidence\DSC_0001_4k_stock_firmware.MOV` (**98 КБ**, `3840×2160` 4K, `29.97p`, 30 кадров, `qt  niko`, `ffprobe -v error`: 0 ошибок).
- `Z:\proshivka\emulator\reports\s169-evidence\DSC_0001_opengate_s144_3216x2160.MOV` (**87.5 КБ**, **`3216×2160` 3:2 Open Gate S144**, `29.97p`, 30 кадров, `qt  niko`, `ffprobe -v error`: 0 ошибок).

**Что честно остаётся следующим этапом (S170):**
1. **Автономная запись `.MOV` физической кнопкой `REC` из Live View (`APPLV`):** сейчас реальные `.MOV` записываются прошивкой через вызов её нативных API записи (`0x1026e9b9`, `0x1026cf3f`, `0x102772ef`, `0x1026cf95`, `0x1026cf9f`, `0x1026cfb7`). Для автономного запуска по кнопке `REC` нужно переключить физический рычажок Photo/Movie в `KEY_STORE` и перевести `capture_frame_code (0xc18c05fb)` из фото-LV (`2`) в видео-LV с `movie_prepare_state (0xc18c0609) = 1`.
2. **Подробный инженерный журнал (факты, адреса, опровергнутые гипотезы):** [`Z:\proshivka\open+lut\05-EMULATOR-DEEP-KNOWLEDGE-LOG-RU.md`](05-EMULATOR-DEEP-KNOWLEDGE-LOG-RU.md) и статус S169 [`Z:\proshivka\emulator\S169-STATUS-RU.md`](https://github.com/n510z/z50-qemu-emulator/blob/main/workspace-2026-12-16/S169-STATUS-RU.md).
