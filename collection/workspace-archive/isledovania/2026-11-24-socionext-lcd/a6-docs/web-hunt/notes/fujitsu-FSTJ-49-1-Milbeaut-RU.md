# FSTJ Vol. 49 No. 1 (январь 2013) — спецвыпуск «Image Processing LSIs»: выжимка

Дата: 2026-11-24. Источник: кэш Wayback Machine,
`http://www.fujitsu.com/global/documents/about/resources/publications/fstj/archives/vol49-1/paperXX.pdf`
(живой сайт fujitsu.com с этой машины отвечает 429). Журнал: FUJITSU Scientific & Technical Journal.
Файлы: `pdf\fujitsu-FSTJ-vol49-1-2013-paper{00,01,02,03,08,09,15,16,17,18}.pdf`, тексты в `pdf\txt\`.
Полный архив FSTJ в Wayback: 931 PDF, тома 33–56 (`api\cdx_wwwfujitsu_fstj_archives.json`); темы спецвыпусков:
`api\fujitsu_FSTJ_special_issues_toc.txt`. **Единственный спецвыпуск про.image-LSI — этот**; после выделения
LSI-бизнеса в Socionext (2014) журнал Milbeaut больше не освещает. В архиве отсутствуют paper07, 10, 11, 14, 19 номера.

## 1. paper02 — Kentaro Endo, «Milbeaut ISP for Digital Cameras», стр. 10–16 — ГЛАВНАЯ

Это та самая статья, что на ResearchGate значится как публикация 290606607 (сниппет совпадает дословно).
DOI у неё нет, поэтому Crossref / OpenAlex / CORE её не индексируют. **IEEE 7783755 — другая статья** (см. отчёт).

**О чём:** **MB91696AM — Milbeaut 6-го поколения (M-6)**. Прочитана полностью.

| Параметр | Значение (из статьи) |
|---|---|
| Техпроцесс | 65 нм КМОП |
| CPU | **два процессора ARM** как независимые ядра; базовая прошивка трактует их как «главный CPU» (управление системой, управление ОС, управление подчинённым CPU) и «подчинённый CPU» (часть задач управления либо выделенный CPU приложений обработки изображений). Тип ядра ARM в статье не назван |
| Тактирование CPU (макс.) | 288 МГц |
| Скорость обработки (макс.) | 216 Мпикс/с (ввод Bayer); ~100 Мпикс/с с быстродействующим сенсором |
| Серийная съёмка | ~8 к/с при 14 Мпикс (в ~5 раз быстрее предшественников) |
| Видео | первый Milbeaut с **H.264 Full HD 1920×1080 30 к/с** (кодек на алгоритме Fujitsu Laboratories) |
| Память | SDRAM-контроллер DDR3/DDR2 (с DDR3 полоса ~2,5× выше предшественников) |
| Интерфейсы | Sensor I/F (параллельный + «дифференциальный последовательный» для новых сенсоров), USB 2.0, HDMI, карта SD (UHS-I, режим SDR50) |
| Корпус | FBGA-385, 13×13 мм |

**Блок-диаграмма (Fig. 1) — перечень блоков** (важно: это ближайший публичный предок блок-схемы M10V):
- блок обработки изображений: Sensor I/F → Pre-processing → Color processing (Demosaic, Color-space conversion) →
  Resolution conversion → Image filtering; AE/AF/AWB; Line output;
- блок кодеков: JPEG codec, H.264 codec;
- блок внешнего вывода: **D-LCD I/F, LCD I/F, HDMI I/F, HDMI Tx, C-DAC, Video**;
- блок периферийных макросов: **OSD control**, **PWM**, Audio codec, **AD**, I2C, UART, CSIO, DMAC, GPIO, **PWC**, RTC;
- карточный блок, SDRAM, PC/USB, Power I/F (Battery), микрофон/динамик.

**Что даёт для Z50 (мои выводы, не из статьи):**
1. Схема «главный CPU + подчинённый CPU + IPC» существует в Milbeaut с M-6. У Z50 (2× Cortex-A7 + ARM926 + IPCU)
   та же топология — теперь это документированная семейная черта, а не догадка.
2. Набор периферии (OSD control, LCD I/F, HDMI, PWM, АЦП, UDC/USB, I2C, CSIO, DMAC, GPIO, PWC, RTC) — устойчивый
   «каркас» Milbeaut; его стоит искать в прошивке Z50 по именам драйверов/писателей регистров.
3. Аппаратный конвейер ISP разбит на независимые ступени без обращения к SDRAM между ними (pipeline processing) —
   объясняет, почему в M10V «open gate»/LUT правятся параметрами, а не кодом.
4. Регистров нет ни одного: уровень детализации — блок-диаграмма без адресов.

**Поправка к прежнему исследованию:** в `Z:\proshivka\mv10\socionext-docs\WEB-RESEARCH-RU.md` §7.2 MB91696
назван «просто Fujitsu MCU-класса (Cortex-M4), а не камерный SoC». По первоисточнику **MB91696AM — камерный SoC
Milbeaut M-6**. Данные реверса Pentax K30 (Cortex-M4) этому не противоречат: ядро может быть Cortex-M4, но чип — ISP.
Файл владельца не менялся.

## 2. paper03 — S. Komatsu, M. Kimura, A. Okawa, H. Miyashita, «Milbeaut Image Signal Processing LSI Chip for Mobile Phones», стр. 17–22
- Milbeaut Mobile на рынке с 2003 г.; 3-е поколение (2008) добавило CAF, детектирование лиц, электронную компенсацию дрожания;
  4-е — суперразрешение, коррекцию шейдинга, local WDR; 5-е — video CAF, кейстоун, панораму, 3D; **6-е — MBG046**
  (2011–2012): Full HD, нулевой лаг затвора, низкое потребление, сверхскоростная серийная съёмка.
- Блок-диаграмма MBG046: **MIPI CSI I/F** на входе, Pre-processing → Color processing → Image filtering →
  AE/AF/AWB → Demosaic → CSC → Resolution conversion; **YUV I/F** на выходе к процессору приложений;
  JPEG codec; SDRAM (MIPI I/F, YUV I/F); периферия: PWM, I2C, **UDC (USB device controller)**, CPU (ARM-модуль),
  EXT INT, DMAC, GPIO, SIO/SPI, I2C I/F мотора. Прямая передача данных в выходной блок в обход SDRAM (низкая задержка).
- Для Z50: модель «ISP-сопроцессор на шине хоста»; словарь блоков. Регистров нет.

## 3. paper08 — A. Suga et al., «Imaging Application Platform Using MB86S62 Application Processor», стр. 49–58
- MB86S62: 45 нм low-power; **ARM Cortex-A8, 1 ГГц** (L1 32 КБ, L2 256 КБ); два входа камер (основной — до 8 Мпикс
  через MIPI CSI или 8-бит параллельный; дополнительный — 3 Мпикс параллельно); видео-кодек; GPU dual-core
  (30 Мполигон/с, 400 Мпикс/с); дисплей: три экрана, XGA, **24-бит RGB-интерфейс и MIPI-дисплей (DSI)**.
- Платформа: **Linux и Android BSP** + мультимедийный фреймворк (HAL для ISP, дисплея, аудио); Linux BSP:
  generic kernel / platform-specific (V4), драйверы (power-supply control, standard driver, display driver, ISP HAL).
- Для Z50: **ближайший публичный предок схемы «ARM + ISP + кодек + дисплей» с Linux-BSP**, т.е. та архитектура,
  из которой выросли SC2000/M10V и тот Linux 6.1, что уже работает у проекта. Класс A — 0 (адресов нет), B/C — 3.

## 4. paper18 — Yoshimi Asada, «Low-Power Technology for Image-Processing LSIs», стр. 117–123
- Методология Fujitsu для image-LSI: **Multi-Vdd** (быстрые блоки — высокое напряжение, медленные — низкое, между
  доменами — level shifter); цепи, **постоянно находящиеся под питанием** (приём внешних прерываний, управление тактами),
  не содержат SRAM и питаются почти вдвое меньшим напряжением с длинноканальными транзисторами; Multi-Vth;
  **power gating** с двумя типами ключей, включаемых с интервалом (борьба с inrush current); clock gating;
  **power control software**. Тренды: утечка выросла ×31 от 180 к 40 нм.
- Для Z50: понятийный аппарат для доменов питания/всегда-включённых доменов — именно там живут регистры типа
  «CLKSTOP / EXSTOP / CHIPTOP» и управление подчинённым ядром. Класс A — 1, C — 2.

## 5. paper01 — T. Miyake, Y. Otobe, «Fujitsu's New Direction for Image Processing LSIs», стр. 3–9
- Стратегия «visual application platform»: приложение → middleware → драйверы → **ОС (Android/Linux)** → BSP;
  процессор = ARM + Camera engine + 2D/3D engine + Video engine + **Display engine** + Audio + Security + Network.
  Milbeaut с 2000 г.; ядро технологии — «pixel generation engines» (демозаика + преобразование разрешения);
  среда разработки включает библиотеку AE/AWB, детектирование лиц, стабилизацию, WDR.
- Для Z50: структурная схема, из которой происходит M10V/SC2000 («камера-движок» как IP-блок рядом с ARM). Класс C/F — 2.

## 6. Прочие сохранённые статьи номера (полистаны по заголовкам/ключам, детально не читались)
- paper00 — предисловие к спецвыпуску (стр. 1–2).
- paper09 — K. Morioka, «H.264/AVC Video Codec Technology for High-Image-Quality and Low-Power Applications» (стр. 59–63; упоминает Milbeaut 1 раз).
- paper15 — I. Tokuda, S. Moride, «Embedded Software: Inspirium» (стр. 97–103) — встраиваемое ПО/промежуточный слой Fujitsu для image-LSI.
- paper16 — H. Kotegawa, N. Hasumi, «Hardware—Software Codesign for Graphic LSIs» (стр. 104–109).
- paper17 — A. Tsuchiya, «LSI Design Flow Development for Advanced Technology» (стр. 110–116; 40/28 нм, 30–100 млн вентилей).
- Не копировались (чужие продукты): GDC для автопрограмм (paper04), чип STB MB86H06 (paper05), H.264-транскодер (paper06),
  инструменты CGI Studio и Inspirium HMI-Studio (paper12, paper13), chip-pkg-PCB co-design (paper20).

## Честные ограничения
- paper09, 15, 16, 17 сохранены «чтобы были», но внимательно не читались — возможные упоминания Milbeaut там не выжимались.
- Не найдено: даташитов, карт регистров, описаний OSD/LCD-контроллеров Milbeaut, T-Kernel, IPCU, клоков M10V.
- Ссылка из статьи на страницу продукта: `http://www.fujitsu.com/global/services/microelectronics/product/assp/milbeaut/` — см. отчёт (проверка в Wayback).
