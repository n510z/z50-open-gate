# Z50 Open Gate + Real LUTs + Эмулятор: главный сводный отчёт (10.12.2026)

Этот каталог ([`Z:\proshivka\open+lut\`](https://github.com/n510z/z50-sd-mods/tree/main/docs)) объединяет результаты полного аудита наших наработок в [`Z:\proshivka`](../README.ru.md), исходников/документации Socionext Milbeaut M10V (`mv10\sources\m10v_ca7_rtos`, `m10v_mono`, `socionext-docs`, `tron-forum-extra`), всех 20 репозиториев **ArcaneLantern** (Sony Open Gate, актуально на 09.12.2026) и свежего сканирования **GitHub Nikon** (топ-300 самых свежих репозиториев = страницы 1–21+, актуально на 09–10.12.2026), а также **конкретные доработки, уже внедрённые в [`Z:\proshivka\emulator`](https://github.com/n510z/z50-qemu-emulator/tree/main/workspace-2026-12-16)**.

## Навигация по документам

**19 · S229. Open Gate 4224×2816 ([`19-Z50-S229-OPEN-GATE-RU.md`](../../docs/dec2026/19-Z50-S229-OPEN-GATE-RU.md))** — проверка геометрии WI, журналов, MOV и результатов испытаний. Sony ([`19a-S229-SONY-RU.md`](../../docs/dec2026/19a-S229-SONY-RU.md)) · Sigma и Nikon ([`19b-S229-SIGMA-RU.md`](../../docs/dec2026/19b-S229-SIGMA-RU.md)) · M10V и RTOS ([`19c-S229-M10V-RU.md`](../../docs/dec2026/19c-S229-M10V-RU.md)).

**17 · Передача SD MOD 1.2 для Z50 ([`17-Z50-SD-MOD-HANDOFF-RU.md`](https://github.com/n510z/z50-sd-mods/blob/main/docs/17-Z50-SD-MOD-HANDOFF-RU.md))** — продолжение по меню SD, программам, направляющим, Picture Control, 3D LUT и Log с раздельным экраном и записью. Срез 15.12.2026, ветка S144 для эмулятора.

- [Z50 LIVE. Выбор 3D LUT из Picture Control](https://github.com/n510z/z50-sd-mods/blob/main/builds/sd-menu-live/README-RU.md) — 14.12.2026. Эксперимент для QEMU. Обновление предпросмотра при выборе куба, только LCD. [Маршрут клавиш и отчёт](https://github.com/n510z/z50-sd-mods/blob/main/builds/sd-menu-live/REPORT-RU.md).
- [SD MENU 3D для Z50 C2.60](https://github.com/n510z/z50-sd-mods/blob/main/builds/sd-menu-3d/README-RU.md) — 14.12.2026. Полные 3D LUT с карты, сравнение кадра в Unicorn, обработка RGB16 в QEMU. Штатная запись REC без куба. [Протокол](https://github.com/n510z/z50-sd-mods/blob/main/builds/sd-menu-3d/REPORT-RU.md).
- SD MENU для Z50 C2.60 ([`sd-menu/README-RU.md`](https://github.com/n510z/z50-sd-mods/blob/main/builds/sd-menu/README-RU.md)) — 14.12.2026. Модификация S144 для эмулятора. Меню с SD, битрейт, команды Open Gate, NKA, кривые NKC и экспериментальная проявка Log. Протокол ([`sd-menu/REPORT-RU.md`](https://github.com/n510z/z50-sd-mods/blob/main/builds/sd-menu/REPORT-RU.md)).

| Файл | Содержание |
|---|---|
| `00-INDEX-AND-SUMMARY-RU.md` | Этот файл: выжимка, главные прорывы сессии и сводная дорожная карта |
| [`01-OPEN-GATE-100PCT-4K-5K-PLAN-RU.md`](../../docs/dec2026/01-OPEN-GATE-100PCT-4K-5K-PLAN-RU.md) | Улучшенный Open Gate (100 % матрицы): 4K 30p `K1`, честный разбор 5K/4K+, новые рычаги (`CLKSEL`/`MXIC`, `M=1`, `ddxbase`, PDAF, `Z50APP.BIN`) |
| [`02-REAL-LUTS-MULTIBIT-AND-PICCTRL-RU.md`](https://github.com/n510z/z50-sd-mods/blob/main/docs/02-REAL-LUTS-MULTIBIT-AND-PICCTRL-RU.md) | Видео-LUT до 8 бит (`ctx+0x964` 12-бит + 15-бит кривые + 3×3 CMAT + `Y2C_GAIN` + 36-секторный HSL `0x20381F90`), **точный адрес LUT ЖК** (`0x24052000` + `LTBLASET 0x201444C0`), снятие лимитов Picture Control (99 B-слотов с SD) |
| [`03-EMULATOR-UPGRADES-AND-GUIDE-RU.md`](../../docs/dec2026/03-EMULATOR-UPGRADES-AND-GUIDE-RU.md) | Все внедрённые изменения в [`Z:\proshivka\emulator`](https://github.com/n510z/z50-qemu-emulator/tree/main/workspace-2026-12-16) (H.264 кодер IRQ 110, видеопоток из файла `.z50vid`, фикс красной батареи, 3:2 ЖК + View-LUT, обновлённый GUI `live_camera.py`) |
| [`04-GITHUB-SONY-NIKON-AND-M10V-DIGEST-RU.md`](../../docs/dec2026/04-GITHUB-SONY-NIKON-AND-M10V-DIGEST-RU.md) | Детальный разбор всех находок: ArcaneLantern (20 репо), GitHub Nikon (стр. 1–21+, свежие обновления 04–09.12), M10V SDK и `tron-forum-extra` |
| [`05-EMULATOR-DEEP-KNOWLEDGE-LOG-RU.md`](../../docs/dec2026/05-EMULATOR-DEEP-KNOWLEDGE-LOG-RU.md) | **Глубокий инженерный журнал S168–S169:** всё, что доказано vs опровергнуто (тупики), карта памяти DRAM, протокол H.264 (`0x24070000` IRQ 110), `MOVS_RM`/`MOVFS_R`/DCF/XDMAC и таблица адресов для будущих агентов |
| [`09-Z50-LUT-LOG-VIEWASSIST-MASTER-MAP-RU.md`](https://github.com/n510z/z50-sd-mods/blob/main/docs/09-Z50-LUT-LOG-VIEWASSIST-MASTER-MAP-RU.md) | **Полная актуальная карта LUT + Log + View Assist (13.12.2026):** точный аудит статуса Z50, 1:1 адреса Direct-ISP `.YF4` (Z30 PR #71 → Z50 `0x100E19F2` / `0x10112D70` / `0x10112EBE`), **исправление бага `GTAEN` в View-LUT** (`0x201444C0` маска `0x606`, `IGTBL+LCC+GTBL`, `LGMMD=1`, `DCORE.RPGEN`, хуки `1024b12a`/`1024b258`), 12-бит IIP и дорожная карта `v29 → Z50APP.BIN` |

---

## 1. Главные новые прорывы этой сессии (сверх отчётов 03–04.12)

### Прорыв №1 — Найден НАСТОЯЩИЙ адрес LUT дисплея и регистра включения `LTBLASET` (для «проявленный экран / файл в Log»)
В предыдущем раунде (04.12, `LUTLAB v28`) для View-LUT ЖК искали таблицы по адресу `0x2014A000` (который всегда читался нулями и имел 0 ссылок в прошивке) и перебирали 3 угаданных регистра (`0x20142100`, `0x20144604`, `0x20144770`).

Сверка заголовков `m10v_ca7_rtos` (`__jdsdisp_lch.h`, `__jdsdisp_lch_tbl.h`, `__jdsdisp_dcore.h`, `__jdsdisp_dcore_tbl.h`) с картой Z50/Z30 EXPEED 6 (`nikon-z50-display.c:3511`) выявила **точные аппаратные адреса**:
- **Реальная SRAM-память таблиц LUT ЖК (Inst 1) — `0x24050000` (НЕ `0x2014A000`!)**:
  - `0x24050000..0x240500BF` — `IGTBLA` (Anti-gamma, банк A, 3 × 32 × 12 бит)
  - `0x24050100..0x240501BF` — `IGTBLB` (Anti-gamma, банк B, 3 × 32 × 12 бит)
  - **`0x24052000..0x240520BF`** — **`GTBLA`** (Main Video Gamma, банк A, 3 × 32 × 12 бит)
  - **`0x24052100..0x240521BF`** — **`GTBLB`** (Main Video Gamma, банк B, 3 × 32 × 12 бит)
  - `0x24055000..0x240553FF` — `DCORE GTBLA/B` (выходная гамма после OSD, 2 банка × 3 × 33 × 8 бит)
- **Точный регистр управления LCH (ТОЛЬКО видеослой, ДО наложения OSD — меню не портится!):**
  - **`LTBLASET = 0x201444C0`** (бит 8 `GTAEN` **ОБЯЗАТЕЛЬНО** выставить в `1` перед записью в `0x24052000/2100`, иначе аппаратный мультиплексор SRAM игнорирует запись и возвращает нули; затем бит 9 `GMEN=1`, бит 10 `GMTSL=0/1`, `GTAEN=0`)!
  - **`LCC[0..2] = 0x201444D0..0x201444E7`** — аппаратная 3×3 матрица цветности (12-бит signed) **прямо на видеослое ЖК**!
  - **`LRSZ0..3 = 0x20144400..0x2014440F`** — аппаратный скейлер видеослоя (0.5×–8.0×) → готов для **аппаратного анаморфного de-squeeze на экране**, как у Sony ArcaneLantern!
  - **`TBLASET = 0x20145510`** — управление выходной гаммой DCORE (после OSD).

### Прорыв №2 — Аппаратный 36-секторный HSL + `Y2C_GAIN` в EXPEED 6 MIPU (настоящие кино-LUT до 8 бит!)
Свежие обновления **`WonderLantern/wonder-lantern-z30`** и **`WuYan-JH/Wonder-Lantern-Z-fc`** (09.12.2026 — тот же чип EXPEED 6 APS-C!) + наш аудит `imp_config` (`0x100e19f2`) показывают, что EXPEED 6 MIPU (`0x2038xxxx`) — это **НЕ только `3×1D + 3×3 CMAT`**, а полноценный многоступенчатый цветовой движок:
1. Линейные **15-битные** кривые (`0x20383900`, 6×205 узлов — уже в LUTLAB)
2. Цветовая матрица **3×3 CMAT** (`0x20380B00` — уже в LUTLAB v28)
3. Кривые **яркостно-зависимой насыщенности `Y2C_GAIN`** (`0x203844C8`, 5×129 — ранее считались «нереверснутыми таблицами PC»)
4. **36-секторные (шаг 10°) таблицы оттенка/насыщенности HSL** (`0x20381F90`, 8×36 байт) + 32-секторные 2×2 матрицы цветности `A2`!
5. Ветка **12-битного внутреннего тракта IIP (`ctx+0x964 = 1`)** → все ступени считают в 12 битах (`0xFFF` / `0x800`) с единственным сжатием в 8 бит на финальном порту!

Это закрывает главную слабость `3×1D + 3×3` (ошибки ΔE00 5–8 на `TEAL_ORANGE`, `SUNSET`, `BLEACH`, `vivid_red` и коже/небе).

### Прорыв №3 — Снятие ограничений Picture Control: 99 B-слотов с SD-карты (проверено на железе EXPEED 6!)
Свежий релиз **`JKWTCN/z7ii-extensions`** (07–09.12.2026, тот же EXPEED 6!) доказал на реальной камере:
- В родное меню **`i → Set Picture Control`** и на быстрые кнопки `Fn1/Fn2/REC + диск` добавляются **99 слотов `B-1…B-99`** напрямую с SD-карты (`CUSTOMPC\*.NP3`) с мгновенным превью при прокрутке и автовосстановлением после перезагрузки!
- С индивидуальной калибровкой (`Z72NPCAL.BIN`) средняя ошибка ΔE76 против NX Studio падает с **6.80 до 3.20** (на 101 пресете, проверено 07.12.2026).
- Плюс подтверждена причина сбоев нашего старого импорта на Z50: прошивка ищет **`B:\NIKON\CUSTOMPC\`** (`0x101E9448`), а штатный импорт NP3 с карты на EXPEED 6 (Z30/Z50) отбрасывает пользовательскую кривую — лечится либо собственным загрузчиком B-слотов (`Z50APP.BIN`), либо PTP `0x90CD`.

### Прорыв №4 — Свежие Open Gate находки (декабрь 2026) и честный ответ про 4K / 5K 100 % матрицы
- **По полю зрения 100 % матрицы у нас УЖЕ ЕСТЬ на камере**: **3840×2560 (3:2, квадратный пиксель, 99.2–99.7 % высоты, ~99 % ширины)** на 23.976p/25p (`c2.py --preset verified-tall`), а модуль **`K1`** (3840×2560 @ **29.97p**, 1.151M MB/s, 180/150 Mbps) уже прошёл загрузку в QEMU.
- **Почему «честный 5K / 5568×3712» упирается в железо EXPEED 6 (M-8M / 1-pipe vs M10V DIV2/DIV4):**
  1. Прореживание сенсора `T1=T2=7/5` → буфер 4000 столбцов (3976 реальных столбцов).
  2. Необъяснённый краш камеры при ширине `>3840` (`3856` валит запись за <0.5 с).
  3. Кольцо RAM `0x2D` (625 МБ) и реф-кадр (24.9 МБ) переполняются на 4096+/5K.
  4. Аппаратный кодер H.264 `0x24070000` (HEVC в EXPEED 6 физически нет!) замерен на камере до **1.28–1.31M MB/s** (`5568×3712@16p = 1.292M` уже на пределе).
- **Что НОВОГО можно попробовать для улучшения Open Gate:**
  1. **Проверить `CLKSEL` (`0x04281000..24`) + `MXIC` (`0x20010000`)** из нашего прорыва `linux3` (09.12.2026, ускорил H.264 decode в 19.3× до 41.31 fps!): если делитель такта кодера H.264 в штатной прошивке занижен, его повышение может поднять потолок 1.31M MB/s!
  2. **Из `JKWTCN/z7ii-extensions` (09.12, EXPEED 6 `OG 25`):** аппаратный **`M=1` (без B-кадров)** + нативный **SPS `frame_cropping_flag=1`** + интеграция **OG-режима прямо в штатное меню «Размер/частота» и i-меню** + **RAW12 `.ZRV`** (через штатный NEF lossless компрессор для 1080p/2K 3:2 RAW!).
  3. **Из Sony `ArcaneLantern` (09.12):**
     - **`ddxbase`** — перенаправление таблицы битых/горячих пикселей на базовую полноматричную таблицу (убирает горячие пиксели в новых строках Open Gate: на ZV-E1 упало с 92 до 0).
     - **Согласованная правка PDAF-регистров** (аналог Sony `reg 14/16/25`) и **инвариант окон всех стадий** (исправляет остаточные цветные «двойники» вверху).
     - **Живой de-squeeze по кнопке Fn/C** через аппаратный `LRSZ0..3` (`0x20144400`).

### Прорыв №5 — Внедрены реальные улучшения в `Z:\proshivka\emulator`
При анализе скриншота `screen-before.png` из S167 обнаружена **главная причина перечёркнутого REC**: в левом нижнем углу горит **красная пустая батарея**! В `101f9850` при отсутствии NOR-калибровки батареи (`0x30`/`0x1a`) тип `0` даёт `0` делений (`0 мВ`), из-за чего камера блокирует запись. При `body[4]=2, body[6]=1` в `battery_info_body()` декодер `0x102428e2` → `0x101f9850` сразу возвращает **4 деления (полная) / 9000 мВ (AC)**!

В [`Z:\proshivka\emulator`](https://github.com/n510z/z50-qemu-emulator/tree/main/workspace-2026-12-16) уже внедрены:
1. **[`emulator/models/nikon-z50-h264.h`](https://github.com/n510z/z50-qemu-emulator/blob/main/workspace-2026-12-16/emulator/models/nikon-z50-h264.h)** — рабочий EXPEED 6 кодер H.264 (`0x24070000`, **GIC IRQ 110** вместо мёртвого 106!), динамический SPS/PPS (1080p, 4K, 3840×2560 Open Gate, 5K), fallback банка 1 (`0x498`), защита от переполнения банка, контроль бюджета `1.31M MB/s` и ширины `>3840`.
2. **[`emulator/models/nikon-z50-frame-device.h`](https://github.com/n510z/z50-qemu-emulator/blob/main/workspace-2026-12-16/emulator/models/nikon-z50-frame-device.h) + [`emulator/video_source.py`](https://github.com/n510z/z50-qemu-emulator/blob/main/workspace-2026-12-16/emulator/video_source.py)** — подача **движущегося видео из файла (`.mp4`/`.mov`/папки кадров/`synthetic`)** на виртуальную матрицу (`.z50vid` RGGB12) + опциональный мост `Z50_LCD_LIVE_BRIDGE=1` в буфер ЖК под родной OSD!
3. **[`emulator/prepare_z50.py`](https://github.com/n510z/z50-qemu-emulator/blob/main/workspace-2026-12-16/emulator/prepare_z50.py)** — исправлен рендер **3:2 Open Gate 720×480** (`lh <= h`, NV12 + NV16) + добавлена эмуляция **View-LUT ЖК (`LTBLASET 0x201444C0` + `0x24052000/2100`)** прямо в сканауте ЖК!
4. **[`emulator/z50_input.py`](https://github.com/n510z/z50-qemu-emulator/blob/main/workspace-2026-12-16/emulator/z50_input.py), `session_z50.py`, `live_camera.py`, `lcd_window.tcl`, `rec_ui_probe.py`** — фикс 4-бар AC батареи (`--full-battery`), расширенный пульт (MENU, `i`, стрелки, OK, Del, Fn1/Fn2, ISO, диски Main/Sub, Shutter, REC) и живая телеметрия (Power, LV геометрия 3:2/16:9, DMA, H.264).

---

## 2. План действий (приоритетный порядок)

1. **Эмулятор (без камеры, на хосте с MSYS2):** пересобрать QEMU командой `bash emulator/build-windows.sh` (подхватит `nikon-z50-h264.h`, `nikon-z50-frame-device.h`, 3:2 ЖК и View-LUT), затем прогнать `rec_ui_probe.py --full-battery --h264-model --calibration-nor --paired-tg` и запустить `live_camera.py --frame-video synthetic --h264-model --lcd-live-bridge --disp-lut-model`.
2. **На камере без прошивки (только SD-карта / RAM, откат = выключение):**
   - Проверить **LUTLAB v28** + патч v29 с **точным адресом View-LUT ЖК** (`0x24052000`/`0x24052100` + `LTBLASET 0x201444C0` с `GTAEN=1`) → мгновенно проверить «экран проявленный / файл в Log»!
   - Проверить **`ctx+0x964 = 1`** (12-бит IIP → 8-бит NV12) на 4K записи.
   - Проверить 14 готовых NKC2 (`HASSEY.NKC` + 13 файлов из `cube_fit_v2.py`).
3. **Улучшенный Open Gate + постоянная доставка:**
   - Протестировать **`K1`** (3840×2560 @ **29.97p**, 180/150 Mbps, QEMU-boot-OK) и сверить потолок кодера с профилями `CLKSEL`/`MXIC`.
   - Собрать единый сид-лоад **`Z50APP.BIN`** (резидентные хуки в EG + весь код Open Gate + LUTLAB v29 + 99 B-слотов Picture Control на SD-карте; вынул карту → чистый сток; страховка: `SAPP*.BIN` «3 кнопки ДО батареи»).
