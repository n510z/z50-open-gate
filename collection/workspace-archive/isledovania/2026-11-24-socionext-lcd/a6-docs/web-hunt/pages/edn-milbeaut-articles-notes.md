# EDN: статьи Socionext о Milbeaut — выжимка фактов

Дата сбора: 2026-11-24. Источник: колонка автора Socionext на EDN (WordPress, ID автора 7522).

## Важная оговорка о способе получения

С этой машины сайт `www.edn.com` **недостижим напрямую**: и curl, и Python вылетают по таймауту
(`api\fetch-log.jsonl`: 4 попытки, `TimeoutError: The read operation timed out`; пустые следы —
`pages\edn_wp_posts_author7522.HTTP0.bin`, `pages\edn_wp_posts_search_milbeaut.HTTP0.bin`).
Поэтому текст получен через удалённые читалки (WebFetch), которые возвращают **пересказ с короткими
цитатами**, а не сырой HTML. Это не постраничная копия: при необходимости процитировать дословно —
страницы нужно открыть в браузере. WP REST API сайта (`/wp-json/wp/v2/posts?author=7522`) существует,
но отсюда также не отвечает.

## Список статей автора на стр. 1 (10 записей, все — декабрь 2016)

| Дата | Заголовок | URL |
|---|---|---|
| 30.12.2016 | Center Console Display LSI | https://www.edn.com/center-console-display-lsi/ |
| 29.12.2016 | H.264 Full HD Multi Channel Codec (SC2M15) | https://www.edn.com/h-264-full-hd-multi-channel-codec/ |
| 28.12.2016 | Socionext Introduces 8K HEVC Real-Time Encoder Solution | https://www.edn.com/socionext-introduces-8k-hevc-real-time-encoder-solution/ |
| **23.12.2016** | **Image Signal Processor Milbeaut** | https://www.edn.com/image-signal-processor-milbeaut/ |
| 22.12.2016 | Smart Inter-Connect Architecture | https://www.edn.com/smart-inter-connect-architecture/ |
| 21.12.2016 | Socionext Releases «MB86M30» Multi-Format Codec IC | https://www.edn.com/socionext-releases-mb86m30-multi-format-codec-ic/ |
| 16.12.2016 | First-Ever Taiwan Networking Broadcasting Conference | https://www.edn.com/first-ever-taiwan-networking-broadcasting-conference/ |
| 16.12.2016 | DTV Front-end LSI for Smartphone/ Mobile (MN88553) | https://www.edn.com/dtv-front-end-lsi-for-smartphone-mobile/ |
| **15.12.2016** | **Socionext Milbeaut Imaging for Cameras & Robotics** | https://www.edn.com/socionext-milbeaut-imaging-for-cameras-robotics/ |
| 14.12.2016 | Leica Camera AG and Socionext EU Continues Partnership Ventures | https://www.edn.com/leica-camera-ag-and-socionext-eu-continues-partnership-ventures/ |

Всего у автора 13 страниц (постранично: `https://www.edn.com/author/socionext/page/N/`). Остальные 12 страниц не просматривались.

## 1. «Image Signal Processor Milbeaut» (23.12.2016)

Тип: маркетинговая заметка, **не техническая статья**. Суть:

- Milbeaut — 15-летняя история (с 2000 г.), применяется в зеркальных камерах, смартфонах, камерах наблюдения.
- Три «решения»: (а) для камер наблюдения — детектирование сцены, удаление дымки, обнаружение
  вмешательства/дрожания камеры/движения/вторжения/пересечения линии, видео-HDR в маломощном ASSP;
  (б) обзор 360° — коррекция дисторсии, кадрирование, зум со сверхразрешением, панорамы;
  (в) «полное решение 4K» от камеры до NVR с распознаванием лиц/объектов.
- Перечисленные функции ISP: **EIS, Video HDR, детектирование/распознавание лиц, автоопределение
  плотности дымки и её удаление, шумоподавление, оптимизация высокой чувствительности, 3DNR**.

## 2. «Socionext Milbeaut Imaging for Cameras & Robotics» (15.12.2016)

Тип: перепечатка пресс-релиза (два абзаца). Факты:

- Решение = **Milbeaut MB86S27** (компактный процессор изображений) + **алгоритмы FotoNation**.
- Позиционируется как полностью настраиваемое **EIS-решение (аппаратное + программное)**.
- Заявлено: обработка HD- и «4K-ready»-видео при **60 к/с** без искажений; снижение веса и энергопотребления камеры.
- Цели: зеркалки, компактные камеры, смартфоны, промышленное видеооборудование; дроны, экшн-камеры, носимые устройства.
- НЕ указано (проверено отсутствует на странице): ядра CPU, техпроцесс, кодеки, интерфейсы, power, корпус, сроки, цены.
- Ссылок на сайт Socionext в теле нет.

## Оценка для Z50

Класс **F (lineage)**: 1/5. Единственная новая крупица — MB86S27 (M-8M) продавался в связке с EIS-алгоритмами
FotoNation при 60 к/с. Для нашей задачи (дисплей/OSD, USB3, клоки M10V) статей EDN не дают ничего.
Класс A — 0, C — 0, E — 0, G — 0. Остальные 11+ страниц автора (пресс-релизы о кодеках/дисплеях) не разбирались:
по заголовкам это другие продукты (SC2M15, MB86M30, GDC на ARM926 — любопытно, но не Milbeaut).

Побочное наблюдение: заметка «Center Console Display LSI» (30.12.2016) описывает графические
дисплей-контроллеры (GDC) Socionext «на ядре ARM926» — у Z50 тоже есть сопроцессор ARM926; но это
автомобильные GDC-чипы (SC17xx / «Sapphire»), а не блок Milbeaut. Не читалась.
