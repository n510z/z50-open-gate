# L2: Внешнее исследование для Nikon Z50 под Linux 6.1 (EXPEED 6 / Milbeaut M-10V)

Дата: 2026-12-04. Автор: субагент L2 (внешние источники: web + скачанные сторонние репозитории).
Аппаратная база (проверено ранее, принимается как данность):

- CPU: 2 x Cortex-A7 r0p5 @ 400 MHz (постоянно), L1 32K I + 32K D на ядро, L2-кэша НЕТ, RAM 2 GiB.
- FPU и NEON в данном кремнии НЕ реализованы (CPACR/NSACR cp10/cp11 RAZ/WI). Только soft-float (armel-класс ABI, -mfloat-abi=soft). armhf-бинарники (VFPv3 hard-float) не запускаются.
- Разгон: проверенного пути нет (PLL CPU не найден ни в загрузчике, ни в стоковой прошивке).
- Аппаратный H.264-энкодер: 0x24070000, используется стоком. Аппаратный декодер: почти наверняка есть (камера проигрывает свои видео), база неизвестна (аудит L1).
- Дисплей: стандартный Milbeaut "JDS DISP" (MAIN/DCORE/OSD), фреймбуфер, VSYNC IRQ; HDMI есть.
- Никакого GPU-драйвера, X11/Wayland нет; userland на Go; UI на фреймбуфере.

Обозначения источников: [W] — веб-источник (URL в тексте/§7); [SDK] — файл из [`Z:\proshivka\mv10\sources\`](../../../nikon-research-landscape/docs/sources-mirror-index.ru.md) (путь указан); [Г] — моя оценка/гипотеза (с арифметикой, если это числа).

---

## Содержание

- §1 Класс производительности нашего CPU против известных плат
- §2 Браузеры для фреймбуферного soft-float (armel) ARMv7 без NEON, 2 GiB RAM
- §3 YouTube: реалистичность и обходные пути
- §4 Варианты «камерного приложения» для Linux без GPU
- §5 Предыстория: как снятие с матрицы устроено в других камерах под Linux
- §6 Рекомендуемая архитектура для Z50
- §7 Источники

---

## §1 Класс производительности нашего CPU против известных плат

### 1.1 Исходные величины (проверенные)

- Cortex-A7 = **1,9 DMIPS/MHz** [W: https://en.wikipedia.org/wiki/ARM_Cortex-A7 ]. Штатный A7 несёт NEON + VFPv4 — у нас они физически отключены (см. вводку).
- ARM1176JZF-S (Pi 1 / Zero): ARMv6, VFP11 = VFPv2, **NEON НЕТ** (есть лишь ARMv6-SIMD), до 1 ГГц [W: https://en.wikipedia.org/wiki/ARM11 ]. Часто цитируемая цифра ~1,25 DMIPS/MHz — на странице Википедии не приведена; ниже помечаю её [Г].
- Raspberry Pi 2 = BCM2836, **4 x Cortex-A7 @ 900 MHz**, FPU = VFPv4 + NEON, 1 ГБ RAM [W: https://en.wikipedia.org/wiki/Raspberry_Pi_2 ].
- Raspberry Pi Zero 2 W = RP3A0 (BCM2710-производная), **4 x Cortex-A53 @ 1 GHz**, 512 МБ RAM (общая с GPU) [W: https://en.wikipedia.org/wiki/Raspberry_Pi_Zero_2_W ]. На A53 «DSP и NEON обязательны в каждом ядре», диапазон 0,4–2,3 ГГц, преемник A7 [W: https://en.wikipedia.org/wiki/ARM_Cortex-A53 ]. DMIPS/MHz для A53 на Википедии нет; использую ~2,3 (материалы ARM) — [Г].
- Наш CPU: 2 x A7 @ 400 MHz, БЕЗ VFP/NEON, БЕЗ L2, 2 ГБ RAM (данность проекта).

### 1.2 Калибровочная таблица

Сумма МГц = ядра x частота; DMIPS = сумма МГц x DMIPS/MHz. Это грубая целочисленная метрика — ниже поясняю, что она НЕ учитывает NEON/VFP/L2, которые для браузинга и видео важнее самих DMIPS.

| Платформа | Ядра | Сумма МГц | Целые DMIPS [расчёт] | VFP/NEON | L2 | RAM | Реально известно о браузинге / софт-видео |
|---|---|---|---|---|---|---|---|
| **Z50 под Linux (наш)** | 2 x A7 @ 400 | 800 | 1520 [Г: 800 x 1,9] | **нет VFP, нет NEON — soft-float** | нет | 2 ГБ | см. §2/§3; софт-видео и браузинг — предмет этого отчёта |
| Raspberry Pi 2 | 4 x A7 @ 900 | 3600 | 6840 [Г: 3600 x 1,9] | VFPv4 + NEON [W: WP Pi 2] | общий ~512 КБ [Г] | 1 ГБ | Chromium/Midori работоспособны; YouTube 720p — только с h264ify (H.264 вместо VP9), 1080p VP9 уже тормозит [Г, консенсус сообщества RPi] |
| Raspberry Pi Zero 2 W | 4 x A53 @ 1000 | 4000 | ~9200 [Г: 4000 x 2,3] | NEON обязателен [W: WP A53] | 512 КБ [Г] | **512 МБ — узкое место** | обычный браузинг приемлем, тяжёлый JS подвисает; VP9/AV1 в браузере декодируются софтом на CPU и 1080p не тянет; 360–480p смотрится [Г, консенсус; RAM-давление главный тормоз] |
| Raspberry Pi 1 / Zero | 1 x ARM1176 @ 700–1000 | 700–1000 | 875–1250 [Г: x 1,25] | VFPv2, NEON нет [W: WP ARM11] | нет [Г] | 256–512 МБ | Midori/Chromium на современном вебе непрактично медленны [W: https://raspberrypi.stackexchange.com/questions/372 , https://forums.raspberrypi.com/viewtopic.php?t=5562 ]; 1080p H.264 только аппаратно (OpenMAX), софт-декод в реальном времени невозможен [Г, консенсус; числа — §3] |

### 1.3 Что из этого следует для Z50

1. **По «голым» целым DMIPS мы ≈ 1,7 x Pi 1 @700 (1520/875), но только ≈ 0,22 x Pi 2 (1520/6840) и ≈ 0,17 x Zero 2 W (1520/9200).** Причём у Pi 2/Zero 2 W каждая медиа-операция ещё и умножается на NEON (типично x2–x5 на пиксельных/кодековых циклах [Г]), а у нас всё это выполняется чистым C.
2. **Отсутствие VFP страшнее отсутствия NEON** для совместимости: любой код с float-вычислениями в hot path (масштабирование, YUV-конверсия, аудио-DSP, JS-движки с double-арифметикой) идёт через soft-float прослойку компилятора. Типичный штраф soft-float против аппаратного FPU — 10–30x на FP-циклах [Г: классическая оценка; точную цифру для нашего GCC можно замерить на камере, это дешёвый первый эксперимент]. NEON-код (armhf) у нас вообще не исполняется.
3. **RAM у нас как у хорошего Pi 3+ (2 ГБ)** — единственный параметр, где мы БОЛЬШЕ всех в таблице. Это снимает проблему «много вкладок = swap» (главную боль Zero 2 W), но не проблему скорости одного вклада.
4. **GPU нет, но дисплейный блок JDS DISP имеет аппаратные планы/оверлеи и, вероятно, YUV-плоскости** [Г — стандартно для Milbeaut DISP; проверить по disp8m-fb.c из m10v_mono, [SDK] Z:\proshivka\mv10\sources\m10v_mono\linux-bsp\linux-4.4.15\drivers\video\fbdev\socionext\disp8m-fb.c ]. Если видео-план DISP принимает YUV напрямую, конверсия YUV->RGB на CPU отпадает (см. §3.5).
5. **Итоговое позиционирование [Г]:** по ощущению это «уровень смартфона 2012 г. без SIMD»: параллель — Android-флагманы на 2xA9 (Galaxy S II) по целочислению, но МЕДЛЕННЕЕ их по медиа из-за отсутствия NEON/VFP. Полноценный современный веб-браузер на таком CPU — предел возможного; рабочая стратегия — «лёгкий движок + веб-упрощение» и «вынос видео из браузера в плеер» (§2–§3, §6).

## §2 Браузеры для фреймбуферного soft-float (armel) ARMv7 без NEON, 2 GiB RAM

### 2.1 Что вообще исполняется на нашем CPU

- Наш совместимый мир — **Debian armel**: базовая архитектура ARMv5T (с buster; ранее v4t), **soft-float EABI**, gcc `-mfloat-abi=soft` [W: https://wiki.debian.org/ArmEabiPort ]. Cortex-A7 (ARMv7-A) исполняет ARMv5-код обратно совместимо, а soft-float ABI ровно совпадает с нашим ограничением «нет VFP» [Г — следствие архитектуры ARMv7].
- Мир **armhf нам недоступен ЦЕЛИКОМ**, и дело не в NEON: baseline Debian armhf = ARMv7 + Thumb-2 + **VFPv3-D16 hard-float** (NEON — лишь опциональное расширение, Debian прямо запрещает его требовать, т.к. Tegra2/Dove без NEON) [W: https://wiki.debian.org/ArmHardFloatPort ]. Hard-float ABI передаёт аргументы через F-регистры → любой armhf-бинарник упадёт/не загрузится у нас.
- Alpine Linux: **armv7 — hard-float порт** (soft-float не существует в Alpine); armhf (armv6) выброшен ещё в 3.10 (2019), armv7 жив как минимум до 3.22 (05.2025) [W: https://wiki.alpinelinux.org/wiki/Release_Notes_for_Alpine_3.22.0 , https://alpinelinux.org/posts/alpine-3.22.0-released ]. Вывод: Alpine для нас не подходит ни в каком виде [Г — следствие hard-float].
- Buildroot: тулчейн настраивается свободно (ARMv7 + soft-float возможно) [Г — стандартная опция Buildroot, специфика сборки браузеров — см. §6], но всё собирать самим.

### 2.2 Таблица браузеров

RAM/вкладка и «юзабилити на 2xA7@400 без GPU» — мои оценки [Г] (заземлённые на п. 1.2–1.3 и опыт Pi-сообщества); доступность в Debian trixie проверена по packages.debian.org.

| Браузер / движок | JS-движок | Доступность armel (Debian trixie) | RAM | Ожидаемая юзабилити у нас (400 МГц, soft-float, fb) |
|---|---|---|---|---|
| **NetSurf** (свой движок, fb-фронтенд netsurf-fb) | свой, с 3.9 есть JS-обработка («improvements to JavaScript handling») [W: https://www.netsurf-browser.org/ ]; обычно указывают Duktape [Г — на странице не назван] | **ЕСТЬ** (netsurf-gtk 3.11-2 и netsurf-fb, оба armel) [W: packages.debian.org/trixie/netsurf-gtk, /netsurf-fb] | ~20–60 МБ [Г] | **Лучший реалистичный вариант**: fb-фронтенд без X/Wayland; проект целится в «30MHz ARM6 + 16MB» [W: netsurf-browser.org]. Рендерит HTML4/CSS2; современный веб частично, JS уровня ES5.1, на тяжёлых сайтах — сломанная вёрстка |
| **Dillo** (свой движок, FLTK) | **JS нет** (сайт называет только HTTP/HTTPS/FTP/local; о JS не упоминает) [W: https://dillo-browser.org/ ] | **ЕСТЬ** (armel) [W: packages.debian.org/trixie/dillo] | ~10–30 МБ [Г] | Быстрый текст/картинки, но без JS современные сайты мертвы; для документации/статичных страниц |
| **Links2** (графический режим на fb, debtags interface::framebuffer) | JS нет | **ЕСТЬ** (armel, 2.29) [W: packages.debian.org/trixie/links2] | ~10–20 МБ [Г] | Табличный рендер, меню-режим; годится для «читалки» и веб-интерфейсов камер |
| **WebKitGTK 2.52** (движок Safari-класса) | JavaScriptCore | **ЕСТЬ, armel-сборка в trixie!** (libwebkit2gtk-4.1-0 2.52.6-1~deb13u1, armel; на остальных арх. 2.54.3) [W: packages.debian.org/trixie/libwebkit2gtk-4.1-0] | ~150–400 МБ на 1–3 вкладки [Г] | **Единственный реально современный движок, доступный в бинарном виде под наш ABI.** Но: требует GUI-стек (GTK → нужен X11/Wayland; у нас их нет — потребуется weston на DRM с программным рендером или X-сервер, всё — программный рендер на 400 МГц [Г]); JIT на ARMv5-baseline, вероятно, отключён/невозможен [Г — проверить при сборке], т.е. JS — только интерпретатор, медленно |
| **Midori** (обёртка WebKitGTK) | JavaScriptCore | в trixie **НЕТ** («package not available») [W: packages.debian.org/trixie/midori] | как WebKitGTK | Смысл теряется — WebKitGTK доступен напрямую; собрать Midori/обёртку можно при необходимости [Г] |
| **Luakit / surf** (обёртки WebKitGTK, «клавиатурные» киоски) | JavaScriptCore | следуют за WebKitGTK [Г] | как WebKitGTK + немного | Реалистичный киоск-клиент поверх WebKitGTK-armel; клавиатурная навигация удобна для кнопок камеры |
| **Chromium** | V8 | в trixie только amd64/arm64/**armhf**/i386/ppc64el, **armel НЕТ** [W: packages.debian.org/trixie/chromium] | 150–300 МБ/вкладку [Г] | **NEON НЕ обязателен**: Debian собирает chromium для armhf и работает на CPU без NEON (baseline VFPv3-D16) [W: wiki.debian.org/ArmHardFloatPort]; в исходниках GN `arm_use_neon` (по умолч. true) и `arm_fpu="neon"` переопределяемы [W: https://chromium.googlesource.com/chromium/src/+/refs/heads/main/build/config/arm.gni ]. **НО**: armhf = hard-float ABI → нам не подходит; пересборка V8/Blink под soft-float — V8 soft-float официально не поддерживается, объём правок огромен [Г]. Вердикт: нереалистично |
| **Firefox / Firefox-ESR** (Gecko) | SpiderMonkey | armel **НЕТ**, armhf есть [W: packages.debian.org/trixie/firefox-esr] | 200–500 МБ/вкладку [Г] | Как Chromium: Debian-armhf-сборка живёт без NEON, но hard-float ABI у нас не исполняется; собственная soft-float сборка Gecko — проект уровня «год работы», без гарантий [Г] |
| **Qt WebEngine** (Chromium-обёртка Qt6) | V8 | armhf есть, armel **НЕТ** [W: packages.debian.org/trixie/libqt6webenginecore6] | как Chromium + Qt | Не для нас; Qt5/Qt6 widget-стек с `-platform linuxfb` пригодится для НАШИХ приложений (не браузера) [Г] |
| Текстовые: **w3m**, Lynx, ELinks | нет/ограниченно | **ЕСТЬ** (w3m armel проверен) [W: packages.debian.org/trixie/w3m] | ~5–15 МБ [Г] | Полезны как «сервисный» доступ (веб-панель OpenIPC, документация) из USB-консоли |

### 2.3 Вердикт по «полному браузеру»

- **Полноценный современный браузер (Chromium/Firefox) на 2xA7@400 soft-float — НЕТ.** Двойная причина: (1) бинарно недоступны (hard-float), (2) пересборка под soft-floatunsupported движками и заведомо неприемлемо медленная на нашем CPU [Г: Blink/V8 рассчитаны на NEON-ускорённые растровые/типографские циклы; без них + без JIT — на порядки медленнее Pi 2, где Chromium и так «на грани»].
- **Реальный максимум [Г]:** киоск на WebKitGTK-armel (единственный современный движок в нашем ABI) ПОД программным стеком отображения (weston-drm software / X11 fbdev), либо NetSurf-fb для повседневного лёгкого веба. WebKitGTK на 400 МГц без NEON будет открывать страницы по 10–60 с и годится для «упрощённых» сайтов (моб. версии, текстовые фронтенды — см. §3), не для youtube.com.
- Практичный шаблон из мира RPi для нас: «лёгкий браузер для UI + вынос видео в отдельный плеер». У нас это означает: NetSurf/WebKitGTK для разметки + yt-dlp/mpv для видео (§3) + возможно наш Go-UI как «оболочка» с окнами отдельных процессов через слои JDS DISP [Г].

### 2.4 Что проверено и не найдено

Доступность именно в armel проверена для: netsurf-gtk, netsurf-fb, dillo, links2, w3m, libwebkit2gtk-4.1, chromium, firefox-esr, midori, Qt6 WebEngine (все — trixie, packages.debian.org). Полных chromium/firefox-armel сборок не существует в Debian; сторонних soft-float сборок Chromium/Firefox не обнаружено в открытых источниках в рамках этого прохода (проверялись только Debian и Alpine; Buildroot/PTXdist — собираются сами, готовых нет) [Г]. Используемые куски: WebKitGTK-armel как ядро будущего киоска, netsurf-fb как лёгкий вариант.

## §3 YouTube: реалистичность и обходные пути

### 3.1 Может ли сам youtube.com работать в каком-либо из наших браузеров

**Нет** (честный вердикт). youtube.com — это Polymer/JS-приложение с современным ES, web components и тяжёлым DOM [Г — общее знание; в рамках прохода страница не рендерилась, эмпирической проверки нет]. Из §2 у нас реально два класса движков:
- NetSurf/Dillo/Links2 — JS уровня «ES5.1-обработка» или его отсутствие → сайт разваливается на этапе загрузки;
- WebKitGTK-armel — сайт, скорее всего, загрузится, но при 400 МГц, без NEON и, вероятно, без JIT [Г — JIT на ARMv5-baseline сборке Debian под вопросом, надо проверять] загрузка страницы займёт десятки секунд, а сам плеер останется софт-VP9/AV1 (см. 3.3) — т.е. неприемлемо.
- «TV/leanback»-страница (youtube.com/tv) — тоже JS-SPA и требует входа в аккаунт; легче не становится [Г].
- Итог: любой «браузерный» путь к YouTube = пустой; видео доставляем иначе (3.2).

### 3.2 Практичные альтернативы (что реально работает на слабом CPU)

| Путь | Как работает | Стоимость CPU у нас | Комментарий |
|---|---|---|---|
| **yt-dlp + mpv** | yt-dlp забирает прямые потоки через API без JS; mpv (`--vo=drm` на dumb-buffer без GPU, либо `mplayer -vo fbdev`) рендерит софтом [W: https://github.com/yt-dlp/yt-dlp ] | декод видео (3.3) + аудио | главный референс-путь; YouTube периодически ломает экстракторы — нужны обновления yt-dlp |
| **Invidious / Piped** (инстанс в интернете) | сервер отдаёт server-rendered HTML + прямые видео/аудио URL [W: https://github.com/iv-org/invidious ] | почти ноль на разметку (HTML без JS, годен даже NetSurf'у) + декод в плеере | аудио можно просить **Opus** (сервер отдаёт DASH/opus) — важно для 3.3; свой инстанс = полный контроль |
| **FreeTube** | Electron-десктоп-клиент | НЕТ — Electron = Chromium, см. §2 | не для нас |
| **Наш Go-клиент** | наш UI: список видео/поиск → за кадром yt-dlp-JSON или свой запрос к Invidious-API → запуск mpv-подпроцесса | как yt-dlp+mpv | лучший вариант интеграции: UI остаётся нашим, «браузер» не нужен |
| HTML5-«клиенты» старого класса (tubearchivist и пр.) | — | — | проверок не проводил; перечислены для полноты |

### 3.3 Стоимость программного декодирования на 2xA7 @ 400 МГц без NEON

Опорная точка [W]: на Raspberry Pi 4 (4 x A72 @ 1,5 ГГц, NEON) программный H.264 720p декодируется на **~243 fps** (софт), аппаратно ~130 fps — https://github.com/raspberrypi/firmware/issues/1238 .

Пересчёт на наш CPU (вся арифметика — оценки [Г], диапазон честный):
- производительность на МГц: A72 ≈ 1,8 x A7 (DMIPS/MHz ~3,5 против 1,9), NEON на h264-декоде даёт ещё ~2–4 x (возьму 3) → итог ~5,5 x на МГц;
- бюджет Pi 4 в «A7-scalar-МГц»: 4 x 1500 x 5,5 = 33 000; наш: 2 x 400 x 1,0 = **800**;
- 243 fps @ 0,92 Мпикс = 222 Мпикс/с → на МГц-единицу = 6,7 кпикс/с; у нас 800 x 6,7k = **~5,4 Мпикс/с** (неопределённость x0,7–1,5 от разброса NEON-фактора).

Таблица вердиктов (fps = 5,4 Мпикс/с / площадь кадра; VP9 ~ x2–3 дороже пикселя, AV1(dav1d) ещё ~x2 [Г]):

| Разрешение | Мпикс/кадр | H.264 fps (оценка) | VP9 fps | AV1 fps | Вердикт для 30 fps |
|---|---|---|---|---|---|
| 320x240 | 0,077 | ~70 | ~28 | ~14 | ОК (H.264) |
| 640x360 | 0,23 | ~23 | ~9 | ~4,5 | ОК/H264, VP9 на пределе |
| 854x480 | 0,41 | ~13 | ~5 | ~2,5 | слайдшоу; 15 fps терпимо |
| 1280x720 | 0,92 | ~6 | ~2,5 | ~1 | НЕТ в реальном времени |
| 1920x1080 | 2,07 | ~2,6 | ~1 | ~0,5 | НЕТ |

Аудио — важный подводный камень именно у нас:
- видеодекодеры H.264/VP9 в ffmpeg — **целочисленные** → soft-float им не страшен [W/Г — свойство кода ffmpeg; видно по архитектуре декодеров];
- **AAC-LC в ffmpeg — float** (аудио-фильтры и декодер aac — float): 48000 x 2 канала x ~50 флоп/сэмпл = ~4,8 MFLOP/с; при soft-float 20–40 такт/операция [Г] = 0,1–0,19 ГГц тактов = **25–50 % одного ядра**;
- **Opus с fixed-point сборкой libopus** (~10–25 МГц [Г]) или серверный транскод в opus — правильный выбор; в DASH-потоках YouTube аудио есть в opus — выбирать его осознанно.

### 3.4 Где это меняет аппаратный декодер

- Семейное доказательство: в прошивках M10V-семейства (Ricoh GR IV v1.11, на дорожках K-3 III) есть **Socionext WAVE5xx H.265/H.264 VPU** с сервисом `H264CodecService::StartDecodeSession` (встроенное воспроизведение, 4K-декод-буфер 12,53 МБ) и оба направления (encode/decode) закрыты лишь гейтами — патчи «bypass» в документе включают `RB_InitParam_Set_Decode` 4K-гейт [SDK: Z:\proshivka\mv10\sources\cqkking_ricoh-gr4-4k-mod\docs\FEAT_4K_K3_PORT_HEVC.md ]. Наш EXPEED 6 (M-10V) почти наверняка несёт декодер того же семейства (камера проигрывает свои ролики) — базу ищет L1; мой вклад: интерфейс, скорее всего, «Chips&Media WAVE-класс» (RB_* API в RTOS), а не «VPU с V4L2-драйвером в mainline» [Г].
- Если декодер заведён (даже сыро, через прошивку RTOS/IPC): YouTube 720p/1080p превращается в «декод вне CPU → YUV-план в DISP» и таблица 3.3 становится неактуальной; на CPU остаётся только аудио+UI. Для поиска интер­фейса: ключевые строки в eg1630/RTOS-мире — `RB_InitParam_Set_Decode`, `RB_AllocMemory`, `H264CodecService` [SDK: там же].
- Дисплейный путь: наша панель 1040x768 [проектная данность]. Софт-конверсия YUV420→RGB без NEON ≈ 6–10 такт/пиксель вывода [Г] → 1040x768@30 = 24 Мпикс/с x 8 = ~192 МГц тактов ≈ **24 % одного ядра** — терпимо, но лучше избегать: у JDS DISP планы, вероятно, принимают YUV-форматы напрямую (типично для Milbeaut DISP; проверить `disp8m-fb.c` из BSP) [SDK: Z:\proshivka\mv10\sources\m10v_mono\linux-bsp\linux-4.4.15\drivers\video\fbdev\socionext\disp8m-fb.c ; гипотеза [Г]]. Тогда пайплайн «декодер → DMA-буфер → YUV-план DISP» вообще не трогает CPU по пикселям.
- Масштабирование 1080p→1040x768 лучше поручить ресайз-юниту DISP/ISP, не CPU (у нас уже есть карта ресайз-юнитов в статике прошивки) [Г].

### 3.5 Промежуточный итог §3

- Браузерный YouTube — нет (§3.1). Рабочая связка сегодня: **Go-UI + yt-dlp/Invidious + mpv (DRM/fbdev)** с видео ≤640x360 H.264 и аудио Opus (±480p на 13 fps «терпимо»).
- Всё меняет заведённый аппаратный декодер (WAVE-класс) + YUV-план DISP: тогда 720p/1080p реальны без CPU-затрат. Поиск его интерфейса — приоритет №1 для «YouTube-задачи» (совместно с L1).

## §4 Варианты «камерного приложения» для Linux без GPU

### 4.0 Ключевой архитектурный факт для M10V-камер

В family-примере (GoPro на нашем же классе SoC) Linux вообще НЕ управляет сенсором: мультимедиа-сервер «принимает видеопоток и картинки от RTOS» и раздаёт их как RTSP/JPEG [SDK: Z:\proshivka\mv10\sources\killsmm_m10v_multimedia_server\README.md (однострочный README на китайском: «сервис на M10v, принимающий видеопоток и картинки от RTOS» — пересказ) + structure.drawio: ipcu555_framed_source/live555_server/jpeg_capture ]. Т.е. «правильная» точка интеграции на M10V — **IPC-стык Linux↔RTOS (IPCU555) + shared buffers**, а не V4L2-драйвер сенсора. У Ricoh GR III/IV (тот же SoC-семейство) в GPL-выкладках ядро 5.15/1.21-сборки идёт **без drivers/media вообще** (в дереве GRIV_121/linux-5.15.182 есть только arch/drivers/{clk,dma,i2c,mmc,net,pinctrl,spi,tty,usb...}; каталога drivers/media нет — проверено ls) [SDK: Z:\proshivka\mv10\sources\ricoh-imaging_oss\GRIV_121\ ] — вендор не отдаёт сенсор/ISP под GPL даже там, где отдаёт kernel.

### 4.1 Таблица фреймворков и проектов

| Проект | Архитектура / требования | Реально на нашем CPU/ABI? | Что берём для Z50 |
|---|---|---|---|
| **libcamera** | pipeline handler (вендорский, в ядре через V4L2 MC) + IPA (изолированный процесс ISP-алгоритмов AE/AWB); приложения: `cam` (CLI), `qcam` (Qt) [W: https://docs.libcamera.org ]. **Milbeaut pipeline handler в mainline НЕТ** (см. 4.2); Visconti — ближайший родственник по архитектуре — в mainline тоже НЕ слит (4.2) | Сам фреймворк собирается soft-float [Г]; но без pipeline handler бесполезен, а писать handler = нужен V4L2-драйвер ISP (у нас его нет и регистры неизвестны) | Контракт «камера как service» + IPA-модель; пригодится на этапе C (свой V4L2-фасад) |
| **Toshiba Visconti5 VIIF** (архитектурно ближайший mainline-кандидат) | платформенный драйвер VIIF (CSI-2 + встроенный ISP): 1 media-controller, 3 capture-ноды, 2 ноды ISP-параметров/статистики; серия дошла до PATCH v11 (07.2024) [W: https://lists.openwall.net/linux-kernel/2024/07/09/73 ] | **В mainline НЕ слит**: в drivers/media/platform/Kconfig нет visconti/toshiba/milbeaut/socionext (проверено по raw Kconfig 2026-12) [W: https://raw.githubusercontent.com/torvalds/linux/master/drivers/media/platform/Kconfig ] | Образец «как описывают CSI+ISP+статистику в V4L2» для нашего будущего handler'а |
| **qcam / cam** | qcam — Qt5+OpenGL-окно (GL нам недоступен; Qt умеет raster/linuxfb [Г]); cam — CLI, без GUI | cam — да; qcam — только как исходник для идеи UI | `cam --list/--stream` как тестовый CLI поверх будущего V4L2-фасада |
| **GStreamer** | v4l2src → (software) → fbdevsink/drm; без GPU работает программно | да, собирается soft-float [Г]; весь путь программный, на 400 МГц тянем ~0,3–2 Мпикс preview (см. §3.3) | v4l2src для захвата, fbdevsink для preview; элемент-конвейер для записи (H.264 — софт или наш WAVE-кодек) |
| **OpenIPC** | Buildroot-фирмварь IP-камер: **162 SoC от 14 вендоров** (SigmaStar/Ingenic/HiSilicon/Fullhan/...), медиа-сервер Majestic (RTSP/HLS, web UI), «vendor SDK alive on mainline kernels», MIT core [W: https://openipc.org ] | Подход переносим; сами сборки — под их SoC (у них есть V4L2/IPC от вендора); на M10V не существует | Их паттерн «веб-UI + RTSP поверх вендорного канала кадров»; идея «живого» SDK-обслуживания |
| **Motion / motionEye** | V4L2-вход, детекция движения, MJPEG-веб; известны работой на слабом ARM | да (Motion однопоточный, MJPEG на 0,3 Мпикс потянет [Г]) | только как генератор идей UI; у нас свой веб уже есть |
| **mjpg-streamer** | http-сервер с MJPEG из V4L2 | да, тривиально [Г] | удобный тестовый сниффер кадров, когда появится V4L2-фасад |
| **Samsung NX (DRIMe5, NX1/NX500)** | Tizen/Linux на камере: root через SD-скрипты+telnet; вендорные user-space библиотеки (libprefman.so и др.) линкуются напрямую (`arm-linux-gnueabihf-gcc --sysroot`), управление камерой — CLI-утилитой `st` (`st cap iq af mv 255 100 2` — движение фокуса; `st cap iq af pos`; ST_CAP_*/DFMS-команды) [SDK: Z:\proshivka\mv10\sources\ottokiksmaler_nx500_nx1_modding\doc\Compile_against_camera_library.md ; «Working with focus.md»; ST_CAP_CAPDTM.md ]; мод-пак NX-KS (KinoSeed) собирает опции вместе [SDK: [README.md](../../../../README.md), ссылка NX-KS2] | «стиль» переносим (наш Linux тоже ARMv7), но их ABI — hard-float (gnueabihf), а главные их плюшки сидят в вендорных .so, которых у нас нет | Модель управления:.pref-параметры, ST-команды capture/AF — прямая параллель «наших» будущих RPC к RTOS; doc-набор = чек-лист, что вообще настраивают камеры (битрейт, silent shutter, focus steps) |
| **Blackmagic Pocket Cinema 4K/6K** | по открытым данным — embedded Linux внутри; официальный SDK — только **протокол управления** (Bluetooth/Serial), захвата сенсора он не даёт [W: https://www.blackmagicdesign.com/developer/products/camera ; https://blog.brixit.nl/reverse-engineering-the-bmd-camera-hdmi-control-part-2 ] | не применим напрямую | урок: даже «Linux-камеры» держат сенсорный трак закрытым; открыт лишь control-протокол |
| **Arducam / RPi-модули** | датчики+MIPI под RPi-стек libcamera | не наш класс задач (модули, не камера) | датасеты sensor-драйверов (imx219/imx477) как образец чистых V4L2 subdev-драйверов [Г] |
| **Raspberry Pi (rpicam-apps + libcamera + HW ISP)** | канонический полный стек: pipeline handler на vendor ISP, IPA, rpicam-still пишет **DNG** | архитектура не переносима (другой ISP), паттерн — да | образец «UI поверх libcamera + сохранение DNG/JPEG»; их IPA = идея для AE/AWB если наш ISP начнёт подчиняться |

### 4.2 Проверка «ближайшего родственника» (Visconti) — детально

- Серия Toshiba «Visconti Video Input Interface driver» дошла до v11 (июль 2024): 1 media-device, 3 capture, 2 ISP-parameter/stats ноды [W: https://lists.openwall.net/linux-kernel/2024/07/09/73 ].
- Проверка current master (2026-12): в drivers/media/platform/Kconfig **нет** ни visconti, ни toshiba, ни milbeaut/socionext [W: https://raw.githubusercontent.com/torvalds/linux/master/drivers/media/platform/Kconfig ] → серия не слита (застряла в review).
- Значит «взять готовый mainline-код для близкого ISP» нельзя; остаётся читать его как справочник контрактов (buffers, statistics, params).

### 4.3 Реалистичные уровни ambition для Z50 (по возрастанию труда)

1. **«Гост» поверх стока (рекомендуемый старт):** RTOS продолжает владеть сенсором/ISP/DISP (как в стоке); наш Linux получает кадры через IPCU-канал/общую память (обратная сторона m10v_multimedia_server [SDK]) и рисует своё UI в OSD-слое JDS DISP. Съёмка — вызовом вендорных сервисов (аналог `st cap ...` у Samsung). Труда: недели; риск: низкий; всё read-only-совместимо.
2. **V4L2-фасад:** наш kernel-модуль превращает IPCU-кадры в /dev/videoX (M2M-стиль), тогда GStreamer/mjpg-streamer/`cam` работают без знаний о M10V. Труда: месяцы; риск: средний.
3. **Clean-room сенсор+ISP под Linux:** аналог Visconti VIIF; требует реверса CSI/ISP-регистров стока (L1). Труда: долгие месяцы+; риск высокий; независимость максимальная.
4. **Дополнение:** «фотоприложение» может вообще не трогать сенсорный тракт на этапе 1: кнопку физического спуска обрабатывает RTOS, наш UI лишь показывает состояние и пишет файлы/метаданные.

## §5 Предыстория: как снятие с матрицы устроено в других камерах под Linux

### 5.1 Три базовые модели

1. **Вендорный код продолжает владеть сенсором** (Linux лишь «гость»/хост для UI): Sony, GoPro, Ricoh, Sigma, Nikon-сток.
2. **Вендорные библиотеки дергает пользовательский процесс** (Linux-камеры с вендорным userland): Samsung NX, Hasselblad X2D II (Android HAL).
3. **Clean-room драйвер сенсора/ISP в Linux**: практически нигде у камер; ближайшие аналоги — mainline SoC-драйверы (Visconti VIIF — не слит) и IP-камерные платформы (OpenIPC, где вендор даёт SDK-драйверы).

### 5.2 Таблица по производителям

| Кто | Сенсор/ISP ведёт | Кадры в user space | Что копируем для Z50 | Источник |
|---|---|---|---|---|
| **(a) Sony Alpha** (BIONZ X/XR: Linux + µITRON на тех же ядрах; X-поколение = ARM64 CXD90057, предыдущее = ARMv7 CXD90045 — «двухмировая» архитектура как у нас) | RTOS-мир (µITRON); Linux-мир крутит camera-app runtime | наружу кадры не выходят: только PTP (Sony-PMCA-RE), service-протокол USB; у ArcaneLantern — временные RAM-патчи параметров конвейера (5-шаговая анатомия open gate), НЕ драйверы | методика RAM-патчей + guards/undo/SHA-256 идентификация; порт-адреса между прошивками (port_addr.py); QEMU-моделирование подсистем; категории дампов fx2read | [SDK] Z:\proshivka\mv10\sources\ma1co_OpenMemories-Docs\ (hardware.rst — таблица SoC, включая Milbeaut MB8AC102 в Sony-camcorder'ах 2009); [SDK] ma1co_Sony-PMCA-RE; [SDK] arcanelantern_fx2-open-gate-test (PORT_NOTES, designs/*.json); [SDK] DavidBuchanan314_--_Sony-ILCE-7M4-Linux (GPL-ядро BIONZ XR); сводка [`Z:\proshivka\isledovania\2026-12-03-ARCANELANTERN-SONY-ITOGI-RU.md`](../2026-12-03-ARCANELANTERN-SONY-ITOGI-RU.md) |
| Публичный Linux-драйвер сенсора/ISP для BIONZ | — | — | **не найден**: в GPL-выкладке ZV-E10 (kernel 3.0.27, mach-cxd900x0, копирайты Fujitsu/Socionext) сенсорных драйверов нет — проверены верхние уровни дерева (arch/drivers/include) и разбор A2 | [SDK] Z:\proshivka\mv10\sources\sony-zve10-gpl-2.02\ ; [SDK-сводка] [2026-12-03-ARCANELANTERN-SONY-ITOGI-RU.md](../2026-12-03-ARCANELANTERN-SONY-ITOGI-RU.md) §2.1 |
| **(b) Canon** | RTOS (DryOS/VxWorks) — Magic Lantern/CHDK живут ПОВЕРХ RTOS как доп. задачи; Linux-камер в массовом хаке нет | ML: общий RAM-буфер + overlay-UI через DUP; наружу — PTP/host | модель «доп. процесс поверх RTOS-мира» и overlay UI; у нас Linux уже есть, поэтому уровень CHDK нам не нужен | [W] https://www.magiclantern.fm/ (сайт проекта; детали архитектуры в их документации) |
| **(c) Nikon Z (EXPEED 6, наш кремний)** | RTOS-мир EXPEED; внешние моды = патчи прошивки/данные | кадры наружу не идут; есть вендорный PTP-опкод 0x90D0 — read-only peek RAM 384 МиБ из стока [Ч-чужой] | карточные модули (CRC16, XOR-маски универсальны Z5…Z8 — включая Z50); PTP 0x90D0 как канал туленга; RAW12/CinemaDNG-путь на Z7II = прецедент «RAW-кадры на карту» на EXPEED 6; **загрузка Linux на Milbeaut-Z кроме нашего SAPP публично не найдена** (ближайшее — bare-metal SAPP-среда z30-sapp; их код отозван, остались методология и Unicorn-стенд) | [SDK] 11ly322_nextz5-fw; [SDK] Origami-Forever_nikon-z50-3x3-grid; [SDK] JKWTCN_z7ii-extensions; [SDK] papepopa_d7200fw; [SDK] WonderLantern_z30-sapp; [SDK-сводка] [`Z:\proshivka\isledovania\2026-12-03-NIKON-SEARCH-ITOGI-RU.md`](../2026-12-03-NIKON-SEARCH-ITOGI-RU.md) |
| **(d) Samsung NX1/NX500** (DRIMe5, Tizen/Linux) | RTOS-сервис; из Linux user space — утилита `st` (ST_CAP_* / DFMS-команды) и вендорные .so | кадры внутри вендорного стека; приложения компилируются ПРОТИВ вендорных библиотек (arm-linux-gnueabihf, sysroot из rootfs камеры); контроль AF/экспозиции — команды (`st cap iq af mv`) | модель «пользовательский процесс + вендорные библиотеки + CLI-фасад» = наш уровень 1-2 (§4.3); список настраиваемых функций (битрейт, silent shutter, focus steps) — чек-лист функций для нашего RPC | [SDK] Z:\proshivka\mv10\sources\ottokiksmaler_nx500_nx1_modding\ (doc/Compile_against_camera_library.md, Working with focus.md, ST Commands.md, DFMS Commands.md) |
| **(e) Fujifilm** (µITRON-мир; fujihack) | RTOS; хак даёт USB read/write/exec, заголовки RTOS API, POSIX/Graphics слои поверх RTOS | через хуки RTOS | приёмы RTOS-хуков; лимит записи/ремап кнопок — как «флаги конфига» | [SDK] Z:\proshivka\mv10\sources\fujihack_fujihack\ ; [SDK-сводка] ARCANELANTERN-ITOGI §2.3 |
| **Panasonic** (UniPhier: проприетарный медиа-CPU «IPP») | IPP = отдельный instruction set; clean-room дизассемблер уже существует (e_machine 0x1040) | н/д публично | доказательство «медиа-CPU камер реверсится»; методика восстановления ISA | [SDK] Z:\proshivka\mv10\sources\19h_ida-uniphier-ipp\README.md |
| **Blackmagic Pocket 4K/6K** | внутри embedded Linux (по открытым данным); официального сенсорного API нет | только control-протокол SDK (BT/serial); HDMI/SDI control-протокол реверснут | урок: control-протокол открыт, capture закрыт; наш путь — наоборот, у нас полный контроль машины | [W] https://www.blackmagicdesign.com/developer/products/camera ; [W] https://blog.brixit.nl/reverse-engineering-the-bmd-camera-hdmi-control-part-2 |
| **(f) GoPro HERO6…11 (GP1/GP2 = Socionext Milbeaut SC2000-семейство — НАШ SoC-класс!)** | RTOS (ca7_rtos) | **Linux-сервер принимает поток кадров от RTOS через IPCU555** и раздаёт RTSP/JPEG/DCF; rootfs Linux грузится с /dev/ipcublk; dmesg HERO10: KARINE EVB, kernel 4.19.124, dwc3-milbeaut, ttyUSI3, sdhci-milbeaut | **главный референс всего §4**: готовый паттерн «RTOS каптурует → IPCU → Linux userland» + userland API (ipcu_userland.h) + сборка образов (make.sh, update tar) | [SDK] Z:\proshivka\mv10\sources\killsmm_m10v_multimedia_server\ ; [SDK] m10v_mono\linux-bsp\linux-4.4.15\ (drivers/ipcu, drivers/block/ipcu.c, sc2000.dtsi); [SDK] hypoxic_GP2-linux-4.19.124 (ядро 4.19.124); [SDK] GoPro-Research\GoPro HERO10\dmesg.txt |
| **Ricoh GR III/IV** (M10V-семейство) | RTOS; вендор GPL-ядро 5.15 (GR IV 1.21) / 1.21-сборка (GR III) — БЕЗ drivers/media | нет публичного канала кадров; моды = прошивочные патчи (GR IV 4K: включение WAVE5xx HEVC, гейты RB_InitParam_Set_Decode/Encode; in-camera декод = PlaybackH264Process с 4K-буфером 12,53 МБ) | препцедент: вендор отдаёт kernel GPL на нашей SoC-линии, но не сенсор; патч-методика на родственном кремнии; WAVE5xx как семейный кодек | [SDK] Z:\proshivka\mv10\sources\ricoh-imaging_oss\GRIV_121\ и \GRIII_221\ ; [SDK] cqkking_ricoh-gr4-4k-mod\docs\FEAT_4K_K3_PORT_HEVC.md ; [SDK] zhaoo_m10v (парсинг/подпись прошивок GR) |
| **Sigma fp/fp L** (TruePhoto/Milbeaut) | RTOS; open-gate = правки прошивки (пропорции 1:1/4:3/6:5, 48/50p, аспект дисплея) | нет публичного канала кадров | ближайший по кремнию прецедент open-gate мода; методология патчей | [SDK] gueipul_--_sigma-fp-l-opengate-cinemod ; [SDK] lachgil_sigma-fp-lab; [SDK] wjhrdy_fpl-modkit; [SDK] charlatanshost_fp-codec-lab |
| **Hasselblad** (X2D II — Android-класс) | Android camera HAL (вендорные blobs) | HAL → приложения камеры; хаки: включение ADB, «source»-выкладки | пример «vendor HAL + приложения сверху» = аналог нашего уровня 2 (V4L2-фасад) | [SDK] derrickyau9_--_Hasselblad-X2DII-ADB-Enable ; [SDK] Jimmy6Smiles_--_Hasselblad-X2DII-400MP-Source ; [SDK] Sputik1290 X1D toolkit (папка Soptik1290_--_Hasselblad-X1D-50c-Firmware-Toolkit) |
| Pentax K-3 III (по нашему прошлому проходу — Linux + T-Kernel двухмирность) | RTOS-мир T-Kernel | — | подтверждение «двухмирности» как индустриального паттерна на камерах | [SDK-сводка] [`Z:\proshivka\isledovania\2026-12-03-ARCANELANTERN-SONY-ITOGI-RU.md`](../2026-12-03-ARCANELANTERN-SONY-ITOGI-RU.md) §2.1; [SDK] tron-forum_* (T-Kernel 2/EXT исходники) |
| Leica M10/M11 | Maestro-SoC; toolkit'ы сообщества | — | методика firmware-инструментария | [SDK] Issue421_leica-m10-toolkit ; [SDK] matnetik_m11-firmware-notes |
| Generic: libcamera / OpenIPC / Android HAL | (см. §4.1–4.2) | V4L2 MC / Majestic поверх вендорных SDK / HAL | структура userland'а, когда появится наш V4L2-фасад | [W] https://docs.libcamera.org ; [W] https://openipc.org |
| Прочее из наших источников (host-side, не on-camera): TruongStream (PTP-вебкам-студия Canon/Sony/Nikon/Fuji), NikonLink/AIControl, USB_Export | хост управляет камерой по PTP | — | пригодится для «Z50 как вебкам для ПК» (отдельная фича, не на камере) | [SDK] iant4093_TruongStream\README.md ; [SDK] AchooLuv_NikonLink; [SDK] Thresher1861_NikonAIControl; [SDK] Maiengelei_Nikon_USB_Export |

### 5.3 Выводы по prior art

1. **Ни у одного вендора нет открытого Linux-драйвера сенсора/ISP.** Проверено по нашим выкладкам: Sony (GPL-ядра без media), Ricoh (GPL 5.15 без drivers/media), mainline (нет milbeaut/socionext/visconti media). Используемые куски: платформенный код m10v (clks/dts/dwc3/ipcu) в m10v_mono и mainline-порте.
2. **Самая близкая рабочая модель — GoPro**: то же семейство SoC, тот же сплит RTOS/Linux, и там уже существует готовый «сенсор→RTOS→IPCU→Linux→RTSP» конвейер. Наш §4-уровень 1 — это фактически «сделать как у GoPro, но для Z50 и с нашим UI».
3. **Второй прецедент-класс — Samsung NX**: Linux user space с вендорными библиотеками и CLI-фасадом `st`; это модель наших уровней 1–2 (RPC + V4L2-фасад).
4. **Патч-методология M10V-камер** (Ricoh GR IV, Sigma fp L, GR III) — отработана сообществом прямо на родственном кремнии: нам остаётся её стыковать с нашим Linux (у нас патчи не нужны — мы выше по стеку).

## §6 Рекомендуемая архитектура для Z50 (предложение L2; координатор мержит с находками L1)

### 6.1 Два трека, один IPC-стык

Трек A «веб/YouTube», трек B «камера». Оба упираются в один и тот же недостающий компонент — **стык кадров/данных между RTOS-миром EXPEED и нашим Linux** (IPCU-класс, по образцу GoPro). Поэтому порядок работ строится вокруг него.

### 6.2 Трек A — веб и YouTube (без ожидания аппаратного декодера)

| Приоритет | Действие | Обоснование / риски | Код извне |
|---|---|---|---|
| A1 | **Go-UI + yt-dlp/Invidious + mpv (`--vo=drm`/fbdev)** | единственный сегодня рабочий путь видео; H.264 ≤640x360 (±480p@13 fps), аудио Opus/fixed-point | yt-dlp (Unlicense), Invidious (AGPL-3.0 — если форкать, держим отдельным сервисом), mpv (GPL-2.0+; как отдельный процесс — ок) |
| A2 | **NetSurf-fb (armel) как «лёгкий браузер»** для документации/простых страниц | fb-фронтенд без X; ~20–60 МБ; лицензия GPL-2.0 (NetSurf) — процесс отдельно от Go-UI | NetSurf из Debian armel |
| A3 | **WebKitGTK-armel киоск** (опционально, weston-drm software): только для «упрощённых» сайтов и своего веб-UI | риски: программный рендер на 400 МГц; возможно отсутствие JIT [Г]; RAM 150–400 МБ | WebKitGTK (LGPL-2.1+), weston (MIT) |
| A4 | Полноценный Chromium/Firefox — **не делать** | soft-float сборки unsupported; CPU заведомо не тянет | — |

Критерий успеха трека A: «открыл список видео на камере → играет 360p-ролик со звуком», плюс NetSurf для случайного веба. Это честный, достижимый результат для 2xA7@400 без NEON.

### 6.3 Трек B — камера (по возрастанию труда, см. §4.3)

| Уровень | Что делаем | Критерий готовности | Риски |
|---|---|---|---|
| B0 (старт) | **Read-only разведка IPCU-мира**: найти в eg1630/сток-RAM сервисы-аналоги `m10v_multimedia_server` (канал ca7_rtos→Linux); дамп IPCU-дескрипторов из mainline (ipcu_userland.h) и из HERO10-dmesg; смотреть, какие буферы крутятся при Live View | карта «кто что пишет в общую память» | низкий; всё read-only |
| B1 | **«Гост»-приложение**: RTOS ведёт сенсор/DISP как в стоке; наш Linux читает кадры из общего буфера (по готовности B0) и рисует свой UI в OSD-слое JDS DISP; съёмка — RPC к вендорному сервису (аналог `st cap ...`) | превью с нашего UI поверх стока, снимок JPEG через сток-сервис | средний: нужен доступ к общим буферам; держим read-only до конца |
| B2 | **V4L2-фасад** (kernel-модуль, M2M/капчур-нода поверх IPCU-кадров) → GStreamer/mjpg-streamer работают | /dev/videoX отдаёт кадры | средний; лицензии наших модулей — GPL-2.0 (ядерные) |
| B3 | **Аппаратный декодер WAVE-класса** (совместно с L1): найти `RB_*`/`H264CodecService`-аналоги в eg1630/RTOS [SDK: cqkking FEAT_4K_K3_PORT_HEVC.md]; завести через прошивку/RTOS, выдавать YUV-буферы → YUV-план DISP | 720p/1080p mpv/YouTube без CPU | высокий; но именно он делает YouTube «нормальным» |
| B4 | Clean-room сенсор+ISP (Visconti-образец) | отдельный дальний горизонт | высокий |

### 6.4 Первые read-only эксперименты (дешёвые, дают максимум информации)

1. Замер soft-float-штрафа на нашем GCC (цикл: float-микробенчмарк с -mfloat-abi=soft) — превращает [Г] §1.3 в число [К].
2. Прогон NetSurf-fb и mpv (fbdev) на камере из Debian-armel rootfs по NFS/SD — подтверждение всей §2/§3 цепочки.
3. Наблюдение IPCU-каналов при работающем стоке (B0): сравнить с m10v_multimedia_server/HERO10-dmesg картой.
4. Поиск сигнатур `H264CodecService`/`RB_InitParam_Set_Decode`/WAVE в eg1630 и RTOS-части — ответ на «есть ли у нас WAVE-декодер и где».
5. Проверка YUV-форматов планов JDS DISP (чтение registers DISP при стоковом воспроизведении видео — сток сам покажет формат).

### 6.5 Лицензии (кратко)

NetSurf GPL-2.0; WebKitGTK LGPL-2.1+; mpv GPL-2.0+ (отдельный процесс); GStreamer LGPL; ffmpeg LGPL/GPL (сборка с --disable-neon --disable-asm? сохраняем чистый C [Г]); libcamera MIT; OpenIPC MIT core; yt-dlp Unlicense; Invidious AGPL-3.0 (держим как внешний сервис/инстанс, не линкуем). Вендорные артефакты ( прошивки, eg1630, RTOS) — только чтение/патчинг по нашей политике.

## §7 Источники

### Веб-источники [W]

Производительность CPU и плат:
- https://en.wikipedia.org/wiki/ARM_Cortex-A7 (1,9 DMIPS/MHz, NEON/VFPv4, Pi 2)
- https://en.wikipedia.org/wiki/ARM11 (ARM1176: VFP11/VFPv2, нет NEON, до 1 ГГц, Pi 1/Zero)
- https://en.wikipedia.org/wiki/ARM_Cortex-A53 (NEON обязателен, 0,4–2,3 ГГц)
- https://en.wikipedia.org/wiki/Raspberry_Pi_2 (4xA7@900, VFPv4+NEON, 1 ГБ)
- https://en.wikipedia.org/wiki/Raspberry_Pi_Zero_2_W (4xA53@1000, 512 МБ)
- https://raspberrypi.stackexchange.com/questions/372/can-i-speed-up-web-browsing-on-the-raspberry-pi (браузинг Pi 1)
- https://forums.raspberrypi.com/viewtopic.php?t=5562 (Midori на Pi 1)
- https://github.com/raspberrypi/firmware/issues/1238 (H.264 720p: софт ~243 fps на Pi 4)
- https://community.element14.com/products/raspberry-pi/b/blog/posts/your-browser-is-slowing-you-down-raspberry-pi-browsers-finding-the-best-performance-on-32bit-and-64bit-raspberry-pi-os (браузеры на Pi OS)

Дистрибутивы и ABI:
- https://wiki.debian.org/ArmEabiPort (armel = ARMv5T baseline, soft-float, -mfloat-abi=soft)
- https://wiki.debian.org/ArmHardFloatPort (armhf = ARMv7+Thumb2+VFPv3-D16; NEON опционален)
- https://packages.debian.org/trixie/netsurf-gtk , /netsurf-fb, /dillo, /links2, /w3m, /libwebkit2gtk-4.1-0, /chromium, /firefox-esr, /midori, /libqt6webenginecore6 (доступность armel/armhf в Debian trixie; проверено 2026-12-04)
- https://alpinelinux.org/posts/alpine-3.22.0-released , https://wiki.alpinelinux.org/wiki/Release_Notes_for_Alpine_3.22.0 (armv7 жив; armhf/armv6 выброшен в 3.10; hard-float)
- https://www.netsurf-browser.org/ (NetSurf: JS с 3.9, «30MHz ARM6 + 16MB», LibNSFB)
- https://dillo-browser.org/ и https://github.com/dillo-browser/dillo (Dillo 3.3.0, JS не заявлен)
- https://chromium.googlesource.com/chromium/src/+/refs/heads/main/build/config/arm.gni (arm_use_neon, arm_fpu переопределяемы)
- https://github.com/yt-dlp/yt-dlp ; https://github.com/iv-org/invidious (клиенты YouTube)
- https://www.magiclantern.fm/ (Canon ML/CHDK — RTOS-модель)

Камеры/капчур:
- https://docs.libcamera.org (libcamera: pipeline handler + IPA; cam/qcam)
- https://lists.openwall.net/linux-kernel/2024/07/09/73 (Toshiba Visconti VIIF, PATCH v11)
- https://raw.githubusercontent.com/torvalds/linux/master/drivers/media/platform/Kconfig (проверка 2026-12: нет visconti/toshiba/milbeaut/socionext)
- https://openipc.org (162 SoC / 14 вендоров, Majestic, MIT core)
- https://www.blackmagicdesign.com/developer/products/camera (SDK = только control-протокол)
- https://blog.brixit.nl/reverse-engineering-the-bmd-camera-hdmi-control-part-2 (реверс control-протокола BMD)

### Локальные источники [SDK] (Z:\proshivka\mv10\sources\, ничего не исполнялось)

- m10v_mono\linux-bsp\linux-4.4.15\ — BSP SC2000 (clk, pm_domains, dwc3-sn, ipcu, sc2000.dtsi, disp8m-fb)
- killsmm_m10v_multimedia_server\ — RTOS→Linux кадры через IPCU555, RTSP/JPEG
- killsmm_m10v_qt_host_controller\ — HTTP-API управления камерой (референс RPC)
- hypoxic_GP2-linux-4.19.124\ — ядро 4.19.124 GoPro (dwc3-milbeaut и пр.)
- GoPro-Research\GoPro HERO10\dmesg.txt — живой dmesg родственной камеры
- ricoh-imaging_oss\GRIV_121\ , \GRIII_221\ — GPL-ядра Ricoh (5.15.182; без drivers/media)
- cqkking_ricoh-gr4-4k-mod\docs\FEAT_4K_K3_PORT_HEVC.md — WAVE5xx H.264/HEVC кодек M10V-семейства (encode+decode, гейты)
- zhaoo_m10v\ — парсинг/подпись прошивок GR III/IV
- ottokiksmaler_nx500_nx1_modding\ — Samsung NX: telnet, st-команды, компиляция против вендорных .so
- ma1co_OpenMemories-Docs\ , ma1co_Sony-PMCA-RE\ — SoC-таблица Sony, USB service-протокол
- arcanelantern_* (fx2/fx30/a7iv/...), DavidBuchanan314_--_Sony-ILCE-7M4-Linux, bionz-x-research, sony-zve10-gpl-2.02 — Sony-экосистема и QEMU-модель a6400
- fujihack_fujihack — RTOS-хуки Fujifilm
- 19h_ida-uniphier-ipp — clean-room дизассемблер UniPhier IPP (Panasonic)
- iant4093_TruongStream — PTP-вебкам студия (хост-сторона)
- 11ly322_nextz5-fw, Origami-Forever_nikon-z50-3x3-grid, JKWTCN_z7ii-extensions, papepopa_d7200fw, WonderLantern_z30-sapp, gueipul_--_sigma-fp-l-opengate-cinemod, lachgil_sigma-fp-lab, wjhrdy_fpl-modkit, charlatanshost_fp-codec-lab, derrickyau9_--_Hasselblad-X2DII-ADB-Enable, Jimmy6Smiles_--_Hasselblad-X2DII-400MP-Source, Soptik1290_--_Hasselblad-X1D-50c-Firmware-Toolkit, Issue421_leica-m10-toolkit, matnetik_m11-firmware-notes, tron-forum_* — по строкам §5

### Сводки проекта [SDK-сводки]

- [`Z:\proshivka\isledovania\2026-12-03-ARCANELANTERN-SONY-ITOGI-RU.md`](../2026-12-03-ARCANELANTERN-SONY-ITOGI-RU.md)
- [`Z:\proshivka\isledovania\2026-12-03-NIKON-SEARCH-ITOGI-RU.md`](../2026-12-03-NIKON-SEARCH-ITOGI-RU.md)
- Z:\proshivka\mv10\sources\GITHUB-M10V-ARMV7-2026-11-22-RU.md
- Z:\proshivka\mv10\sources\GITHUB-NIKON-2026-11-15-RU.md и Z:\proshivka\mv10\sources\GITHUB-NIKON-2026-11-20-RU.md (в тексте не цитировались напрямую)
- [`Z:\proshivka\isledovania\2026-12-03-github-round\a2-sony\REPORT-RU.md`](../2026-12-03-github-round/a2-sony/REPORT-RU.md) , a3-nikon-search\REPORT-RU.md (использованы через ITOGI-сводки)

### Что проверено и «не найдено» (негативные результаты, по правилам — со списком проверенного)

- Chromium/Firefox в Debian armel — отсутствуют (проверено packages.debian.org trixie: chromium amd64/arm64/armhf/i386/ppc64el; firefox-esr — те же плюс riscv64/s390x).
- Midori в trixie отсутствует («package not available»); Qt6 WebEngine — armhf без armel.
- Milbeaut/Socionext/Visconti media-драйверы в mainline — отсутствуют (Kconfig drivers/media/platform, raw-файл 2026-12).
- Публичный Linux-драйвер сенсора/ISP для BIONZ — не найден (проверены sony-zve10-gpl-2.02 верхние уровни и разборы A2; ищу не далее этой выборки).
- drivers/media в GPL-выкладке Ricoh GR IV — отсутствует (ls GRIV_121/linux-5.15.182/drivers — нет каталога media; DISCLAIMER: дерево распаковано частично, полноту вендорской выкладки не проверял).
- Точный NEON-фактор ffmpeg для h264-decode как цитируемое число — не найден (поиски по коммитам дали issue #24871 про отсутствие NEON-покрытия High10, но не общий множитель); в §3.3 фактор взят как диапазон [Г] 2–4x.
