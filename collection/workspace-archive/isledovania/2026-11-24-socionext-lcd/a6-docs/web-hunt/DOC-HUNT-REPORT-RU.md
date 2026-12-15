# Охотник за документами — ФИНАЛЬНЫЙ ОТЧЁТ (Nikon Z50 / Socionext Milbeaut M10V)

Дата: 2026-11-24 … 2026-11-25. Папка: [`Z:\proshivka\isledovania\2026-11-24-socionext-lcd\a6-docs\web-hunt\`](./).
Журнал выполнения (3 срыва по лимиту модели, пометки «возобновлён») сохранён: [`notes\DOC-HUNT-REPORT-journal-appendix.md`](notes/DOC-HUNT-REPORT-journal-appendix.md).
Сводка координатора по ранним результатам: [`DOC-HUNT-FINAL-RU.md`](DOC-HUNT-FINAL-RU.md) (не менялся) и [`Z:\proshivka\mv10\docs\47-SOCIONEXT-ECOSYSTEM-DOCS-OPENGATE-EMU-RU.md`](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/docs/47-SOCIONEXT-ECOSYSTEM-DOCS-OPENGATE-EMU-RU.md) §4 / §Г от 25.11.

**Итог в одну строку:** список сайтов даташитов и регистров M10V не дал, но дал три вещи плотнее: (1) полный открытый
архив журналов Fujitsu **FIND** (Wayback) и **FSTJ** — включая спецвыпуск FSTJ 49-1 (2013) с **двумя англоязычными
статьями Milbeaut**, одна из которых — та самая «Milbeaut ISP for Digital Cameras» с ResearchGate (про **MB91696AM,
Milbeaut M-6**); (2) учебный стек Xilinx/AMD по ISP (Gamma LUT, Demosaic, framebuffer, MIPI CSI-2) с готовыми ID
документов; (3) даташет моста Infineon CX3 (MIPI CSI-2 → USB3) как запасной путь «видео наружу».

Классы: **A** регистры/семантика M10V, **B** ОС, **C** учебник ISP, **D** MIPI/SLVS/LVDS, **E** мосты CX3/FX3,
**F** родословная Milbeaut, **G** референс-платы. Шкала 0–5. Помечено **[П]** — проверено исполнением (лог `api\fetch-log.jsonl`).

## 1. Сводная таблица по каждому источнику списка

| # | Источник / URL | Статус | Что скачано (файл, размер) | A–G | Вывод: как применить к Z50 |
|---|---|---|---|---|---|
| 1 | `kagafei.com` (JP) | **[П] недоступен**: HTTPS-соединение не устанавливается (код 000); CDX по домену с нашими словами — 0 строк | — | — | японский сайт KAGA FEI мёртв для этой сети; при необходимости — только из другой сети |
| 2 | `kagafeieurope.com` → редирект на `eu.kagafei.com` | **[П] жив**, WP REST открыт | `pdf\kagafei-europe_milbeaut-factsheet_6_12.pdf` (652 664 Б, 2 стр.); `pdf\kagafei-europe_linecard-2026-10.pdf` (1 692 392 Б, 4 стр.); `api\wp_kagafeieurope_media.json` (509 записей) | **F 3** | Фейсбук: IP Milbeaut 9-го поколения (2016), demosaic 300 Мпикс/с на 55 нм, MIPI 4/2/1 полосы ×1,5 Гбит/с, 512 КБ SRAM, ZSL 16 Мпикс@30 — контекст поколения M10V, без регистров. Лайн-кард: Socionext возит «Imaging & Graphics Solutions» и «Custom SoC». Поиск WP (`?search=`) анониму закрыт (0 на любое слово), список медиатеки неполный (509/863) |
| 3 | `docs.amd.com/search/all?query=m10v` | **[П] жив** (JS-оболочка; поиск только в браузере); API каталога `/api/khub/maps` **открыт без ключа** — выгрузка 17 МБ | `api\amd_khub_maps.json` (3281 док.); выборка `api\amd_docs_selected_ids.tsv`; контроль `pages\amd_ug1085_…`, `pages\amd_pg285_…` (URL `/r/en-US/<id>` — 200) | **C 4, D 3, A 1** (справочник DWC3) | По «m10v» совпадений нет (и не должно). Найдены и верифицированы: **UG1085** ZynqMP TRM (главы DWC3/USB3 — добивка наших md-фрагментов), **PG202** MIPI D-PHY, **PG232/PG260** CSI-2 Rx/Tx, **PG435/436** C/D-PHY, **PG231** Video Processing Subsystem, **PG285 Gamma LUT**, **PG286 Sensor Demosaic**, **PG278** Frame Buffer R/W, **PG016** Video Timing Controller, **PG243** Video Mixer (аналог OSD-слоёв), **PG432** Versal ISP. Готовый «учебник ISP» под задачи LUT/open gate/дисплей; сами PDF (сотни МБ) не качались — пути и ID зафиксированы |
| 4 | `researchgate.net/publication/290606607_Milbeaut_ISP_for_Digital_Cameras` | **[П] опознана**; RG сам — 403 (антибот), в Wayback не архивирована | Полный текст найден в другом месте: **`pdf\fujitsu-FSTJ-vol49-1-2013-paper02.pdf`** (1 267 835 Б, 7 стр., текст `pdf\txt\…`) | **F 5, A 2, C 2** | Это FSTJ Vol. 49 No. 1, pp. 10–16 (янв. 2013), **Kentaro Endo**. Статья про **MB91696AM = Milbeaut 6-го поколения**: 65 нм, **два ARM-ядра «главный+подчинённый»**, 288 МГц, 216 Мпикс/с, 8 к/с@14 Мпикс, первый Milbeaut с H.264 1080p30, DDR3/DDR2, USB2.0, HDMI, FBGA-385. Блок-диаграмма перечисляет **D-LCD I/F, LCD I/F, HDMI, OSD control, PWM, AD, PWC, RTC, UDC, CSIO, DMAC** — «каркас» периферии, общий с M10V. DOI у статьи нет — потому Crossref/OpenAlex/CORE её не видели |
| 5 | `ieeexplore.ieee.org/document/7783755` | **[П] опознана** (мета из Wayback-снимка 2017-05-17 + Crossref + OpenAlex); статья за paywall; прямой PDF (iel7) — 301-оболочка; S2 — 429 | `api\crossref_doi_MICRO2016_7783755.json`, `api\openalex_doi_MICRO2016_7783755.json`; **открытый аналог**: `pdf\stanford-2019-vasilyev-phd-thesis-spatially-programmable-ISP.pdf` (2 851 014 Б, 132 стр., CC BY-NC 3.0) | **C 3** | Это **НЕ Milbeaut**: «Evaluating programmable architectures for imaging and vision applications», MICRO-49 (Тайбэй, 15–19.10.2016), DOI 10.1109/MICRO.2016.7783755, Vasilyev/Bhagdikar/Pedram/Richardson/Kvatinsky/Horowitz (Stanford+Technion), стр. 1–13. Milbeaut упомянут 1 раз (пример ASIC-ISP). Открытая расширенная версия — диссертация (CGRA против SIMD для ISP-конвейеров) — учебная ценность |
| 6 | Научные API: Crossref / OpenAlex / CORE / Unpaywall / Semantic Scholar | **[П] работают**, кроме S2 (429 оба дня) | `api\crossref_query_milbeaut.json` (0), `api\openalex_search_milbeaut.json` (6 fulltext), `api\core_search_milbeaut.json` (0), Unpaywall по DOI (closed), `api\openalex_title_search_milbeaut.json` | — | По «Milbeaut» в библиографиях почти пусто: 2 японские статьи Fujitsu-2012 (CiNii, закрытые; их английские двойники найдены в FSTJ 49-1 — п. 4) и ITEJ-2016 (была у координатора). Вывод: Milbeaut живёт в журналах производителей, а не в индексах |
| 7 | `ovt.com` (OmniVision) | корень 200; **не изучался** | — | — | Лакуна (§6): сенсор Z50 — не OmniVision; app notes OVT отложены |
| 8 | Infineon: **даташет CX3** (прямая ссылка из задания) | **[П] жив, без регистрации** | **`pdf\infineon-cx3-cyusb306x-mipi-csi2-to-usb3-bridge-datasheet.pdf`** (431 287 Б, 52 стр., текст есть) | **D 4, E 4** | CYUSB306X: MIPI CSI-2 Rx (v1.01) 4 полосы × 1 Гбит/с (3065) / 2 полосы (3064), CCI (I²C-конфигурация сенсора), RAW8/10/12/14, YUV422/444, RGB888/666/565; USB 3.0 PHY 5 Гбит/с (PIPE 3.0), 32 эндпоинта; **ARM926EJ-S 200 МГц**; I²C/SPI/UART/I²S; **разделы электрики MIPI D-PHY и тактирования** — готовый справочник приёма CSI-2. Запасной путь «сенсор→USB3 наружу» |
| 9 | Infineon: **страница продукта CX3** | **[П] жив** | [`pages\infineon-cx3-product-page.md`](pages/infineon-cx3-product-page.md) | **E 3** | Семейство CYUSB3064/65; заявлен SDK с примерами прошивок FX3 для CX3 — вход к п. 10 |
| 10 | Infineon: **страница FX3 SDK** | **[П] жив**; загрузка — **за логином myInfineon** (`softwaretools.infineon.com/tools/com.ifx.tb.tool.ezusbfx3sdk`) — **не обходилась** | [`pages\infineon-fx3-sdk-page.md`](pages/infineon-fx3-sdk-page.md) | **E 4** | Состав SDK задокументирован на странице: **FX3 Programmer's Manual, FX3 API Guide**, релиз-ноты, troubleshooting, **UVC-примеры с сенсорами Aptina и OmniVision для CX3**, **GPIF II Master example**, Arm GNU toolchain + Eclipse, CyUSB для Windows/Linux/macOS — ровно наш «запасной путь»: чужая прошивка UVC-моста MIPI→USB3 |
| 11 | Infineon: `infineon.com/search#q=Socionext`, community.infineon.com | не доведено: `#q=` на сервер не передаётся; Khoros-форум — JS | — | — | Лакуна (§6). Кандидат на ручной запрос в браузере |
| 12 | `e-consystems.com` | **[П] жив**, не WordPress (REST отдаёт главную) | [`pages\econ-socionext-cameras.md`](pages/econ-socionext-cameras.md); sitemap-выжимка `api\sitemap_econsystems.*` (1 968 URL) | **E 2** | «Socionext is the ISP partner of e-con Systems»: их USB3-камеры (See3CAM) на ISP Socionext с его Bayer-алгоритмами, HDR, демозаикой, денойзом; актуальна фактически одна модель (See3CAM_CU27). Пресс-релиз про RDK «Cypress CX3 + Socionext ISP + 2× Sony» — 404 на живом сайте и **не архивирован** (`api\wayback_available_econ_cx3_socionext_pr.json`). Milbeaut/EdgeTuring на сайте нет (по sitemap) |
| 13 | Fujitsu: `global.fujitsu` / `fujitsu.com` | **[П] живой домен 429** с этой сети; всё взято из **Wayback** | — | — | Прямые запросы не велись, обход не пытался |
| 14 | Fujitsu: **Wayback `fujitsu.com*`** (по заданию) | **[П] главный источник находок** | FIND: 17 PDF в `pdf\fujitsu-FIND-*.pdf` (5,3 МБ); индексы `api\fujitsu_FIND_19-24_index.*`, `api\fujitsu_FIND_jp_only_index.*`; FSTJ: 10 PDF в `pdf\fujitsu-FSTJ-vol49-1-2013-paper*.pdf`; карта `api\cdx_wwwfujitsu_fstj_archives.json` (931 PDF, тома 33–56) | **F 4, D 3, C 2, B 1** | Журнал **FIND** (`edevice.fujitsu.com/fj/MARCOM/find/…`, тома 18–24, до 2007): 268 англ. статей скачано во Temp, 17 отобрано — Millennia-2/2Mobile/3 (линия FR70→FR80, REALOS/µITRON), MB86V00/01 (ARM7TDMI), обзоры LVDS/subLVDS-макросов. Журнал **FSTJ** (`www.fujitsu.com/global/documents/about/resources/publications/fstj/archives/volNN-M/paperXX.pdf`): спецвыпуск 49-1 «Image Processing LSIs» — п. 4–5; Milbeaut в FSTJ после 49-1 больше не встречается |
| 15 | Fujitsu FIND выпуски 20–30 | **[П]**: томов 25–30 не существует в архиве (обрыв на 24-2/24-3, 2006–2007) | аннотации: [`notes\fujitsu-FIND-19-24-annotations-RU.md`](notes/fujitsu-FIND-19-24-annotations-RU.md); выжимка FSTJ: [`notes\fujitsu-FSTJ-49-1-Milbeaut-RU.md`](notes/fujitsu-FSTJ-49-1-Milbeaut-RU.md) | F/C/D | FIND закончился до M-5/M-6; продолжение линейки — в FSTJ (найдено) и у Socionext (ранее выжато) |
| 16 | `manuals.plus/deep-search?query=Milbeaut` | 403 (координатор); повторно не пробовал | — | — | Лакуна (§6) |
| 17 | NXP: AUT-N1807 (FTF 2016) PDF | **скачан координатором** (дубль не делался) | `pdf\nxp-ftf2016-AUT-N1807-camera-processing-for-ADAS.pdf` (4 641 228 Б; текст есть) | **C 3** | Учебный материал «назначение→архитектура→программирование ISP» на чужом SoC (S32V234); корень community.nxp.com — 403 |
| 18 | Stanford `cs231m/lecture-11-camera-isp.pdf` | **скачан координатором** | `pdf\stanford-cs231m-lecture-11-camera-isp.pdf` (15 730 787 Б; текст есть) | **C 3** | Классика: оптика → CDS → WB → демозаика → γ → сжатие; вводный учебник ISP |
| 19 | `static.sched.com/…/ISP-presentation.pdf` (OSS NA 2020) | **скачан координатором** | `pdf\ossna2020-ISP-presentation.pdf` (1 340 949 Б; текст есть) | **C 4, B 2** | Helen Koike (Collabora): оформление драйвера ISP в Linux (media-controller/V4L2, rkisp1, libcamera) — методология для нашего Linux 6.1 |
| 20 | `edn.com/author/socionext/` | **[П] с этой сети timeout**; получено удалёнными читалками | выжимка: [`pages\edn-milbeaut-articles-notes.md`](pages/edn-milbeaut-articles-notes.md) | **F 1** | Обе «статьи» о Milbeaut (23.12 и 15.12.2016) — пресс-релизы: MB86S27 + алгоритмы FotoNation, EIS 60 к/с. Автор — WP user 7522; REST сайта жив, но наша сеть режет (следы `pages\edn_wp_*.HTTP0.bin`) |
| 21 | `web.archive.org` (как инструмент) | **[П]** — центральный метод | `api\cdx_*.json` (21 запрос), `api\_cdx_batch_status.tsv` | — | См. §2 |

Дубль-контроль: перед копированием проверялось наличие в [`mv10\socionext-docs\downloads\`](../../../../../nikon-research-landscape/docs/socionext-docs/), `…\pdf\` и в своей папке; статья FIND 24-1 про MB91680 из Wayback оказалась **текстуально идентична** имеющейся (21 709 симв., совпадение 1.0) и не копировалась.

## 2. Методы вытягивания: что сработало / что нет

### Сработало
1. **Wayback CDX API по ПРЕФИКСУ хоста** — главный метод. Пример: `…cdx?url=edevice.fujitsu.com&matchType=prefix&filter=mimetype:application/pdf` → 4202 PDF (техархив Fujitsu Semiconductor), из них `fj/MARCOM/find/` → 1058 URL журнала FIND. Так же найден архив FSTJ (`www.fujitsu.com/global/documents/about/resources/publications/fstj/` → 931 PDF). Подсказка к источнику — поле `subject: edevice.fujitsu.com` в метаданных уже имевшегося PDF.
2. **Скачивание снимков Wayback** `https://web.archive.org/web/<ts>if_/<url>` (`tools\wayback_batch.py`): ~700 файлов; латентность 13–25 с на файл → параллелизм долениями списка (`--mod N M`, `--reverse`).
3. **WordPress REST API**: `kagafeieurope.com/wp-json/wp/v2/media` (X-WP-Total=863, 9 стр.) — инвентарь медиатеки дистрибьютора; на EDN найден WP user id=7522.
4. **Sitemap через robots.txt**: `e-consystems.com/sitemap.xml` → 1 968 URL; `kagafeieurope.com` → 51 URL (в т.ч. `/products/semiconductors/imaging-controllers-isp/` — редиректит на новый сайт).
5. **Научные API без ключа**: Crossref (реквизиты DOI 10.1109/MICRO.2016.7783755), OpenAlex (`works?search=`, `filter=title.search:`), CORE v3, Unpaywall.
6. **Fluid Topics (docs.amd.com)**: `/api/khub/maps` — каталог 3281 док. с ID, открыт без ключа; страницы `/r/en-US/<id>` проверены (200).
7. **Wayback availability API**: доказал, что пресс-релиз e-con RDK не архивирован.
8. **Веб-поиск + библиография**: URL фейсбука KAGA FEI — из выдачи; существование статьи Komatsu-2013 — из библиографии диссертации Vasilyev; Stanford Purl-JSON → имя PDF в `stacks.stanford.edu`.
9. **`pdftotext` как запасной извлекатель**: PyMuPDF не справился с таблицами шрифтов одного PDF (FIND 19-4e-014) — `pdftotext -enc UTF-8` дал читаемый текст (сохранён рядом как `*-pdftotext.txt`).

### НЕ сработало (и почему)
1. **CDX `matchType=domain` + filter по `original:`** — систематически 0 даже там, где файлы есть (`fujitsu.com`+`MB91680` → 0 при существующих FSTJ-PDF под `www.fujitsu.com`). Вывод: доменные выборки с фильтром ненадёжны — **искать по префиксу конкретного хоста/пути**.
2. **`(?i)` в CDX-фильтрах** → HTTP 500; регистр обходится классами `[Mm]`.
3. **Semantic Scholar Graph API** — 429 на каждый запрос оба дня (общий пул без ключа).
4. **Прямой доступ**: `edn.com` (read-timeout), `researchgate.net`/`manuals.plus` (403), `global.fujitsu` (429), IEEE PDF (301 на HTML-оболочку), `kagafei.com` (нет TLS).
5. **WP `?search=` анониму** на kagafeieurope/eu.kagafei — всегда 0 (поиск закрыт), при живом сайте.
6. **Поисковый эндпоинт docs.amd.com** `/api/khub/spot-search` — 404 (только для сессии браузера).
7. **Полнотекстовый metadata-поиск Wayback** (`/__wb/search/metadata`) — «unexpected error».

## 3. ТОП-10 находок для Z50

1. **`pdf\fujitsu-FSTJ-vol49-1-2013-paper02.pdf`** — Endo, «Milbeaut ISP for Digital Cameras» (= ResearchGate 290606607). Ближайший публичный предок блок-схемы M10V: два ARM «главный+подчинённый», OSD control, D-LCD/LCD/HDMI, PWM, AD, PWC, RTC, UDC, CSIO, DMAC; H.264 1080p30; DDR3. Правка к прежнему выводу: **MB91696AM — полноценный камерный SoC Milbeaut M-6**, а не «MCU-класс» ([`notes\fujitsu-FSTJ-49-1-Milbeaut-RU.md`](notes/fujitsu-FSTJ-49-1-Milbeaut-RU.md)).
2. **`pdf\fujitsu-FSTJ-vol49-1-2013-paper03.pdf`** — Komatsu и др., «Milbeaut … for Mobile Phones» (MBG046): MIPI CSI-2 на входе, YUV-выход на хост, JPEG, ARM-модуль; родословная мобильной линии 2003→2012.
3. **`pdf\fujitsu-FSTJ-vol49-1-2013-paper08.pdf`** — платформа **MB86S62**: Cortex-A8 + Linux/Android BSP, HAL для ISP/дисплея, дисплей 24-бит RGB **и** MIPI DSI — архитектурный предок SC2000/M10V под Linux.
4. **`pdf\fujitsu-FSTJ-vol49-1-2013-paper18.pdf`** — низкое потребление image-LSI: Multi-Vdd, всегда-включённые домены (прерывания/клоки) без SRAM на пониженном напряжении, power gating с двумя типами ключей — понятийный аппарат для CHIPTOP/EXSTOP-подобных регистров Z50.
5. **Архив FIND** (`pdf\fujitsu-FIND-*.pdf`, 17 статей, аннотации в `notes\`): Millennia-2/2Mobile/3 (FR70→FR80, REALOS/µITRON3.0, AE/AWB-библиотеки, DSU-отладка), MB86V00/01 (ARM7TDMI) и два **учебника последовательных интерфейсов**: LVDS-макрос для image-LSI (24-1e-1) и subLVDS/CDR/eq (23-2e-1) — прямой словарь для входов M10V.
6. **`pdf\stanford-2019-vasilyev-phd-thesis-spatially-programmable-ISP.pdf`** — открытая (CC BY-NC) диссертация = расширенная версия MICRO-2016: структура ISP-конвейера, таксономия ASIC/DSP/CGRA, метрики энергии/площади.
7. **`pdf\infineon-cx3-cyusb306x-mipi-csi2-to-usb3-bridge-datasheet.pdf`** — электрика MIPI D-PHY, тайминги CSI-2, USB3 PIPE 3.0, ARM926EJ-S; мост «видео наружу» без нашего USB3-стека.
8. **`api\amd_docs_selected_ids.tsv`** — верифицированные ID документов AMD/Xilinx: UG1085 (DWC3), PG285 Gamma LUT, PG286 Demosaic, PG231 VPS, PG278 Frame Buffer R/W, PG016 VTC, PG243 Video Mixer, PG232/260/202/435/436 MIPI, PG432 ISP — открытый «учебник» под задачи LUT/open-gate/дисплей.
9. **[`pages\fujitsu-milbeaut-product-page-2011-wayback.md`](pages/fujitsu-milbeaut-product-page-2011-wayback.md)** — страница Fujitsu (2011): «MB91696AM represents the sixth generation of the Milbeaut» — второе независимое подтверждение нумерации поколений.
10. **`pdf\kagafei-europe_milbeaut-factsheet_6_12.pdf`** — состояние IP Milbeaut на 12.2016 (9-е поколение, 300 Мпикс/с@55 нм, MIPI ×1,5 Гбит/с) — привязка поколения к эпохе M10V.

## 4. Что недоступно / за стеной (куда запросить при желании)

| Что | Где | Стена |
|---|---|---|
| FX3 SDK (исходники прошивок CX3/FX3: GPIF II, UVC, Programmer's Manual) | `https://softwaretools.infineon.com/tools/com.ifx.tb.tool.ezusbfx3sdk` | логин myInfineon (регистрация бесплатная; **не обходилась**) |
| Статья MICRO-2016 (10.1109/MICRO.2016.7783755) | IEEE Xplore / ACM DL | paywall; открытая альтернатива — диссертация (сохранена) |
| Страница ResearchGate 290606607 | researchgate.net | логин; содержимое установлено и получено из FSTJ |
| Техдокументация Socionext по Milbeaut/SC2000 | NDA-портал Socionext; запрос через KAGA FEI Europe («ask for the most up-to-date Product Standards», контакты в фейсбуке) | NDA |
| Поиск по community.infineon.com («Socionext», «CX3») | Khoros, JS-only | требует браузера |
| manuals.plus («Milbeaut») | manuals.plus | 403 антибот |
| Японский сайт KAGA FEI | kagafei.com | соединение не устанавливается |

## 5. Инструменты (`tools\`) — все проверены исполнением

| Скрипт | Запускался | Результат |
|---|---|---|
| [`whcommon.py`](tools/whcommon.py) | импортируется всеми | работает; лог `api\fetch-log.jsonl`; правки: вывод под cp866-консоль, пауза 1.1 с/хост, ≤2 попытки |
| [`fetch.py`](tools/fetch.py) | ~30 URL | работает (OpenAlex, Infineon, AMD, e-con, KAGA…); ответы об ошибках сохраняет как `pages\*.HTTP<код>` |
| [`wp_inventory.py`](tools/wp_inventory.py) | 10+ прогонов | работает; баг пагинации (`page=1`→`per_page=100`) найден и исправлен по ходу |
| [`cdx_query.py`](tools/cdx_query.py) | 2 запроса | работает; вывод поправлен под CDX-массивы |
| [`cdx_batch.py`](tools/cdx_batch.py) (новый) | 21 запрос (3 батча) | работает; журнал `api\_cdx_batch_status.tsv` |
| [`sitemap_grep.py`](tools/sitemap_grep.py) | 2 сайта | работает (robots.txt → sitemap → grep) |
| [`pdf2txt.py`](tools/pdf2txt.py) | 30+ PDF | работает (PyMuPDF; fallback `pdftotext` задействован вручную) |
| [`wayback_batch.py`](tools/wayback_batch.py) (новый) | ~700 скачиваний | работает; уроки: латентность Wayback 13–25 с; повтор отказавших URL запрещён в скрипте |
| [`find_index_jp.py`](tools/find_index_jp.py) (новый) | 1 прогон | работает (индекс 182 яп. текстов) |

Нарушение вежливости (зафиксировано честно): при перезапуске работников 10 отказавших URL японских FIND были повторены до 8 раз вместо ≤2 — скрипт тогда пропускал только скачанные файлы; после обнаружения правило «отказавшие не повторяются» внесено в `wayback_batch.py`.

## 6. Лакуны — честно

1. **ovt.com не изучался** (сенсор Z50 не OmniVision); app notes OVT по CSI-2/PDAF обычно открыты — при необходимости отдельный заход.
2. **community.infineon.com и поиск infineon.com** не доведены (JS / эндпоинт не найден).
3. **manuals.plus** не повторялся после 403 координатора.
4. 630 англ. мануалов/даташитов `edevice.fujitsu.com` (`fj/MANUAL/MANUALp/en-pdf`, `fj/DATASHEET/e-ds`) есть в CDX-выгрузке, **но именованы номерами документов** (AM15-…, CM71-…); карты «номер → изделие» в архиве нет — Milbeaut-документы могут скрываться там; разбор возможен только скачиванием.
5. FSTJ 49-1: в Wayback нет paper07/10/11/14/19; из японских FIND не скачались 10 файлов (сеть).
6. Даташитов/регистров M10V, документации T-Kernel и IPCU в открытой части не найдено (ожидаемо: NDA-периметр Socionext).
7. EDN: просмотрена только страница 1 автора из 13 (остальные — другие продукты).

## 7. Артефакты

- `pdf\` — 38 PDF (FIND 17, FSTJ 10, Vasilyev 1, CX3 1, KAGA FEI 2, координаторские 6, сопутствующие 1), тексты: `pdf\txt\` (38).
- `pages\` — 18 файлов (выжимки страниц и следы ошибок HTTP).
- `api\` — 89 файлов (CDX-выгрузки, WP-инвентари, ответы научных API, индексы FIND EN/JP, каталог спецвыпусков FSTJ, выборка AMD ID, журнал обращений `fetch-log.jsonl`).
- `notes\` — [`fujitsu-FIND-19-24-annotations-RU.md`](notes/fujitsu-FIND-19-24-annotations-RU.md), [`fujitsu-FSTJ-49-1-Milbeaut-RU.md`](notes/fujitsu-FSTJ-49-1-Milbeaut-RU.md), [`DOC-HUNT-REPORT-journal-appendix.md`](notes/DOC-HUNT-REPORT-journal-appendix.md) (журнал шагов с пометками «возобновлён»).
- `tools\` — 9 скриптов (см. §5).
