# z50-open-gate · каталог документов (16.12.2026)

[English](DOCS-INDEX.md)

Документы Open Gate после 07.12.2026. Ранние документы репозитория — в [docs/](docs). Как снимать — [GUIDE.ru.md](GUIDE.ru.md).

Всего документов: **43**. Заголовки приведены так, как они написаны в файлах (документы на русском).

## Разделы

- [Итоги и передачи работы](#state) (7)
- [Результаты на камере (S228–S238)](#cam) (5)
- [4176×2784 и UHD 40p](#4176) (2)
- [Пределы ширины и M10V](#limits) (3)
- [OG30 (3216×2160 30p) из меню](#og30) (2)
- [Другие камеры и внешние источники](#other) (5)
- [Эмулятор и разгон](#emu) (3)
- [Инструменты](#tools) (16)

<a id="state"></a>
## Итоги и передачи работы

полное состояние, планы, передачи следующему исполнителю

| Документ | Заголовок |
|---|---|
| [01-OPEN-GATE-100PCT-4K-5K-PLAN-RU.md](docs/dec2026/01-OPEN-GATE-100PCT-4K-5K-PLAN-RU.md) | Улучшенный Open Gate на Nikon Z50 (EXPEED 6): 100 % матрицы, 4K 30p и честный разбор 5K |
| [06-FULL-STATE-AND-HANDOFF-RU.md](docs/dec2026/06-FULL-STATE-AND-HANDOFF-RU.md) | Nikon Z50 C2.60 — Полный Handoff и Состояние Проекта (Open Gate + Multibit Real-LUT + QEMU Эмулятор) |
| [08-HANDOFF-S172-S173-RU.md](docs/dec2026/08-HANDOFF-S172-S173-RU.md) | Передача работы: Nikon Z50 — Open Gate, Real-LUT, Picture Control и эмулятор (состояние после S173) |
| [15-Z50-HANDOFF-4176-40P-RU.md](docs/dec2026/15-Z50-HANDOFF-4176-40P-RU.md) | Nikon Z50. Передача работы по 4176×2784 и UHD 40p после S225 |
| [22-Z50-HANDOFF-S230-4096-RU.md](docs/dec2026/22-Z50-HANDOFF-S230-4096-RU.md) | Nikon Z50 C2.60 WT. Передача работы после DSC_0052 |
| [29-Z50-HANDOFF-XD-XE-RU.md](docs/dec2026/29-Z50-HANDOFF-XD-XE-RU.md) | Z50: сводка для следующего агента (XD → XE, 15.12.2026) |
| [UPDATE-2026-12-16.ru.md](UPDATE-2026-12-16.ru.md) | z50-open-gate · что добавлено 16.12.2026 (github2) |

<a id="cam"></a>
## Результаты на камере (S228–S238)

3984/4096/4224, очередь IIP, 4096×2304 25p на WV

| Документ | Заголовок |
|---|---|
| [18-Z50-S228-OPEN-GATE-RU.md](docs/dec2026/18-Z50-S228-OPEN-GATE-RU.md) | S228. Open Gate на Z50 WI 148: ширина кадра, FRECT и путь к 4096×2736 |
| [19-Z50-S229-OPEN-GATE-RU.md](docs/dec2026/19-Z50-S229-OPEN-GATE-RU.md) | S229. Nikon Z50 C2.60 WI 148. Проверка Open Gate 4224×2816 при 25 кадрах/с |
| [23-Z50-S231-OPEN-GATE-BACKLOG-RU.md](docs/dec2026/23-Z50-S231-OPEN-GATE-BACKLOG-RU.md) | S231. Open Gate 4096×2560: откуда очередь после 4 секунд |
| [26-Z50-S232-OPEN-GATE-CAMERA-RU.md](docs/dec2026/26-Z50-S232-OPEN-GATE-CAMERA-RU.md) | S232. Open Gate: камера недоступна, E1/E2 не выполнены. Расчёт нагрузки |
| [30-Z50-S238-WV-4096-RU.md](docs/dec2026/30-Z50-S238-WV-4096-RU.md) | Z50 S238: 4096×2304 25p на отладочной WV (15.12.2026) |

<a id="4176"></a>
## 4176×2784 и UHD 40p

пересмотр, аудит штатной прошивки, прогнозы

| Документ | Заголовок |
|---|---|
| [16-Z50-RETHINK-4176-40P-S226-RU.md](docs/dec2026/16-Z50-RETHINK-4176-40P-S226-RU.md) | Nikon Z50 (S226). Независимый пересмотр 4176×2784 Open Gate, 4K40 и расхождения +28 в S214 |
| [17-Z50-AUDIT-STOCK-4176-40P-S227-RU.md](docs/dec2026/17-Z50-AUDIT-STOCK-4176-40P-S227-RU.md) | Nikon Z50. Передача проекта S227 с аппаратными результатами S228–S229 |

<a id="limits"></a>
## Пределы ширины и M10V

FRECT, граница 256 макроблоков, две ширины в IDR

| Документ | Заголовок |
|---|---|
| [19c-S229-M10V-RU.md](docs/dec2026/19c-S229-M10V-RU.md) | S229c. Откуда Z50 берёт 32 столбца FRECT и какие пределы есть у M10V |
| [19d-S229-ROW256-M10V-RU.md](docs/dec2026/19d-S229-ROW256-M10V-RU.md) | S229. Две ширины в одном IDR и проверка 4096×2688 |
| [19e-S229-ROW256-SONY-RU.md](docs/dec2026/19e-S229-ROW256-SONY-RU.md) | S229e. Где проходит граница 256 макроблоков |

<a id="og30"></a>
## OG30 (3216×2160 30p) из меню

кольцо буферов, XD/XE, история и результат XF

| Документ | Заголовок |
|---|---|
| [28-Z50-XD-OG30-RING-RU.md](docs/dec2026/28-Z50-XD-OG30-RING-RU.md) | Z50 XD: почему OG 3216×2160 30p пишет «Запись отменена» |
| [32-Z50-OG30-HISTORY-RU.md](docs/dec2026/32-Z50-OG30-HISTORY-RU.md) | Z 50 · История OG30 и результат XF · 16 декабря 2026 |

<a id="other"></a>
## Другие камеры и внешние источники

Sony ZV-E10/ZV-E1, Sigma fp, Z8/Z6III, ArcaneLantern, GitHub

| Документ | Заголовок |
|---|---|
| [04-GITHUB-SONY-NIKON-AND-M10V-DIGEST-RU.md](docs/dec2026/04-GITHUB-SONY-NIKON-AND-M10V-DIGEST-RU.md) | Справочник находок: ArcaneLantern (Sony), GitHub Nikon (стр. 1–21+), Milbeaut M10V SDK и TRON Extra |
| [07-EXTERNAL-REPOS-RU.md](docs/dec2026/07-EXTERNAL-REPOS-RU.md) | 07. Внешние репозитории: что из присланных ссылок применимо к Z50 (2026-12-11) |
| [12-SONY-ZVE10-RU.md](docs/dec2026/12-SONY-ZVE10-RU.md) | Sony ZV-E10 и Nikon Z50. Сопоставление для S212 |
| [19a-S229-SONY-RU.md](docs/dec2026/19a-S229-SONY-RU.md) | S229a. Sony ZV-E10, ZV-E1 и две физические записи Nikon Z50 |
| [19b-S229-SIGMA-RU.md](docs/dec2026/19b-S229-SIGMA-RU.md) | S229. Что дают Sigma fp, Nikon Z8 и Z6III, Ricoh GR IV для Open Gate на Z50 |

<a id="emu"></a>
## Эмулятор и разгон

апгрейды эмулятора, инженерный журнал S168–S169, аудит разгона

| Документ | Заголовок |
|---|---|
| [03-EMULATOR-UPGRADES-AND-GUIDE-RU.md](docs/dec2026/03-EMULATOR-UPGRADES-AND-GUIDE-RU.md) | Эмулятор Nikon Z50 ([`Z:\proshivka\emulator`](https://github.com/n510z/z50-qemu-emulator/tree/main/workspace-2026-12-16)): внедрённые улучшения, верификация и инструкция |
| [05-EMULATOR-DEEP-KNOWLEDGE-LOG-RU.md](docs/dec2026/05-EMULATOR-DEEP-KNOWLEDGE-LOG-RU.md) | Глубокий инженерный журнал эмулятора Nikon Z50 (S168–S169): что доказано, что опровергнуто, как всё устроено |
| [13-Z50-OVERCLOCK-GAPS-REPORT-RU.md](docs/dec2026/13-Z50-OVERCLOCK-GAPS-REPORT-RU.md) | Nikon Z50 (C2.60 / EXPEED 6): максимально полный аудит упущенного по разгону и ускорению видео/CPU |

<a id="tools"></a>
## Инструменты

живые USB-инструменты, раунды, сценарии S172–S174

| Документ | Заголовок |
|---|---|
| [README.ru.md](tools/live/README.ru.md) | live/ — живые инструменты USB-канала (open gate, PDAF, scout-скрипты) |
| [README.ru.md](tools/round2/README.ru.md) | round2/ — серия исследований 2026-12-03/04 (b1…b7) |
| [README.ru.md](tools/sessions/README.ru.md) | sessions/ — сборщики экспериментальных EG-модулей серии S (октябрь–ноябрь 2026) |
| [README.ru.md](tools/z50_usb/README.ru.md) | z50_usb/ — USB-хелперы живых инструментов Z50 |
| [s172-section.md](tools/s172-tools/s172-section.md) | S172 (2026-12-10): ROM-разбор ch10, opt-in Z50_EXMCU_LV_VR_POLL=1 и НАСТОЯЩАЯ причина lv_lock=1 |
| [s172b-section.md](tools/s172-tools/s172b-section.md) | S172b (2026-12-11): кто должен снять lv_lock — цепочка событий LV → APP |
| [s172c-section.md](tools/s172-tools/s172c-section.md) | S172c (2026-12-11): почему LV_STARTED (0x04100009) не доходит до APP — цепочка до сервиса 0x20 |
| [s172d-section.md](tools/s172-tools/s172d-section.md) | S172d (2026-12-11): исправление S172c и настоящая причина таймаутов 0xc2559070 |
| [s172e-section.md](tools/s172-tools/s172e-section.md) | S172e (2026-12-11): почему LV-сервис не двигает подсостояние [0xc23879b1]. Справка по исходникам Milbeaut |
| [s172f-section.md](tools/s172-tools/s172f-section.md) | S172f (2026-12-11): линии GPIO 0x58/0x59/0x5a — это контакты кнопки спуска, а не блокировка LV. Поправка к S172e |
| [s172g-section.md](tools/s172-tools/s172g-section.md) | S172g (2026-12-11): ISP IRQ 94 и StartLV. Состояние 2 модуля захвата штатное, нужен живой снимок камеры |
| [s172h-section.md](tools/s172-tools/s172h-section.md) | S172h (2026-12-11): первый живой снимок lv-state с камеры (S70R, видео-режим, LV идёт) |
| [s172i-section.md](tools/s172-tools/s172i-section.md) | S172i (2026-12-11): попытка перевести эмулятор в видео-режим LV |
| [s172j-section.md](tools/s172-tools/s172j-section.md) | S172j (2026-12-11): сравнение с fpSup (SIGMA fp, XZ01) — карта IRQ и реестры колбэков |
| [s173-section.md](tools/s173-tools/s173-section.md) | S173 — покадровые ISP-прерывания (Z50_PPC_FRAME_MODEL) и замер камеры (2026-12-12) |
| [s174_sdes-RU.md](tools/s174-tools/s174_sdes-RU.md) | S174. Регистр SDES 0x20065504 и выбор режима |
