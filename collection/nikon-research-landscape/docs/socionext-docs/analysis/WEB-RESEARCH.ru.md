# Веб-поиск: даташиты, GitHub и API сайта Socionext — итоги 13.11.2026

[English version](WEB-RESEARCH.md)

> Архивный документ. Первоисточник: Z:\proshivka\mv10\socionext-docs\analysis\WEB-RESEARCH-RU.md, 2026-11-13.

Дополняет `README-RU.md` (разбор исходной папки документов Socionext) и `CORES-2-OR-4-RU.md`.
Проверка велась отдельными под-исследованиями с открытием каждой ссылки (WebFetch/HTTP-заголовки/реальное скачивание).
Скачанные файлы — в [`mv10/socionext-docs/downloads/`](../) (22+ файла) и `mv10/socionext-docs/pdf/`.

Метки: **[DOC]** — проверено на живых файлах, **[CALC]** — вывод, **[HYP]** — гипотеза.

## 1. Главная находка: MB86S7X — платформа Socionext ровно на 2× Cortex-A7 [DOC]

LKML 2014, серия патчей Fujitsu/Socionext с полными DTS-файлами:

- Архив письма с полными `mb86s70.dtsi` / `mb86s73.dtsi` (910 строк):
  http://lists.infradead.org/pipermail/linux-arm-kernel/2014-July/271938.html
  — сохранено локально: `downloads/mb86s70-dts-lkml-2014.html`
- Обложка серии: https://lists.infradead.org/pipermail/linux-arm-kernel/2014-July/271937.html
- Протокол SCB-mailbox (128 команд, клоки/DVFS через Cortex-M3): https://lists.infradead.org/pipermail/linux-arm-kernel/2015-March/327595.html

Факты из DTS:

| Что | MB86S7X | EXPEED 6 (Z50) |
|---|---|---|
| Состав | **MB86S70: 2× Cortex-A7 + 2× Cortex-A15 (big.LITTLE, MCPM) + Cortex-M3; MB86S73: только 2 CPU-ноды, обе `arm,cortex-a7`** — проверено парсингом сохранённого HTML | 2× Cortex-A7 + ARM926EJ-S |
| GIC | 0x2C001000 (т.е. CBAR = **0x2C000000**), полный расклад dist/CPU/vgic 0x2C001000/2000/4000/6000 | CBAR = **0x2C000000** — совпадает. Источники: [`REPORT-EXPEED6-HARDWARE-RU.md`](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/REPORT-EXPEED6-HARDWARE-RU.md) §8 [STATIC/CAM] и модель эмулятора (`emulator/emulator/qemu/nikon-z50-display.c:4098`, `reset-cbar 0x2c000000`, помечено как проверенное на камере) |
| Частота A7 | в DTS MB86S70: `clock-frequency = <800000000>` (A15 — 1 ГГц) | у Z50 не определена (нужен замер); ориентиры Socionext: A7 400–800 МГц |
| Загрузка SMP | трамплин вторичных ядер во внутренней SRAM 0x2E000000+0x3C00 (16 КБ ISRAM), управление через MHU/CM3 | ящик вторичных ядер в boot-SRAM 0x04008FFC (0xBABEBABE), управление через ARM926/IPCU — тот же паттерн |
| Управление питанием/клоками | `mcpm.c` (big.LITTLE), pm_domains, SCB/MHU mailbox 128 команд | per-CPU T-Kernel + IPCU — та же школа «CPU-домены через IPC» |
| Карта прерываний | SPI: MHU 68, SDHCI 196/204, Taiki 195, UART 0x3104xxxx = **GIC 352–354**, SP804-таймер = **GIC 356**, PMU-A7 50 | UART = **GIC 154–159**, таймеры = **GIC 140–151**, PCIe 210–214 — **не совпадает** (сравнение скриптом `tools/compare_irq_mb86s7x.py`) |
| Диапазон периферии | 0x2A…–0x36… | 0x2000_0000–0x2Cxx_xxxx — тот же «стиль» адресации Socionext [CALC] |
| UART | dw-apb 0x31040000… | консоль 0x2C090000 (другой адрес; 0x2C090000 у MB86S7X занят CCI) |
| Управление клоками/питанием | через CM3 + MHU/SCB mailbox (SHM 0x2E000000) | у Z50 — ARM926 + IPCU (почтовые ящики в общей памяти) — **тот же паттерн «main SoC + управление через IPC»** [CALC] |

Значение: у Socionext существовала **серийная платформа ровно на 2× Cortex-A7** (MB86S73) с той же
самой базой GIC, что у Z50. Гипотеза из [`REPORT-EXPEED6-HARDWARE-RU.md`](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/REPORT-EXPEED6-HARDWARE-RU.md) §8
(«EXPEED 6 = платформенные блоки линейки MB86S7x/M-8M + камерная часть») получает прямое
подтверждение по GIC и по составу ядер. Двухъядерность EXPEED 6 — не урезание, а обычная
конфигурация этой платформы.

Дополнительно о платформе:
- Биндинг клок-контроллера CRG11: https://github.com/greearb/linux-ct-5.4/blob/master/Documentation/devicetree/bindings/clock/fujitsu,mb86s70-crg11.txt
- GSG платы MB86S73 EVB (u-boot, загрузка 0x80008000): https://linuxlink.timesys.com/docs/gsg/mb86s73

## 2. Кодек EXPEED 6 = потолок MB86S27 (M-8M) — документально [DOC]

`downloads/AD04-00104-1E_Milbeaut_MB86S27.pdf` (официальный продукт-бриф, Dec 2016):

- CPU: **ARM Cortex-A5 MP 400 МГц** (I$32К + D$32К + L2 128К)
- H.264: **FHD 120 к/с / 4K 30 к/с, до 6 потоков**
- Sensor: SubLVDS 12lane 800Мб/с; обработка 594 Мпикс/с
- JPEG 600 Мпикс/с; HDMI до FHD30; USB2.0; PCIe Gen2 ×2; DDR3 16-бит ×3 канала; 1.3 Вт

Сравнение с Z50: H.264 4K30 + 1080p120 — **ровно тот же потолок кодека**, что доказан по прошивке Z50
([`REPORT-EXPEED6-HARDWARE-RU.md`](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/REPORT-EXPEED6-HARDWARE-RU.md) §3). Т.е. кодек/ISP EXPEED 6 — поколение M-8M, ядра заменены
A5→A7. Это же объясняет отсутствие HEVC: у M-8M его никогда не было.

## 3. Полная спека SC2000 + роадмап серии [DOC]

`downloads/AD04-00113-3E_Milbeaut_SC2000.pdf` (May 2017) — самый полный публичный документ по SC2000:
28 нм; CPU **Cortex-A7 Quad 650 МГц**; H.264 4Kp30 / HEVC 4Kp30; 1.2 Гпикс/с; PoP 15×15 мм;
LPDDR3; MIPI Rx 4lane 2.3G ×1ch + S-LVDS 16lane + SLVS-EC 8lane ×4ch; PCIe/USB3.0/1GbE; HDMI 2.0;
**Full HD 240 к/с (slow motion)**; HDR/EIS/3DNR/LDC — аппаратные. На 1-й стр. — «Milbeaut Series
Product Roadmap» (диаграмма-картинка).

`downloads/SC2000_SNA-Info_ISP-FS-30139-2018.pdf` — ревизия 2018: HEVC уже 4Kp60. Т.е. в семействе
SC2000 HEVC-возможности даже между ревизиями документов «плавали» — маркетинг, не один кремний.

## 4. API сайта производителя — что удалось вытянуть [DOC]

### socionextus.com (WordPress)
- `GET https://socionextus.com/wp-json/wp/v2/media?per_page=100&page=N` — **полностью открыт**:
  всего 1990 медиа, выгружено 1305 записей, из них 137 PDF. Инвентарь: `socionext-docs/tmp/media_inventory.json`.
- Через Yoast-карту (`/sitemap_index.xml`) найдены скрытые типы записей: `documents` (41 шт.),
  `products` (65 шт.) и таксономии `documenttype/documentcategories/documentkeyword`.
- `wp-json/wp/v2/posts?search=milbeaut` — 25 пресс-релизов (в т.ч. про GoPro GP1).
- Закрыты (401, нужен nonce): `pods/v1/pods`, `facetwp/v1/fetch` — бэкенд их «Document Search».

### www.socionext.com (глобальный)
- Найден настоящий бэкенд поиска документов: `https://www.socionext.com/cgi-bin/document/document_search.cgi`
  (параметры DOCNAME, PARTNO, DOCTYPE=D01..D24, DLANG, STYMD/EDYMD).
- Прогон по Milbeaut-именам (MB86S27, SC2000, MB86M30, SC2M50, MB91696) × 24 типа — **0 результатов**:
  камерные чипы сняты с производства и вычищены из базы. Поиск полезен для живых продуктов (SC17xx GDC и др.).
- `eu.socionext.com` — sitemap 456 URL, «Customized Image Processors» — только маркетинг.

### Итог по Milbeaut на сайтах производителя
Выжато досуха: register/SDK-документации-документации Milbeaut в открытом доступе нет (NDA-портал).
Максимум — 2-страничные AD04-брифы со spec-таблицами + роадмапы. Всё это скачано.

## 5. Скачано в downloads/ (с сайта производителя) [DOC]

| Группа | Файлы |
|---|---|
| SC2000/M10V | `AD04-00113-3E_Milbeaut_SC2000.pdf` (спека+роадмап), `SC2000_SNA-Info_ISP-FS-30139-2018.pdf`, `SC2002_SNA-Info_ISP-FS-30138-2018.pdf`, `M11S-Factsheet_Jul-2018.pdf`, `Socionext-Application-Catalog-2017-09.pdf` |
| MB86S27 / камерные | `AD04-00104-1E_Milbeaut_MB86S27.pdf`, `AD04-00084-1E_MN2WS0230.pdf` |
| Кодеки | `AD04-00099-1E_MB86M31.pdf`, `AD04-00097-3E_MB86M25.pdf`, `MB86M25_FactSheet.pdf`, `MB86M31_flyer_*.pdf` ×2, `M30-Media-Cloud-solution-Factsheet.pdf`, `NAB17_M30_*.pdf`, `NAB17_M50.pdf` (SC2M50), `NAB17_M820_EdgeServerBox.pdf` |
| Мобильные Milbeaut | `socionext_flyer_M10MO_v1.1_eng.pdf` (MBG965…), `M12MO` (MB86S29/MBG967), `MH1` |
| Прочее | `Advantech-Socionext_Whitepaper_HW-accelerated-video-processing-UHD.pdf`, `ds-MB86R11F-12-13-rev1-00.pdf` (дубль), `fujitsu-find-24-1e-milbeaut-m4-mb91680.pdf` (Fujitsu FIND 2006: архитектура ранних Milbeaut M-3/M-4 на FR80, roadmap M-1…M-4), `mb86s70-dts-lkml-2014.html` (полные DTS MB86S7X) |

## 6. Даташиты: вердикт по каждой цели [DOC]

| Цель | Даташит? | Что есть вместо |
|---|---|---|
| MB86S27 (M-8M) | **Нет.** | AD04-00104 (спека, скачан), пресс-релизы |
| MB86S73 | **Нет.** | **Полные DTS в LKML (адреса периферии!)** + GSG Timesys + биндинг CRG11 |
| MB91696B | — | Ни одного упоминания в сети, только карточка в каталоге 2016 г. |
| MN2WS0230 / MN2WS03101 | Нет PDF | AD04-00084 скачан (0230); для 03101 — только пресс-релиз |
| SC2000/M10V | **Нет.** | AD04-00113 + SNA-Info + факты-листы (скачаны) |
| UniPhier (LD6b/LD11/LD20/LD30) | Нет PDF | Регистры — в mainline DTS + U-Boot/ATF; boot chain: trustedfirmware-a.readthedocs.io/en/latest/plat/socionext-uniphier.html |
| Ранние Milbeaut M-1…M-4 | Нет | Fujitsu FIND 2006 (скачан) — блок-схемы и roadmap |
| FR80 (ядро EXPEED 1/2/3) | **Полный Hardware Manual!** | https://www.infineon.com/assets/row/public/documents/10/57/infineon-fr80-mb91605a-series-hardware-manual-additionaltechnicalinformation-en.pdf (Fujitsu CM71-10147-2E: CPU-регистры, I/D-cache, клоки, таймеры, ext.bus/SDRAM, I/O map). К EXPEED 6 напрямую не применим — но это единственный настоящий регистровый мануал линии EXPEED |
| EXPEED 6 кристалл | Фото/маркировка **не найдены** | Dieshot EXPEED 7: https://kurnal-insights.com/en/dieshot/nikon-expeed7 (TSMC N16/N12, 125 мм², 2021); видео-разборы EXPEED 7 на Bilibili (BV143Yq6KEjm); TechInsights-отчёт по EXPEED 3 платный |

## 7. GitHub: новые проекты [DOC] — все проверены открытием страниц, склонированы (где отмечено)

### 7.1 Прямо по Z50 / EXPEED 6 (самый ценный блок)

| Репозиторий | Что это | Польза для Z50 | Локально |
|---|---|---|---|
| `Aristyo2006/z50-HighBitrate` | **Работающий, проверенный на живой камере Z50 C2.60 патч битрейтов H.264** (data-only): 4K High 144→200 Мбит/с, 1080p60 56→108, 1080p30 28→72. Таблица битрейтов в рантайме на **0x106459CC** (записи 0x1C байт, скорости на +0x14), правятся 8 пар + CRC | Прямое доказательство: Z50-кодер принимает ≥200 Мбит/с; готовый канал установки — **голый `EG163060.BIN` (31 404 090 байт) в корень SD**, контейнерный digest не нужен. Тот же размер EG-модуля, что у нашего `z50-eg-stock.bin` | ✅ `mv10/sources/Aristyo2006_z50-HighBitrate` |
| `chen001-design/nikon-z50-downloads` | «Z50 Lab r10.1» — сборщик модифицированной прошивки Z50 (звуки затвора «M5» + пункт напряжения батареи), тоже генерирует голый `EG163060.BIN` (31 665 490 байт, CRC16 665B) | **Второе независимое подтверждение** канала «голого модуля» на Z50; образец добавления пунктов меню | ✅ `mv10/sources/chen001-design_nikon-z50-downloads` |
| `11ly322/z5-fw-research` | Полный разбор **формата прошивки Z5 (EXPEED 6)**: header digest = SHA1(body[0x20:]+K8), KDF ключа `k[i]=b+a*((i+1)*0x260+i(i+1)/2) mod 256`, XOR-маски T1/T2/T3 по 256Б (период 16 МиБ, переиспользуются между моделями), **база загрузки модуля 0x10020000**, 4096-байтовая «дыра» под стабы | Форматный референс нашей платформы: K8 не восстановим без ROM — поэтому канал голого модуля и есть практический путь; таблицы XOR-ключей переиспользуемы | ✅ `mv10/sources/11ly322_z5-fw-research` |
| `abaeyens/qemu-expeed` | Эмулятор **Z6II с двумя EXPEED 6** на QEMU: запускает настоящий firmware 1.70 — live view, меню, playback, JPEG/NEF на эмулированные слоты; DOOM как T-Kernel-таска (косвенное подтверждение T-Kernel) | Самый функциональный публичный эмулятор E6 — источник моделей устройств для нашей QEMU-машины | ✅ `mv10/sources/abaeyens_qemu-expeed` |
| `LuoStickmin/D780-QEMU` | Прототип QEMU для D780 (EXPEED 6): `-smp 2`, CPU — 2× Cortex-A15, payload-base 0x10020000; прошивка доходит до idle-спина; автор просит дампы SPI-флеша камер E6/E5/E4 | Ещё одна модель E6; его запрос на SPI-дампы наш проект потенциально может закрыть | ✅ `mv10/sources/LuoStickmin_D780-QEMU` |
| `WonderLantern/z5-qemu` | QEMU-машина **Nikon Z5 C1.50 — EXPEED 6**: GUI рисуется, меню/клавиши через оригинальные интерфейсы (`0x101ED678`), поле занятости `0xC1828D48` | Прямо наш чип; адреса Z5 в диапазонах Z50 (0x2006xxxx) | ✅ `mv10/sources/z5-qemu` |
| `WonderLantern/nikon-fw-key-tool` | Расшифровка прошивок: XOR-таблицы T1/T2/T3, CRC-16 poly 0x1021, SHA1+K8; поддерживает Z_50_0260.bin | Уже используется проектом | есть |
| `WonderLantern/Fenestra` (+ форк `RdWing/Fenestra`, активен 13.11.2026) | Рантайм `.wlm`-модулей Z9/ZR + porting guide (`platform_profiles.py`, hook points) | Методика портирования модулей между камерами | — |
| `JKWTCN/z7ii-extensions` | Фреймворк нативных расширений Z7II: модули **Z72APP.BIN с SD**, лимиты 1 МиБ модуль / 4 МиБ image+BSS, clang/ld.lld | Архитектурный образец «SD-модулей с SDK» для Z50 | — |
| `WonderLantern/z63-qemu`, `z9-qemu`, `e7-bird-network`; `XinmiaoZhao/NikonFirmwarePatch` (416★); `RdWing/z63patch`; `YCX81/z8-qemu`; `n3therlands/z7-qemu` | EXPEED 7-поколение: эмуляторы, патч-билдер Z8 (open-gate N-RAW, ProRes), извлечение нейросети «resource744» из прошивки | Методология патч-архитектуры; сам чип — не наш | — |

### 7.2 Milbeaut / Socionext-чипы

| Репозиторий | Что это | Польза | Локально |
|---|---|---|---|
| `cqkking/ricoh-gr4-4k-mod` | Мод **GR IV** (Milbeaut-класс): инжекция 3072×1728 через ARM-хук в `LiveViewMovieSetup`, **кастомная сетка макроблоков на Milbeaut VPU**, пул памяти 0x00798000, таблица битрейтов `MovieRecordTable` (слоты 5–8), H.264 Level 5.1 | **Единственный публичный источник по программированию H.264 VPU Milbeaut** (макроблоки, таблицы битрейтов) — ложится прямо на H.264-задачу Z50 | ✅ `mv10/sources/cqkking_ricoh-gr4-4k-mod` |
| `atsidaev/samsung-nx-kernel` | Исходники ядра Linux NX300/NX2000 (Milbeaut **MB86S22A**): готовые драйверы ISP/VPU/GPIO/CSI | Регистровый референс Milbeaut-периферии старшего поколения | — (116 МБ; скачается при необходимости) |
| `yunhyok/pentax-k3iii-firmware-analysis` | Разбор **Pentax K-3 III** (Socionext SoC): пересборка прошивки, C-функция color-matrix, AF, **«verified Socionext UART source»** | Свежая камера на Socionext с проверенным UART — источник методики логирования на железе | — |
| `i-am-shodan/PHDK` | Pentax K30: CPU идентифицирован как **Cortex-M4 @ 0xA0000000 = Fujitsu MB91696AM** — точное попадание в пропавший член линейки | MB91696 — это просто Fujitsu MCU-класс (Cortex-M4), а не камерный SoC; закрывает «пустую» строку линейке | — |
| `hypoxic/stubby-1.60.1` | Оригинальный stubby перезалит под hypoxic-аккаунтом: «Stubby and SD based bootloader for GP1, SC2000 and other ARM Socionext Milbeaut DSC Processors» | Наш `sources/stubby-1.60.1` — это то же самое | есть |
| `hypoxic/GP2-linux-4.19.124` | Выгруженный open-source Linux для **GP2** (чип GoPro следующего поколения) | Референс периферии Socionext DSC-поколения | — |
| `hhornbacher/gr3x-fw-hack` | Активный реверс Ricoh GR III(x) (SC2000): распаковка, моки IPCU/shmem, `docs/system.md`, docker-запуск Linux-стороны | Живой пример архитектуры SC2000 | ✅ `mv10/sources/gr3x-fw-hack` |
| `killsmm/m10v_qt_host_controller`, `m10v_multimedia_server` | Хост-программы того же автора, что m10v_mono | Linux-сторона M10V-стека | — |
| `armijnhemel/binaryanalysis-ng` (BANG) | Распаковщик прошивок, **явная поддержка Milbeaut** | Готовый инструмент авто-разбора дампов | — |

### 7.3 GoPro, T-Kernel, прочее

- GoPro: `evilwombat/gopro-fw-tools`, `KonradIT/gopro-firmware(-archive)`, `hypoxic/hero4-session`, `hypoxic/gopro-HERO7`; статьи gethypoxic.com по SC2000a (GP1) boot/update sequence.
- T-Kernel: `jr4qpv/rtk_kernel` (T-Kernel 2.02 + T2EX на ARM — уже в `sources/jr4qpv_rtk_kernel`), `HIDEYUKI-KISHIDA/tkernel2-aarch64` (порт под QEMU).
- Методология камерных RE: `fujihack/fujihack` (Fuji), `Pinksert/D300-emulator-analysis` (лучший публичный разбор REALOS/μITRON-ядра Nikon, FR-поколение), `simeonpilgrim/nikon-firmware-tools` (NKBinTool — классика распаковки, 304★).
- UniPhier: `uniphier/uniphier-bl` — first-stage loader Socionext (ARM64).

### 7.4 Практические выводы

1. **Канал «голый EG163060.BIN в корень SD» на Z50 подтверждён двумя независимыми проектами** — это самый короткий путь к исполняемому патчу: header-digest не пересчитать (K8 из ROM), а голый модуль камера принимает.
2. `11ly322/z5-fw-research` — главный форматный референс EXPEED 6 (маски, KDF, база 0x10020000, «дыра» под стабы).
3. По H.264 VPU: `ricoh-gr4-4k-mod` (Milbeaut VPU, макроблоки) + `z50-HighBitrate` (таблица Z50 на 0x106459CC) + `E4_HQ_VID` (H.264-таблицы EXPEED 4) — тройка источников для нашей задачи битрейта/open gate.
4. Три независимых QEMU-эмулятора EXPEED 6 (наш, abaeyens/z6ii, LuoStickmin/d780, плюс z5-qemu) — можно сверять модели устройств.
5. `D780-QEMU` активно просит SPI-дампы/UART-логи камер E6/E5/E4 — обмен дампами взаимно полезен.

## 8. Обновлённая картина происхождения EXPEED 6 [HYP→CALC]

Собирается так (все опоры проверены):

1. **Платформа:** MB86S7x-класс Socionext — 2× Cortex-A7, GIC CBAR 0x2C000000 (совпадает с Z50),
   управление клоками/питанием через отдельный маленький процессор по mailbox
   (MB86S7x: CM3+MHU; Z50: ARM926+IPCU). **НО карта прерываний не совпадает** (таблица выше) —
   EXPEED 6 это не «MB86S7x-кремний», а заказной кристалл той же школы: база GIC и стили
   заимствованы, раскладка периферии своя. Сопоставление с DTS MB86S7X теперь имеет обе стороны
   (адреса/IRQ) и даёт отрицательный результат — тоже результат: периферию Z50 надо искать
   по писателям регистров, а не по чужим DTS.
2. **Камерная часть:** ISP/кодек поколения M-8M/MB86S27 — H.264 4K30/FHD120, без HEVC, JPEG-блок.
3. **Кастомизация:** по каталогу PG06 число/тип ядер и набор IP — выбор заказчика (Nikon).
4. Следствие: «4 ядра как у GoPro» — это SC2000 (другой продукт с HEVC и Image DSP);
   у EXPEED 6 двухъядерность заложена в платформу (см. `CORES-2-OR-4-RU.md`).

Что осталось сделать, чтобы добить идентификацию: сравнить регистровые раскладки DMA/USIO/таймеров
Z50 (когда найдём писателей в прошивке) с DTS MB86S7X из LKML — теперь есть обе стороны уравнения.
