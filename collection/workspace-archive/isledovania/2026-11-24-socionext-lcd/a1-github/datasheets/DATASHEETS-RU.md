# Даташиты и пресс-релизы Socionext — что скачано 2026-11-24 (A1)

Папка: [`Z:\proshivka\isledovania\2026-11-24-socionext-lcd\a1-github\datasheets\`](./) (PDF) и `datasheets\txt\` (текст через pdftotext).
Источники: Wayback Machine по `socionextus.com` (снимки без панели, `id_`) и живые пресс-релизы `socionext.com`.
Сырые логи: [`LIST.md`](LIST.md) (1-й проход), [`LIST-2.md`](LIST-2.md) (2-й проход, curl). Сравнение с имеющимся — по SHA-256 с
`mv10\socionext-docs\{pdf,downloads}`. Скрипты: `scripts\datasheets_fetch.py`, `scripts\datasheets_fetch2b.sh`.

Итог: **32 PDF скачано (≈46 МБ), 2 — побайтные дубликаты имеющегося, 3 — зашифрованы паролем, 1 — усечён в архиве.**

## 1. Главное, что нового против `mv10\socionext-docs` (по файлам)

### Milbeaut по поколениям

| Файл | Чем нов | Для Z50 |
|---|---|---|
| `sn_pr20151022_01e_Milbeaut_MB86S27.pdf` (PR2015102x, 853 КБ) | **Полная спецификация M-8M = MB86S27**: CPU **ARM Cortex-A5 MP 400 МГц × 2 «(Socionext RTOS/Linux)»**; сенсоры subLVDS 12 линий + 3 тактовых, 800 Мбит/с на линию; PCIe Gen2 ×2 линии / Gen1 ×2 канала; RGMII 1 Гбит/с; TCP/IP/RTP offload; H.264: Full HD@120, **4K@30**, до 6 потоков; **1,3 Вт** при 4K30; коррекция 360°; суперразрешение до 4×. У нас был только факты-лист | Официальное подтверждение, что M-8M — «RTOS + Linux» на двух ядрах с 4K30/H.264. Потолок EXPEED 6 (4K30, без HEVC, 2 ядра ~400 МГц) — как у M-8M; ядро у нас A7, здесь A5 → EXPEED 6 не копия MB86S27, а заказной вариант того же поколения IP |
| `socionext_flyer_M6M2_v1.2.pdf` (662 КБ) | **M6M2 = Milbeaut MB91696B** (мобильный): 14 Мп/7 с (100 Мпикс/с), H.264 1080p30, стабилизация, 3DNR, WDR, звук на суб-CPU ARM9; «Milbeaut с 2000 года, 15 лет истории» | закрывает лакуну «M-6» |
| `socionext_flyer_M7M_v1.2_-eng-2.pdf` (759 КБ) | **M7M = Milbeaut MB86S22A**: MPEG-4/AVC H.264 High/Main L4.0 1080i60/1080p30; серийная съёмка Bayer 25 Мп 20 кадров/с, JPEG 25 Мп 10 кадров/с; стабилизация, HDR, WDR | закрывает лакуну «M-7»; у нас был только `fujitsu-find-24-1e-milbeaut-m4-mb91680.pdf` (M-4) |
| `SC2002-M11S-Factsheet_2020-.pdf` (841 КБ) | факты-лист SC2002 редакции 2020 (у нас была только Jul-2018): 3 Мп 60 кадров/с, H.265/H.264 3M60, DOL3 HDR, аппаратный video analytics, < 1,5 Вт | новая редакция; новых регистров нет |
| `pr2017069_Socionext_Develops_New_Milbeaut_Processor_for_Security_Camera.pdf` (643 КБ) | пресс-релиз SC2002 «M11S» (29.05.2017, Ланген; Cortex-A9) | контекст; регистров нет |
| `sn_pr20171002_01e_Socionext_Collaborates_with_GoPro_on_GP1.pdf` (381 КБ) | PR2017100x: GP1 разработан совместно с GoPro «на базе Milbeaut», HERO6 Black 4K/60, 12 Мп | первоисточник по GP1 |
| `sn_pr20170719_01e_360_degree_camera.pdf` (1,4 МБ) | PR2017074: референсные 360°-камеры на Milbeaut (у нас был только PDF с /tw/ в `pdf\360-camera-solutions…` — тот же релиз, другой файл) | дубль по смыслу |

### Кодеки и прочее (справочно)

| Файл | Чем нов |
|---|---|
| `FS_SC2M50_AD04-00117-1E-1.pdf` (743 КБ) | факты-лист SC2M50: slave-кодек через PCIe; HEVC Main/Main10/RExt 4:2:2 и 4:2:0, 8/10 бит, 4K60p кодирование+декодирование; HDR; **3,5 Вт** при 4K60; аудио MPEG1 L2 / MPEG2 AAC-LC |
| `sn_pr20170411_01e_PR2017063_SC2M50_4K60p_HEVC_codec.pdf` (1,5 МБ) | пресс-релиз SC2M50 (11.04.2017): 25×25 мм, сэмплы в мае, серия в октябре 2017 |
| `MB86M30_factsheet-07_2020.pdf` (376 КБ) | факты-лист M30 редакции 2020 (был AD04-00110 без даты): 4×ядра, HEVC/AVC/MPEG2, 4K-скейлер, PCIe Gen2, **6 контроллеров LPDDR4** |
| `MB86M30_factsheet_Jun-2018.pdf` (5,3 МБ) | редакция 2018: 6,3 Вт при 4K60, задержка кодирования 10 мс, 4 DRAM в корпусе |
| `Socionext_MB86M31_FS-1.pdf` (764 КБ) | M31: HEVC 4K60p; каналы 1080p60 ×4, 720p60 ×8, 480p ×16; PCIe Gen2 (4 линии ×2, 5 Гбит/с), UART ×4, I2C ×2, SPI, 20-битный параллельный порт ×4 |
| `MB86M31-REB-M300_flyer_20160621.pdf` (816 КБ) | референс-кит M300: **Cortex-A9 ×2 500 МГц**, DDR3-1600, чипы MB86M31ARBB (энкодер), MB86M25APBS (аудио+TS MUX), MB86E631BBGL (host CPU); RTP/RTSP/HTTP HLS/DASH |
| `AD04-00129-4E-2020.pdf` (970 КБ) | X500E — HEVC/UHD low-latency энкодер (коробка): < 50 мс, HDMI 2.0a, main 4:2:2 10 бит до L5.1 |
| `factsheet_Socionexte8-1.pdf` (6,9 МБ), `s8-c21_fs.pdf` (762 КБ), `sn_pr20180320_01e.pdf`, `sn_pr20190717_01e.pdf` | коробки e8 (8K60p стриминг) и s8-c21 (HDMI 2.0×4 → 2.1×1), NAB 2018 (1U на 32 потока 4K60P), e8 на MB86M31 |
| `8K4K-TV-Demodulator-LSI-FS_SC1501A.pdf` (448 КБ), `SC1502A-…-FS.pdf` (468 КБ) | демодуляторы ISDB-S3 (+ ITU-T J.183 channel bonding) и ISDB-S3 + DVB-S2X |
| `leica_press_information_Collaboration_Leica_Socionext.pdf` (65 КБ) | 21.09.2016, Вецлар: Leica и Socionext Europe (SNEU, с 2015 — преемник Fujitsu Semiconductor) продолжают сотрудничество — следующие поколения SoC |
| `sn_pr20180928_01e.pdf` (692 КБ) | **PR2018119, Photokina 2018 (28.09.2018): Leica и Socionext расширяют сотрудничество — следующие поколения камерных процессоров; «сотрудничество с 2008 года, несколько поколений процессоров»** |

### Опознаны (не камерные — закрыли вопрос «что это»)

| Файл | Что это |
|---|---|
| `AD04-00078-2E.pdf` | MN2WS03101AA — LSI 4K-медиаплеера (UniPhier): HEVC 4K60p Main10 160 Мбит/с декодер, H.264 2K30p многоканальный кодек, HDMI 2.0 Tx/Rx, FCBGA 31×31 |
| `AD04-00085-1E.pdf` | MN2WS0270E/H — SoC Smart TV (Cortex-A9 до 600/800 МГц) |
| `AD04-00086-1E.pdf` | MN2WS0290 — SoC дешёвого 2K TV |
| `AD04-00087-1E.pdf` | MN2WS03201 — SoC 4K TV (4×Cortex-A9, HEVC/VP9) |
| `LSI-Line-up_AD04-00082-2E-2020-1-1.pdf` | линейка LSI для автомобильных дисплеев (графические SoC) |
| `Socionext_PlatformSoC_Catalog.pdf` | каталог «PF SoC» MB86S71/S72/S73/S8x — big.LITTLE 2×A15 + 2×A7, Wake on USB. Milbeaut не упоминается |
| `Socionext_booklet_092017.pdf` | корпоративный буклет; про Milbeaut ни слова |
| `360_OmniView_AppNote.pdf` (9,1 МБ) | Fujitsu «360° Wrap-Around Video Imaging (360WAV)» — автомобильная сшивка 4 камер, задержка 30 мс, ПО под Linux, дисплейные SoC MB86R13. **К Milbeaut/SC2000 отношения не имеет** |
| `Socionext_360_Omniview.pdf` | та же технология от Socionext |
| `Foxconn-Socionext-Hailo_demo-overview.pdf` | Edge VMS сервер с Hailo-8 (M.2, PCIe), 20 камер. Milbeaut не упоминается |

## 2. Не получить

| Файл | Состояние |
|---|---|
| `MB86M24_M25_M26_datasheet.pdf` (629 КБ), `MB86M24_M25_M26_Product_Specifications.pdf` (1,98 МБ), `MB86M24_M25_M26_Low-delay_Encoding_Specifications.pdf` (356 КБ) | **скачаны целиком, но зашифрованы**: стандартный security handler V=4/R=4 (AES-128), требуется непустой пользовательский пароль (пустой не подходит; число страниц неизвестно). Лежали открыто на `socionextus.com` в 2016–2024. Это единственные найденные «настоящие» спецификации кодеков Milbeaut-семейства. **Пароль не подбирался** — это защита, установленная правообладателем; файлы сохранены как есть, текста нет |
| `Socionext_Milbeaut_Final_12-01-15_web.pdf` (буклет Milbeaut 12.2015) | **в Wayback один снимок, отдаёт ровно 1 048 576 байт и обрывается** (3 попытки с докачкой, curl и urllib). Сохранён как `….pdf.TRUNCATED-1MiB`, не читается. Живого экземпляра в сети не нашёл |
| «SC2006A LSI Specification» (упомянут в GP2 `driver-api/clk-m10v.rst`) | вне этого списка — см. `FINAL-RU.md` |

## 3. Дубликаты имеющегося (не копировались)

| Файл | Совпадает побайтно с |
|---|---|
| `socionext_flyer_M12MO_v1.2_eng-2.pdf` | `mv10\socionext-docs\downloads\socionext_flyer_M12MO_v1.2_eng.pdf` |
| `MB86M25_FactSheet.pdf` | `mv10\socionext-docs\downloads\MB86M25_FactSheet.pdf` |

Остальное из CDX-списка (202 PDF) — те же факты-листы SC2000/SC2002/MB86M31/M30, даташиты демодуляторов, радаров, SynQuacer, корпоративные профили; полный список — `..\..\a6-docs\lists\cdx-socionextus-pdf.txt`.

## 4. Чего в открытой сети по-прежнему нет

Полного регистрарового даташита на SC2000/SC2000A/M10V, M-8M, EXPEED 6; спецификаций на «SC2006A»; даташитов Fujitsu на Milbeaut M-1…M-5 (MB9xxxx серии 2000–2006 годов, кроме пресс-релиза MB91680A-T 2007 г.); die shot EXPEED 6 / GP1 / MAESTRO; TechInsights DFR GP2 — только анонс.
Низкоуровневая спецификация M10V остаётся в открытом коде: mainline-ядро, GP2 4.19, BSP 4.4.15 (см. [`LCD-JDS DISP-REGMAP-FOR-Z50-RU.md`](../LCD-JDS%20DISP-REGMAP-FOR-Z50-RU.md)).


## Дополнение (2026-11-25)

* `Socionext_Milbeaut_Final_12-01-15_web.pdf` — снимок в Wayback сам обрезан ровно на 1 048 576 байтах (CDX-длина 964 607 не соответствует факту; проверено id_ и обычным режимом). PDF не восстанавливается; извлечена только обложка (). Замена:  (KAGA FEI Europe, 2020) — факты-лист Milbeaut-IP: 9-е поколение, 300 Мпикс/с (референс 55 нм), MIPI 4/2/1 ×1,5 Гбит/с, 512 КиБ SRAM, ядро Bayer-NR/AE/AWB/DPC/EE/demosaic/R2Y, опции shading/DPC/LDC/WDR/chroma-NR/LTM.

* Замена найдена и скачана: `KAGA_Milbeaut_Factsheet_6_12.pdf` (KAGA FEI Europe, 2020, 652 664 Б, полный) — факты-лист по Milbeaut как IP: 9-е поколение; «используется в старших DSLR премиум-производителей»; 300 Мпикс/с (референс 55 нм); MIPI 4/2/1 линии ×1,5 Гбит/с; 512 КиБ SRAM; ядро Bayer-NR/AE/AWB/DPC/Edge-Enhance/demosaic/R2Y, опции shading/DPC/LDC/adaptive-WDR/chroma-NR/LTM.
