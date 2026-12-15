# A3: GitHub «nikon» (updated) — промежуточный статус, 2026-12-03

## Готово
- Топ-200 получен GitHub REST API (`search/repositories?q=nikon&sort=updated&order=desc&per_page=100`, страницы 1–2;
  эквивалент поисковых страниц 1–20). total_count = **1998** (20.11 было 1898, 15.11 — меньше).
- Сырой JSON: `raw/page1.json`, `raw/page2.json`.
- Полная таблица: [`data-top200-ru.md`](data-top200-ru.md) (200 позиций: owner/name, язык, ★, pushed, описание; метки ✱NEW / [S]=есть в sources).
- Дифф-выписка: `new-and-updated.txt`.

## Дифф со сканом 22.11 (list.txt = старый топ-100)
- **141 НОВОЕ** из текущего топ-200 (не было в list.txt от 22.11).
- **57 обновившихся** (pushed_at изменился; у части наш список не ловил дату, т.к. файл покрывал только топ-100).
- Оговорка: list.txt — топ-100, поэтому «новизна» считается против топ-100 22.11; позиции 101–200 сравниваются
  ещё и со сводками 15.11/20.11 и с папками [`mv10/sources`](../../../../nikon-research-landscape/docs/sources-mirror-index.ru.md).

## Главное в дельте (первичный триаж по описаниям)
- **WonderLantern/z30-sapp** — «bare-metal SAPP.BIN для Z30, LCD bring-up из NOR BootLoader» — ровно наш SAPP-путь.
- **WonderLantern/z5-sapp-rescue** — ремонт убитой MAIN-прошивки Z5 через карточный SAPP бутлоадера.
- **Anasshlaibi/nikon-zr-opengate-lab** — open gate лаборатория Nikon ZR (новая Z-кино линейка).
- **Origami-Forever/nikon-z50-3x3-grid** — data-only патч сетки 3×3 для Z50 C 2.60 (НАША камера/версия).
- **11ly322/nextz5-fw** — Z5 (EXPEED 6): формат контейнера, KDF, тулинг (преемник z5-fw-research).
- **tylermcm/nikon-z7-extensions** (★12) и **WonderLantern/wonder-lantern-z7** — расширения Z7 C 3.80 (EXPEED 6!).
- **iampaulc/open-camera-firmware** (★34) — RE-тулкит для 126 моделей Panasonic/Leica/Fuji/Nikon + ~20 per-model репо.
- **papepopa/d7200fw** — D7200 C1.04: HQ 64 Мбит/с, клипы >4 ГиБ, longer clips.
- **Narrowcat/FReLIT-CMOS** — RAM-прошивка региональной 14-бит экспозиции на D5100 (non-destructive).
- **South-Bridge/z8-single-point-subject-detection** — Z8 C3.11 патч: subject detection в Single-point AF.
- **Ackermancxy/z8-negative-auto** — инверсия негатива + 3D LUT менеджмент в Fenestra Z8.
- **cskx097986/nikon-d5300-firmware-patch** — выбор NEF-сжатия + обход встроенных RAW-коррекций (ISP bypass).
- **WonderLantern/z63-qemu** (★22, Go) — новый эмулятор Z6III.
- Обновлённые существующие: wonder-lantern-z30 (★342, +65), XinmiaoZhao/NikonFirmwarePatch (★637, +134),
  JKWTCN/z7ii-extensions (★22, +13), abaeyens/qemu-expeed (двойной EXPEED 6 Z6II), Findefor/Z6ModKit (пуш 12-03),
  LuoStickmin/D850-QEMU (12-03), sedirk/nikon-z-astro-firmware (Modified22), WonderLantern/wonder-lantern-z5 (★46).

## Далее — ЗАВЕРШЕНО 2026-12-03
- README разобраны у 25 репо (сохранены в `raw/readmes/`, включая отозванные z30-sapp/z5-sapp-rescue — только доки).
- **ФИНАЛЬНЫЙ ОТЧЁТ: [`REPORT-RU.md`](REPORT-RU.md)** — методика, компактная таблица топ-200, детальный разбор новых находок,
  ответы на спец-вопросы (а)-(г), выводы «что напридумывали нового», список на скачивание (15 обязательных +
  2 опциональных + pull-лист ~31 репо), артефакты и лицензионные границы.
- Полная таблица: [`data-top200-ru.md`](data-top200-ru.md). Дифф-выписка: `new-and-updated.txt`. Воспроизводимость: `scripts/`.

## Краткие выводы (см. REPORT-RU.md §4)
1. Контейнер EXPEED 6 вскрыт: голый модуль EG1650??.BIN принимается по одному CRC16, дайджест обходится
   (железо-проверено на Z5); XOR-маски T1/T2/T3 универсальны Z5/Z6/Z7II/Z50/Z6II/Z8.
2. SAPP-путь стал инструментом спасения кирпича (Z5, 02.12.2026): регламент «3 кнопки ДО батареи» обязателен
   для нашей SAPP-инструкции.
3. Open gate на ZR доказан как «кроп сенсора»: конверт 6064×4040 (3:2), 16:9 = −312 строк — модель для
   поиска таблицы строк в EG1630 Z50.
4. Карточные модули стали экосистемами (Z5/Z7/Z7II/Z8-Fenestra/Zfc); на Z7II появилось RAW-видео RAW12 (ZRV).
5. Новые эмуляторы: z63-qemu (Z6III, MCU STM32F4, до GUI) и zr-qemu (реальная запись R3D/HEVC в эмуляторе).
6. Низкоуровневые каналы: PTP 0x90D0 RAM-peek 384 МиБ (D7200), USB RAM-инъекция сенсорной шины (D5100),
   отладочная консоль `pc` и EnableTest.txt (COOLPIX) — аналоги стоит искать на Z50.
