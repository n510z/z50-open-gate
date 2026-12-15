# Ландшафт внешних исследований: взлом прошивок Nikon/Sony (зеркало + указатель)

[English version](README.md)

> **[Поддержать проект](https://donatr.ee/zondst/)** · Разработка заняла почти два месяца. Ваша поддержка поможет продолжить исследования Nikon Z50, тестировать новые функции на камере и выпускать обновления.

Дата среза: **2026-12-03** (сканы GitHub), зеркало [`mv10/sources`](docs/sources-mirror-index.ru.md) — **247 позиций** (~240 git-клонов).

Этот репозиторий — **не код, а карта**: он индексирует мировую сцену взлома прошивок камер Nikon (и соседей по кремнию Sony/Sigma/Fujifilm/Pentax/GoPro), объясняет, кто что доказал, какие папки нашего локального зеркала исходников к чему относятся, как всё это перекачать заново, и какие находки легли в наши репозитории-результаты.

> ⚠️ **Безопасность.** Здесь описаны эксперименты на реальных камерах. Прошивка модифицированных образов и запись в RAM живой камеры могут **убить камеру** (прецеденты: убитая Z5 приживой записи таблицы видеорежимов; boot-loop от постоянного загрузчика у ArcaneLantern). Правила спасения — в [z50-sapp](https://github.com/n510z/z50-sapp). Никаких бинарей прошивок Nikon и ключей этот репозиторий не содержит и не будет.

## Что сообщают авторы проектов о своих камерах

| # | Факт | Кто доказал | Куда у нас |
|---|---|---|---|
| 1 | **Контейнер EXPEED 6 вскрыт**: XOR-маски T1/T2/T3 универсальны для Z5/Z6/Z7II/**Z50**/Z6II/Z8; голый модуль принимается по одному CRC16, дайджест контейнера обходится; версия сверяется по имени файла | [11ly322/nextz5-fw](https://github.com/11ly322/nextz5-fw) (Z5, лестница 1.50→1.52 на живой камере) | [z50-firmware-re](https://github.com/n510z/z50-firmware-re) |
| 2 | **SAPP спасает кирпич**: бутлоадер грузит неподписанный `SAPP*.BIN` с карты; на кирпиче «3 кнопки» надо жать **ДО установки батареи** | [WonderLantern/z5-sapp-rescue](https://github.com/WonderLantern/z5-sapp-rescue) (проверено на железе 02.12) | [z50-sapp](https://github.com/n510z/z50-sapp) |
| 3 | **Open gate = доказанный кроп сенсора**: на ZR метаданные .R3D показывают 3:2-конверт 6064×4040, 16:9 — обрезка 312 строк в таблицах | [Anasshlaibi/nikon-zr-opengate-lab](https://github.com/Anasshlaibi/nikon-zr-opengate-lab) | [z50-open-gate](../..) |
| 4 | **RAM-only open gate на Sony**: 3840×2560@25p базово, 5.7K@300Мбит I/P-only, PAL-only до 6528×4288, HEVC 2-инструкцией; применимость метода к Z50 требует отдельной проверки | [ArcaneLantern](https://github.com/ArcaneLantern) (18 репо, 8+ камер) | [z50-open-gate](../..) |
| 5 | **RAW-видео на EXPEED 6 существует**: Z7II пишет RAW12 (ZRV) + экспорт CinemaDNG; pixel shift 4/8/16/32 через сервис IBIS | [JKWTCN/z7ii-extensions](https://github.com/JKWTCN/z7ii-extensions) | идея для [z50-open-gate](../..) |
| 6 | **Живой peek стока без прошивки**: вендорский PTP-опкод 0x90D0 читает произвольную RAM (384 МиБ) по USB из живой камеры D7200 | [papepopa/d7200fw](https://github.com/papepopa/d7200fw) | кандидат в тулинг |
| 7 | **Независимая валидация нашего конвейера пересборки модулей**: data-only патч сетки **ровно Z50 C2.60** (адреса 0x106627C2–0x1066280E), размер модуля совпал с нашим `eg1630_026000.bi` байт-в-байт по размеру | [Origami-Forever/nikon-z50-3x3-grid](https://github.com/Origami-Forever/nikon-z50-3x3-grid) | [z50-firmware-re](https://github.com/n510z/z50-firmware-re) |
| 8 | **Эмуляторы пишут видео и моделируют MCU**: zr-qemu пишет 6K R3D/4K HEVC внутри QEMU; z63-qemu моделирует корпусной MCU STM32F4 + байонет; `abaeyens/qemu-expeed` — модель H.264-кодера на **нашем** адресе 0x24070000 | WonderLantern, abaeyens | [z50-qemu-emulator](https://github.com/n510z/z50-qemu-emulator), [z50-h264-codec](https://github.com/n510z/z50-h264-codec) |

Полная карта по темам — [docs/landscape-map.ru.md](docs/landscape-map.ru.md).

## Как оценивать источники

Метка camera-tested отражает заявление автора. Для подтверждения ищите модель, версию прошивки, условия, файлы и журналы. Проверяйте воспроизводимость и отрицательные результаты. Число звёзд не показывает достоверность опыта.

## Статус и легенда

Срез: 2026-12-03 (сканы GitHub; зеркало — 247 позиций). Факты с меткой `[CAM]` проверены на
реальной камере проекта; `[EXT-CAM]` — проверены авторами чужих проектов на железе (их слова);
`[STATIC]` выведено из байтов прошивки; `[CALC]` — расчёт или вывод; `[HYP]` — гипотеза,
на камере не проверялась; `[DOC]` — документальное подтверждение.

| Метка | Значение |
|---|---|
| `[CAM]` | подтверждено на физической камере (журналы, файлы, снимки) |
| `[QEMU]` | исполнено настоящим кодом прошивки в QEMU |
| `[UNI]` | исполнено в Unicorn / на хостовом стенде с заглушками сервисов |
| `[STATIC]` | выведено из байтов образа / дизасма / декомпиляции — без исполнения |
| `[HYP]` | гипотеза, не проверено |
| `[CALC]` | расчёт или вывод |
| `[DOC]` | документальное подтверждение (вендорские PDF и тексты) |
| `[EXT-CAM]` | проверено авторами чужого проекта на железе — их слова |
| `[NOTFOUND]` | не найдено в доступных источниках |
| `[TRM]` | документация ARM (TRM) |
| `[SDK]` | исходники или документация поставщика |

## Карта репозитория

| Путь | Что это |
|---|---|
| [docs/landscape-map.ru.md](docs/landscape-map.ru.md) | **Главная карта**: темы сцены (open gate, контейнер/XOR, QEMU, SAPP, RAW-видео, PTP/диагностика, Sony/Sigma-аналоги) → какие папки зеркала к чему → что ушло в наши репо |
| [docs/sources-mirror-index.ru.md](docs/sources-mirror-index.ru.md) | **Указатель зеркала**: все 247 позиций [`mv10/sources`](docs/sources-mirror-index.ru.md) — тема, почему интересно |
| [docs/local-mirror-map.ru.md](docs/local-mirror-map.ru.md) | Что лежит в `mv10` вокруг `sources/`: наши гайды, evidence, заметки о чужих проектах, документы Socionext/Milbeaut, T-Kernel |
| [docs/methodology.ru.md](docs/methodology.ru.md) | Методика сканов GitHub (API-лимиты, без gh CLI), как докачивать зеркало, фильтр SEO-фейков, дисциплина |
| [docs/itogi/](docs/itogi) | Итоговые документы серий исследований 2026-11-25 и 2026-12-03 (RU — копия-первоисточник, EN — перевод) |
| [docs/github-round-2026-12-03/](docs/github-round-2026-12-03) | Отчёты под-исследований A1/A2/A3 + скрипты докачки `download_*.sh` + топ-200 таблица |
| [docs/snapshot-2026-11/](docs/snapshot-2026-11) | Исторические снимки сканов 15.11 / 20.11 / топ-100 22.11 |
| [docs/guides/](docs/guides) | Наши выжимки-гайды (справочник разработчика, чип EXPEED 6, ARM926/BT, геймпад): RU — полные копии, EN — переводы/адаптации |
| [docs/external-notes/](docs/external-notes) | Наши заметки о чужих проектах (Pentax/Theta, zhaoo/m10v, T-Kernel API) + мелкие evidence-таблицы |
| [docs/socionext-docs/](docs/socionext-docs) | Документация Socionext/Milbeaut, которую мы держим: сводка публичных данных о регистрах M-10V, фактыheets, извлечения |
| [docs/re-toolbox/](docs/re-toolbox) | Мелкие наши RE-скрипты (SYSCONF, xrefs, сравнение прерываний) |
| [docs/research/](docs/research) | Архивные досье-исследования (патенты EXPEED/Milbeaut, автофокус/«нейросеть» Z30/Z50/Z6, Sony ZV-E10 и USB-блок DWC3): RU — копия-первоисточник, EN — полный перевод |
| [docs/archive/](docs/archive/README.ru.md) | архив исходных отчётов исследований: дословные русские оригиналы и полные английские переводы (адреса, журналы экспериментов, пробы) |
| [tools/](tools/README.ru.md) | Рабочие скрипты докачки зеркала (серия сканов GitHub 2026-12-03), сборщики таблиц поиска A3 и хост-стенд под-исследования expeed6 (2026-12-04) |

Индексом покрыты, но **не копируются**: сами ~240 клонов (read-only зеркало исходников), код приложений [`mv10/apps`](https://github.com/n510z/z50-firmware-re/tree/main/mv10-workspace/apps) (уходит в репо [z50-apps-menu](https://github.com/n510z/z50-apps-menu) и [z50-linux](https://github.com/n510z/z50-linux)), сырые JSON сканов.

## Как это читать «по задаче»

| Задача | Куда |
|---|---|
| «Что вообще происходит в мире open gate?» | [landscape-map](docs/landscape-map.ru.md) `1–2 |
| «Чем прошить/пересобрать модуль Z50?» | [landscape-map, §3](docs/landscape-map.ru.md#3-контейнер-прошивки-и-криптография) + [z50-firmware-re](https://github.com/n510z/z50-firmware-re) |
| «Камера не включается — что делать?» | [landscape-map, §4](docs/landscape-map.ru.md#4-sapp-путь-с-карты-и-спасение-кирпича) + [z50-sapp](https://github.com/n510z/z50-sapp) |
| «Хочу эмулировать камеру» | [landscape-map, §5](docs/landscape-map.ru.md#5-qemu-эмуляторы) + [z50-qemu-emulator](https://github.com/n510z/z50-qemu-emulator) |
| «Найти репо X в зеркале» | [sources-mirror-index](docs/sources-mirror-index.ru.md) |
| «Как проверить, что репо не фейк» | [methodology, §3](docs/methodology.ru.md#3-фильтр-seo-фейков-и-шума-обязательное-правило-доверия) |
| «Докачать новые репо» | [methodology, §2](docs/methodology.ru.md#2-как-докачивать-зеркало) + `docs/github-round-2026-12-03/download_*.sh` |

## Благодарности

Сцена, из которой мы учились: **WonderLantern** (Z30/Z5/Z7-моды, SAPP-спасение, QEMU-семейство), **ArcaneLantern** (open gate на Sony, методология патчей), **11ly322** (контейнер EXPEED 6), **Origami-Forever** (первый публичный патч ровно Z50), **XinmiaoZhao** (NikonFirmwarePatch, Z8), **abaeyens** (qemu-expeed, модель кодера), **ma1co** (OpenMemories/PMCA — фундамент Sony-сцены), **DavidBuchanan314** (BIONZ XR RE), **gueipul** (open gate на Milbeaut-камере Sigma fp L), **fujihack** (RTOS-хуки), **RdWing**, **PIPA12344/Fenestra**, **YCX81**, **LuoStickmin**, **simeonpilgrim** и многие остальные — см. [sources-mirror-index](docs/sources-mirror-index.ru.md).

## Связанные репозитории

- [z50-open-gate](../..) — open gate и пределы видеотракта
- [z50-linux](https://github.com/n510z/z50-linux) — Linux на камере
- [z50-qemu-emulator](https://github.com/n510z/z50-qemu-emulator) — QEMU-эмулятор Z50
- [z50-sapp](https://github.com/n510z/z50-sapp) — карточная загрузка и спасение кирпича
- [z50-firmware-re](https://github.com/n510z/z50-firmware-re) — разбор и пересборка контейнера прошивки
- [z50-ghidra](https://github.com/n510z/z50-firmware-re/tree/main/z50-ghidra/) — Ghidra-инфраструктура: зависимости, как всё искалось
- [z50-apps-menu](https://github.com/n510z/z50-apps-menu) — приложения с карты памяти
- [z50-h264-codec](https://github.com/n510z/z50-h264-codec) — модель H.264-кодера
- [z50-cpu-perf](https://github.com/n510z/z50-cpu-perf) — процессор, память, частоты
- [z50-firmware-reconstruction](https://github.com/n510z/z50-firmware-reconstruction) — реконструкция модуля EG на читаемом C по проверенным контрактам, карта символов с классами доказательности, образ EG-RECON с самотестами
- nikon-research-landscape — этот репозиторий (указатель сцены)

## Лицензия и права

Репозиторий публикуется под свободной лицензией **GNU GPL v3.0 или новее**
(`GPL-3.0-or-later`); текст лицензии — файл [LICENSE](LICENSE) в корне репозитория.
Лицензия покрывает собственные материалы: документы, руководства, таблицы и
сценарии, написанные в этом репозитории. У файлов репозитория нет заголовков
лицензий — на них распространяется лицензия репозитория.

Упомянутые сторонние проекты и документы сохраняют свои лицензии (примеры:
AGPL-3.0 — `RdWing/z63patch`; CC BY-NC-SA — порт Fenestra от YCX81; PolyForm NC —
`FReLIT-CMOS`; пометка «Confidential» — заголовки iAnywhere Blue SDK; права на
PDF Socionext/Leopard Imaging — у вендоров). Репозиторий хранит только ссылки,
текстовые выжимки и суммы SHA-256, не копии файлов.

При повторном использовании материалов необходимо указывать этот репозиторий,
а также оригинальные репозитории и проекты, перечисленные в разделе «Благодарности».

## Первоисточники

workspace: Z:\proshivka (зеркало исходников: [Указатель исходников (`sources`)](docs/sources-mirror-index.ru.md),
247 позиций, срез 2026-12-03).
