# Хронология проекта Nikon Z50: с 2026-10-30 по 2026-12-16

[English version](TIMELINE.md)

## XZ · опыты и сборка

[Запись и PLAY](https://github.com/n510z/z50-sd-mods/blob/main/docs/33-Z50-PLAY-OG.ru.md) · [Замеры JPEG и MOV](https://github.com/n510z/z50-sd-mods/blob/main/docs/34-Z50-COLOR.ru.md) · [Меню и тесты CAL](https://github.com/n510z/z50-sd-mods/blob/main/docs/35-Z50-XZ.ru.md)

| Версия | Результат |
|---|---|
| XM | [CAM] DSC_0071 · USB · 65,065 с · 1950 кадров |
| XM Play 4 | [CAM] Пять просмотров DSC_0068, чистый I и повреждённые P |
| XN | [CAM] Плеер продолжил читать оригинал вместо копии |
| XP | [UNI] Отдельное приложение PLAYDBG для XM/XN, без BIN |
| XQ | [CAM] OG30 записал 1080p в 0075 и 0076 |
| XR | [CAM] OG30 через меню, DSC_0078, 171 кадр |
| XS | [UNI] Уменьшение задержки, индикация, просмотр оригинала |
| XT | [CAM] При просмотре обрезались 672 столбца |
| XU | [UNI] Окно просмотра 3840×2160 со всей шириной |
| XV | [UNI] Две фазы, защита от раннего REC. Шесть новых стилей SDR |
| XW | [UNI] Опыты с 4096 TAG и 16×9 |
| XX | [CAM] Структура MODS, близкое кадрирование 0105/0106 |
| XY | [UNI] Выбор окна по дескриптору, в MOD01 оставлены два режима |
| XZ | [CAM] Серии JPEG и MOV. [UNI] Общие таблицы ZC3 и CAL VIDEO V5 |

Единая хронология всех тем коллекции: эмулятор и пропатченные сборки прошивки, open gate и видео-LUT,
порт Linux, USB/Bluetooth/Wi-Fi, меню и приложения, кодек H.264, процессор, Ghidra и читаемая
реконструкция модуля EG. Даты — из журналов сессий и итоговых документов; если источник даты не
проставил, это указано прямо. Пропуски в нумерации сборок — это пропуски в первоисточниках, а не
потерянные строки: S1–S4 не датированы, серии S113–S125 и S132–S153 в журналах отсутствуют.

Теги доказательности (те же, что во всех репозиториях): `[CAM]` — проверено на физической камере;
`[QEMU]` — исполнено настоящим кодом прошивки в QEMU; `[UNI]` — Unicorn или хост-стенд; `[STATIC]` —
выведено из байтов образа или дизассемблера; `[HYP]` — гипотеза; `[PLANNED]` — запланировано, не сделано.
Результат в эмуляторе не является результатом на камере. Модули K1/K1b, вариант WO-A1 и образы
EG-RECON никогда не прошивались.

## Октябрь 2026

| Дата | Что делалось | Результат | Тема | Статус | Документ |
|---|---|---|---|---|---|
| до 30.10 | Сборки S1–S4 (эпоха до первого датированного журнала) | в журналах не датированы — пробел | эмулятор | `[STATIC]` | [history](https://github.com/n510z/z50-qemu-emulator/blob/main/docs/history.ru.md) |
| 30.10 | S5–S13: меню качества и длинная запись | первые сборки, доказанные на камере (аппаратная проверка S11/S13) | прошивка | `[CAM]` | [history](https://github.com/n510z/z50-qemu-emulator/blob/main/docs/history.ru.md) |
| 31.10 | S14–S19: первые попытки open gate | S16 отклонена (регрессия photo-LV); открытый режим ещё не достигнут | open gate | `[CAM]` | [history](https://github.com/n510z/z50-qemu-emulator/blob/main/docs/history.ru.md) |
| 31.10 | S20–S32: журнальные сборки на камере | S23 — ошибка захвата, «не выпускать»; S21-diag виснет; правила безопасности пополнены | прошивка | `[CAM]` | [SAFETY](https://github.com/n510z/z50-qemu-emulator/blob/main/SAFETY.ru.md) |
| 31.10 | S33–S48-diag: цепочка сенсора и окно сенсора | карта регистров сенсора, окно вывода; база для высоты кадра | open gate | `[CAM]` | [history](https://github.com/n510z/z50-qemu-emulator/blob/main/docs/history.ru.md) |
| 31.10 | Комплекты эмулятора v2/v4/v5/v6, модель SDES | v2 отклонён, v4 не принят, v5 перенесён (114 тестов, 0 пропусков), SDES — opt-in | эмулятор | `[QEMU]` | [history](https://github.com/n510z/z50-qemu-emulator/blob/main/docs/history.ru.md) |

## Ноябрь 2026

| Дата | Что делалось | Результат | Тема | Статус | Документ |
|---|---|---|---|---|---|
| 01.11 | S49–S61: окно, фильтры, муксер | достигнута полная высота кадра | open gate | `[CAM]` | [history](https://github.com/n510z/z50-qemu-emulator/blob/main/docs/history.ru.md) |
| 01.11 | EG-атлас + прогоны Ghidra (быстрый/полный), сервер | 47 052 функции в прогоне, успешно декомпилированы 47 007; mmio_flow; совпадения с Z30/Z6/Z7 | Ghidra | `[STATIC]` | [how-it-was-found](https://github.com/n510z/z50-firmware-re/blob/main/z50-ghidra/docs/how-it-was-found.ru.md) |
| 01.11 | Комплекты v7/v8/v9 | v7 отклонён (не собирается); v8 — 133 теста, расхождения задокументированы; v9 разослан | эмулятор | `[QEMU]` | [history](https://github.com/n510z/z50-qemu-emulator/blob/main/docs/history.ru.md) |
| 01–02.11 | S62–S68: попытки горизонтальной ширины | ширина не поддалась (предел выяснялся до декабря) | open gate | `[CAM]` | [history](https://github.com/n510z/z50-qemu-emulator/blob/main/docs/history.ru.md) |
| 02.11 | S69–S77: USB-отладчик, отказ IMP; исполнение TZ v10 | USB-отладка вместо перепрошивки; 89+ сборок восстановлены; QEMU 10.2.4; инцидент с бэкапом → git | USB/эмулятор | `[QEMU]` | [history](https://github.com/n510z/z50-qemu-emulator/blob/main/docs/history.ru.md) |
| 03.11 | S78–S86: выделение отказа 0x2000; перенос v11 | причина отказа локализована; v11 — 261 тест; черновик S79 отклонён | open gate | `[QEMU]` | [history](https://github.com/n510z/z50-qemu-emulator/blob/main/docs/history.ru.md) |
| 04.11 | S87–S97: первопричины и первый настоящий файл 3:2 | первый валидный ролик 3:2 с камеры; статус open gate зафиксирован | open gate | `[CAM]` | [history](https://github.com/n510z/z50-qemu-emulator/blob/main/docs/history.ru.md) |
| 04–05.11 | S98–S108: остаточная рябь, экран, живые размеры | сборка S108 — рабочая база (позже: 24-минутная приёмка, 0 ошибок PTP) | open gate | `[CAM]` | [open-gate-recipe](../docs/open-gate-recipe.ru.md) |
| 05–07.11 | S109–S112: модели входного блока T9/T10, IRQ блока 0x2016, закон периода | P7 (fps 4K не задаётся настройкой сенсора) закрыт; набор тестов 584; P0-приёмка S108 на камере | эмулятор | `[QEMU]`+`[UNI]`+`[CAM]` | [history](https://github.com/n510z/z50-qemu-emulator/blob/main/docs/history.ru.md) |
| 06.11 | Старт проекта реконструкции модуля EG: «доказательство работоспособности исходников» и разбор пробелов | читаемое C-дерево по проверенным контрактам запущено; побайтовая пересборка стока признана невозможной | реконструкция | `[STATIC]` | [proof-of-working](https://github.com/n510z/z50-firmware-reconstruction/blob/main/docs/proof-of-working.ru.md) |
| 06–12.11 | Серия реконструкции модуля EG: спецификации камерных сборок и сценарии сессий, карта таблиц ресайзера, атлас задач/IRQ, карта svc T-Kernel, справочник T-Kernel 2.0, раскладка кнопок (опыт E-01), загрузчик программ и «Змейка» | курированный C и карта кода; образы EG-RECON и EG-RECON-V2 — только из исходников: самотесты 19/19 и ОС-тесты ядра 13/13 в QEMU, диффы Unicorn 2692/2692; на камеру не прошивалось ничего | реконструкция | `[QEMU]`+`[UNI]` | [reconstruction-status](https://github.com/n510z/z50-firmware-reconstruction/blob/main/docs/reconstruction-status.ru.md) |
| начало ноября (дата в источнике не проставлена) | zf-research: доноры 10-битного видео / H.265 (Z6/Z8/Z9) | вывод: готового HEVC-донора для Z50 нет; пригодные куски перечислены | видео | `[STATIC]` | [ZF-DONORS-REPORT](https://github.com/n510z/z50-firmware-re/blob/main/docs/references/ZF-DONORS-REPORT.ru.md) |
| 07.11 | Внешние источники (сводка firewere) | систематизирован чужой опыт T-Kernel/Milbeaut | ландшафт | `[STATIC]` | [tkernel-os](https://github.com/n510z/z50-firmware-re/blob/main/docs/tkernel-os.ru.md) |
| 08.11 | (серия S113–S125) | в журналах не датирована — пробел; перебор фильтров и сетки сохранился в логах рабочего набора | open gate | `[STATIC]` | [history](https://github.com/n510z/z50-qemu-emulator/blob/main/docs/history.ru.md) |
| 09–10.11 | S126–S131: закон пирамиды и полный сенсор | S126: сетка побеждена (уровень шума 0,016%); S128: полный сенсор 3216×2160 пишет, но с полосами; S131: закон T1 подтверждён, полос нет, квадратный пиксель измерен; S130 отклонена («не прошивать») | open gate | `[CAM]` | [open-gate-limits](../docs/open-gate-limits.ru.md) |
| 11–15.11 | (серия S132–S153) | в журналах отсутствует — пробел; параллельно на камере: encoder-тесты enctest1/enctest2 (14–15.11), USB-пульт и живой вывод по USB (live, ring40, s149 — 15.11) | кодек/USB | `[CAM]` | [encoder-limits](../docs/encoder-limits.ru.md) |
| 16.11 | Кадры меню и приложений с живой камеры | атлас из 21 скриншота для карты меню | меню | `[CAM]` | [gallery](https://github.com/n510z/z50-apps-menu/blob/main/docs/gallery.ru.md) |
| 16.11 | S154–S154d: гейт дисплея, скан-out LCD, ввод, автомат питания | стоковая загрузка не настраивает LCD; пути ввода доказаны; скан-out LCD в QEMU ещё заперт | эмулятор | `[QEMU]`+`[UNI]`+`[CAM]` | [history](https://github.com/n510z/z50-qemu-emulator/blob/main/docs/history.ru.md) |
| ~16–17.11 | Серия S155–S167: дисплей, питание, NOR, MCU | S161 — LCD читаем (первый скриншот эмулятора); S165 — cosim с контроллером питания; S166 — PDAF-зонд. В коллекции отражены частично (S157, S162, S164–S166 — пробел) | эмулятор | `[QEMU]` | [firmware-and-builds](https://github.com/n510z/z50-qemu-emulator/blob/main/docs/firmware-and-builds.ru.md) |
| 17–18.11 | SAPP-серия resume-r1…r13 на кирпичном пути | resume-r12 впервые передал управление исправленной прошивке; комбинация Playback+MENU+OK подтверждена на исправной камере | SAPP | `[CAM]` | [rescue-guide](https://github.com/n510z/z50-sapp/blob/main/docs/rescue-guide.ru.md) |
| 20–21.11 | Старт Linux-порта: загрузчик SAPP → ядро | r1–r2: ядро молчит → служба меток в DDR; r3 (21.11): Linux 6.1.176 дошёл до `/init` (1 ГиБ ОЗУ, arch timer 48 МГц) | Linux | `[CAM]` | [boot-on-camera](https://github.com/n510z/z50-linux/blob/main/docs/boot-on-camera.ru.md) |
| 22–23.11 | r40–r48: USB-консоль, подсветка, слова панели, SMP | фикс EXIU EISRCSEL; 169 слов панели принимаются; прямой Image (−8 с); тайминг run43; серии USB R27–R45 и code43 (док 35–45) | USB/Linux | `[CAM]` | [boot-on-camera](https://github.com/n510z/z50-linux/blob/main/docs/boot-on-camera.ru.md) |
| 24.11 | Серия Socionext-LCD (a1–a7): regmap, драйвер fb, питание LCD | карта регистров дисплея; вывод: RGB565 напрямую даёт неверные цвета — нужен штатный YUV-режим + программное преобразование | LCD/Linux | `[STATIC]` | [drivers](https://github.com/n510z/z50-linux/blob/main/docs/drivers.ru.md) |
| 25–29.11 | r49–r75: картинка на ЖК | YYUV 720×480 на встроенном ЖК; 2 ГиБ DDR; журнал; кнопки через EX MCU | Linux/LCD | `[CAM]` | [boot-on-camera](https://github.com/n510z/z50-linux/blob/main/docs/boot-on-camera.ru.md) |
| 28–29.11 | r72–r75f: code43, переключение USB-ролей, чтение конфигурации MCU | причины code43 найдены; конфигурация MCU читается из Linux | USB | `[CAM]` | [boot-on-camera](https://github.com/n510z/z50-linux/blob/main/docs/boot-on-camera.ru.md) |
| 30.11 | r77–r84: Bluetooth BCM43455 напрямую из A7 (ARM926 в сбросе) | patchram, HCI-UART, геймпад 8BitDo Pro 2 через HID; **инцидент**: запись RAM_PD `0x04281058/5C` повесила камеру, восстановление по правилу «кнопки до батареи» | BT/безопасность | `[CAM]` | [forbidden-operations](https://github.com/n510z/z50-sapp/blob/main/docs/forbidden-operations.ru.md) |

## Декабрь 2026

| Дата | Что делалось | Результат | Тема | Статус | Документ |
|---|---|---|---|---|---|
| 01–04.12 | r85–r92: Wi-Fi SDIO BCM43455 | задержки CMD/DAT, 1,8 В signaling, armel-тулзы; DNS+HTTP работают на камере (r92) | Wi-Fi/Linux | `[CAM]` | [drivers](https://github.com/n510z/z50-linux/blob/main/docs/drivers.ru.md) |
| 03.12 | Ландшафтная серия 2026-12-03: GitHub-поиск «nikon» (топ-200), ArcaneLantern, Sony | карта сцены; что переносимо на Z50, а что нет; срез зеркала — 247 позиций | ландшафт | `[STATIC]` | [landscape-map](nikon-research-landscape/docs/landscape-map.ru.md) |
| 03–04.12 | Серия LUT/open gate 2026-12-03/04 (b1–b7): бут-тесты модулей, статика LUT, LUTLAB v28 | только OG 30p проходит бут; N=12 в строках 20/21 вешает модуль (поймано эмулятором); LUTLAB v28 — стенд 86/86, на камере не запускалась; флаг 12 бит `ctx+0x964` (Unicorn) | LUT/open gate | `[UNI]`+`[QEMU]` | [lutlab-app](../docs/lutlab-app.ru.md) |
| 04.12 | Серия «меню из карты» 2026-12-04 (M1–M4): статика меню, глитч строки приложений, меню в QEMU, ext-загрузчик | правило «подписи до открытия страницы»; WO-A1 — кандидат исправления ранней надписи, **не прошивался** | меню | `[STATIC]`+`[UNI]` | [wo-a1-early-label](https://github.com/n510z/z50-apps-menu/blob/main/docs/wo-a1-early-label.ru.md) |
| 04.12 | Серия «источники для полного тракта эмулятора» 2026-12-04 (E1–E4): инвентаризация 247 папок зеркала, EXPEED6, Nikon-QEMU, Sony Milbeaut | какие части сенсор→ISP→кодер чем покрывать; готового полного примера нет | эмулятор | `[STATIC]` | [sources-audit](https://github.com/n510z/z50-qemu-emulator/blob/main/docs/sources-audit.ru.md) |
| 04.12 | Серия CPU/VFP/clock 2026-12-04 (F, G): FPU/NEON, тактовые деревья, разгон | FPU/NEON не реализованы; путь разгона отсутствует; L1-prefetch уже активен под Linux | CPU | `[STATIC]`+`[CAM]` | [fpu-neon-absence](https://github.com/n510z/z50-cpu-perf/blob/main/docs/fpu-neon-absence.ru.md) |
| 04.12 | Серии Linux-плана (L1–L2) и производительности (OC/HW/UI/PB) 2026-12-04 | загрузка до 25 с ограничена SD (12,5 МГц); кандидаты ускорения интерфейса готовы | Linux/CPU | `[STATIC]` | [sd-card-bottleneck](https://github.com/n510z/z50-cpu-perf/blob/main/docs/sd-card-bottleneck.ru.md) |
| 04.12 | Серия «видео в Linux» 2026-12-04 (D1–D4): декодер, vendor-Linux, Sony-аналоги, userspace | аппаратный декодер H.264 `0x24070000` описан; готового vendor-драйвера нет; YouTube — только через клиент, не в браузере | H.264 | `[STATIC]` | [decoder-protocol](https://github.com/n510z/z50-h264-codec/blob/main/docs/decoder-protocol.ru.md) |
| 04–05.12 | r93–r102: X-десктоп (WebKit, HID, VLC) | десктоп проверен в QEMU; интернет и локальное видео — на камере (r100/r101); NV16-скан (r102) | Linux | `[QEMU]`+`[CAM]` | [status](https://github.com/n510z/z50-linux/blob/main/docs/status.ru.md) |
| 05.12 | Сборка коллекции репозиториев | 9 репозиториев собраны; аудит нашёл битые ссылки, непереведённые документы, лишние бинарии | публикация | `[STATIC]` | [PUBLISHING](PUBLISHING.ru.md) |
| 06.12 | Централизованная нормализация: пары RU/EN, единые теги статусов, добавлен z50-ghidra, созданы TIMELINE и отчёт о покрытии | коллекция приведена к единому стандарту; K1/K1b и WO-A1 остаются непрошитыми | публикация | `[STATIC]` | [README](README.ru.md) |
| 06.12 | Коллекция доведена до полного состава: 11 репозиториев — папки кода, таблицы доказательств, архивный слой (дословные русские отчёты исследований с полными английскими переводами), новый репозиторий z50-firmware-reconstruction | обзорные README, TIMELINE и PUBLISHING приведены к фактическому состоянию коллекции | публикация | `[STATIC]` | [README](README.ru.md) |
| 06.12 | Декодер H.264 под Linux: резервирование памяти, питание, такты, сброс, первый кадр; раунды исследований 2026-12-06 (аудит Linux, GEVG и ускорители; DSP и статус проекта) | первый аппаратно декодированный кадр 3840×2160 под Linux (19:22, sysfs-тест); протокол GEVG расшифрован, на камере не запускался; DSP (в эмуляторе): прошивка включает его линии прерываний, к самому блоку не обращается | H.264/Linux | `[CAM]`+`[QEMU]`+`[STATIC]` | [h264-decoder-on-camera](https://github.com/n510z/z50-linux/blob/main/docs/h264-decoder-on-camera.ru.md), [theories](https://github.com/n510z/z50-linux/blob/main/docs/theories.ru.md) |
| 06–07.12 | r103-ui: ускорение рабочего стола — паузы в циклах опроса, прямоугольники повреждений, монтирование до проверки, медиа-слой одним файлом, «Настройки» запущены заранее, фоновый прогрев кэша | серия 2 стенда QEMU: стол готов на 6–7 с раньше, клик вдвое быстрее, «Настройки» по тапу 0,24 с (сборка kit-5); окончательная сборка kit-7 без прогонов; на камере как комплект не принимался | Linux | `[QEMU]` | [ui-kit-r103](https://github.com/n510z/z50-linux/blob/main/docs/ui-kit-r103.ru.md) |
| 07.12 | Декодер: последовательность кадров, сохранение слотов, дренаж; тест восьми кадров; такт SD-карты | восемь кадров 3840×2160 в правильном порядке, контрольные пиксели совпали с программным эталоном; ≈2,1 кадра/с против 29,97 у штатной прошивки, 99,7 % времени — до сигнала готовности кадра; патч такта SD готов, прогон камеры 02:41 оспаривает его предпосылки | H.264/Linux | `[CAM]` | [h264-decoder-on-camera](https://github.com/n510z/z50-linux/blob/main/docs/h264-decoder-on-camera.ru.md), [sd-card-speed](https://github.com/n510z/z50-linux/blob/main/docs/sd-card-speed.ru.md) |
| 07.12 | Обновление репозитория z50-linux: исходники r103-ui, драйвер декодера, инструменты, журналы камеры; четыре новых документа (теории, декодер на камере, скорость SD-карты, комплект r103-ui) | репозиторий доведён до состояния на 2026-12-07 | публикация | `[STATIC]` | [README](https://github.com/n510z/z50-linux/blob/main/README.ru.md) |

## Архив вопросов на 07.12

Статусы ниже относятся к ранним версиям. Позднее [GEVG использовали в плеере](https://github.com/n510z/z50-linux/blob/main/docs/dec2026/4K-PLAYBACK.ru.md). Актуальные вопросы — [раздел 4](GAPS-AUDIT.ru.md).

- K1/K1b (29,97p / 23,976p) — грузятся только в QEMU, на камеру не прошивались; WO-A1 — кандидат, не прошит. `[PLANNED]`
- Образы EG-RECON/EG-RECON-V2 исполнены только в QEMU и Unicorn; на камере не проверялось ничего из репозитория реконструкции; приложение «Змейка» не запускалось ни в QEMU, ни на камере. `[HYP]`/`[PLANNED]`
- Воспроизведение 4K на камере сломано правками ширины эпохи S60 (P4); запись не затронута. `[PLANNED]`
- HDMI ни разу не проверялся. `[PLANNED]`
- 100% ширины/высоты сенсора упирается в законы T2/T1; анизотропный финальный скейлер требует трассировки маршрута записи. `[HYP]`/`[PLANNED]`
- Серии сборок S113–S125 и S132–S153 в журналах отсутствуют; сессии S157/S162/S164–S166 описаны только логами. `[STATIC]`
- Открытая задача — стабильный вывод всех кадров 4K 29,97 с SD. [Замеры и логи](https://github.com/n510z/z50-linux/blob/main/docs/dec2026/4K-PLAYBACK.ru.md)
- Комплект linux-r103-ui собран, но на камере как комплект не принимался; его выигрыши — числа QEMU и оценки. `[QEMU]`/`[HYP]`
- Такт SD-карты: патч готов, предпосылки оспорены прогоном камеры 07.12 в 02:41; нужны пять команд консоли без сборки («Шаг 0»). `[HYP]`/`[PLANNED]`
- GEVG (2D-ускоритель): протокол расшифрован, регистр питания не найден, на камере не запускался. `[STATIC]`/`[PLANNED]`
- По линии Linux 21 решение владельца ждёт ответа: принятие r103 на камере, пересборка ядра, такт карты, питание GEVG, HDMI. `[PLANNED]`

## Первоисточники

- workspace: [`Z:\proshivka\emulator\AGENTS.md`](https://github.com/n510z/z50-qemu-emulator/blob/main/workspace-2026-12-16/AGENTS.md) — журнал сессий эмулятора (S-серии, даты).
- workspace: [`Z:\proshivka\линукс\README.md`](workspace-archive/linux-r1-r102/README.md) и [`линукс/out/camera-runs`](workspace-archive/linux-r1-r102/out/camera-runs/) — история r1–r102 и журналы декодера 06–07.12.
- workspace: [`linux2`](https://github.com/n510z/z50-linux/tree/main/research-2026-12/linux2-r103) — исходники и документы комплекта r103-ui, стенд QEMU (06–07.12).
- workspace: [`isledovania`](workspace-archive/isledovania/README.ru.md) — итоговые документы серий 24–25.11, 03.12, 04.12.
- workspace: [Реконструкция EG](https://github.com/n510z/z50-firmware-reconstruction/blob/main/README.ru.md) — проект реконструкции модуля EG (серия 2026-11-06…11-12).
- workspace: [`mv10/docs`](https://github.com/n510z/z50-firmware-re/tree/main/mv10-workspace/docs) — досье по LCD, USB, ARM926, SAPP, энкодеру.
- workspace: [`zf-research`](workspace-archive/zf-research/), [`firewere/docs`](workspace-archive/firewere-docs/), [`z50-work`](workspace-archive/z50-work/) — смежные исследования.

## Декабрь 2026, продолжение (07–16.12, добавлено в github2)

| Дата | Что сделано | Результат | Тема | Статус | Документ |
|---|---|---|---|---|---|
| 09–10.12 | linux3 01–03: ускорение Linux, 4K-воспроизведение, карта блоков SoC; план Open Gate 100 % и 4K/5K | план работ; карта аппаратных блоков | Linux/open gate | `[STATIC]` | [linux3/docs](https://github.com/n510z/z50-linux/tree/main/research-2026-12/linux3/docs), [01-OPEN-GATE-100PCT](../docs/dec2026/01-OPEN-GATE-100PCT-4K-5K-PLAN-RU.md) |
| 10.12 | S168–S170: тулчейн и QEMU пересобраны; интерактивное MENU; запись валидных MOV 1080p/4K/OG 3216×2160 реальной прошивкой; модель MIPU Real-LUT и конвертер `.cube` | эмулятор впервые пишет MOV | эмулятор | `[QEMU]` | [S168–S170](https://github.com/n510z/z50-qemu-emulator/tree/main/workspace-2026-12-16) |
| 11–12.12 | linux3 04–10: журнал экспериментов, источники, воспроизведение через штатный IIP, скорость десктопа и такты, восстановление загрузки v3d | IIP-плеер, v3d | Linux | `[CAM]`+`[STATIC]` | [linux3/docs](https://github.com/n510z/z50-linux/tree/main/research-2026-12/linux3/docs) |
| 12.12 | S174–S191: виртуальный объектив, FTZ + Sigma 18–35, Live View, запись на виртуальную SD, IIP-кадры, 4K25 и Open Gate в QEMU, возврат LV после записи | Live View и запись в эмуляторе | эмулятор | `[QEMU]` | [S174–S191](https://github.com/n510z/z50-qemu-emulator/tree/main/workspace-2026-12-16) |
| 13.12 | linux3 11–23 (линия v4): CRC загрузки, загрузка с SD, MOV на рабочем столе, касания, сеть, Sintel, 4K-банки, ранний LCD, первые ретро-эмуляторы | загрузка ~1 мин вместо ~4; v4z | Linux | `[CAM]` | [linux3/docs](https://github.com/n510z/z50-linux/tree/main/research-2026-12/linux3/docs) |
| 13.12 | S193–S213: OG 3840×2560 25p, охват фото, Guard, 4176×2784 в QEMU, память и повторное использование буферов, управление битрейтом **на физической Z50** (S210) | 4176×2784 25p пишет в QEMU | эмулятор/open gate | `[QEMU]`+`[CAM]` | [S193–S213](https://github.com/n510z/z50-qemu-emulator/tree/main/workspace-2026-12-16) |
| 13.12 | Карта LUT/LOG/View Assist; Sony ZV-E10; отчёт по разгону (пробелы) | разгон не найден | LUT/CPU | `[STATIC]` | [09](https://github.com/n510z/z50-sd-mods/blob/main/docs/09-Z50-LUT-LOG-VIEWASSIST-MASTER-MAP-RU.md), [13](../docs/dec2026/13-Z50-OVERCLOCK-GAPS-REPORT-RU.md) |
| 14.12 | linux3 24–29: управление ретро, SNES, выключение через EX-MCU, звук SNES по USB, геймпад на A7, LCH | Mario на камере | Linux | `[CAM]` | [linux3/docs](https://github.com/n510z/z50-linux/tree/main/research-2026-12/linux3/docs) |
| 14.12 | S214–S224: зависание и повторы кадров 4176×2784, ожидание Y/UV, UHD 40p, два замера штатного 4K30 **на камере** (S219) | прогноз узких мест | эмулятор/open gate | `[QEMU]`+`[CAM]` | [S214–S224](https://github.com/n510z/z50-qemu-emulator/tree/main/workspace-2026-12-16) |
| 14.12 | Прототипы SD-меню: sd-menu, -3d, -live, -rec | движок 3D LUT, живой монитор | SD-моды | `[UNI]`/`[QEMU]` | [z50-sd-mods/builds](https://github.com/n510z/z50-sd-mods/tree/main/builds) |
| 14.12 | Retro24, 4K с SD | 404 из 501 кадров за 22,795 с, 17,7 кадр/с | Linux | `[CAM]` | [Замеры и логи](https://github.com/n510z/z50-linux/blob/main/docs/dec2026/4K-PLAYBACK.ru.md) |
| 15.12 | **Звук в Linux**: кодек WM8962 (id 0x6243) через SIO6 `0x2C0A0600`, PLL3, HDMAC1 исследован; музыка >2 мин и звук SNES через динамик с временным pcm33 в ОЗУ; v32 установлена на карту (16:26) | первый физический звук из Linux | Linux | `[CAM]` | [30-AUDIO-SIO6](https://github.com/n510z/z50-linux/blob/main/research-2026-12/linux3/docs/30-AUDIO-SIO6-RU.md), [31-HANDOFF](https://github.com/n510z/z50-linux/blob/main/research-2026-12/linux3/docs/31-HANDOFF-Z50-LINUX-AUDIO-CPU-RU.md) |
| 15.12 | Stage A/B/B2: 33A, 33B (ядро с DMA), 33B.2 (колесо громкости, звук) | обновления собраны и проверены в QEMU | Linux | `[QEMU]` | [releases/linux/updates](releases/linux/updates) |
| 15.12 | S225–S232: 4176 повторный старт; S228 3984p/4096p на камере; S229 4096×2560 DSC_0048/0049; S230 WT DSC_0050–0052 (до 198 кадров), очередь IIP с ~4,2 с; S231–S232 офлайн-разбор | **4096×2560 25p записан на камере** (короткие дубли) | open gate | `[CAM]` | [18](../docs/dec2026/18-Z50-S228-OPEN-GATE-RU.md), [19](../docs/dec2026/19-Z50-S229-OPEN-GATE-RU.md), [22](../docs/dec2026/22-Z50-HANDOFF-S230-4096-RU.md), [23](../docs/dec2026/23-Z50-S231-OPEN-GATE-BACKLOG-RU.md) |
| 15.12 | Прошивки WO→WS: SD-меню, приложения, LUT-монитор, H32; **WS: Infrared Vibes изменил цвет в 4 MOV 4K25** | LUT в записи | SD-моды | `[CAM]` | [21-WS-PHYSICAL](https://github.com/n510z/z50-sd-mods/blob/main/docs/21-Z50-WS-PHYSICAL-RU.md) |
| 15.12 | WT–WZ, XA–XE: «холодная» ячейка RAM, путь цвета LUT (WW), дефекты IR (WY), кольцо OG30 (XD/XE — не подтвердилось) | диагностика | SD-моды | `[CAM]`+`[UNI]` | [25](https://github.com/n510z/z50-sd-mods/blob/main/docs/25-Z50-WW-LUT-COLOUR-RU.md), [26-WY](https://github.com/n510z/z50-sd-mods/blob/main/docs/26-Z50-WY-HANDOFF-RU.md), [28](../docs/dec2026/28-Z50-XD-OG30-RING-RU.md), [29](../docs/dec2026/29-Z50-HANDOFF-XD-XE-RU.md) |
| 15.12 | S238 на WV: 4096×2304 25p — 10 с чисто, 26,5 с до защитной остановки; [DSC_0059](../docs/dec2026/32-Z50-OG30-HISTORY-RU.md) — 948 кадров по индексу, без полного декодирования | WV, 663 кадра декодированы | open gate | `[CAM]` | [30-S238](../docs/dec2026/30-Z50-S238-WV-4096-RU.md) |
| 16.12 | XF: владелец подтвердил обрыв OG30 и полосу в Play; история OG30; XG–XM: переход OG30, PLAY DEBUG, USB-монитор | XF не рекомендуется; XM выпущена в 02:03, позднее записан DSC_0071 по USB | SD-моды/open gate | `[CAM]`+`[QEMU]`+`[UNI]` | [31](https://github.com/n510z/z50-sd-mods/blob/main/docs/31-Z50-XF-WV-RU.md), [32](../docs/dec2026/32-Z50-OG30-HISTORY-RU.md), [XM](releases/firmware/EG1630XM-latest/README-RU.md) |
| 16.12 | SEGA → SEGA2 → **RETRO3**: PicoDrive, FCEUmm, Snes9x, звук pcm31, MOV со звуком | [Скорость и потери по прогонам](https://github.com/n510z/z50-linux/blob/main/research-2026-12/sega-builds-logs/retro3-recheck-20261216/README.ru.md). На камере RETRO3 не проверяли | Linux | `[QEMU]` | [RETRO3](releases/linux/updates/06-RETRO3-from-33B2/README-RU.md) |
| 16.12 | Сборка github2: старое + новое, база Linux 33B.2 + RETRO3 из девяти файлов, релизы прошивок и эмулятора | коллекция дополнена, аудит пробелов | публикация | `[STATIC]` | [GAPS-AUDIT](GAPS-AUDIT.ru.md) |
| 16.12 | YA, ранний вход в Picture Control | На стенде после возврата ISP XZ осталась в WAIT, YA перешла в READY за 4 такта | SD-моды | `[UNI]` | [Сравнение](https://github.com/n510z/z50-sd-mods/blob/main/experiments/ya-isp/README.ru.md) |

Открытые вопросы на 16.12 — в [GAPS-AUDIT.ru.md](GAPS-AUDIT.ru.md), раздел 4.
