# Охотник за документами: Socionext Milbeaut / KAGA FEI / Xilinx / Fujitsu / Infineon — итоги

**ПРОМЕЖУТОЧНАЯ ВЕРСИЯ (черновик 1)** — написана по требованию координатора сразу после разведки.
Отчёт перезаписывается по ходу работы; эта шапка убирается, когда все источники отработаны.

Проект: Nikon Z50 (SoC Socionext Milbeaut M10V-класса / EXPEED 6, 2× Cortex-A7, T-Kernel,
ЖК 720×480 с SPI-инициализацией и параллельной RGB-шиной, USB3 DWC3 gadget под Linux 6.1).
Дата работы: 2026-11-24. Папка результатов: `a6-docs\web-hunt\`.

## Маркировка достоверности

- **[П]** — проверено лично: HTTP-запрос выполнен, код/размер зафиксированы (лог `api\fetch-log.jsonl`).
- **[Н]** — не опробовано (в очереди). Ничего не утверждается.
- **[Ч]** — частично: хост доступен, но конкретный URL ещё не запрашивался.

Важно: в этой версии **ни один документ ещё не скачан и не прочитан**. Оценки A–G и разделы
«ТОП находок» появятся в следующей версии — проставлять их раньше, чем файлы открыты, было бы выдумкой.

## 1. Статус по каждому URL из списка (черновик 1)

Оценка A–G (0–5) — пусто везде: ставить её не по чему.

| # | Источник / URL | Статус | Что скачано | Куда | A–G |
|---|---|---|---|---|---|
| 1 | https://kagafei.com/ | **[П] недоступен по HTTPS**: соединение не установлено (код 000, обрыв за 0.6 с). Варианты `http://` и `www.kagafei.com` — **[Н]** | — | — | — |
| 2 | https://www.kagafeieurope.com/ | **[П]** хост отвечает 301 (редирект); содержимое — **[Н]** | — | — | — |
| 3 | https://docs.amd.com/search/all?query=m10v | **[Ч]** корень хоста 200 (2 575 байт — JS-оболочка); сам поиск — **[Н]** | — | — | — |
| 4 | DWC3 (USB3) TRM ZynqMP | **[Н]** | — | — | — |
| 5 | Xilinx MIPI CSI-2 / ISP app notes | **[Н]** | — | — | — |
| 6 | Xilinx DRM/OSD (framebuffer/display) | **[Н]** | — | — | — |
| 7 | https://www.researchgate.net/publication/290606607_Milbeaut_ISP_for_Digital_Cameras | **[Ч]** корень ResearchGate отдаёт 403 на curl (защита от ботов); конкретный URL — **[Н]** | — | — | — |
| 8 | https://ieeexplore.ieee.org/document/7783755 | **[Ч]** корень IEEE 301; конкретный URL — **[Н]** | — | — | — |
| 9 | Crossref API | **[П]** отвечает 200; результаты по «Milbeaut» ещё не разобраны | — | — | — |
| 10 | Semantic Scholar Graph API | **[П]** на пробный запрос ответил 429 (лимит); повторять с паузами — **[Н]** | — | — | — |
| 11 | Unpaywall API | **[П]** 422 на пробный запрос. **Оговорка:** в пробе стоял DOI-заглушка (`10.1109/ISSCC.2015.7418020`), подобранный наугад, — это **не** установленный DOI статьи. Реальный DOI не определён — **[Н]** | — | — | — |
| 12 | CORE API | **[П]** 301 (редирект не прослежен) — **[Н]** | — | — | — |
| 13 | https://www.ovt.com/ (OmniVision) | **[Ч]** хост 200 (198 739 байт); поиск по сайту — **[Н]** | — | — | — |
| 14 | Infineon: даташет CX3 (PDF) | **[Ч]** хост infineon.com 200; сам PDF — **[Н]** | — | — | — |
| 15 | Infineon: страница продукта CX3 | **[Н]** | — | — | — |
| 16 | Infineon: страница FX3 SDK | **[Н]** | — | — | — |
| 17 | https://www.infineon.com/search#q=Socionext (+ `&firstResult=20`) | **[Н]** (фрагмент `#q=` на сервер не передаётся — нужен реальный эндпоинт) | — | — | — |
| 18 | https://community.infineon.com/forums | **[Н]** | — | — | — |
| 19 | https://www.e-consystems.com/ | **[Ч]** хост 200 (424 726 байт); «Milbeaut» / «EdgeTuring» — **[Н]** | — | — | — |
| 20 | https://global.fujitsu/ | **[П]** 429 (лимит запросов) — идти через кэш Wayback; **[Н]** | — | — | — |
| 21 | http://fujitsu.com | **[Н]** | — | — | — |
| 22 | Wayback `http://fujitsu.com*` (CDX) | **[Ч]** web.archive.org 200; сам CDX-запрос — **[Н]** | — | — | — |
| 23 | Fujitsu FIND, выпуски 20–30 (кроме имеющегося 24-1) | **[Н]** | — | — | — |
| 24 | https://manuals.plus/deep-search?query=Milbeaut | **[Ч]** хост 200 (70 273 байта); сам поиск — **[Н]** | — | — | — |
| 25 | NXP FTF 2016 «Camera Processing for ADAS» (PDF) | **[Ч]** корень community.nxp.com отдаёт 403 на curl; сам PDF — **[Н]** | — | — | — |
| 26 | https://community.nxp.com/ (i.MX ISP, PDAF, HDMI) | **[П]** 403 на curl (корень) | — | — | — |
| 27 | Stanford cs231m lecture-11-camera-isp.pdf (+ другие лекции) | **[Ч]** корень web.stanford.edu 301; сам PDF — **[Н]** | — | — | — |
| 28 | https://static.sched.com/hosted_files/ossna2020/e3/ISP-presentation.pdf | **[П]** 200, **1 340 949 байт** (проба без сохранения на диск) | — | — | — |
| 29 | https://www.edn.com/author/socionext/ | **[П]** хост не ответил за 20 с (код 000); повторить / Wayback — **[Н]** | — | — | — |

## 2. Что проверено по окружению [П]

- Целевая структура создана: `web-hunt\{pdf\txt, pages, api, notes, tools}`. До этого папки `web-hunt` не существовало.
- Python 3.12.10. Модули PDF→текст: **`fitz` (PyMuPDF 1.27.1) — есть, выбран рабочий**;
  `pypdf`, `PyPDF2`, `pdfminer`, `pdfplumber`, `pikepdf` — отсутствуют. `pdftotext` есть в PATH
  (`/c/Users/admin/.zcode/preinstalled-tools/production/bin/pdftotext`) — запасной вариант.
- `requests`, `bs4`, `lxml` отсутствуют → скрипты пишутся только на стандартной библиотеке.
- Существующие загрузки (для защиты от дублей) прочитаны списком: 30 файлов в [`mv10\socionext-docs\downloads\`](../../../../../../nikon-research-landscape/docs/socionext-docs/),
  18 в `mv10\socionext-docs\pdf\`. В их числе уже есть `fujitsu-find-24-1e-milbeaut-m4-mb91680.pdf`,
  `LI-M10V-*-USB30-camera-datasheet-Leopard.pdf`, брифы AD04 по SC2000/MB86S27/MB86M31.
- Прежний обзор `mv10\socionext-docs\WEB-RESEARCH-RU.md` прочитан: домены из моего списка в прежних
  исследованиях **не упоминаются** (grep по kagafei / docs.amd / infineon / e-consystems / ovt / cs231m / edn — 0 попаданий).

## 3. Методы вытягивания

### Сработавшие
Пока рано: подтверждена только сетевая достижимость (см. §1). Из неё следует:
- `api.crossref.org`, `api.openalex.org` (200) — научные API доступны без ключа;
- `static.sched.com` отдаёт PDF напрямую;
- `global.fujitsu` (429) и `researchgate.net` (403) напрямую не идут → только Wayback / WebFetch.

### Не сработавшие
- `kagafei.com` по HTTPS — соединение рвётся (причина не установлена).
- Semantic Scholar — 429 на первый же запрос.
- `edn.com` — таймаут 20 с.

### Инструменты
- `tools\whcommon.py` — общий модуль (лимит 1.1 с на хост, ≤2 попыток, лог `api\fetch-log.jsonl`, HTML→MD, PDF→текст). **Написан, но ещё не запущен ни в одном прогоне** — не проверен в деле.
- `wp_inventory.py`, `cdx_query.py`, `sitemap_grep.py`, `pdf2txt.py` — **не написаны**.

## 4. Очередь (порядок)

1. Дешёвые прямые PDF: OSS NA (sched.com), Stanford cs231m, NXP FTF, Infineon CX3 → `pdf\` + текст.
2. Научные API (Crossref/OpenAlex/CORE/Unpaywall/S2) — определить, что за IEEE 7783755, найти DOI, открытые копии.
3. KAGA FEI (EU-сайт: WP REST, sitemap, поиск), Wayback по обоим доменам.
4. Wayback CDX по fujitsu.com (Milbeaut, MB9xxxx, FIND, FR80) + socionext/e-con/edn.
5. docs.amd.com (DWC3 TRM, MIPI/ISP, DRM) — найти эндпоинт поиска.
6. Infineon (CX3, FX3 SDK, community), e-con, OmniVision, manuals.plus, EDN.
7. Финальный отчёт с оценками A–G.

## 5. Что недоступно / за стеной
По состоянию на черновик 1 известных NDA-форм ещё нет (страницы не открыты). Известны только сетевые барьеры: п. 1, 7, 20, 26, 29.


> **возобновлён** — 2026-11-24 13:34 (после лимита использования модели; работа продолжена с проверки состояния папки).

## 6. Журнал прогресса (обновляется по шагам; в финале сворачивается в основной отчёт)

### Шаг 1 — инструменты проверены исполнением [П]
Все запускались командой `python -I` на реальных URL. Итог: **все 6 работают** (после правок).

| Инструмент | Чем проверен | Итог |
|---|---|---|
| [`tools\pdf2txt.py`](../tools/pdf2txt.py) | `pdf\socionext-pr2017055-m10v.pdf` → Temp | работает: PyMuPDF, 2 стр., 3 762 симв. (у `pdftotext` координатора — 4 260 байт с `-layout`, расхождение только в пробелах) |
| [`tools\fetch.py`](../tools/fetch.py) | `api.openalex.org/works?search=Milbeaut` | работает: HTTP 200, 83 248 байт → `api\openalex_search_milbeaut.json` |
| [`tools\cdx_query.py`](../tools/cdx_query.py) | CDX `fujitsu.com` + `milbeaut` | работает: HTTP 200, 0 строк (результат подлинный, см. шаг 2) |
| [`tools\sitemap_grep.py`](../tools/sitemap_grep.py) | `e-consystems.com/robots.txt` → sitemap.xml | работает: 1 968 URL, 177 по маске milbeaut/socionext/edgeturing/mipi/isp |
| [`tools\wp_inventory.py`](../tools/wp_inventory.py) | `e-consystems.com` (`/wp-json`, `?rest_route=`) | работает как детектор: сайт **не WordPress** (REST отдаёт главную HTML, `X-WP-Total` нет) |
| [`tools\whcommon.py`](../tools/whcommon.py) | импортируется всеми | работает |

Правки по ходу: (1) docstring → сырые строки (был SyntaxWarning); (2) консоль здесь декодирует вывод как **cp866**, а не UTF-8 — `setup_stdout()` переключён на OEM, сообщения инструментов сделаны ASCII; (3) строки CDX приходят **массивами**, а не словарями — исправлен вывод сводок.
Добавлены: `tools\cdx_batch.py` (последовательная серия CDX-запросов), `tools\wayback_batch.py` (пакетное скачивание из Wayback).

### Шаг 2 — CDX: что реально существует [П]
Журнал: `api\_cdx_batch_status.tsv`. Выгрузки: `api\cdx_*.json`.

| Запрос | Строк | Вывод |
|---|---|---|
| `fujitsu.com` (весь домен), «milbeaut» в URL, любой регистр | **0** | под *.{www.,jp.,…}fujitsu.com **нет ни одного URL со словом Milbeaut** — документы именовались по номерам деталей |
| `fujitsu.com` домен, PDF, имя `MB9xxxx.pdf` | 0 | доменные запросы возвращают пусто — **требуют контрольной проверки** (шаг 3), пока не считаю доказанным |
| `fujitsu.com` домен, PDF, `MB86S…` | 0 | то же |
| `fujitsu.com` домен, PDF, `FR80…` | 0 | то же |
| `edevice.fujitsu.com`, путь содержит `find/` | **1 058** | архив журнала **FIND**: `/fj/MARCOM/find/<том>-<номер><язык>/pdf/` (англ.) и `/jp/catalog/find/…` (яп.) |
| `edevice.fujitsu.com`, все PDF | **4 202** | технический архив Fujitsu Semiconductor целиком |
| `edn.com/author/socionext` | 2 | мало; страницы статей искать по другим URL |
| `kagafei.com`, `kagafeieurope.com`, `eu.kagafei.com` + Socionext/Milbeaut/SC2000/M10V/MB86 | 0 ×3 | в Wayback нет URL этих доменов с нашими словами (контрольная проверка — шаг 3) |

FIND в архиве: тома **18–24** (2001–2007), англ. выпуски 19-1 … 24-3, включая выпуск **24-3 (2006)** и статьи 24-1, кроме уже имеющейся. Томов 25–30 по этому пути нет.
Запущено скачивание **341 англ. PDF (≈90 МБ)** во временную папку `%USERPROFILE%\AppData\Local\Temp\wh-find\en\` (сырье), далее индексирование по ключевым словам; в `web-hunt\pdf\` пойдут только релевантные.

### Шаг 3 — **возобновлён 2-й раз** (снова лимит использования модели). Статус на момент возобновления [П]

**Что уже установлено (все факты ниже проверены исполнением, сырьё лежит в `api\`):**

1. **IEEE 7783755 — это НЕ «Milbeaut ISP for Digital Cameras».** Из кэша Wayback страницы Xplore (снимок
   2017-05-17) + Crossref + OpenAlex: «**Evaluating programmable architectures for imaging and vision
   applications**», авторы Artem Vasilyev, Nikhil Bhagdikar, Ardavan Pedram, Stephen Richardson,
   Shahar Kvatinsky, Mark Horowitz (Stanford; Kvatinsky — Technion); **MICRO-49** (49th Annual
   IEEE/ACM International Symposium on Microarchitecture), Тайбэй, 15–19.10.2016, стр. 1–13,
   **DOI 10.1109/MICRO.2016.7783755**. К Fujitsu/Socionext отношения не имеет.
   Файлы: `api\crossref_doi_MICRO2016_7783755.json`, `api\openalex_doi_MICRO2016_7783755.json`.
   OpenAlex: `is_oa: false`, открытой копии не знает.
2. **«Milbeaut ISP for Digital Cameras» (ResearchGate 290606607)** — отдельная запись; её библиографические
   реквизиты (DOI, авторы, где издана) **пока НЕ установлены**: Crossref по «Milbeaut» — 0 записей,
   CORE — 0, OpenAlex по названию — только две японские статьи Fujitsu-2012. ResearchGate напрямую — 403,
   в Wayback не архивирована (CDX: 0 строк).
3. **KAGA FEI Europe — WordPress с открытым REST API** (`/wp-json/wp/v2/media`, X-WP-Total = 863) и
   нестандартным каталогом `/wp-22677-content/`. Скачан найденный поиском фейсбук:
   `pdf\kagafei-europe_milbeaut-factsheet_6_12.pdf` (652 664 Б, 2 стр.), текст — `pdf\txt\`.
   Координатор раньше смотрел только `/vendor/socionext/` и `/download-center/`.
4. **Fujitsu FIND (Wayback, `edevice.fujitsu.com`)**: скачаны **все 268 уникальных английских статей
   томов 19–24** (341 URL → 268 имён; все «коллизии» — один и тот же файл под двумя путями
   `/fj/MARCOM/find/` и `/jp/catalog/find/`, потерь нет). Сырьё: `%USERPROFILE%\AppData\Local\Temp\wh-find\en\`.
   Индекс по ключевым словам: `api\fujitsu_FIND_19-24_index.{md,json}`.
   Хиты: 24-1 (MB91680 M-4 — уже есть у проекта), **22-1 «MB9138x Millennia-3»**, **21-3 «MB91188/89
   Millennia-2Mobile»**, 20-2 (MB91301 ×9), 20-3 (DSC-процессор), 22-3 (MB86V00/01), статьи про FR-V
   (MB93093, MB93461, FR-V Media Solution), статья 24-1 с 24 упоминаниями LVDS. Разбор и отбор — следующий шаг.
5. **EDN**: с этой машины недостижим (timeout), получено через удалённую читалку; обе «статьы» —
   пресс-релизы; выжимка: [`pages\edn-milbeaut-articles-notes.md`](../pages/edn-milbeaut-articles-notes.md).
6. Инструменты: все 6 проверены исполнением и работают; добавлены `tools\cdx_batch.py`, `tools\wayback_batch.py`.

### Шаг 4 — Fujitsu FIND: отбор и аннотации готовы [П]
- Аннотации 17 отобранных статей (о чём / что даёт для линейки Milbeaut / класс A–G):
  **[`notes\fujitsu-FIND-19-24-annotations-RU.md`](fujitsu-FIND-19-24-annotations-RU.md)**. Файлы: `pdf\fujitsu-FIND-*.pdf` (17 шт., 5,3 МБ), тексты `pdf\txt\`.
- Статья 24-1 про MB91680 из Wayback **текстуально идентична** имеющейся (8 стр., 21 709 симв., совпадение 1.0) — не дублировалась.
- Новое для lineage: параллельная DSC-линейка **Millennia** (MB9118x → MB9138x, FR 66–96 МГц, REALOS/µITRON3.0),
  мобильная MB86V00/01 (ARM7TDMI), ядро **FR70** у Millennia-2Mobile против **FR80** у Milbeaut M-4;
  ОС Fujitsu: REALOS (µITRON), axLinux и «стандартный Linux» на FR450 (MMU).
- Проверено grep по всем 268 англ. текстам: **нет** MIPI / C-PHY / D-PHY / SLVS / T-Kernel / IPCU, номеров MB91683, MB91585/86, MB91696;
  регистровых карт Milbeaut/Millennia нет.
- Только-японские выпуски: скачано 182 из 192 (индекс [`api\fujitsu_FIND_jp_only_index.md`](../api/fujitsu_FIND_jp_only_index.md)); **Milbeaut там тоже нет**
  (зацепки — автомобильные чипы с FR80, FR60-микроконтроллер MB91302A-010 с μITRON в ПЗУ, японские оригиналы про MB86S01/MB86571).
- Томов FIND 25–30 в Wayback по этому пути нет (архив обрывается на 24-2/24-3, 2006–2007).
- **Нарушение моего же правила вежливости:** 10 отказавших URL японских выпусков были повторены перезапущенными
  работниками (до 8 обращений на URL вместо ≤2) — скрипт пропускал только уже скачанные файлы. Исправлено в
  `tools\wayback_batch.py` (теперь отказавшие URL пропускаются). Повторных обращений больше не было.
- Контрольные CDX: домен `kagafeieurope.com` в Wayback почти отсутствует (2 снимка, одна главная) → сайт брать только «вживую».

### Шаг 5 — ГЛАВНАЯ НАХОДКА: статья «Milbeaut ISP for Digital Cameras» найдена в открытом доступе [П]
- **Что это:** Fujitsu Scientific & Technical Journal (**FSTJ**), **Vol. 49, No. 1, pp. 10–16 (январь 2013)**,
  автор **Kentaro Endo** (Fujitsu Semiconductor). Это и есть запись ResearchGate 290606607 (сниппет совпадает дословно).
  Никакого DOI у неё нет, поэтому Crossref/OpenAlex/CORE её «не знают».
- **Где:** журнал FSTJ целиком лежит в кэше Wayback:
  `http://www.fujitsu.com/global/documents/about/resources/publications/fstj/archives/volNN-M/paperXX.pdf`
  (931 PDF, тома 33–56). Найдено через CDX-запрос по префиксу после наводки из библиографии диссертации Vasilyev.
- **Содержание:** статья посвящена **MB91696AM — Milbeaut 6-го поколения (M-6)**: 65 нм; **два ARM-процессора**
  как независимые ядра («главный CPU + подчинённый CPU»), 288 МГц; 216 Мпикс/с; серийная съёмка ~8 к/с (14 Мпикс);
  первый Milbeaut с H.264 Full HD 1080p30; DDR3/DDR2; USB 2.0; HDMI; FBGA-385 13×13 мм. В блок-диаграмме (Fig. 1):
  Sensor I/F (параллельный + дифференциальный последовательный), Pre-processing, Color processing, Demosaic,
  Resolution conversion, Image filtering, AE/AF/AWB, JPEG codec, H.264 codec, **D-LCD I/F, LCD I/F, HDMI I/F,
  Video (C-DAC), OSD control**, PWM, Audio codec, AD, I2C, UART, CSIO, DMAC, GPIO, PWC, RTC, Card (SD UHS-I SDR50).
- **Поправка к прежнему исследованию** (`mv10\socionext-docs\WEB-RESEARCH-RU.md` §7.2): там MB91696 назван
  «просто Fujitsu MCU-класса (Cortex-M4), а не камерный SoC». По первоисточнику **MB91696AM — это камерный SoC
  Milbeaut M-6** с двумя ARM-ядрами. Файл координатора не менялся — поправку нужно внести ему.
- Соседние статьи того же номера (тоже скачаны): «Milbeaut Image Signal Processing LSI Chip for Mobile Phones»
  (Komatsu, Kimura, Okawa, Miyashita, стр. 17–22), обзор «Fujitsu's New Direction for Image Processing LSIs»,
  «Imaging Application Platform Using MB86S62», «Low-Power Technology for Image-Processing LSIs» и др.
- Файлы: `pdf\fujitsu-FSTJ-vol49-1-2013-paper{00,01,02,03,08,09,15,16,17,18}.pdf` (+ `pdf\txt\`).

### Шаг 6 — FSTJ дочитан, прочие источники [П]
- Выжимка спецвыпуска: **[`notes\fujitsu-FSTJ-49-1-Milbeaut-RU.md`](fujitsu-FSTJ-49-1-Milbeaut-RU.md)** (M-6: два ARM «главный+подчинённый», OSD control, D-LCD/HDMI/PWM/AD/PWC;
  Milbeaut Mobile MBG046 с MIPI CSI-2 → YUV; платформа MB86S62: Cortex-A8 + Linux/Android BSP; низкопотребляющая методология Multi-Vdd/power gating).
- FSTJ: 931 PDF томов 33–56 в Wayback; единственный image-спецвыпуск — 49-1. Каталог тем: `api\fujitsu_FSTJ_special_issues_toc.txt`.
- Страница продукта Fujitsu (Wayback, 26.09.2011): «MB91696AM represents the sixth generation of the Milbeaut» —
  [`pages\fujitsu-milbeaut-product-page-2011-wayback.md`](../pages/fujitsu-milbeaut-product-page-2011-wayback.md). Даташитов там нет.
- **MICRO-2016** (Vasilyev и др.): сама статья за paywall (IEEE/ACM); открытая расширенная версия — **диссертация**
  `pdf\stanford-2019-vasilyev-phd-thesis-spatially-programmable-ISP.pdf` (Stanford, 2019, CC BY-NC 3.0, 132 стр.) — учебная (CGRA против SIMD для ISP), к Milbeaut отношения не имеет (упоминает его 1 раз как пример ASIC).
- **KAGA FEI Europe**: REST API открыт, но поиск для неавторизованных отключён (0 даже на существующее слово), список медиа неполный
  (509 из 863); на новом домене `eu.kagafei.com` от Socionext только логотипы. Скачаны: `pdf\kagafei-europe_milbeaut-factsheet_6_12.pdf`
  (Socionext Europe, дек. 2016: IP 9-го поколения, 300 Мпикс/с на 55 нм, MIPI 1,5 Гбит/с на полосу; без регистров) и
  `pdf\kagafei-europe_linecard-2026-10.pdf` (Socionext — поставщик групп «Imaging & Graphics Solutions» и «Custom SoC»).

### Шаг 7 — **возобновлён 3-й раз** (лимит использования модели). Статус [П]
- e-con Systems закрыт: «Socionext is the ISP partner of e-con Systems», на странице одна модель (See3CAM_CU27);
  пресс-релиз про RDK «CX3 + Socionext ISP» на живом сайте 404, в Wayback не архивирован (`api\wayback_available_econ_cx3_socionext_pr.json`). Страница: [`pages\econ-socionext-cameras.md`](../pages/econ-socionext-cameras.md).
- docs.amd.com: эндпоинт поиска Fluid Topics `/api/khub/spot-search` даёт 404, но **карта каталога
  `/api/khub/maps` открыта** — выгрузка 17 МБ сохранена: `api\amd_khub_maps.json` (разбор — следующий шаг).
- Infineon: даташет CX3 по прямой ссылке из задания **доступен без регистрации** (HEAD: HTTP 200, application/pdf, 431 287 Б) — скачивание следующим шагом.
