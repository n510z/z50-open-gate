# Охота за документами (дополнение к задаче 1): итоги и выводы

Дата: 2026-11-24. Папка: [`Z:\proshivka\isledovania\2026-11-24-socionext-lcd\a6-docs\web-hunt\`](./).
Сводная версия также в [`Z:\proshivka\mv10\docs\47-SOCIONEXT-ECOSYSTEM-DOCS-OPENGATE-EMU-RU.md`](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/docs/47-SOCIONEXT-ECOSYSTEM-DOCS-OPENGATE-EMU-RU.md) §4.
[`DOC-HUNT-REPORT-RU.md`](DOC-HUNT-REPORT-RU.md) рядом — черновик-разведка агента (только достижимость хостов); этот файл — итог.

## Вывод

**Новых даташитов или регистровых документов по Milbeaut / M10V, которых у нас не было, список сайтов не дал.**
Регистровая спецификация SC2000A/M10V в открытой сети не индексируется (поиск: 0 попаданий по
CLKSTOP / JDSDISP / SC2006A). Список сайтов принёс: два официальных документа по SC2000 (пресс-релиз M10V и
бриф), одну открытую статью разработчиков Milbeaut (2016, японский) и три методических презентации по ISP.
Два сайта из списка технического материала по Socionext не содержат вовсе (KAGA FEI Europe, manuals.plus).

## Что сохранено (`pdf\`, тексты в `pdf\txt\`)

| Файл | Размер | Что это | Польза для Z50 |
|---|---|---|---|
| `socionext-pr2017055-m10v.pdf` | 454 КБ | Пресс-релиз Socionext о SC2000 (M10V), 05.01.2017 | спецификация семейства: 4× Cortex-A7 660 МГц, SLVS-EC / MIPI D-PHY / C-PHY / subLVDS, PCIe Gen2 ×2, USB2.0 H/D, USB3.0 Device, HEVC+H.264, 1,2 Гпикс/с |
| `socionext-SC2000-product-brief.pdf` | 2,5 МБ | Product brief SC2000 | то же, официальный бриф |
| `itej-70-1-53-imaging-technology-capture-processing-2016.pdf` | 1,27 МБ | Iga, Sei, Kajiki, Tsutsumi (Socionext Milbeaut BU), ITEJ 70(1), 2016. Открытый доступ (J-Stage) | алгоритмы Milbeaut (rolling shutter, HDR, LTM, шумоподавление) — по-японски, без регистров; ссылка: doi 10.3169/itej.70.53 |
| `ossna2020-ISP-presentation.pdf` | 1,34 МБ | Helen Koike (Collabora): «Image Signal Processor (ISP) Drivers & How to merge one upstream» | методика: media framework, V4L2, rkisp1, libcamera — как оформлять драйвер ISP/дисплея в Linux |
| `stanford-cs231m-lecture-11-camera-isp.pdf` | 15,7 МБ | Kari Pulli (Light): «Camera Processing Pipeline», cs231m лекция 11 | учебное: оптика и этапы ISP |
| `nxp-ftf2016-AUT-N1807-camera-processing-for-ADAS.pdf` | 4,6 МБ | NXP FTF 2016 AUT-N1807: ISP S32V234 | чужой SoC; общий материал «назначение → архитектура → программирование ISP» |

## Статус по URL из списка

| URL | Итог |
|---|---|
| kagafei.com | HTTPS-соединение не устанавливается |
| kagafeieurope.com | редирект на `eu.kagafei.com`; на `/vendor/socionext/` — «No products found», в `/download-center/` только AGF-15S / AMF-07S |
| docs.amd.com search m10v | JS-оболочка; по m10v материала быть не должно; Xilinx TRM/MIPI/DRM — общий справочник (не качали) |
| researchgate.net/publication/290606607 | 403 (антибот); в Crossref записи нет; OpenAlex знает только статьи Fujitsu-2012 и ITEJ-2016 |
| ieeexplore.ieee.org/document/7783755 | пустой ответ (доступ не получен) |
| ovt.com | не изучался (сенсор Z50 — не OmniVision) |
| Infineon CX3 datasheet / продукт / FX3 SDK | не качали: мост USB3↔MIPI-CSI-2 для периферии, к SoC Z50 не относится; FX3 SDK за регистрацией |
| infineon.com/search#q=Socionext, community.infineon.com | не доведено (фрагмент `#q=` на сервер не передаётся; нужен эндпоинт) |
| e-consystems.com | хост доступен; поиск по Milbeaut/EdgeTuring не выполнен |
| global.fujitsu, fujitsu.com, Wayback `fujitsu.com*` | напрямую 429; CDX-запрос не выполнен (очередь) |
| manuals.plus deep-search Milbeaut | 403 |
| community.nxp.com AUT-N1807 PDF | **скачан** (прямая ссылка: `…/ftf2016/94/1/AUT-N1807 Camera Processing for ADAS Application.pdf`) |
| community.nxp.com (корень) | 403 на curl |
| Stanford lecture-11 | **скачан** |
| static.sched.com OSS NA ISP | **скачан** |
| edn.com/author/socionext | листинг получен (13 страниц): «Image Signal Processor Milbeaut» (23.12.2016), «Socionext Milbeaut Imaging for Cameras & Robotics» (15.12.2016), «Center Console Display LSI», MB86M30 и др.; статьи по curl — таймаут |

## Методы

- Сработали: прямое `curl` PDF с `User-Agent` браузера (6 из 7 ссылок), `pdftotext` (есть в PATH), Crossref и
  OpenAlex API без ключа, WebFetch для HTML-страниц.
- Не сработали: WebFetch на PDF (`Unsupported content type`) и на файлы > 10 МБ; curl на ResearchGate, IEEE,
  manuals.plus, NXP Community (корень), EDN; Semantic Scholar (429); kagafei.com.
- Инструменты агента `tools\*.py` (`whcommon.py`, `fetch.py`, `cdx_query.py`, `sitemap_grep.py`, `wp_inventory.py`,
  `pdf2txt.py`) написаны, но **ни разу не запускались** — не проверены.

## Очередь даташитов (Wayback CDX по socionextus.com, `..\lists\cdx-socionextus-pdf.txt`, 202 файла; не скачаны)

`Socionext_Milbeaut_Final_12-01-15_web.pdf`, `socionext_flyer_M6M2_v1.2.pdf`, `socionext_flyer_M7M_v1.2_-eng-2.pdf`,
`360_OmniView_AppNote.pdf`, `Socionext_360_Omniview.pdf`, `MB86M24_M25_M26_datasheet.pdf` (+ Product Specifications,
Low-delay Encoding Specifications), `FS_SC2M50_AD04-00117-1E-1.pdf`, `SC2002-M11S-Factsheet_2020-.pdf`,
`MB86M30_factsheet-07_2020.pdf`, `LSI-Line-up_AD04-00082-2E-2020-1-1.pdf`, `Socionext_PlatformSoC_Catalog.pdf`,
`AD04-00085/00086/00087-1E`, `AD04-00078-2E`, `AD04-00129-4E-2020`; пресс-релизы GP1 `sn_pr20171002_01e`,
MB86S27 `sn_pr20151022_01e`, `pr2017069`, `sn_pr20180320/20180928/20190717_01e`.
Логин/NDA-стены не обходились.
