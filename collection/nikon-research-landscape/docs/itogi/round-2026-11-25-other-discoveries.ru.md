# ИТОГИ РУНДА 24–25.11.2026 — ВСЕ ОСТАЛЬНЫЕ ОТКРЫТИЯ АГЕНТОВ (кроме Linux-ЖК)

[English version](round-2026-11-25-other-discoveries.md)

> Архивный документ. Первоисточник: [`Z:\proshivka\isledovania\2026-11-24-socionext-lcd`](../../../workspace-archive/isledovania/2026-11-24-socionext-lcd/README.ru.md) (итоги исследований 24–25.11.2026), 2026-11-25.

Дата: 2026-11-25 (раннее утро). Составил координатор по отчётам агентов раунда
(рабочая папка [`isledovania/2026-11-24-socionext-lcd`](../../../workspace-archive/isledovania/2026-11-24-socionext-lcd/README.ru.md)). Linux-ЖК вынесен отдельно:
[`2026-11-25-LINUX-Z50-ITOGI-RU.md`](../../../workspace-archive/isledovania/2026-11-25-LINUX-Z50-ITOGI-RU.md). Полные первоисточники: `mv10/docs/47` (экосистема/open
gate/эмулятор), `docs\49` (похожие процессоры), отчёты агентов в их папках.

---

## A. Open gate и разрешения видео (агент A2b, завершён)

Полный план: [`a2b-opengate\notes\OPEN-GATE-PLAN-RU.md`](../../../workspace-archive/isledovania/2026-11-24-socionext-lcd/a2b-opengate/notes/OPEN-GATE-PLAN-RU.md) (85 КБ, финальный). Выжимка проверенного:

### Что доказано
- **Потолок Z50 по видео уже достигнут на камере [CAM]: 3840×2560 (3:2) при 23,98/25 к/с** (живые правки RAM,
  док 25). Выше тракт не даёт: ширина >3840 роняет запись [CAM], кодер ≈1,28–1,31 млн макроблоков/с (4K50/60
  = 1,62/1,94 млн — недостижимо), финальный скейлер не найден. N-RAW/HEVC/ProRes RAW в EG Z50 нет
  (строк hvc1/hev1/hvcC — 0; в мультиплексоре только avc1/avcC).
- **Таблица видеорежимов** `0x106459CC` (30 записей по 0x1C: Ш, В, tb, dur, M, N, max, avg); селектор
  `0x103542DC` (вход: размер/частота/качество), копия записи `0x103543C4`, геттер GOP `0x103543E6`.
  **Селектор сверен с родным кодом на Unicorn: 176 входов + полный перебор 5632, 0 расхождений.**
- **Строки 20–23 таблицы (1280×720 60p/50p) в меню Z50 не используются** — четыре свободные записи.
- Z30 C 1.20 (`0x10713154`): содержимое то же; записей 3:2 нет; переносить нечего. У Z50II/Z30/Zfc
  open gate нет (веб-сводки). Кроп-факторы: 4K 30/25/24p и 1080p60 — без кропа; 1080p 120p/100p — кроп 1,5×.
- **Скрытых строк в меню размера кадра Z50 НЕТ** (страница `0x11D8936C` — ровно 13 строк/13 событий; таблица
  `0x11E17EA0` и слоты `0x3D/0x3E` — это дописанная область S144) — приём RdWing (Z6III) непереносим.
- Индексы режимов захвата 0…12 дают `movie_mode_index` `0x1041834C` и `movie_mode_derive` `0x103E7FEA`;
  **где индекс превращается в код размера — не найдено** (выдать код 3 некому).
- Кандидаты на «финальный скейлер»: `post_isp_crop_read` `0x10125248`, `post_isp_buffer_select` `0x10126074`
  (имена из атласа, код не разбирался).

### Готовый артефакт (файл, НЕ прошивка)
- **Патч строк 20–23 → 3:2 3840×2560**: `a2b-opengate\out\og-rows-c\eg1630_026000.og-rows.bi`
  (модуль EG, 31 404 090 Б, SHA-256 `36d903bc…e022ac`, CRC пересчитан). Изменения: строки 20/22 →
  3840×2560 tb 24000/1001 и 25000/1000, M=1 N=12, 180/150 Мбит/с (High/Normal); код селектора
  `0x103542EC` (`cmp r4,#2`→`#3`) и обработчик `0x103543A6`. Скрипт: `src\make_og_rows.py` (ключ
  `--size-code`). Самопроверка на Unicorn: штатные размеры не изменились (44/44), различие ровно в 8
  входах из 5632 (`out\selfcheck\diff-stock-vs-patched.txt`).
- **Чего патч не делает и что нужно для полной идеи 1** (3:2 в сборке, четыре обязательные правки высоты
  2640): `0x1136E134` (2268→2688), код `0x101245E2` (`40 F6 DC 00`→`40 F6 80 20`), `0x11369496`
  (2240→2656), строки пирамиды (567→660, 284→330); только таблиц — 2 конфликта памяти, с четырьмя
  правками — 0 (`out\contract-tall-2640-v3.json`).
- **На камере ничего не прошивалось.** Внедрение: патч — заготовка для будущего модуля EG; полный путь —
  идеи 1+2+3 плана §6 (геометрия тракта + битрейты ≥170/140 + меню по рецепту S136).

## А-доп. Финал A1 (экосистема, 25.11): [`a1-github\FINAL-RU.md`](../../../workspace-archive/isledovania/2026-11-24-socionext-lcd/a1-github/FINAL-RU.md) (27 КБ)

- **Скачано всего: 70 папок в sources (итого 191), 36 PDF Socionext (~47 МБ), 25 веб-статей, die shot EXPEED 7.**
- **Свежее GPL-окружание нашего кремния**: портал Ricoh OSS — **Stubby 1.00.1 + Linux 5.15.182 для GR IV**
  (`milbeaut_ricoh_EG1_HM`, `sc2000-ricoh.dtsi`, ipcufs) — новее нашего m10v_mono (4.4.15); 65 архивов, вкл.
  K-3 III до 2.20 (`sources\ricoh-imaging_oss\`, выборочная распаковка).
- **Карта регистров дисплея** доведена: 0x20147000 = **OSD1 (свободная плоскость)**; два разделительных опыта
  (FDOEN — аппаратный цвет на шину панели без DMA; чтение INTF/AXISTS). ВНИМАНИЕ: по блоку 0x2014C0xx мнения
  агентов РАСХОДЯТСЯ: A5 — Synopsys MIPI DSI TX (в режиме ЖК выключен и в стоке), A1 — «включение выхода»,
  главный кандидат. Проверять только чтением на живой камере.
- **AMP-чертежи**: goprofw `ispterm` (консоль RTOS-шелла из Linux; «возможности диктует RTOS»), GRKit
  (установщик в Linux пишет хуки в живой RTOS через /dev/mem; холст 720x480 ARGB), radium-wang GR4
  (память AMP, заводское меню, QEMU-подъём стокового ядра).
- **Методы**: пары камер с SHA-256-окнами (Fenestra Z9-Zf — переносимо на Z6II-Z50), OpenVG-слой Nikon
  байт-в-байт между камерами, Zig как Thumb-компилятор, SHELLCMD-таблицы (650/957 символов).
- **Даташиты**: MB86S27 = M-8M (2xA5 «RTOS/Linux», 4K30 H.264, 1,3 Вт — профиль EXPEED 6); 3 спецификации
  MB86M24/25/26 зашифрованы AES; буклет Milbeaut 2015 обрезан в самом Wayback. Регистровых даташитов
  SC2000A/EXPEED 6/SC2006A в сети нет (NDA); die shot EXPEED 6 не существует.

## Б. Эмулятор и «рекордер видео» (агент A2a, завершён)

Итоговый отчёт: [`a2-emulator\notes\FINAL-RU.md`](../../../workspace-archive/isledovania/2026-11-24-socionext-lcd/a2-emulator/notes/FINAL-RU.md) (v4).

### Работает (проверено, в т.ч. координатором)
- **Съём экрана настоящего QEMU в MP4**: `a2-emulator\src\emu_watch.py` + `main\emu-video\emurec.py`;
  прогоны `out\emu\watch-lcd-default.mp4` (613 кадров) и 9 частей `watch-lcd-v3-part001…009.mp4`
  (186 кадров, режим `--idle 20 --segment 10`) — все декодируются. Один ранний файл `watch-boot.mp4`
  не читается (рекордер сняли до закрытия; поэтому в emurec появились `--segment`/`--idle`/`--frag`).
- **Конвертер «фото → сцена сенсора»** `src\mkscene.py`: 5600×3728 LE16 Bayer, 4 паттерна, разметка;
  selftest 13/13. В эмулятор сцена пока не подавалась (модель читает один файл за прогон — нужна правка-копия
  `frame-device.h`).
- **Куски «виртуального рекордера»**: регистры конфигурации кодера сняты Unicorn-стендом (89 записей,
  `out\enc\encoder-lab.json`); модель регистра статуса `src\encmodel.h`+`encmodel_test.c` (45 проверок PASS
  на хосте, gcc -Wall -Wextra -Werror); сборщик MP4 заданной геометрии `src\mp4build.py` (5 сценариев,
  вкл. 3840×2560@23.976 и анаморф 3840×2160 pasp 56:65); сканер вызовов `src\find_calls.py` (совпадает с
  capstone 46/46).

### Важные факты об эмуляторе
- На записи — штатный экран видеосъёмки с мигающим «Err»; REC экран не меняет (как в S167);
  `frame_dma_transfers` = 0 — снятое НЕ видеотракт. Сквозного пути «картинка → кодер → MOV на карте» нет
  ни на одном уровне: H.264-кодер `0x24070000` в модели — заглушка.
- **`Z50_LCD_SCANOUT_TEST=1` включать не нужно**: кадры пишутся и без него; с флагом прошивка показывает
  «Error. Turn camera off…», кадр повёрнут на 180°.
- **Регистры кодера Z50 (сняты исполнением)**: `+0xE00/+0xE04` = `0x8000|W` / H (ширина/высота),
  `+0xC80` = макроблоков на кадр (32400 при 3840×2160), `+0xE30/+0xE34` = 100 / 41 или 51 (профиль High,
  уровень), `+0xE10` = GOP (младшие 12 бит), `+0xC84` — зависит от размера/частоты, НЕ битрейт. Не заданы:
  битрейт, входной буфер YUV, протокол пуск/стоп (у драйвера 8 мест чтения статуса).

### Главная находка: готовая модель кодера того же EXPEED 6
`mv10/sources/abaeyens_qemu-expeed/qemu/expeed6_h264.c` (Arne Baeyens, GPL-2.0+, эмулятор
Nikon Z 6II, прошивка 1.70, живой вид/меню/воспроизведение/фото) — модель H.264-кодера на том же адресе
`0x24070000`: STATUS `0xC28`, ACK `0xC30`, IRQ_EN `0xC24`, ENABLE `0x454` (1 = пуск, 2 = стоп), CMD `0xC00`
(`0x2000`), GIC IRQ 110; при кодировании читает банки `0x470/0x474` (или `0x490`), размеры `0x494/0x49C`,
кольцо `0x4B0/0x4B4` + размеры `0x4C4/0x4C8`, GOP = `0xE10 & 0xFFF`; битстрим из I_PCM-макроблоков (IDR) и
пропущенных P-кадров. **Совпадение протокола с Z50 не проверено** (наш драйвер читает статус в
`0x240704F0/0x4F4`). У z7/z7ii/z62-qemu моделей кодера нет. У RdWing (Z8/Z6III): Wave5-совместимый VPU
`0x16010000`, кодирование x264/x265 на хосте, файл на карту пишет сама прошивка — тот же уровень «У3».
**Как внедрять:** взять за образец для виртуального рекордера Z50; сначала сверить 8 мест чтения статуса
нашего драйвера с регистрами модели. **Нужны два решения владельца:** разрешение на правку модели
эмулятора (или работа копией в isledovania + патч для ручного применения) и приоритет: быстрый уровень
«кадры ресайзера + заглушка ISP на хосте» (проверка геометрии open gate уже сейчас) против полного У3.

## В. Экосистема Socionext/Milbeaut на GitHub (агент A1; промежуточные данные — финал см. «А-доп» выше)

Промежуточный отчёт: [`a1-github\INTERIM-RU.md`](../../../workspace-archive/isledovania/2026-11-24-socionext-lcd/a1-github/INTERIM-RU.md) (91 КБ, v от 18:37).

### Скачанное (всего 186 папок в `mv10\sources`, +69 за раунд)
- **Nikon EXPEED 6**: `WonderLantern_z7-qemu` (модель 0x20140000–0x2014C000 с той же раскладкой блоков,
  что Z50 — семейство делит IP дисплея), `tylermcm_WonderLanternZ7` (расширения прошивки Z7: трассы событий,
  clean display), `youyli03_z5mod` (патчер Z5), QEMU z7ii/z62, `missingno7_nevtoraw`, `simeonpilgrim_nikon-firmware-tools`.
- **GoPro GP1 = SC2000A (тот же кремний)**: `hypoxic_gopro-HERO7` (DTB Linux-стороны без узлов дисплея —
  им владеет RTOS; список задач T-Kernel `rtos_tasks`), `ADCDS_gopro-root` (root через сервисную команду),
  `hypoxic_m16c-interface` (UART-программатор M16C).
- **Pentax/Ricoh (Milbeaut+Linux+RTOS)**: `ahonn_GRKit` (нативный код с SD без правки прошивки, live
  preview/оверлеи — образец рисования на экране; дерево без чекаута), `Nielk74_ricoh-gr3-doom`,
  `radium-wang_ricoh-gr4-firmware-analysis…`, `yunhyok_pentax-k3iii…` («verified Socionext UART source»),
  моды GR IV: XPanUnlock (смена окна считывания — родня open gate), hlg-mod, GRKit-LUTSmith.
- **Разбор содержимого (после возобновления)**: заметки `notes\snip-D1/D2D3/E1.md`, [`web\ricoh_oss.md`](../../../workspace-archive/isledovania/2026-11-24-socionext-lcd/a1-github/web/ricoh_oss.md)
  (портал GPL Ricoh — версии ядер GR IIIx/GR IV/K-3 III), **полная карта регистров дисплея**
  [`LCD-JDS DISP-REGMAP-FOR-Z50-RU.md`](../../../workspace-archive/isledovania/2026-11-24-socionext-lcd/a1-github/LCD-JDS%20DISP-REGMAP-FOR-Z50-RU.md) (см. Linux-итог §4), [`notes\regmap-sec8.md`](../../../workspace-archive/isledovania/2026-11-24-socionext-lcd/a1-github/notes/regmap-sec8.md) (ревизия по z7-qemu:
  EXPEED 6 = M-10V; +0x100 у OUT = режим IFS).
- **Даташиты (35 PDF в `a1-github\datasheets\`, с [`DATASHEETS-RU.md`](../../../workspace-archive/isledovania/2026-11-24-socionext-lcd/a1-github/datasheets/DATASHEETS-RU.md))**: Socionext_Milbeaut_Final_2015,
  flyer M6M2/M7M, 360_OmniView(+AppNote), MB86M24/25/26 (+Product/Low-delay Spec), FS_SC2M50_AD04-00117,
  SC2002-M11S-Factsheet, MB86M30 factsheet ×2, MB86M31 flyer, LSI-Line-up 2020, PlatformSoC_Catalog,
  booklet 2017, AD04-00078/85/86/87/129, SC1501A/SC1502A (8K демодуляторы), пресс-релизы GP1/MB86S27/
  SC2M50/360-camera/2018-2019, Leica×Socionext. Один обрезан (Milbeaut_Final — 1 МиБ, докачать).
  **Регистровых данных M10V в них нет** (маркетинговые briefs/factsheets) — «даташит» заменяют GPL-исходники.
- Неполные клоны: `Fly-beep-256_z62_qemu`, `He0xD4C0_Nikon_Z5_2-firmware-research`; tree-only:
  GRKit, OpenGoPro, PHDK, nikon-firmware-tools; ветки RdWing/Fenestra не склонированы.

## Г. Документы и статьи (агент A6, ЗАВЕРШЁН; финальный отчёт [`a6-docs\web-hunt\DOC-HUNT-REPORT-RU.md`](../../../workspace-archive/isledovania/2026-11-24-socionext-lcd/a6-docs/web-hunt/DOC-HUNT-REPORT-RU.md), 26,6 КБ,
журнал шагов [`notes\DOC-HUNT-REPORT-journal-appendix.md`](../../../workspace-archive/isledovania/2026-11-24-socionext-lcd/a6-docs/web-hunt/notes/DOC-HUNT-REPORT-journal-appendix.md); всего 38 PDF + 38 текстов, 18 выжимок, 89 API-выгрузок)

### Найдено и скачано (36 PDF в `a6-docs\web-hunt\pdf\`, тексты в `pdf\txt\`)
- **ГЛАВНОЕ: Fujitsu FSTJ vol.49-1 (янв. 2013), спецвыпуск «Image Processing LSIs»** — 12 статей из кэша
  Wayback (живой fujitsu.com = 429). Русская выжимка: [`notes\fujitsu-FSTJ-49-1-Milbeaut-RU.md`](../../../workspace-archive/isledovania/2026-11-24-socionext-lcd/a6-docs/web-hunt/notes/fujitsu-FSTJ-49-1-Milbeaut-RU.md).
  Статья paper02 «Milbeaut ISP for Digital Cameras» (Kentaro Endo) — **та самая «ResearchGate 290606607»**:
  MB91696AM (M-6): 65 нм, **два ARM** (главный CPU + сопроцессор — прямое объяснение нашей AMP-схемы),
  288 МГц, 216 Мпикс/с, первый Milbeaut с H.264 1080p30, DDR2/DDR3, USB2.0+HDMI+SD, FBGA-385.
  Блок-диаграмма — ближайший публичный предок схемы M10V. DOI нет, поэтому Crossref/OpenAlex её не знают.
  **IEEE 7783755 — другая статья** (MICRO 2016, DOI 10.1109/MICRO.2016.7783755; открытой копии нет).
- Полный архив FSTJ в Wayback: 931 PDF, тома 33–56 (`api\cdx_wwwfujitsu_fstj_archives.json`); других
  спецвыпусков про image-LSI после выделения Socionext (2014) нет.
- Ранее координатором: PR и product brief SC2000 (M10V), ITEJ 70(1) 2016 (Socionext BU, япон.),
  OSS NA 2020 (ISP-драйверы), Stanford cs231m, NXP FTF ADAS, фейсбук Milbeaut от KAGA FEI Europe.
- e-con Systems: страницы сохранены ([`pages\econ-socionext-cameras.md`](../../../workspace-archive/isledovania/2026-11-24-socionext-lcd/a6-docs/web-hunt/pages/econ-socionext-cameras.md)), RDK с CX3+Milbeaut в архиве
  отсутствует — ценность низкая. docs.amd.com: работает на Fluid Topics (`api\amd_khub_maps.json`, 17 МБ —
  карта документации; поиск по «m10v» ничего специфичного не даст). KAGA FEI Europe: техники Socionext нет
  («No products found»). ResearchGate/IEEE/manuals.plus — 403; BCM2835 — 404/503; linux-sunxi (A20/V3s) — 521.

**Финальные результаты A6 (25.11):**
- **IEEE 7783755 — НЕ Milbeaut**: это MICRO-49 (Vasilyev/Horowitz, DOI 10.1109/MICRO.2016.7783755, пространственно-программируемый
  ISP). Открытый аналог скачан: диссертация Vasilyev 2019, 132 стр., CC BY-NC
  (`pdf\stanford-2019-vasilyev-phd-thesis-spatially-programmable-ISP.pdf`) — учебник архитектуры ISP (CGRA vs SIMD).
- **Журнал FIND (тома 18–24) целиком в Wayback** (4202 PDF в домене): скачаны 17 отобранных статей + аннотации
  `notesujitsu-FIND-19-24-annotations-RU.md` — родословная FR70/FR80/Millennia и два учебника LVDS/subLVDS
  (24-1e-1, 23-2e-1) — словарь входов сенсора M10V.
- Из FSTJ 49-1 дополнительно: paper03 = **Milbeaut Mobile MBG046** (MIPI CSI-2 → YUV хосту); paper08 = платформа
  **MB86S62** (Cortex-A8, Linux/Android BSP, HAL ISP/дисплея, RGB + MIPI DSI — прямой предок нашей схемы «Linux + дисплей»);
  paper18 = домены питания/ Multi-Vdd / power gating (понятийный аппарат CHIPTOP/EXSTOP).
- **Поправка**: MB91696 — полноценный камерный SoC (не «MCU-класс»).
- **Infineon CX3**: даташет скачан (52 стр.: D-PHY-электрика, CSI-2 Rx 4×1 Гбит/с, USB3 PIPE) — справочник для
  «кадров по USB»; FX3 SDK за бесплатным логином myInfineon (не обходился; состав задокументирован в pages\).
- **docs.amd.com**: каталог `/api/khub/maps` открыт (3281 док.), верифицированы ID: UG1085 (DWC3!), PG285 Gamma LUT,
  PG286 Demosaic, PG231 VPS, PG278 Frame Buffer, PG016 VTC, PG243 Mixer, PG232/260/202/435/436 MIPI, PG432 ISP
  (`apimd_docs_selected_ids.tsv`) — готовый учебник под нашу LUT/open-gate/дисплей-работу.
- KAGA FEI Europe: linecard 2026 (WP REST); техдокументация Socionext — только под NDA.
- Метод, который всё открыл: CDX Wayback по ПРЕФИКСУ хоста (подсказка — `subject: edevice.fujitsu.com` в метаданных
  уже имевшегося PDF); `matchType=domain` с фильтром `original:` систематически даёт 0.
- Лакуны: 630 даташитов `edevice` именованы номерами документов без карты «номер→изделие» (Milbeaut может скрываться);
  в FSTJ 49-1 не архивированы paper07/10/11/14/19; ovt.com/manuals.plus/community.infineon не доведены.

### Вывод по документам
Регистровой спецификации M10V/SC2000A в открытой сети не существует. Рабочая замена — иерархия:
(1) GPL-исходники того же IP (m10v_mono, GP2-ядро, SDK m10v_ca7_rtos) → (2) карта регистров A1
(LCD-JDS DISP-REGMAP) → (3) похожие процессоры (docs/49). Маркетинговые PDF — только для контекста.

## Д. Похожие процессоры как «словарь» блоков (координатор, по идее пользователя)

Полный отчёт: `mv10/docs/49-SOCIONEXT-ECOSYSTEM-DOCS-OPENGATE-EMU-RU.md`→ нет,
[`docs\49-SIMILAR-SOC-OPEN-DOCS-ANALOGS-RU.md`](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/docs/49-SIMILAR-SOC-OPEN-DOCS-ANALOGS-RU.md). Главное:

- **Официальные драйверы Socionext уже на диске** (`sources\hypoxic_GP2-linux-4.19.124`):
  GPIO = PDR(+маска в ст.16 битах)/DDR +0x100/EPCR +0x200/PUDER +0x300/PUDCR +0x400 — ровно Z50;
  CLKSTOP: **1 = такт остановлен** (CLK_GATE_SET_TO_DISABLE); EXIU 0x2B000000: `+0x00` EIMASK (1 = маска),
  **`+0x04` EISRCSEL** (выбор источника входа; наш USB-фикс = выбор источника для входа 3);
  сбросы: у поколений Milbeaut полярность противоположная — Z50 ведёт себя по M10V.
- Скачаны: **ARM Cortex-A7 TRM r0p3** (ACTLR: L1PCTL[14:13], SMP[6], бита L2 нет; Z50 ACTLR=0x6040),
  **Allwinner R40 UM** (4×Cortex-A7: handshake PLL_LOCK_CTRL = наш «строб» 0x04281030; TCON; гейты),
  **TI AM335x TRM** (MODULEMODE/IDLEST = наш 0x04287000; LCDC).
- 14 файлов mainline-ядра как образцы (`sources\linux-mainline-analogs-8d7fe988\`, коммит 8d7fe988):
  exynos fimd (окна+тени), rockchip/imx PLL (HIWORD_UPDATE — старшие 16 бит = маска, как у нас),
  ti interface/clkctrl, pwm-bcm2835 (PWM включён, но без такта не идёт = наша подсветка), sunxi clk,
  dw-mipi-dsi (смещения = 0x2014C000). pinctrl-bcm2835 в mainline отсутствует (заметка в папке).

## Е. Методы/инструменты раунда, пригодятся снова

- **Съём-с-трассой на стоке** (lcdsnap): поллит регистры и пишет изменения с временем — именно так
  найдены «строб» и переключение островов. Расширить: добавить `0x20146880` (GRALP) и `0x0426a000`.
- **Разделяющая схема A–D** (одна переменная за шаг + общий тест T) — шаблон для любых будущих «не знаю,
  чего не хватает» проблем на консоли.
- **Unicorn-сверка геттеров** (селектор видеорежимов, кодер) — статическим таблицам больше не верим без
  исполнения; test_selector_unicorn.py и encoder-lab — образцы.
- **Рекордер emurec.py v3** (`main\emu-video\`): кадр по содержимому файла (mtime давал повторы/пропуски),
  `--idle`/`--segment`/`--frag`, ничего не перезаписывает; `Z50_FRAME_DIR` держать на локальном диске.
- Патчить большие MD файлом-скриптом (`main\patch_doc4x_v*.py`), не heredoc в Bash (обрывается).
- Правила дисциплины раунда: агентам — INTERIM-файл после каждого шага (лимит модели рвёт контекст),
  никаких рекурсивных find/grep по сетевому `Z:` под 7 агентами (диск замирает), агентам передавать
  только проверенное координатором.

## Ж. Статус агентов на момент составления

- **Завершены с финальными отчётами:** A2b (open gate), A2a (эмулятор), A3 (питание ЖК).
- **A6 (документы) завершился 25.11 финальным отчётом** (см. §Г).
- **Завершились 25.11 с финальными отчётами:** A5 (дисплей: [`a5-lcd-controller\INTERIM-RU.md`](../../../workspace-archive/isledovania/2026-11-24-socionext-lcd/a5-lcd-controller/INTERIM-RU.md) §0–19 — PWM-драйвер
  каналов по коду стока (таблица ROM 0x11D133D4), таблица 22 выводов пиксельной шины, план включения HDMI
  (домены 0x04281038 b17 / 0x04281040 b13 запаркованы — потому чтение висло), план «кадров по USB»
  (F_ECM+CONFIGFS к r48), QEMU-тест закрыт статически: модель не читает INTF/строб и причину не
  различает в принципе), A1 (экосистема, см. А-доп), A6 (документы, см. §Г); ранее — A2b, A2a, A3.
- **Работает:** A4 (LINUXAPP: Unicorn-тест kit-r1, HANDOFF-STEPS, AMP-OPTION).
