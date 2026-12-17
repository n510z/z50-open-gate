# Исследования прошивки Nikon Z50 — коллекция репозиториев

[English version](README.md)

**[Смотреть на YouTube — Nikon Z50 в работе — Open Gate, LUT, приложения и Linux](https://youtu.be/uACvmyoeXV8)**

> **[Поддержать проект](https://donatr.ee/zondst/)** · Разработка заняла почти два месяца. Ваша поддержка поможет продолжить исследования Nikon Z50, тестировать новые функции на камере и выпускать обновления.

**С чего начать** · [Open Gate](../GUIDE.ru.md) · [LUT и приложения](https://github.com/n510z/z50-sd-mods/blob/main/GUIDE.ru.md) · [Linux с SD-карты](https://github.com/n510z/z50-linux/blob/main/GUIDE.ru.md)

## Прошивка YA · один репозиторий

**[Собрать YA на ПК из собственного пакета Nikon C2.60](https://github.com/n510z/z50-sd-mods/blob/main/YA.ru.md)**

Для самостоятельной сборки нужен один репозиторий — `z50-sd-mods`. Нужны Windows, Python 3.12 и официальный пакет Nikon Z 50 C2.60. Поместите `Z_50_0260.bin` рядом с [BUILD-YA.cmd](https://github.com/n510z/z50-sd-mods/blob/main/BUILD-YA.cmd) и запустите его двойным щелчком. [Пошаговая инструкция](https://github.com/n510z/z50-sd-mods/blob/main/YA.ru.md).

В `out-YA/YA-card.zip` входят `EG1630YA.BIN`, 98 файлов MODS и пустая папка LOGS. Распакуйте содержимое ZIP в корень подготовленной карты. На карте должен остаться один `EG1630*.BIN`. Команда `latest` закреплена за XZ.

**Экспериментальная сборка.** YA повторяет применение LUT при раннем входе в Picture Control. [Испытания в Unicorn](https://github.com/n510z/z50-sd-mods/blob/main/experiments/ya-isp/README.ru.md).

> **Автор проекта проверил YA на реальной Nikon Z50.** Прошивка остаётся экспериментальной. При обновлении возможен сбой, после которого камера перестанет загружаться. Если это произошло, сначала прочитайте [руководство по восстановлению Z50 через SAPP](https://github.com/n510z/z50-sapp/blob/main/docs/rescue-guide.ru.md). Восстановление не гарантировано.

**[Linux с рабочим столом, 11 файлов](https://github.com/n510z/z50-linux/releases/tag/retro3-33b2)**

## Как собрать SAPP, Linux и прошивку

Команды с путями [`z50-linux/`](https://github.com/n510z/z50-linux) и [`z50-sd-mods/`](https://github.com/n510z/z50-sd-mods) запускаются из корня `github2`. Для YA откройте саму папку `z50-sd-mods`. Каждая сборка использует свой каталог вывода.

| Задача | Команда или инструкция | Что проверено |
|---|---|---|
| Собственное приложение SAPP | [Пример на ARM, сборка и проверка на ПК](https://github.com/n510z/z50-sapp/blob/main/README.ru.md) | Учебный образ 28 байт. В Unicorn регистр R0 получает 42. Оставьте пример на ПК. Для запуска через меню XZ см. [приложения NKA](https://github.com/n510z/z50-apps-menu/blob/main/docs/apps-platform.ru.md). |
| Подготовить Linux 33B.2 + RETRO3 для чистой карты | [Linux 33B.2 + RETRO3](https://github.com/n510z/z50-linux/releases/tag/retro3-33b2) | 11 файлов с рабочим столом и медиаслоем. В старом ZIP с пометкой FULL только 9 файлов. |
| Пересобрать RETRO3 на готовой базе 33B.2 | [Инструкция из чистого клона](https://github.com/n510z/z50-linux/blob/main/README.ru.md) | Меню, FCEUmm и PicoDrive. Проверяются 11 файлов. |
| Прошивка YA и все файлы MODS | [Сборка из одного репозитория](https://github.com/n510z/z50-sd-mods/blob/main/YA.ru.md) | `BUILD-YA.cmd` → `out-YA/YA-card.zip`. [UNI] Ранний вход в Picture Control |
| Собрать XZ с меню, LUT и Open Gate | Команды ниже или [подробная инструкция](https://github.com/n510z/z50-sd-mods/blob/main/FIRMWARE-BUILD.ru.md) | Образ из патчей и комплект карты. [Сверка сборок из исходников](https://github.com/n510z/z50-sd-mods/blob/main/tools/z50fw/REBUILD-REPORT.md). |

[Что проверено и как повторить измерения](EVIDENCE.ru.md) · [Проверка чисел и журналов](tools/check_evidence.py)

## XZ · опыты и сборка

**XZ · 16 декабря 2026**. Два режима записи Open Gate и 17 общих LUT. [CAM] Предыдущие серии JPEG и MOV на XZ. [UNI] Итоговые таблицы ZC3 и CAL VIDEO V5.

[Комплект XZ](releases/firmware/EG1630XZ/README.ru.md) · [Запись и PLAY](https://github.com/n510z/z50-sd-mods/blob/main/docs/33-Z50-PLAY-OG.ru.md) · [Замеры JPEG и MOV](https://github.com/n510z/z50-sd-mods/blob/main/docs/34-Z50-COLOR.ru.md) · [Меню и тесты CAL](https://github.com/n510z/z50-sd-mods/blob/main/docs/35-Z50-XZ.ru.md)

Из корня github2, Python 3.12, штатная C2.60 по указанному пути. Выберите отдельную папку вывода.

```powershell
py -3.12 -B z50-sd-mods\tools\z50fw\z50fw.py latest --package ..\z50-work\Z_50_0260.bin -o C:\tmp\Z50-XZ
py -3.12 -B z50-sd-mods\tools\z50fw\check_xz.py C:\tmp\Z50-XZ\XZ-card.zip
```

Реверс-инжиниринг, порт Linux, эмуляция и исследование open gate для **Nikon Z50** (EXPEED 6 = Socionext Milbeaut M-10V, два ядра Cortex-A7, штатная прошивка C 2.60 на базе T-Kernel). В коллекции 12 направлений и 10 репозиториев. Индексы Ghidra находятся в z50-firmware-re, а обзор и каталог внешних исследований — в z50-open-gate.

> ⚠️ **Безопасность.** Прошивка изменённых модулей и запись в память работающей камеры могут привести камеру в нерабочее состояние. Некоторые операции уже убивали камеры: живая запись в таблицу видеорежимов убила Z5 (чужой проект), запись в регистры питания повесила нашу Z50. Перед любым экспериментом читайте [z50-qemu-emulator/SAFETY.ru.md](https://github.com/n510z/z50-qemu-emulator/blob/main/SAFETY.ru.md) и репозиторий [z50-sapp](https://github.com/n510z/z50-sapp/blob/main/README.ru.md).


## Обновление github2 · 16.12.2026

В коллекции собраны материалы до 16 декабря. [Сводка и открытые вопросы](GAPS-AUDIT.ru.md) · [Хронология](TIMELINE.ru.md) · [Готовые комплекты](releases/README.ru.md) · [Снимки состояния](project-state-2026-12-16) · [Архив](workspace-archive).

`[CAM]` В тесте WV по USB [декодированы 663 кадра](../docs/dec2026/30-Z50-S238-WV-4096-RU.md) 4096×2304 25p до защитной остановки на 26,52 с. Для DSC_0059 [948 кадров за 37,92 с](../docs/dec2026/32-Z50-OG30-HISTORY-RU.md) посчитаны по индексу MOV без полного декодирования. В меню XZ вариантов 4096 нет.

`[CAM]` [SNES со звуком](https://github.com/n510z/z50-linux/blob/main/research-2026-12/linux3/docs/31-HANDOFF-Z50-LINUX-AUDIO-CPU-RU.md) работал на v32 с временным процессом pcm33 в ОЗУ. Первый запуск штатного для v32 звука прервался с `status=4`. На карте 33B.2 + RETRO3 есть NES, SNES и Sega. Тест RETRO3 в QEMU с приёмником PCM не проверяет динамик камеры.

## Репозитории

| Репозиторий | Тема | Содержимое и статус |
|---|---|---|
| [z50-open-gate](../README.ru.md) | **Open Gate и видео-LUT** | Стенд LUTLAB, ранние модули K1/K1b и эксперименты по USB. В [меню XZ](https://github.com/n510z/z50-sd-mods/blob/main/docs/35-Z50-XZ.ru.md) есть 3840×2560 25p и 3216×2160 30p. [История записи и PLAY](https://github.com/n510z/z50-sd-mods/blob/main/docs/33-Z50-PLAY-OG.ru.md). |
| [z50-sd-mods](https://github.com/n510z/z50-sd-mods/blob/main/README.ru.md) | Дополнения SD и LUT | **[YA](https://github.com/n510z/z50-sd-mods/blob/main/YA.ru.md)** · повтор при ожидании ISP. **XZ · 16 декабря 2026**. Два режима записи Open Gate и 17 общих LUT. [CAM] Предыдущие серии JPEG и MOV на XZ. [UNI] Итоговые таблицы ZC3 и CAL VIDEO V5. |
| [z50-linux](https://github.com/n510z/z50-linux/blob/main/README.ru.md) | **Порт Linux** | Загрузка с SD, LCD, USB-консоль, Wi-Fi, кнопки, аппаратное видео, звук WM8962. [Замеры и логи](https://github.com/n510z/z50-linux/blob/main/docs/dec2026/4K-PLAYBACK.ru.md) · [33B.2 + RETRO3, рабочий стол и 11 файлов](https://github.com/n510z/z50-linux/releases/tag/retro3-33b2) |
| [z50-qemu-emulator](https://github.com/n510z/z50-qemu-emulator/blob/main/README.ru.md) | **Эмулятор камеры** | В ноябрьской модели S167 были ограничения меню и записи. В декабрьской ветке доступны MENU, Live View и запись MOV в QEMU. [S239](https://github.com/n510z/z50-qemu-emulator/blob/main/workspace-2026-12-16/reports/s239-evidence/wv-og30-long/verified.json) содержит 372 кадра 3216×2160 на виртуальной карте. Это проверка модели. |
| [z50-sapp](https://github.com/n510z/z50-sapp/blob/main/README.ru.md) | **Спасение из «кирпича»** | Загрузка SAPP с карты проверена на исправной Z50. Восстановление нерабочей Z50 по этой инструкции не проверено. В README есть учебная сборка SAPP для ПК. |
| [z50-firmware-re](https://github.com/n510z/z50-firmware-re/blob/main/README.ru.md) | **Реверс прошивки** | Формат контейнера EXPEED 6, XOR-маски T1/T2/T3, приём модуля по CRC16, конвейер пересборки, USB-отладка (FEE0–FEE7), ОС T-Kernel; таблицы-доказательства и журналы живых сессий. На камере проверены: приём «голого» модуля, служебный PTP-канал, запуск NKA; новая упаковка Zf/Z5II/Z50II/Z6III/ZR не расшифрована. **С 07.12:** рабочая папка mv10 — USB-пульт `z50_remote.py`, `livecore.py`, fwpatch, 50 документов (`mv10-workspace/`) |
| [z50-firmware-reconstruction](https://github.com/n510z/z50-firmware-reconstruction/blob/main/README.ru.md) | **Реконструкция модуля EG** | Реконструкция контрактов EG на C. Образы EG-RECON и EG-RECON-V2 проходили стендовые проверки QEMU и Unicorn. Побайтового совпадения со штатным EG и проверки на камере нет. |
| [z50-ghidra](https://github.com/n510z/z50-firmware-re/blob/main/z50-ghidra/README.ru.md) | **Ghidra** | В [индексе EG](https://github.com/n510z/z50-firmware-re/blob/main/z50-ghidra/index/README.ru.md) 51 615 уникальных адресов. В [серверном прогоне](https://github.com/n510z/z50-firmware-re/blob/main/z50-ghidra/docs/server-run.ru.md) из 47 052 функций успешно декомпилированы 47 007. Это разные выборки. |
| [z50-apps-menu](https://github.com/n510z/z50-apps-menu/blob/main/README.ru.md) | **Меню и приложения** | Строки меню и запуск NKA с SD проверены на камере. [Галерея](https://github.com/n510z/z50-apps-menu/blob/main/docs/gallery.ru.md) содержит 54 иллюстрации. WO-A1 проверяли на стенде. |
| [z50-h264-codec](https://github.com/n510z/z50-h264-codec/blob/main/README.ru.md) | **Кодек H.264** | Протокол аппаратного энкодера и декодера `0x24070000`: регистры, прерывания, выход NV12M, путь на дисплей, QEMU-модель энкодера. Протоколы сняты из статики и подтверждены замерами на живой камере (реальная запись 4K30). 2,1 кадр/с — результат раннего аппаратного теста 6–7 декабря. После настройки тактов время от подачи до готовности кадра в двух сериях по 8 кадров соответствует 42,1 кадр/с без вывода. [Замеры и логи](https://github.com/n510z/z50-linux/blob/main/docs/dec2026/4K-PLAYBACK.ru.md) |
| [z50-cpu-perf](https://github.com/n510z/z50-cpu-perf/blob/main/README.ru.md) | **Процессор и производительность** | Cortex-A7, проверки FPU/NEON, тактирование, SD и ускорение интерфейса. [Измерения плеера](https://github.com/n510z/z50-linux/blob/main/docs/dec2026/4K-PLAYBACK.ru.md) учитывают чтение с карты. |
| [nikon-research-landscape](nikon-research-landscape/README.ru.md) | **Обзор внешних проектов** | Карта сцены взлома прошивок Nikon и Sony, указатель зеркала источников — 247 позиций (срез 2026-12-03), методика сканов и фильтр SEO-фейков |

Корневые файлы: [TIMELINE.ru.md](TIMELINE.ru.md) — общая хронология проекта по всем темам; [PUBLISHING.ru.md](PUBLISHING.ru.md) — как опубликовать коллекцию на GitHub.

## Как читать статусы

Метки в сводках обозначают условия проверки.

| Метка | Значение |
|---|---|
| `[CAM]` | проверено на физической камере (журнал, файлы, фото) |
| `[QEMU]` | запуск в QEMU с моделями устройств, включая тесты Linux и кода прошивки |
| `[UNI]` | исполнено в Unicorn или на хост-стенде с подставными сервисами |
| `[STATIC]` | выведено из байтов образа, дизассемблера или декомпилята — не исполнялось |
| `[HYP]` | гипотеза, не проверено |
| `[PLANNED]` | запланировано, не сделано |

Результат в эмуляторе не является результатом на камере. Модули прошивки K1/K1b, образ WO-A1 и исследовательские образы EG-RECON/EG-RECON-V2 исполнены только на стендах (QEMU/Unicorn) и никогда не прошивались на камеру.

## Главные результаты

- Open Gate 3840×2560 3:2 @ 23,976/25p на стоковой Z50 — живыми правками ОЗУ по USB.
- Ядро Linux грузится на камере с карты: LCD, USB-консоль, Wi-Fi, геймпад, кнопки.
- На камере под Linux плеер z50play4k вывел 117 кадров 4K за 5,488 с (21,3 кадр/с) в короткой пробе и 404 за 22,795 с (17,7 кадр/с) за полный проход того же MOV. [Замеры и логи](https://github.com/n510z/z50-linux/blob/main/docs/dec2026/4K-PLAYBACK.ru.md)
- Рабочий стол X на камере и исследованные пути ускорения: пять причин медленной работы, карта ускорителей SoC (GEVG, дисплей-контроллер, декодер), 28 рычагов загрузки.
- Исследование движка меню стоковой прошивки и запуск приложений (`*.NKA`) с SD-карты.
- Конвейер разбора и пересборки контейнера EXPEED 6; декомпиляция прошивки в Ghidra с индексом функций.
- Читаемая реконструкция модуля EG на C по проверенным контрактам; образы EG-RECON собираются из исходников и проходят самотесты в QEMU (на камеру не прошивались).

## Соглашения

- Для основных инструкций есть пары `name.ru.md` и `name.md`. Часть исходных журналов и архивных отчётов доступна на одном языке.
- Для сборки нужен собственный пакет Nikon C2.60. В `releases/firmware` лежат модифицированные образы с кодом Nikon.
- Внешние проекты, на которые мы опирались, указаны в каждом репозитории и в [nikon-research-landscape](nikon-research-landscape/README.ru.md).
- Условия использования см. в LICENSE или COPYING нужного проекта. Отдельно проверяйте условия сторонних компонентов и образов.

## Первоисточники

workspace: `Z:\proshivka\` (исследовательское рабочее пространство, октябрь–декабрь 2026).

## Инструкции

С чего начать и где какая инструкция — **[DOCS-MAP.ru.md](DOCS-MAP.ru.md)**: установка прошивки и LUT, сборка прошивки
(`z50fw.py`), Open Gate, Linux, эмулятор; каталоги документов каждого репозитория по темам (русский и английский).

Продолжение работы (новые сборки, куда класть исследования, проверки) — [AGENT-HANDOFF.ru.md](AGENT-HANDOFF.ru.md).
