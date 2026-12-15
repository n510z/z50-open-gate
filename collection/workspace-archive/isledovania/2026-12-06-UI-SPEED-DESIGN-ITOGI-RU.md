# Ускорение Nikon Z50: проекты V4L2-декодера, переноса в ОЗУ, загрузки камеры и открытия окон

**Дата:** 2026-12-06 (вечер).
**Запрос владельца:** проработать теорию — как сделать V4L2, как перенести всё вызываемое в ОЗУ, чтобы быстрее открывалось, и как максимально ускорить загрузку камеры и открытие окон; сделать md-файл.
**Состав:** часть 0 — сводка координатора и единая дорожная карта; части I–III — проекты агентов дословно (V1 — V4L2, M1 — ОЗУ, B2 — загрузка и окна).
**Материалы раунда:** [`Z:\proshivka\isledovania\2026-12-06-ui-speed-design\`](2026-12-06-ui-speed-design/README.ru.md).
**Границы:** это проект, а не реализация. Дерево [`Z:\proshivka\линукс`](../linux-r1-r102/) не менялось, на камере ничего не запускалось. Все числа о выигрыше — оценки; измерены только отправные точки.

**Пометки:** [К] — журнал камеры или файл; [КК] — проверено координатором лично; [S] — из исходников или документации; [О] — оценка; [Г] — гипотеза, требует проверки.

---

### 0.1. Ответы коротко

1. **V4L2.** Делается «обычный» (stateful) декодер с одним узлом `/dev/videoN`: на вход — H.264 по кадрам, на выход — кадры NV12. Такое железу и нужно: оно само разбирает поток и хранит опорные кадры. GStreamer увидит его как элемент `v4l2h264dec` [КК], и в скрипте плеера меняется одно слово. Питание включается один раз на старт потока, завершение кадра — по прерыванию вместо опроса. Порядок работ: тест восьми кадров → каркас драйвера и один кадр → полнозначный декодер → GStreamer → показ кадра напрямую из видео-слоя дисплея. До пути через GStreamer — около 5–6 недель неполного времени [О].
2. **ОЗУ.** Копировать всё в оперативную память почти нечего: базовый слой и так целиком читается при проверке перед монтированием и остаётся в кэше. Холодный старт — это в основном процессор (старт программы на 400 МГц без FPU) и борьба за занятые ядра. Что даёт эффект: держать «Настройки» заранее открытыми (0,55–0,61 с по нажатию — измерено), прогреть нужные файлы в фоне, обрезать образ и заранее собрать кэши шрифтов и значков.
3. **Загрузка и окна.** Сначала измерения: команды оболочки в USB-консоли и разбор журнала загрузчика, который уже пишет метки времени. Затем: монтировать образ сразу и проверять фоном, слой приложений одним файлом, X раньше; освободить процессоры от фоновых циклов; «Настройки» как мгновенный список; ядро с `-O2`, вытеснением и 250 Гц. Реалистично: от включения до стола около 40–60 с вместо 130 и больше, список настроек мгновенно, клик быстрее на 57 мс [О].

---

### 0.2. Единая дорожная карта

Три проекта соприкасаются в четырёх местах, поэтому порядок общий. «Декодер» можно вести параллельно: его файлы (ядро, тесты) не пересекаются с файлами рабочего стола.

| Кит | Загрузка и окна (часть III) | ОЗУ и программы (часть II) | Декодер (часть I) |
|---|---|---|---|
| **r103 — только измерения** | команды `sh` и `user` в USB-консоли; разбор журнала загрузчика; одна загрузка с `initcall_debug`; кто ест процессор в простое; холодная скорость карты | базовые замеры: байты с карты на запуск, холодный и тёплый старт программ | тест восьми кадров `sequence8` (ядро собрано, на карту не записано) |
| **r104 — путь до стола** | монтировать сразу, проверять фоном с баннером; слой приложений одним файлом; отдача карты на 1-й секунде; без selftest в загрузке | фоновый прогрев файлов — обязательный спутник этого кита: бесплатный прогрев проверкой исчезает | каркас драйвера с V4L2; прерывание и один кадр |
| **r105 — простой и отзывчивость** | пауза опроса кнопок 4 мс в тишине; прямоугольники XDamage; клик 5/15 мс; реже опрос панели и USB; один скомпилированный помощник ввода вместо двух python; без xfconf; «Настройки» списком | «Настройки» запущены заранее; обрезка образа и готовые кэши | полнозначный декодер: восемь кадров, 720p/1080p, конец потока |
| **r106 — ядро и кадр** | `-O2`, вытеснение, 250 Гц, `PERF_EVENTS`; кэшируемая запись в экран; проверка `lcd-mode rgba`; readahead | — | GStreamer вместо программного декодера (пересборка ядра общая) |
| **дальше** | такт карты 25 МГц; GEVG по карте из прошлого отчёта | полная копия образа в память — только если замер вытеснения покажет нужду | кадр напрямую в видео-слой; устойчивость к сбоям |

Одна оговорка к r104: сегодня при битом блоке стол не появляется. В новом порядке загрузка продолжится, а ошибка покажется баннером — это изменение договора, его должен одобрить владелец.

---

### 0.3. Что даёт каждый шаг

| Что | Сейчас [К] | После [О] | Чем достигается |
|---|---|---|---|
| Включение → готовый стол | ≈130–137 с (122 с от входа в ядро [К] плюс неизмеренная фаза загрузчика [Г]) | ≈60–73 с на r104; ≈40–58 с на r106 | маунт до проверки, медиа одним файлом, X раньше, помощники, ядро |
| Нажатие → «Настройки» | 18,1 с холодный запуск; 0,55 с на открытое окно | 0,55–0,61 с, если окно запущено заранее; список — мгновенно | резидентное окно или подменю |
| «Настройки» после закрытия окна | 18,1 с | 12–15 с по оценке части II; 4–8 с по более оптимистичной оценке части III | прогрев файлов, обрезка, свободные процессоры |
| Первый запуск браузера | 46,8 с | 29–38 с | прогрев файлов |
| Клик | +77 мс | +20 мс | задержки в помощнике ввода |
| Простой процессора | около 180 % одного ядра по замеру r98 (не перемеряли) | минус 60–70 % одного ядра | паузы опроса, прямоугольники вместо сравнения кадра |
| Видео | программный декодер, 144p, без звука | аппаратный декодер, 360p/480p, процессор свободен | V4L2 + видео-слой; звук — отдельная работа |

Не лечится софтом: JavaScript на 400 МГц без FPU (google.com грузится 119 с [К]), тяжёлые страницы, отсутствие L2 и FPU.

---

### 0.4. Поправки координатора к частям агентов

| Где | Написано | Как на самом деле |
|---|---|---|
| Часть I §1.1, §5.1 | элемент GStreamer `v4l2h264dec` | верно, и это легко перепутать: `v4l2h264dec` — «обычный» (stateful) декодер, plugin `v4l2`, имя строится как `v4l2%sdec` в `sys/v4l2/gstv4l2videodec.c` GStreamer 1.22 [КК]; `v4l2slh264dec` — декодер без состояния, требует Request API и нам не подходит |
| Часть I §3.2 | «кольцо дескрипторов 0x490/0x498» | проверено по коду: `z50_codec_stream(regs, index ≤ 1, input)` пишет адрес в `0x490 + 8*index`, ждёт сброса бита 0 и пишет размер (`z50_h264_regs.c:131-145`); в сессии два дескриптора `input[2]` — глубина 2, не длинное кольцо |
| Часть I §2 | таблица символов конфигурации | взята из Kconfig 4.19; переименования в 6.1 в самом отчёте помечены непроверенными — сверить при первой сборке через `make olddefconfig` |
| Часть II §3.1 | «пула декодера 320 МБ в r102 нет» | для r102 верно, но на карте сейчас декодерная сборка, где пул есть; бюджет памяти надо считать с ним |
| Часть II, часть III | взаимодействие «монтировать до проверки» и «прогрев» | оба агента указали: проверка перед монтированием бесплатно кладёт слой в кэш; без неё фоновый прогрев обязателен (учтено в §0.2) |
| Часть III §2.1 | метки загрузчика | проверено: `checkpoint` пишет номер шага и счётчик 48 МГц в отчёт и сбрасывает его в журнал (`sapp\build_sapp_linux.py:1993-2013`); чтение — запросами по 128 байт (`:1890`) |
| Часть III §2.7 | `sd_handover_ms=1000` | проверено: ограничение параметра 1000…60000 (`z50-sd-handover-time.patch:17`) |
| Часть III §4.6, §6.1 | команда `lcd-mode rgba` не действует на рабочий стол; команды `sh`/`user` | проверено: X-путь жёстко пишет `yyuv` (`xdesktop_linux.go:165`), `/run/lcd-mode` читает только меню (`menu_render_linux.go:145-150`); `xRoot` и `setpriv` уже используются (`xdesktop_linux.go:28,232`), так что команды реализуемы |
| Часть III §6.1 | команды `sh`/`user` | это оболочка с правами root по USB; консоль и так умеет писать в память и файлы, но набор — отладочный, в обычный комплект его не включать |
| Все части | эффекты и сроки | ничего не выполнялось на камере; все выигрыши — оценки от измеренных отправных точек |

---

### 0.5. Что нужно решить владельцу

1. **Набор r103 (только измерения).** Команды оболочки в консоли и разбор журналов ничего не меняют в поведении камеры. Готовить ли правки в копии дерева и кто будет применять — эта сессия или сессия декодера.
2. **Изменение договора в r104:** битый блок образа больше не останавливает загрузку — показывается баннер.
3. **«Настройки»:** держать окно запущенным заранее (плюс 15–30 МБ памяти) и дополнительно сделать список мгновенным. Я рекомендую оба варианта вместе.
4. **Декодер:** записать `sequence8` на карту и выполнить тест восьми кадров — это первый шаг проекта V4L2.
5. **Одна пересборка ядра** на `-O2`, вытеснение, 250 Гц и опции V4L2 — делать вместе, чтобы не собирать дважды.
6. **Такт карты 25 МГц** — эксперимент с риском ошибок чтения; разрешить или отложить.

---

### 0.6. Дополнение контекста (добавление к тексту из отчёта о состоянии)

```
Проект ускорения (6 декабря, вечер) — отчёт isledovania\2026-12-06-UI-SPEED-DESIGN-ITOGI-RU.md.
Три проекта: V4L2-интерфейс декодера, перенос вызываемого в ОЗУ, загрузка камеры и окна.
Порядок: r103 — только измерения (команды sh/user в USB-консоли, разбор BOOTLOG.BIN,
initcall_debug, срез CPU); r104 — монтировать до проверки (проверка фоном с баннером),
медиа-слой одним файлом, sd_handover_ms=1000, без testcpus, фоновый прогрев файлов;
r105 — пауза опроса кнопок 4 мс, прямоугольники XDamage (файл damage: u32 head + кольцо
по 16 Б), клик 5/15 мс, один C-хелпер zinput вместо 2×python3, без xfconf, «Настройки»
списком и с предзапуском; r106 — ядро -O2/PREEMPT_VOLUNTARY/HZ_250/PERF_EVENTS, кэшируемый
LCD + cacheflush, lcd-mode rgba в X-пути. Декодер: stateful M2M V4L2 в
drivers/media/platform/nikon/z50-h264/, GStreamer-элемент v4l2h264dec, затем кадр напрямую
в видео-слой. Всё — оценки, на камере ничего не проверялось; нужны решения из §0.5 отчёта.
```

---



---

## Часть I. Проект V4L2-интерфейса декодера H.264 — отчёт агента V1 (дословно)

> Приведён дословно; расхождения с проверкой координатора перечислены в §0.4.

# V1: теория — как сделать V4L2 для аппаратного H.264-декодера Nikon Z50

Дата: 2026-12-06. Автор: агент V1 (дизайн-раунд). Задача: спроектировать стандартный V4L2 stateful-интерфейс
над драйвером декодера `nikon,z50-h264` (0x24070000). Создан один файл: этот отчёт; ничего вне
[`Z:\proshivka\isledovania\2026-12-06-ui-speed-design\V1-v4l2\`](2026-12-06-ui-speed-design/V1-v4l2/).
Пометки: [К] — подтверждено камерным логом/файлом (путь:строка); [S] — из исходников (путь:строка);
[О] — оценка с арифметикой; [Г] — гипотеза/не проверено.

## Сводка

1. API — **stateful m2m-декодер** (`V4L2_CAP_VIDEO_M2M_MPLANE`, один `/dev/videoN`): OUTPUT = AnnexB
   по кадру, CAPTURE = NV12; контракт знают GStreamer (`v4l2h264dec`), ffmpeg (`h264_v4l2m2m`), mpv.
   Свой ioctl-девайс отвергнут. Железо совпадает с контрактом: декодер сам парсит поток и держит DPB.
2. Драйвер — в `drivers/media/platform/nikon/z50-h264/`; из allnoconfig нужны `MEDIA_SUPPORT`,
   `MEDIA_CAMERA_SUPPORT`, `VIDEO_DEV`, `V4L2_MEM2MEM_DEV`, `VIDEOBUF2_*` (DMA_CONTIG); CMA не нужен.
3. CAPTURE: vb2 через `vb2_dma_contig` — буфер и есть банк (pitch=ALIGN(w,128), chroma=pitch*h);
   OUTPUT: vb2-буферы = дескрипторы входного кольца {адрес, размер} (0x490/0x498), без копирования.
4. Планировщик: `v4l2_mem2mem` + прерывание SPI 78 вместо опроса; кадровый цикл — неблокирующий
   автомат OPEN→ACK→SELECT→ACK→SUBMIT→FRAME_READY на workqueue.
5. Питание — один цикл на первый STREAMON, гасим на финальном STREAMOFF; pm_uncertain → dead до ребута.
6. Zero-copy: адрес кадра — приватный ioctl `Z50_BANK_INFO`; видео-слой программирует Go (/dev/mem,
   LIDT=0x00034204, LIBCTL-флип по vsync), UI — прозрачный RGBA поверх видео.
7. Шаги: (1) 8-кадровый sequence8 на камере (порядок банков; [К ST1:5]); (2) media-дерево + vb2/m2m +
   IRQ, один кадр через v4l2-ctl; (3) `v4l2h264dec` вместо `avdec_h264` в `lcd_video.py:39-42`.

---

## 1. Выбор API

### 1.1 Потребители и альтернативы

- GStreamer из python (`lcd_video.py:39-42` — сейчас `avdec_h264`) требует элемент с известным именем;
  в Debian bookworm armel есть GStreamer 1.22 с `v4l2h264dec` [К ITOGI:51]. mpv 0.35.1 и ffmpeg 5.1.9
  говорят только на stateful m2m (`h264_v4l2m2m`) [К ITOGI:52,143]. Go-приложение использует GStreamer
  как движок (кадры через appsink), физический адрес — приватным ioctl (§3.3).
- Декодер **сам** парсит поток: сток подаёт CPU-разобранный AnnexB по кадру в кольцо VCPB (до 32
  банков), блок сам разбирает SPS/PPS/срезы и держит опорные кадры [К ITOGI:60-62,280] — это точное
  определение stateful-декодера. Отвергнуто: **свой ioctl-девайс** (свой элемент ~1000 строк C,
  ffmpeg/mpv отпадают), **stateless Request API** (нужен CPU-парсер SPS — нет кода и нет нужды),
  **DMA-heap** (не решает форматы/очереди/EOS).
- Решение: один video-узел, `device_caps = V4L2_CAP_VIDEO_M2M_MPLANE | V4L2_CAP_STREAMING`;
  OUTPUT `V4L2_PIX_FMT_H264` (AnnexB, один AU на буфер), CAPTURE `V4L2_PIX_FMT_NV12` (single-plane,
  обоснование против NV12M в §3.2).

### 1.2 Эталонные драйверы (локальное дерево)

Полное `drivers/media` есть в `Z:\proshivka\mv10\sources\hypoxic_GP2-linux-4.19.124` (проверено ls;
`linux-mainline-milbeaut` — набор отдельных файлов, не дерево). Шаблоны:
- `drivers/media/platform/coda/coda-common.c` — тот же класс железа (кольцо битстрима + банки + IRQ):
  `coda_ioctl_ops` :1160, `coda_device_run` :1204, `coda_job_ready` :1253, `coda_queue_setup` :1396;
- `drivers/media/platform/samsung/s5p-mfc/s5p_mfc_dec.c` — stateful MPLANE (форматы, события);
- `include/media/v4l2-mem2mem.h`: `struct v4l2_m2m_ops {device_run, job_ready, job_abort}` :44-48,
  `v4l2_m2m_init` :324, `v4l2_m2m_ctx_init` :363, `v4l2_m2m_job_finish` :177, `v4l2_m2m_buf_done` :181.
Документ stateful-контракта (`dev-decoder.rst`) в 4.19 отсутствует — есть лишь `vidioc-decoder-cmd.rst`
[S]; контракт описываем по коду coda/s5p-mfc и практике mainline 6.1 [Г].

## 2. Конфигурация ядра 6.1 (от allnoconfig) и место в дереве

| Символ | Зачем | Опора (4.19 Kconfig; в 6.1 то же, кроме `VIDEO_V4L2`→`VIDEO_DEV` в 5.16 [Г]) |
|---|---|---|
| `MEDIA_SUPPORT=y` | вход в media | drivers/media/Kconfig:16-22 (`depends HAS_IOMEM`) |
| `MEDIA_CAMERA_SUPPORT=y` | открывает VIDEO_DEV | drivers/media/Kconfig:118-122 |
| `VIDEO_DEV=y` | V4L2 core | drivers/media/Kconfig:118 (в 4.19 auto-select `VIDEO_V4L2`) |
| `V4L2_MEM2MEM_DEV=y` | v4l2-mem2mem.ko | drivers/media/v4l2-core/Kconfig:44-46 (`depends VIDEOBUF2_CORE`) |
| `VIDEOBUF2_CORE=y` | vb2 | common/videobuf2/Kconfig:1-4 (`select DMA_SHARED_BUFFER`) |
| `VIDEOBUF2_V4L2=y` | связка vb2↔v4l2 | drivers/media/v4l2-core/Kconfig:10 |
| `VIDEOBUF2_MEMOPS=y` | mem_ops | common/videobuf2/Kconfig:9-11 |
| `VIDEOBUF2_DMA_CONTIG=y` | contig-аллокатор буферов | common/videobuf2/Kconfig:13-17 |
| `CONFIG_VIDEO_Z50_H264=y` | наш драйвер | свой Kconfig (§2.2) |

Не нужны: `MEDIA_CONTROLLER`, `VIDEO_V4L2_SUBDEV_API`, `DVB_CORE`, `VIDEOBUF2_VMALLOC`, `V4L2_FWNODE`,
`DMA_CMA` — пул DT уже даёт `dma_alloc_coherent` из `h264_pool` (`layout_4k=verified` [К ST1:44]).

Место в дереве и сборка. Сегодня: `cp` в `drivers/soc` + `obj-y` (h264-probe.sh:20-23). Для V4L2 переносим
в media — `drivers/soc` не место для v4l2-устройств, m2m-каркас зависит от media-символов:

```
drivers/media/platform/nikon/Kconfig
drivers/media/platform/nikon/Makefile                     # obj-$(CONFIG_VIDEO_Z50_H264) += z50-h264/
drivers/media/platform/nikon/z50-h264/Kconfig:
    config VIDEO_Z50_H264
        tristate "Nikon Z50 hardware H.264 decoder"
        depends on VIDEO_DEV && OF
        select V4L2_MEM2MEM_DEV
        select VIDEOBUF2_DMA_CONTIG
drivers/media/platform/nikon/z50-h264/Makefile
drivers/media/platform/nikon/z50-h264/z50_h264_v4l2.c     # platform driver + v4l2 + vb2 + m2m
drivers/media/platform/nikon/z50-h264/z50_h264_regs.c/.h, z50_h264_pm.c  # слой регистров + питание
```

В `drivers/media/platform/Kconfig`/`Makefile` добавить `source`/`obj-$(CONFIG_VIDEO_Z50_H264) += nikon/`
(там алфавитный список вендоров [Г]). Правки `h264-probe.sh`: копировать в новый каталог,
`obj-$(CONFIG_VIDEO_Z50_H264) += z50_h264_regs.o z50_h264_v4l2.o z50_h264_pm.o`, блок §2 в
`z50-sapp.config`, `make olddefconfig` перед Image. DT менять не надо: узел `video-codec@24070000`
(4 окна reg, `interrupts = <0 78 4>`, `memory-region`) уже есть [К board.dts:63-70]. Sysfs-атрибуты
тестов (`test_core`, `frame_samples`, …) сохраняем в новом драйвере до M3 — они работают по USB-консоли
[К ST1:101-115], удаляем после M3.

## 3. Дизайн драйвера

### 3.1 Слои

userspace `v4l2h264dec`/`v4l2-ctl`/Go (+ioctl Z50_BANK_INFO) → kernel: v4l2 ioctl ops → vb2
(OUTPUT H264 / CAPTURE NV12) → `v4l2_mem2mem` (job_ready/device_run, v4l2-mem2mem.h:44-48) → z50 job
автомат (workqueue, шаг по completion от IRQ) → `z50_h264_regs.c` (существующий слой регистров) +
`z50_h264_pm.c` (PD1/CLKSTOP/ресурсные линии, mutex) → железо: Ribery 0x24070000, IRQ SPI 78,
PD1 0x04287000, CLKSTOP 0x04280080 биты 6-8, res 0x04281000.
Декодер один (сток: пул контекстов dec+enc [К ITOGI:412]); m2m-ядро само сериализует job'ы
(`v4l2_m2m_job_finish` → следующий, v4l2-mem2mem.h:28-40) — очередей контекстов не нужно.

```c
enum z50_state { Z50_IDLE, Z50_OPEN, Z50_RUNNING, Z50_DRAINING, Z50_RES_CHANGE, Z50_DEAD };
struct z50_ctx {                          /* на open() */
    struct v4l2_fh fh;  struct z50_dev *dev;
    struct v4l2_m2m_ctx *m2m;             /* v4l2_m2m_ctx_init */
    enum z50_state state;
    u32 bytesperline, chroma_off, coded_w, coded_h;    /* chroma_off = bytesperline*h */
    struct vb2_v4l2_buffer *ring[2];      /* OUTPUT-дескрипторы в полёте (слоты 0/1) */
    unsigned int ring_wr, ring_rd;        /* FIFO; кадры завершаются в порядке декодирования */
    bool eos;  spinlock_t lock;
};
struct z50_dev {
    void __iomem *codec, *pm, *lines, *gate;      /* 4 окна reg [S board.dts:65-66] */
    int irq;
    struct mutex pm_lock, instance_lock;
    bool powered, pm_uncertain, dead;
    unsigned int power_refs, held_capture;
    struct v4l2_device v4l2; struct video_device vfd; struct v4l2_m2m_dev *m2m_dev;
    struct workqueue_struct *wq; struct work_struct work;
    struct completion irq_done; struct z50_codec_session sess;  /* regs.h:50-56 */
    /* work 2x12МиБ (regs.h:29) + 4КиБ patch-таблица (regs.c:115) аллоцируются в probe;
       слово после стоковых коэффициентов — RTOS-адрес, не реплицировать (regs.h:32-33) */
};
```

### 3.2 Очереди и память

**CAPTURE = NV12 single-plane.** `sizeimage = bytesperline*height*3/2`, `bytesperline = ALIGN(width,128)`
(ширина на 128, строки на 32 [S ITOGI:97]; `width=((0xd08>>8&255)+1)*16`, `height=((0xd08&255)+1)*16`
[S regs.c:300-301]). `mem_ops = &vb2_dma_contig_memops`: каждый CAPTURE-буфер аллоцируется из
`h264_pool` одним непрерывным куском — **буфер = банк**. Раскладка NV12 (Y, затем интерливнутый CbCr)
совпадает с банком бит-в-бит: chroma-offset = `bytesperline*height` пишется в 0x4d4 раз на сессию
[S regs.c:190]. NV12M не нужен: он предполагает два независимых выделения, а у нас C обязан лежать на
фиксированном смещении внутри банка. Ограничения `validate_session` [S regs.c:154-183]: bank_count ≤ 30
(клампим REQBUFS), одинаковый pitch у всех банков (следует из одного формата очереди), банки не
пересекаются с input/work (аллокатор пула даёт непересекающиеся куски), высота кратна 16 (МБ-единицы).
Бюджет пула 320 МиБ [К board.dts:18]: work 24 МиБ + таблица; на банки ~290 МиБ ≈ 23 банка UHD
(12 441 600 Б) [О]; `min_buffers_needed = 4` (показ + DPB [Г]).

**OUTPUT = дескрипторы кольца, без копирования.** Вход железа — не "два фиксированных банка", а кольцо
дескрипторов {адрес, размер}: `z50_codec_stream(regs, i, input)` пишет `0x490+8*i = dma_base` (строб +
опрос бита 0), `+4 = bytes` [S regs.c:131-145]; сток вёл до 32 VCPB по кадру [К ITOGI:60]. Валидация
допускает **любые** непересекающиеся с банками/work адреса [S regs.c:165-180] — OUTPUT-буфер vb2 (уже
с AU от h264parse) отдаётся железу нулевым копированием. Тестовый драйвер заливал весь клип в два
64 МиБ-сегмента — работало [К ST1:44]; подача дескриптора **во время** декодирования (после события
"буфер свободен") — поведение стока (`h264_decode_set_vcpb` [К ITOGI:60]), но через наши 0x490-стробы
не проверена [Г] — первый пункт верификации M2. Fallback без смены семантики кольца: драйвер копирует
AU в свои 2×64 МиБ слэба и ставит дескриптор на адрес в слэбе (1 МиБ/с при 1080p30 ≈ 4-8 Мбит/с —
ничтожно на A7 [О]). `sizeimage` OUTPUT = 8 МиБ (худший AU 4K: HC06TEST.264 целиком 6.9 МиБ [К ST1:76]).

**Статус 0xc28 (raw), сводка**

| raw бит | смысл | основание |
|---|---|---|
| 7 | SLOT_ACK | [К ST1:31 events=0x80/0x880] |
| 11 | FRAME_READY | [К ST1:31] |
| 13 / 14 | DECODE_ERROR / AXI_ERROR | [S regs.h:22-23; ITOGI:416-417] |
| 9,12 / 10,15 | "буфер 0/1 свободен" | [О — обратное преобразование `normalize_irq` (raw i → 31-i, regs.c:275-284) стоковых битов 19/22 и 16/21 (ITOGI:415-416); на камере не видели] |

Ключ: `normalize_irq` зеркалит биты 4..20 (31-i) — "бит 20 = FRAME_DECODED" стока [К ITOGI:414] и наш
raw бит 11 — одна линия событий в двух нумерациях.

### 3.3 Zero-copy: как userspace узнаёт адрес банка

Стандартного способа получить физический адрес v4l2-буфера нет; DMA-heap для нашего пула не
зарегистрирован. Решение — приватный ioctl через `.vidioc_default`:

```c
#define VIDIOC_Z50_BANK_INFO  _IOWR('Z', 0x80, struct z50_bank_info)
struct z50_bank_info { __u32 index;          /* CAPTURE buffer index */
                       __u64 y_phys, c_phys; /* c = y + bytesperline*h (LYSA/LCSA видео-слоя) */
                       __u32 pitch, width, height, bytesused; };
```

Буферы идентично-маппированы (DMA-адрес = физический, 32 бита; правило identity-DMA уже проверено
[S platform.c:702]).

### 3.4 Планировщик: v4l2_mem2mem + IRQ SPI 78

- `job_ready` (v4l2-mem2mem.h:44-48): OUTPUT и CAPTURE готовы, сессия сконфигурирована, питание
  включено, слот кольца свободен, `held_capture < bank_count` (back-pressure §4.2).
- `device_run` (шаблон coda-common.c:1204): только `queue_work()` — из атомного контекста нельзя.
- **Прерывание SPI 78** вместо опроса: DT уже даёт `interrupts = <0 78 4>` [К board.dts:68]. hardirq:
  `raw = readl(0xc28); writel(raw, 0xc30);` — это и есть ACK [S regs.c:268-273] — затем
  `complete(&irq_done)`; весь автомат — в workqueue. Параметр `poll_mode=1` — аварийный путь (опрос
  0xc28 каждые 50-100 мкс, как в тестах [К ST1:75]). IRQ никогда не использовался [К ST1:21] —
  маска 0xc24 (0x1ffeb0 [S regs.c:43,247]) и полярность проверяются в M2.

**Кадровый автомат.** Проверенный протокол [К ST1:31; S regs.c:219-266; ST1:73]: `start_first` (конфигурация + открытие
сессии: 0x440=0x7f000000, 0xc00=0x1000, 0xc24=0x1ffeb0, 0x464=0, конфиг, 0x454=2) → ждём SLOT_ACK →
`select_picture` (0xc00=0x1000, 0x464=0, 0x454=1) → ждём следующий SLOT_ACK → `submit_picture`
(0xc00=0x4000) → ждём FRAME_READY → кадр в банке `0xfc0&31`, размеры 0xd08, chroma 0x4d4.
Неуспех 18:27 против успеха 19:22 — логи одного дня [К ST1:30-31]. Закрытие слота: 0x1000 / 0x10 в
0x464 / 0x454=1 / 0x8000 [S platform.c:450-454]. Скелет автомата — §8.3.

### 3.5 Питание/клоки/ресурсы: один цикл на STREAMON

Порядок и правила переносим из проверенного `z50_core_cycle` [S platform.c:508-581]:
1. Проверка idle PM-контроллера **перед каждым захватом**: `0x04287000 = 3110/0/1/3c`, ресурсные линии
   читаются все "1" (0x04281040 & 0xd0000000), стробы биты 6-8 стоят [S platform.c:517-521; К ST1:122];
   не idle → `-EBUSY` (LCD-инициализатор владеет тем же контроллером [К ST1:119]).
2. Захват: acquire ресурсных линий (0x04281000 +0x240, биты 28/30/31) → клоки (CLKSTOP 0x04280080
   биты 6-8, **только RMW этих битов** [S regs.c:56-65]) → PD1 on (submit/ack [S regs.c:84-99]) →
   `z50_codec_reset` + флаги 0x4f0 0x0→0xf [К ST1:28].
3. Момент перехода: **первый STREAMON** (оба потока); гасим на последнем STREAMOFF и release всех fh.
   Между кадрами питание не трогаем: цикл PD1 — секунды [К ST1:28], декод кадра — сотни мс [О].
4. Выключение в обратном порядке с верификацией возврата [S platform.c:555-571].
5. **pm_uncertain** [S platform.c:576-580,641-643]: незавершённый переход → `dev->dead = 1`; все
   ioctl/queue/IRQ → `-EIO` до ребута; DMA-области не освобождать до reboot ("поздняя транзакция
   не должна дойти до нового владельца").
6. `pm_lock` сериализует переходы; STREAMON раньше lcd-init → `-EBUSY` (тесты ждут lcd-init PASS
   [К ST1:101-104]).

### 3.6 Таймауты без ребута

| Фаза | Дедлайн | Действие |
|---|---|---|
| PD1 переход | 100 мс poll [S platform.c:163] | pm_uncertain → dead |
| patch (0xc20 бит 4) | 20 мс [S regs.c:19] | stop+reset, 1 retry, потом dead |
| SLOT_ACK после select/submit | 200 мс [Г] | закрытие слота + reset [S platform.c:450-454], буферы ERROR |
| FRAME_READY | 1000 мс [S platform.c:390] | как выше; повторный сбой → dead |
| STREAMOFF/STOP | 500 мс [Г] | stop 0x8000 + reset + power off |

"Submission timeout требует восстановления, прежде чем буферы можно освободить" [S regs.h:46-49] —
vb2-буферы возвращаем ERROR только после успешного reset+recovery.

## 4. Протокольные вопросы

### 4.1 Порядок декодирования vs показа, B-кадры

Железо выдаёт FRAME_DECODED по факту декодирования; reorder по PTS делает софт (в стоке — DISP-задача
`h264_decode_search_display_index` [К ITOGI:263]). Контракт V4L2 совпадает: CAPTURE — в порядке
декодирования, показ reorder'ит плеер. MP4-сэмплы идут в DTS-порядке, декодер завершает кадры в
порядке очереди дескрипторов → CAPTURE получает timestamp соответствующего OUTPUT-буфера (FIFO).
Для IPPP точно; для B-кадров [Г] — проверить клипом (M3). 8-кадровый HC06TEST.JSON (8 AU, эталонные
sha256 по кадрам [К ST1:7]) закрывает порядок/тайминги для IPPP.

### 4.2 Когда CAPTURE/OUTPUT можно переиспользовать

- **OUTPUT**: свободен после события "буфер N пуст" (raw биты 9/10/12/15 [О §3.2, подтвердить в M0]);
  драйвер делает `v4l2_m2m_buf_done(OUTPUT, DONE)`, слот освобождается, в следующий submit ставится
  новый дескриптор.
- **CAPTURE**: банк выбирает **само** железо (`0xfc0&31` [S regs.c:294]); DPB живёт в этих же банках
  [К ITOGI:62], поэтому пока userspace держит буфер, железо может его переиспользовать. Защита:
  (1) `job_ready` требует `held_capture < bank_count` — back-pressure вместо порчи буфера (GStreamer
  возвращает буферы сразу после рендера, stalls кратковременны); (2) если выбор банка циклический
  (проверить M0), стелем подачу, пока банк `(last_bank+1) % n` у userspace [Г]. Минимум CAPTURE для
  B-потока: число ссылок из SPS + 2 [Г]; клампинг через `min_buffers_needed`.

### 4.3 EOS и flush

`VIDIOC_DECODER_CMD(V4L2_DEC_CMD_STOP)` → доедаем OUTPUT, аппаратный флаш, все CAPTURE выдаются,
последний с `V4L2_BUF_FLAG_LAST`, событие `V4L2_EVENT_EOS` (шаблон coda-common.c:870-896). Аппаратный
флаш по стоку `0x104D5AF8`: `0xC00=0x800` → poll `0xFC0` бит 24 → банк → `0xC00=0x1000` [К ITOGI:418];
0x2000/0x4000 — флаш, разница не ясна [Г, M3]. OUTPUT-буфер с `bytesused==0` также считаем EOS.

### 4.4 Смена разрешения, выравнивания, флаги

- Новые 0xd08 ≠ текущие → выдать текущий кадр, `V4L2_EVENT_SOURCE_CHANGE` + `V4L2_BUF_FLAG_LAST`,
  состояние `Z50_RES_CHANGE`, userspace пере-REQBUFS (стандарт mainline [Г, шаблон s5p-mfc]).
- Выравнивания/размеры [О]: `bytesperline = ALIGN(w,128)`, height кратно 16; 720x480 → 768x480,
  sizeimage 552 960; 1080p → 1920x1088, 3 145 728; UHD → 3840x2160, 12 441 600. Мелкие клипы: банки
  крупнее нужного — не проблема; клампим `num_buffers` бюджетом пула.
- Crop: 0xd08 даёт **кодированный** размер в МБ, видимый размер железо не отдаёт → кропит показ
  (размер от qtdemux/h264parse); если будут мусорные края — V4L2_SEL_TGT_CROP + парсер SPS [О].
- Флаги CAPTURE: `V4L2_BUF_FLAG_LAST` (EOS/RES_CHANGE), `V4L2_BUF_FLAG_ERROR` при raw 13/14
  (нормализованные 18/17 [О §3.2]); timestamps копируем из OUTPUT (правило stateful-контракта [Г]).

## 5. Userspace

### 5.1 GStreamer

Элемент stateful-декодера из gst-plugins-good: `v4l2h264dec` (device=/dev/video0). Проверки на камере
[Г — элемент есть в 1.22 armel, К ITOGI:51]: (1) `gst-inspect-1.0 v4l2h264dec` — ожидаем sink
`video/x-h264, stream-format=byte-stream, alignment=au`; src `video/x-raw, format=NV12`; (2)
`v4l2-ctl -d /dev/video0 --all` (FORMATS OUT/IN = H264/NV12); (3) дым `gst-launch-1.0 filesrc
location=… ! qtdemux ! h264parse ! v4l2h264dec ! fakesink sync=false`; (4) `v4l2-compliance -d
/dev/video0` — частичный проход ожидаем, чинить по списку.

### 5.2 Минимальное изменение lcd_video.py

Строки 39-42 [S lcd_video.py:39-42]: заменить декодер, остальной тракт не трогать:

```python
dec = "v4l2h264dec" if os.path.exists("/dev/video0") else "avdec_h264 max-threads=2"
pipeline = parse(f"filesrc name=file ! qtdemux ! h264parse ! {dec} "
                 "! videoscale method=0 add-borders=true ! videoconvert "
                 "! video/x-raw,format=NV16,width=384,height=256,pixel-aspect-ratio=1/1,colorimetry=bt601 "
                 "! appsink name=out sync=true max-buffers=1 drop=true", ...)
```

NV12→NV16 384x256 — дешёвая конверсия малого кадра [О]; декод UHD уходит из CPU [Г ITOGI:48].
Альтернативы: ffmpeg `-hwaccel h264_v4l2m2m` — дым-тест [К ITOGI:143]; mpv `--hwdec=v4l2m2m-copy`
(+0.13-0.2 ядра [Г ITOGI:52]); нативный Go-клиент — финальная цель, не первый шаг.

### 5.3 Zero-copy показ: кто программирует видео-слой

Без нового DRM-драйвера, разделение как в стоке:
- **Go-приложение** программирует L-слой через /dev/mem (как сейчас UI-плоскость): `LIDT 0x20144200 =
  0x00034204` (IFMT=4 YCC420 RP8) [Г ITOGI:325], `LISIZE 0x20144204`, двойной буфер `LYSA[0/1]
  0x20144210/18`, `LCSA[0/1] 0x20144220/28`, strides `0x20144240/50`, флип `LIBCTL 0x20144260`
  (IBEN=1, IBSET) по vsync-флагу `INTF 0x20145214` бит 16 [К ITOGI:303-313,342]; скейлер
  `0x20144400-0C` (1080p→720x480 = M/N 3/8 [Г ITOGI:334]); физадреса — ioctl Z50_BANK_INFO (§3.3).
- **UI → прозрачность**: `lcd-mode rgba` (проверка в наборе [К ITOGI:41]); при активном видео Go не
  рисует фон (только элементы); смешение LALP 0x20144500 / BLDCTL 0x20145480 [К ITOGI:342]; при
  остановке — вернуть фон (LALP=0).
- Тик показа: кадры через appsink; Go на каждый кадр пишет LYSA/LCSA чужого банка и флипает LIBCTL по
  vsync. Путь "GStreamer → наш sink-элемент на C, который сам DQBUF+Z50_BANK_INFO+LAYER" (~300 строк
  [О]) — вариант M5.

## 6. Аудио — вне объёма

Аудио-драйвера нет [К ST1:138]. Контракт: PTS идут из контейнера через OUTPUT/CAPTURE без пересчёта;
до появления ALSA мастер-часы — видео (appsink sync=true [S lcd_video.py:42]), после — мастер аудио
(стандарт GStreamer). Ничего в V4L2-драйвере для аудио не требуется.

## 7. Пошаговый план

| # | Миля | Содержание | Тест | Оценка | Риски |
|---|---|---|---|---|---|
| M0 | 8 кадров на камере | kit sequence8 готов, не записан [К ST1:5]; логировать raw 0xc28 по кадрам | `test_h264_power_usb.py --sequence` vs HC06TEST.JSON | 1-2 дня | порядок банков и buffer-free биты [О §3.2] не подтвердятся |
| M1 | media-каркас | перенос в platform/nikon, Kconfig/Makefile, v4l2+vb2+m2m без железа; sysfs-тесты сохранить | QEMU: /dev/video0, v4l2-ctl --all; Unicorn-стенд зелёный | 3-5 дней | 6.1-renames VIDEO_DEV [Г]; вставка в platform/Kconfig |
| M2 | IRQ + PM + один кадр | request_irq SPI 78, PM-цикл на STREAMON/OFF, dead-политика, enqueue AU во время декода | камера: 1 кадр через v4l2-ctl --stream-mmap, сравнение с эталоном; poll_mode fallback | 1 нед | IRQ не приходит (маска/полярность); runtime-дескриптор не принимается → слэб-fallback §3.2 |
| M3 | Полный stateful | кольцо без копирования, back-pressure, EOS/flush, SRC_CHANGE, клампы пула | камера: 8 кадров, 720p/1080p клипы, EOS-тест, v4l2-compliance | 1-2 нед | bank-порядок/B-кадры (§4.1-4.2), флаш 0x2000/0x4000 |
| M4 | GStreamer | замена в lcd_video.py, gst-inspect-проверки, замер CPU | камера: MP4 1080p играет, perf frames=… | 3-5 дней | капсы stream-format/alignment |
| M5 | Zero-copy дисплей | ioctl Z50_BANK_INFO + Go L-слой + RGBA-UI + vsync-флип | камера: видео под интерфейсом без tear'ов | 1 нед | LIDT=0x00034204 [Г], альфа-режим |
| M6 | Хардненинг | таймауты/восстановление, pm_uncertain, long-run 30 мин, ошибочные клипы | камера: стоп/старт x20 без ребута | 1 нед | зависание шины при неподтактовом ядре |

Итого до GStreamer-пути ~5-6 недель неполного времени [О; ср. ITOGI §6 [К ITOGI:486]].

## 8. Скелеты кода (НЕ компилировались — отправная точка)

### 8.1 probe

```c
/* z50_h264_v4l2.c - sketch */
static int z50_probe(struct platform_device *pdev)
{
    struct z50_dev *dev;
    int ret;
    dev = devm_kzalloc(&pdev->dev, sizeof(*dev), GFP_KERNEL);
    if (!dev) return -ENOMEM;
    dev->dev = &pdev->dev;
    platform_set_drvdata(pdev, dev);
    dev->codec = devm_platform_ioremap_resource_byname(pdev, "codec");
    dev->pm    = devm_platform_ioremap_resource_byname(pdev, "pmu");
    dev->lines = devm_platform_ioremap_resource_byname(pdev, "resources");
    dev->gate  = devm_platform_ioremap_resource_byname(pdev, "clock-stop");
    if (IS_ERR(dev->codec) || IS_ERR(dev->pm) || IS_ERR(dev->lines) || IS_ERR(dev->gate))
        return -ENODEV;
    ret = dma_set_mask_and_coherent(&pdev->dev, DMA_BIT_MASK(32));
    if (ret) return ret;
    ret = of_reserved_mem_device_init(&pdev->dev);   /* h264_pool -> dma_alloc_coherent */
    if (ret) return dev_err_probe(&pdev->dev, ret, "dma pool\n");
    dev->irq = platform_get_irq(pdev, 0);
    if (dev->irq < 0) return dev->irq;
    mutex_init(&dev->pm_lock);
    mutex_init(&dev->instance_lock);
    init_completion(&dev->irq_done);
    INIT_WORK(&dev->work, z50_job_work);
    dev->wq = alloc_workqueue("z50-h264", WQ_UNBOUND | WQ_HIGHPRI, 1);
    ret = z50_alloc_globals(dev);      /* 2x12MiB work + 4KiB table, как platform.c:302-347 */
    if (ret) goto err_wq;
    ret = z50_pm_init(dev);            /* только проверка idle-состояния, без переходов */
    if (ret) goto err_globals;
    if (!poll_mode) {
        ret = request_irq(dev->irq, z50_isr, 0, "z50-h264", dev);
        if (ret) goto err_globals;
    }
    v4l2_device_register(&pdev->dev, &dev->v4l2);
    dev->vfd = z50_vfd_template;       /* fops: v4l2_fh open/release; poll */
    dev->vfd.v4l2_dev = &dev->v4l2;
    dev->vfd.ioctl_ops = &z50_ioctl_ops;
    dev->vfd.device_caps = V4L2_CAP_VIDEO_M2M_MPLANE | V4L2_CAP_STREAMING;
    dev->vfd.lock = &dev->instance_lock;
    ret = video_register_device(&dev->vfd, VFL_TYPE_VIDEO, -1);
    if (ret) goto err;
    return 0;
err: /* unwind: v4l2_device_unregister, z50_free_globals, destroy_workqueue */
    return ret;
}
/* remove: video_unregister_device; free_irq; z50_pm_force_off при powered (с верификацией,
   иначе dead); z50_free_globals; destroy_workqueue; v4l2_device_unregister;
   of_reserved_mem_device_release. */
```

### 8.2 vb2 ops и ioctl ops

```c
static int z50_queue_setup(struct vb2_queue *q, unsigned int *num_buffers,
                           unsigned int *num_planes, unsigned int sizes[],
                           struct device *alloc_devs[])
{
    struct z50_ctx *ctx = vb2_get_drv_priv(q);

    *num_planes = 1;
    if (q->type == V4L2_BUF_TYPE_VIDEO_OUTPUT_MPLANE) {
        sizes[0] = max_t(u32, sizes[0], Z50_OUT_MAX_AU);          /* 8 MiB */
        *num_buffers = clamp_t(u32, *num_buffers, 2, Z50_RING_MAX);
    } else {                              /* CAPTURE: буфер = банк; лимит 30 банков + бюджет пула */
        sizes[0] = max_t(u32, sizes[0], z50_cap_sizeimage(ctx));
        *num_buffers = min_t(u32, *num_buffers, z50_cap_buffer_max(ctx));
    }
    return 0;
}

/* .buf_prepare: OUTPUT 0 < payload <= Z50_OUT_MAX_AU (один AU); CAPTURE size >= sizeimage */
static void z50_buf_queue(struct vb2_buffer *vb)
{
    struct z50_ctx *ctx = vb2_get_drv_priv(vb->vb2_queue);
    struct vb2_v4l2_buffer *vbuf = to_vb2_v4l2_buffer(vb);

    spin_lock(&ctx->lock);
    if (vb->type == V4L2_BUF_TYPE_VIDEO_OUTPUT_MPLANE) {
        if (!vb2_get_plane_payload(vb, 0)) {          /* EOS-маркер */
            ctx->eos = true;
            v4l2_m2m_buf_done(vbuf, VB2_BUF_STATE_DONE);
        } else {
            z50_ring_push(ctx, vbuf);                 /* FIFO дескрипторов */
        }
    } else {
        /* CAPTURE: банк уже зарегистрирован таблицей сессии (STREAMON) */
        z50_capture_ready(ctx, vbuf);
    }
    spin_unlock(&ctx->lock);
    v4l2_m2m_try_schedule(ctx->m2m);
}
static const struct vb2_ops z50_vb2_ops = {
    .queue_setup        = z50_queue_setup,
    .buf_prepare        = z50_buf_prepare,   /* см. проверку в комментарии выше */
    .buf_queue          = z50_buf_queue,
    .start_streaming    = z50_start_streaming,   /* оба потока: pm_get + configure_session */
    .stop_streaming     = z50_stop_streaming,    /* stop 0x8000; буферы DONE/ERROR */
    .wait_prepare       = vb2_ops_wait_prepare,
    .wait_finish        = vb2_ops_wait_finish,
    .min_buffers_needed = 4,
};
static const struct v4l2_ioctl_ops z50_ioctl_ops = {
    .vidioc_querycap              = z50_querycap,
    /* форматы: enum/g/s/try_fmt для vid_out (V4L2_PIX_FMT_H264) и vid_cap (V4L2_PIX_FMT_NV12,
       bytesperline=ALIGN(w,128)) */
    .vidioc_reqbufs               = v4l2_m2m_ioctl_reqbufs,
    .vidioc_querybuf              = v4l2_m2m_ioctl_querybuf,
    .vidioc_qbuf                  = v4l2_m2m_ioctl_qbuf,
    .vidioc_dqbuf                 = v4l2_m2m_ioctl_dqbuf,
    .vidioc_expbuf                = v4l2_m2m_ioctl_expbuf,
    .vidioc_streamon              = v4l2_m2m_ioctl_streamon,
    .vidioc_streamoff             = v4l2_m2m_ioctl_streamoff,
    .vidioc_decoder_cmd           = z50_decoder_cmd,       /* V4L2_DEC_CMD_STOP/START */
    .vidioc_try_decoder_cmd       = v4l2_m2m_ioctl_try_decoder_cmd,
    .vidioc_subscribe_event       = z50_subscribe_event,   /* EOS + SOURCE_CHANGE */
    .vidioc_unsubscribe_event     = v4l2_event_unsubscribe,
    .vidioc_default               = z50_default_ioctl,     /* VIDIOC_Z50_BANK_INFO */
};
```

### 8.3 Автомат job (неблокирующий, шаг по IRQ)

```c
enum z50_phase { Z50_IDLE, Z50_PWR_ON, Z50_RESET, Z50_PATCH, Z50_WAIT_ACK_OPEN, Z50_SELECT,
                 Z50_WAIT_ACK_SEL, Z50_SUBMIT, Z50_WAIT_FRAME, Z50_CLOSE };

static void z50_job_work(struct work_struct *w)
{
    struct z50_dev *dev = container_of(w, struct z50_dev, work);
    struct z50_ctx *ctx = dev->job.ctx;
    switch (dev->job.phase) {
    case Z50_PWR_ON:
        if (z50_pm_get(dev)) { z50_job_fail(dev, -EIO); return; }  /* idle-check + переход */
        z50_codec_reset(dev->codec, z50_settle);
        dev->job.phase = Z50_PATCH;
        break;
    case Z50_PATCH:
        if (z50_codec_patch(dev->codec, &z50_coeff, dev->table_dma))
            { z50_job_fail(dev, -EIO); return; }
        z50_codec_ack_irq(dev->codec);                    /* снять застарелые события */
        z50_codec_start_first(dev->codec, &dev->sess, dev->work_banks);
        dev->job.phase = Z50_WAIT_ACK_OPEN;
        break;
    case Z50_SELECT:
        z50_codec_select_picture(dev->codec);
        dev->job.phase = Z50_WAIT_ACK_SEL;
        break;
    case Z50_SUBMIT:                                      /* после ACK select'а */
        z50_codec_stream(dev->codec, dev->job.slot, &dev->job.in);   /* {addr,bytes} AU */
        z50_codec_submit_picture(dev->codec);
        dev->job.phase = Z50_WAIT_FRAME;
        break;
    case Z50_CLOSE:                                       /* platform.c:450-454 */
        z50_slot_close(dev->codec);
        z50_codec_reset(dev->codec, z50_settle);
        z50_pm_put(dev);
        dev->job.phase = Z50_IDLE;
        v4l2_m2m_job_finish(dev->m2m_dev, ctx->m2m);
        return;
    }
    /* ждём событие с дедлайном фазы (§3.6); IRQ разбудит раньше */
    if (!wait_for_completion_timeout(&dev->irq_done, dev->job.deadline)) {
        if (z50_job_recover(dev))                         /* stop+reset; false -> dead */
            z50_job_fail(dev, -ETIMEDOUT);
        return;
    }
    if (dev->job.raw & (Z50_CODEC_AXI_ERROR | Z50_CODEC_DECODE_ERROR))
        { z50_job_fail(dev, -EIO); return; }
    if (dev->job.phase == Z50_WAIT_FRAME && (dev->job.raw & Z50_CODEC_FRAME_READY)) {
        z50_deliver_frame(dev, ctx);        /* take_frame + vb2 done + ts из FIFO OUTPUT */
        dev->job.phase = z50_next_phase(ctx);   /* SELECT / CLOSE(EOS) / IDLE */
    } else if ((dev->job.raw & Z50_CODEC_SLOT_ACK) &&
               (dev->job.phase == Z50_WAIT_ACK_OPEN || dev->job.phase == Z50_WAIT_ACK_SEL)) {
        dev->job.phase = (dev->job.phase == Z50_WAIT_ACK_OPEN) ? Z50_SELECT : Z50_SUBMIT;
    }
    queue_work(dev->wq, &dev->work);        /* следующий шаг */
}
static irqreturn_t z50_isr(int irq, void *arg)
{   /* ACK = z50_codec_ack_irq [S regs.c:268-273] */
    struct z50_dev *dev = arg;
    u32 raw = readl(dev->codec + 0xc28);

    writel(raw, dev->codec + 0xc30);
    if (raw) { dev->job.raw = raw; complete(&dev->irq_done); }
    return IRQ_HANDLED;
}
static int z50_job_ready(void *priv)
{
    struct z50_ctx *ctx = priv;
    struct z50_dev *dev = ctx->dev;

    if (dev->dead || !z50_ring_has_slot(ctx) ||
        !v4l2_m2m_next_src_buf(ctx->m2m) || !v4l2_m2m_next_dst_buf(ctx->m2m))
        return 0;
    if (dev->held_capture >= z50_bank_count(ctx))   /* back-pressure (§4.2) */
        return 0;
    return 1;
}

static void z50_device_run(void *priv)
{
    struct z50_ctx *ctx = priv;
    struct z50_dev *dev = ctx->dev;

    dev->job.ctx = ctx;
    dev->job.raw = 0;
    dev->job.deadline = msecs_to_jiffies(dev->powered ? 200 : 2000);
    dev->job.phase = dev->powered ? Z50_SELECT : Z50_PWR_ON;
    reinit_completion(&dev->irq_done);
    queue_work(dev->wq, &dev->work);
}
/* z50_job_abort: пометить job прерванным; автомат завершит его на ближайшей фазе */

static const struct v4l2_m2m_ops z50_m2m_ops = {
    .device_run = z50_device_run,
    .job_ready  = z50_job_ready,
    .job_abort  = z50_job_abort,
};
```

## Открытые вопросы

1. **Порядок банков** при 8 кадрах — циклический ли выбор (нужно для back-pressure §4.2). Закроет M0.
2. **Raw-биты входных буферов** (вывод [О]: 9/12 = buffer0, 10/15 = buffer1) — подтвердить в M0/M3.
3. **Runtime-дескриптор**: принимает ли 0x490-строб новый AU во время декодирования [Г §3.2] — ключевой пункт M2; fallback — слэб-копия.
4. **Флаш 0x2000 vs 0x4000**: какой для drain при EOS (сток-путь 0x104D5AF8 приоритет [К ITOGI:418]).
5. **B-кадры**: достаточно ли FIFO-сопоставления AU↔кадр (§4.1) — нужен клип с B-кадрами.
6. **Глубина кольца**: можно ли >2 дескрипторов (сток до 32 [К ITOGI:60]); кольца 0x4B0/0x4C4/0x4B4/0x4C8 [К ITOGI:434] не исследованы.
7. **Crop**: отдаёт ли железо видимый размер кроме 0xd08; нужен ли парсер SPS в драйвере.
8. **LCD-инициализатор**: STREAMON раньше lcd-init → просто `-EBUSY` или ждать.
9. **6.1-переименования Kconfig** (`VIDEO_DEV`/`VIDEO_V4L2`) — сверить `make oldconfig` в M1.

## Что не проверено

- Всё после 19:22:57 на камере: sequence8 не записан и не тестирован [К ST1:5,132].
- Прерывание SPI 78: не использовалось (только опрос) [К ST1:21] — маска 0xc24/полярность неизвестны [Г].
- B-кадры, флаш, динамическая смена разрешения, 720p/1080p — на нашем железе не запускались [К ST1:137].
- Кэш-когерентность: dma_alloc_coherent-тесты совпали с эталоном [К ST1:44]; некогерентный сценарий [Г].
- GStreamer `v4l2h264dec` на камере не запускался (пакет есть в armel [К ITOGI:51]); скелеты §8 не
  компилировались (дизайн-черновики); LIDT=0x00034204 — расчёт по SDK [Г ITOGI:325].

## Файлы-доказательства

- Драйвер (read-only): [`Z:\proshivka\линукс\kernel\z50_h264_regs.c`](../linux-r1-r102/kernel/z50_h264_regs.c) (317), `z50_h264_regs.h` (81),
  `z50_h264_platform.c` (733), [`Z:\proshivka\линукс\kernel\buildvm\h264-probe.sh`](../linux-r1-r102/kernel/buildvm/h264-probe.sh).
- DT: [`Z:\proshivka\линукс\out\h264-linux-sequence8\board.dts`](../linux-r1-r102/out/h264-linux-sequence8/board.dts) (узел 63-70, пул 14-21).
- Отчёты: [`Z:\proshivka\isledovania\2026-12-06-dsp-status\ST1-h264-state\REPORT-RU.md`](2026-12-06-dsp-status/ST1-h264-state/REPORT-RU.md) (ссылки на все
  камерные логи `линукс\out\camera-runs\*`; успех 19:22 — first-picture-857fbbba.txt:48-77) и
  [`Z:\proshivka\isledovania\2026-12-04-VIDEO-PLAYBACK-ITOGI-RU.md`](2026-12-04-VIDEO-PLAYBACK-ITOGI-RU.md) (протокол SDK/стока, L-слой, IRQ 78).
- Userspace: [`Z:\proshivka\линукс\out\linux-r102\src-desktop\lcd_video.py`](../linux-r1-r102/out/linux-r102/src-desktop/lcd_video.py).
- Референс ядра (только Read): `Z:\proshivka\mv10\sources\hypoxic_GP2-linux-4.19.124\` —
  `drivers\media\Kconfig`, `drivers\media\v4l2-core\Kconfig`, `drivers\media\common\videobuf2\Kconfig`,
  `include\media\v4l2-mem2mem.h`, `drivers\media\platform\coda\coda-common.c`,
  `drivers\media\platform\samsung\s5p-mfc\s5p_mfc_dec.c`, `Documentation\media\uapi\v4l\vidioc-decoder-cmd.rst`.




---

## Часть II. Перенос вызываемого в ОЗУ: чтобы программы открывались быстро — отчёт агента M1 (дословно)

> Приведён дословно; расхождения с проверкой координатора перечислены в §0.4.

# M1 — «Всё в RAM»: теория быстрого открытия программ на Nikon Z50 (дизайн-раунд)

Дата: 2026-12-06. Только чтение дерева [`Z:\proshivka\линукс\`](../linux-r1-r102/) и логов; ничего на камере и в дереве не менялось.
Метки: **[К]** — подтверждено камерным логом/файлом (файл:строка); **[S]** — из исходников (файл:строка); **[О]** — оценка с арифметикой от измеренных чисел; **[Г]** — гипотеза, не проверено.

## Резюме (рекомендация)

1. Быстрое открытие программы складывается из четырёх частей: чтение с SD, распаковка squashfs, старт процесса на 400 МГц без FPU, конкуренция с фоном (~200 % двух ядер заняты в простое, [К]). RAM-резидентность убирает только первые две; последние две — нет.
2. Ключевой факт: базовый слой 215 МБ и так читается целиком при верификации до монтирования ([К] `r99-live-timing:24`), то есть сразу после загрузки он уже в page cache — но вытесняемый.
3. Рекомендуемая комбинация: **(C) прогрев горячего набора** в фоне после готовности ввода + **(D) резидентное окно Settings** (тап 0,55–0,61 с вместо 18,1 с, [К]) + **(E) обрезка base-слоя и предсобранные кэши** + **(F) readahead 512–1024 КиБ и mksquashfs -b 1M**. Полная копия base в tmpfs (A) — только как эксперимент по вытеснению; распаковка всего слоя (B) — отвергнута по памяти.
4. Первые три шага: (1) захват списка горячих файлов и фоновый прогрев `posix_fadvise(WILLNEED)`; (2) предзапуск Settings после `input-ready` со сворачиванием окна; (3) обрезка пакетов и кэшей в образе + `-b 1M`.
5. Ожидания: тап Settings — 0,6 с (резидент, [К] измерено в r100); холодный Settings 18,1 с → ~12–15 с [О]; холодный браузер 46,8 с → ~32–38 с [О]; бюджет RAM: +60–130 МБ прогрев + ~20 МБ резидентный Settings, браузер +150–400 МБ; предохранитель — MemAvailable ≥ 300 МБ с порядком сброса «page cache → Settings → браузер».

---

## 1. Куда уходит время при открытии программы сегодня (вопрос 1)

### 1.1. Измеренные отправные точки

| Факт | Значение | Основание |
|---|---|---|
| Холодное открытие Settings (`xfce4-settings-manager`) | **18,1 с** (887,80 → 905,91) | [К] `out\camera-runs\r100-live-focus.txt:14-15` |
| Переключение фокуса на УЖЕ ОТКРЫТОЕ окно Settings | 0,552–0,609 с | [К] `r100-live-focus.txt:34-39` |
| Переключение фокуса на открытое окно браузера | 0,546–1,058 с | [К] `r100-live-focus.txt:34-39` |
| Поиск окна резидентным ридером при втором тапе | `polls=0` — мгновенно, по `_NET_CLIENT_LIST_STACKING` | [К] `r100-live-focus.txt:3`; [S] `src-desktop\focus.py:54-70` |
| Холодный запуск браузера (r98) | 46,8 с от тапа до «started» | [К] ITOGI:1485 (ui-perf §3.2) |
| Фаза старта X на камере | 42,7 с; в QEMU с быстрым диском 38,8 с | [К] `r99-live-timing:27`; ITOGI:1354 |
| Фон в простое (r98) | exe 48,9 % + init 40,8 % + python3 26,6 % + Xvfb 20,9 % + thunar 17,8 % + z50usbpoll 11,5 % + … ≈ 200 % двух ядер | [К] `r98-live-cpu.txt:2-21` |
| Фон сразу после старта X (r99) | loadavg 6,83; exe 66,4 % + init 44,4 % + z50usbpoll 9,8 % | [К] `r99-live-timing:38-39`; `r99-live-processes.txt:1` |
| Скорость SD при чтении слоёв | 4,5 МБ/с (base), 3,9 МБ/с (media) | [К] ITOGI:1333; `r99-live-timing:24-25` |
| «`perf sd`» 10,7 МБ/с | тёплый page cache (Cached в тот момент 669 МБ) | [К] `r99-live-timing:37,46`; [Г] тёплость — ITOGI:1334 |

Вывод, уже видный из цифр: разница «холодный Settings 18,1 с» против «открытый Settings 0,6 с» — это почти целиком стоимость старта процесса и инициализации, а не путь до окна ([К] `r100-live-focus.txt:14-15` против `:34-39`).

### 1.2. Четыре составляющие холодного открытия

Обозначим полный бюджет холодного старта T (Settings: 18,1 с [К]; браузер: 46,8 с [К]).

**(a) Чтение файлов с SD-карты.**

- Сегодняшний важный нюанс: base-слой **уже прочитан целиком** (215 МБ) при SHA-верификации до монтирования [S] `xdesktop_linux.go:406-428` (`io.Copy(h, f)` :415-416), и эти страницы лежат в page cache: Cached = 669 МБ сразу после загрузки [К] `r99-live-timing:46`. То есть **первые** холодные запуски после загрузки идут не с карты, а из page cache — «прожаренный» старт. Но page cache вытесняемый: после запуска браузера и его аллокаций часть страниц будет сброшена, и следующий запуск снова пойдёт на карту.
- Оценка объёма чтения при холодном старте Settings: бинарник + libgtk-3 + libgdk + pango + cairo + glib + иконки/темы ≈ 10–25 МБ файлов [О: installed-size gtk-свойства на armel, точная цифра — замером из §1.3]. При 4,5 МБ/с → **2,2–5,6 с** [О].
- Для браузера: цепочка WebKitGTK (libwebkit2gtk + libsoup + gstreamer-registry + javascriptcore) ≈ 40–80 МБ файлов [О/Г] → **9–18 с** чтения [О].

**(b) Распаковка squashfs на CPU.**

- Конфиг: `SQUASHFS_FILE_CACHE=y`, `SQUASHFS_DECOMP_SINGLE=y` (один поток распаковки), компрессоры только zlib и xz (kernel.config SQUASHFS-блок; zlib/xz — ITOGI:1891-1894 [КК]). Образ собран `-comp gzip` без явного размера блока = 128 КиБ [S] `src-desktop\build-app-layer.sh:15-17`.
- zlib-распаковка на Cortex-A7 400 МГц ≈ 20–40 МБ/с на ядро [Г: типичная скорость zlib на A7 при 1 ГГц ~80–120 МБ/с, масштабируем на 400 МГц]. Для 10–15 МБ сжатых данных Settings → **0,3–0,8 с** [О]; для ~35–50 МБ браузера → **1–2,5 с** [О].
- RAM-резидентность **(A)** распаковку не убирает (squashfs на tmpfs всё равно распаковывается при чтении); убирает только **(B)** — распаковка в обычное дерево.

**(c) Старт процесса и инициализация библиотек на 400 МГц без FPU/NEON** (в кремнии нет NEON/VFP — [К] ITOGI:368 «VFP support v0.3: not present»; `CONFIG_NEON=y` в конфиге — лишь сохранение состояния, kernel.config).

- Прямое доказательство масштаба: фаза старта X — 42,7 с на камере и 38,8 с в QEMU с быстрым диском [К] ITOGI:1354 — то есть **старты процессов, а не I/O**. Усугубляется ядром `-Os`, `PREEMPT_NONE`, `HZ_100` [S] kernel.config:100-101,167,388.
- Остаток для Settings: 18,1 с минус (a) 2,2–5,6 с минус (b) 0,3–0,8 с ≈ **12–15 с чистого CPU** [О]. Для браузера: 46,8 − 9–18 − 1–2,5 ≈ **26–37 с CPU** [О].
- Это RAM не убирается. Убирается только: резидентностью (D), сокращением работы при старте (E: предсобранные кэши fontconfig/pixbuf/иконок вместо их построения при первом старте), быстрым ядром (вне рамок этого отчёта, см. L4 ITOGI:1421).

**(d) Конкуренция с фоновым фоном.**

- В простое занято ~200 % из 200 % двух ядер [К] `r98-live-cpu.txt:2-21`; сразу после старта X loadavg 6,83 [К] `r99-live-timing:39`. Главные едоки — наш собственный цикл кадров (exe/PID 1, 40–66 %) и poll-помощники [К] `r99-live-processes.txt:1`.
- Холодный старт делит CPU с этим фоном: при занятых двух ядрах старт тянется дольше, чем на простаивающей машине. Коэффициент ~1,2–1,8× к (c) [О/Г]. Замечание из r100: замер 18,1 с сделан при открытом браузере ([К] `r100-live-focus.txt:13` — окно браузера присутствует), так что это число уже «с конкуренцией».
- RAM не убирается. Частично убирается уменьшением фона (damage-rects U3, отказ от xfconfd — вне рамок, см. ITOGI U3/U5).

**Итог по вопросу 1:** RAM-резидентность снимает (a) целиком и навсегда, (b) — только если резидентность несжатая (вариант B). (c) и (d) — это ~2/3 холодного старта Settings и ~3/4 браузера [О] — лечится резидентными окнами (D) и обрезкой работы на старте (E), но не копированием файлов в RAM.

### 1.4. Сводка: что убирает каждый рычаг

| Составляющая | Доля в холодном старте [О] | Убирает RAM (A/C) | Убирает RAM (B) | Убирает (D) резидентность | Убирает (E) обрезка/кэши |
|---|---|---|---|---|---|
| (a) чтение с SD | Settings 2,2–5,6 с; браузер 9–18 с | **да** | **да** | да (старт в фоне при загрузке) | частично (меньше файлов) |
| (b) распаковка zlib | 0,3–0,8 / 1–2,5 с | нет (squashfs на tmpfs всё равно распаковывается) | **да** | да (старт в фоне) | частично (меньше байт) |
| (c) старт процесса + инициализация | Settings 12–15 с; браузер 26–37 с | нет | нет | **да** (окно уже открыто: 0,55–0,61 с, [К]) | частично (предсобранные кэши вместо построения) |
| (d) конкуренция с фоном | ×1,2–1,8 к (c) [О/Г] | нет | нет | нет | нет (фон — домен U3/U5, вне задачи) |

Практическое следствие: комбинация «(C) прогрев + (D) резидентный Settings» закрывает почти весь путь до быстрого открытия; полная копия образа в RAM (A) добавляет только устойчивость к вытеснению.

### 1.3. Метод измерения составляющих на камере

Дешёвый набор (всё из USB-консоли `debugshell`/`peek`-команд или крошечного python3-хелпера):

1. **(a) Сколько байт реально читается с карты.** `cat /proc/diskstats` до и после холодного старта; дельта секторов `mmcblk0` × 512 = байты с карты. Отделяет (a) от остального без всяких инструментов [S: стандартный /proc/diskstats]. Показано в §5, п. 3.
2. **(a)+(b) против (c).** Пара запусков: сразу после загрузки (тёплый page cache после верификации) и после `echo 3 > /proc/sys/vm/drop_caches` (по-настоящему холодный). Разность = (a)+(b); общий таймер — существующий харнесс из r100 (`settings request`/`launcher returned`, [К] `r100-live-focus.txt:14-15`).
3. **(b) отдельно.** Одноразовый эксперимент: скопировать DESK93.SFS в tmpfs, перемонтировать squashfs из RAM-копии, `drop_caches`, замерить запуск. Старт из RAM-копии минус старт из тёплого page cache ≈ доля SD-чтения; разница (B)-эксперимента (распакованное дерево) — доля распаковки.
4. **(c) CPU-часть.** Сумма utime+stime из `/proc/<pid>/stat` процесса и детей за время старта (python-хелпер в стиле существующих `*_smoke.py` [S] `src-desktop\home_smoke.py`); wall − cpu = ожидание I/O и конкуренции.
5. **(d) фон.** Срез `/proc/loadavg` и top-подобный срез перед каждым замером (формат уже есть: [К] `r99-live-processes.txt:1`, `r98-live-cpu.txt:2-21`).
6. **Фаза X по-детально** — метки внутри `session.sh` (подозреваемые: 2×python3, xfconf-первый-запуск, dbus) — уже предложено в ITOGI:1533-1535, не повторяю.

---

## 2. Варианты RAM-резидентности (вопрос 2)

### 2.0. Контекст: что уже лежит в RAM

| Слой | Где живёт сегодня | Основание |
|---|---|---|
| media-слой 84 МБ | целиком в RAM: собирается в `/run/desk93-*.sfs` tmpfs-файл (`CreateTemp("/run")`) и монтируется оттуда | [S] `xdesktop_linux.go:242,268-272,439-456` |
| base-слой 215 МБ | монтируется с карты; но во время верификации полностью проходит через page cache | [S] `xdesktop_linux.go:413-419`; [К] Cached 669 МБ, `r99-live-timing:46` |
| overlay upper | tmpfs 192 МБ (`/run/z50-x`): web-cache, GStreamer-реестр, Xvfb fb, xfconf | [S] `mount.sh:8,19`; `launch.sh:17-19`; `session.sh:7` |
| YT101.ZIP 9 МБ | bind-маунт с карты (не в RAM) | [S] `mount.sh:73-77` |

То есть «читать base один раз и держать в RAM» частично уже происходит — просто бесплатно, вытесняемо и только пока не начнётся давление памяти.

```
DDR 2046 МБ [К r99:42]
├─ резервации DT: дисплей 4 МБ + radio 6,1 МБ + bt + 16 КиБ   [S board.dts:14]
├─ (декодерные киты: +320 МБ @ 0xa9000000)                     [Г, в r102 отсутствует]
├─ ядро + initramfs ~35–40 МБ (LowTotal-MemFree-остаток)       [О от r99:56-59]
├─ Go PID 1: init 44,4 + exe 66,4 + exe 5,9 ≈ 117 МБ           [К r99-live-processes:1]
├─ /run (initramfs ramfs): desk93-*.sfs 80 МБ (media-слой)     [S xdesktop_linux.go:242]
├─ tmpfs /run/z50-x 192 МБ: overlay upper/work, Xvfb fb 1,4    [S mount.sh:8, session.sh:7]
├─ page cache 669 МБ: base 215 МБ (след верификации) + прочее  [К r99:46, О]
└─ anon 100 МБ: Xvfb/jwm/2×python3/xfsettingsd/xfconfd         [К r99:64]
```

### 2.1. (A) Полная копия base-squashfs в tmpfs, маунт RAM-копии

- **Суть.** После `x11-ready` скопировать `/run/z50-log/DESK93.SFS` в tmpfs-файл, размонтировать карту-маунт и перемонтировать squashfs с RAM-файла (или изначально маунтить копию, а верифицировать фоном — тогда это сольётся с идеей L1).
- **Стоимость загрузки [О].** В критическом пути — ноль, если копировать в фоне: байты уже в page cache после верификации, копия = memcpy 215 МБ ≈ 0,5–2 с CPU на фоне [О: DDR на A7 ~200–400 МБ/с, Г]. Если делать до маунта вместо верификации — +1–2 с, но тогда теряется прогрев (см. связку с L1 ниже).
- **RAM.** +215 МБ tmpfs. Внимание: tmpfs `size=192m` из `mount.sh:8` не вместит 215 МБ — нужно либо поднять до ~256 МБ, либо отдельный tmpfs под образ. После копии `echo 1 > /proc/sys/vm/drop_caches` освободит исходные 215 МБ page cache карты → чистый прирост ≈ +215 МБ постоянных.
- **Выигрыш.** Все последующие запуски вообще не трогают карту и не зависят от вытеснения. Против (C): добавка мала — (C) и так убирает 90 % чтений первых запусков. Главный побочный бонус — устойчивость к давлению памяти и безопасный «сброс», когда карта читается только при загрузке.
- **Риск.** Средний: если размер tmpfs посчитан впритык и браузер раздуется, tmpfs-ENOSPC уронит запись в upper (web-cache, xfconf) — явная деградация, не зависание. Верификация всё равно должна остаться (это отдельное решение L1, вне этой задачи).
- **Файлы.** `xdesktop_linux.go` (горутина после готовности X + флаг командной строки), `mount.sh:8,11` (размер tmpfs, путь образа как аргумент).
- **Откат.** Флаг не задан → старое поведение (маунт с карты). Ничего на карте не меняется.

### 2.2. (B) Распаковка squashfs в несжатый tmpfs-корень в фоне

- **Суть.** После готовности стола распаковать base в tmpfs-дерево и переключить overlay на него.
- **Стоимость загрузки [О].** Чтение 215 МБ уже оплачено верификацией (page cache); распаковка zlib ~215 МБ по ~20–40 МБ/с = **6–11 с CPU в фоне** [О]; в критический путь не попадает.
- **RAM.** Размер распакованного дерева. Оценка: сжатие gzip в squashfs ~2–2,5× для Debian-набора [Г] → **430–540 МБ**. Это делает вариант нежизнеспособным: вместе с браузером (§3) упираемся в потолок, HIGHMEM-highmem фрагментация (COMPACTION выключен, kernel.config:648) усугубит. **Отвергается как дефолт**; допустим как разовый эксперимент на 1–2 замера (через `unsquashfs`-подобный перебор в tmpfs с последующим удалением).
- **Выигрыш.** Убирает (b) целиком: минус 0,3–0,8 с (Settings) и 1–2,5 с (браузер) на каждый запуск [О] — несоразмерно цене.
- **Откат.** Не внедрять; эксперимент не оставлять в ките.

### 2.3. (C) Прогрев горячего набора (hot-set prewarm)

- **Суть.** Список файлов, реально читаемых при старте конкретных программ, читается в page cache в фоне сразу после готовности ввода. Page cache — вытесняемый, поэтому вариант безопасен по построению: под давлением RAM прогрев отдается обратно без всякого менеджера.
- **Захват списка (инструмент).** Три уровня, от простого к сложному:
  1. **inotify IN_OPEN** на дерево `/usr` (python3, `ctypes`/`inotify_simple`-стиль без зависимостей): пишем пары «путь → счётчик первых открытий» в `/opt/z50/hotset.txt` во время первого ручного прогона «Settings → браузер → Files». Требует `CONFIG_INOTIFY_USER` (почти наверняка включён, [Г] — проверить `zcat /proc/config.gz | grep INOTIFY`).
  2. **fanotify FAN_OPEN** на весь корень — меньше вотчей, но требует `CONFIG_FANOTIFY` [Г — не проверено] и CAP_SYS_ADMIN (сессия работает от root в новом mount-namespace, [S] `xdesktop_linux.go:480-481`).
  3. **На ПК в QEMU**: `strace -f -e trace=openat` прогона тех же программ из kit'а (пути совпадают, порядок может отличаться — не важно) [Г]. Подходит для сборки кита без камеры.
  Итог захвата: список путей, отсортированный по времени первого открытия; кладётся в кит как `/etc/z50-desktop/prewarm.list` (копируется в `/opt/z50/` маунт-скриптом, как остальные `*.py`/`session.sh` — [S] `mount.sh:35`).
- **Прогреватель.** `session.sh` после строки `printf 'ready 0 0\n'` и появления `input-ready` ([S] `session.sh:27`; маркер пишет `input.py:72`): `nice -n 19 python3 /opt/z50/prewarm.py /opt/z50/prewarm.list &`. Хелпер читает построчно, `os.posix_fadvise(fd, 0, 0, POSIX_FADV_WILLNEED)` — страницы уходят в cache без копии в userspace; пауза ~1 с на каждые 8 МБ, чтобы не мешать первым тапам.
- **Бюджет RAM [О].** Settings-набор ~15–30 МБ + браузерный ~40–80 МБ + шрифты/иконки ~10–20 МБ = **60–130 МБ page cache**. Кэш вытесняемый: формально «+N МБ», фактически заменяет равный объём простаивающего кэша (сейчас Cached 669 МБ [К] `r99-live-timing:46`).
- **Стоимость загрузки.** 13–29 с SD-чтения в фоне [О: 60–130 МБ при 4,5 МБ/с]; `x11-ready` не сдвигает (стартует после), создаёт мягкую конкуренцию в первую минуту — лечится nice и троттлингом.
- **Выигрыш [О].** Settings: −(a) 2,2–5,6 с → **18,1 → 12–15 с**; браузер: −(a) 9–18 с → **46,8 → 29–38 с**; совпадает с оценкой U1 (−15…−30 с на первый запуск браузера, ITOGI:1492). Повторные запуски в течение сессии — и так из кэша.
- **Риск.** Низкий: читаются только существующие файлы существующего образа. Ошибки в списке безвредны (файл пропущен).
- **Файлы.** Новый `prewarm.py` (сначала прототип в этой папке), `session.sh` (+3 строки), кит-билдер (`build_lcd_release.py:227-234` — добавить имя в список копируемых). `launch.sh` не трогается.
- **Откат.** Убрать хук из `session.sh` (пустой/отсутствующий список = прогрев не запускается).

### 2.4. (D) Резидентные и предзапущенные программы

- **Что уже есть.** Один инстанс на ярлык: `flock` на `$XDG_RUNTIME_DIR/<title>.lock` [S] `launch.sh:30-33`; тап по ярлыку при работающем столе отправляет `open settings|web 0` в FIFO резидентного ридера [S] `launch.sh:8-11`; ридер (`focus.py.WindowLauncher`) находит окно по `WM_CLASS` и поднимает его через `_NET_ACTIVE_WINDOW` [S] `focus.py:51-73`; если окна нет — сам запускает `launch.sh --cold` [S] `focus.py:71-73`. Замер: активация открытого окна 0,55–0,61 с (Settings) и 0,55–1,06 с (браузер) [К] `r100-live-focus.txt:34-39`.
- **Предзапуск Settings при загрузке.** После `input-ready`: `launch.sh --cold settings` в фоне (`--cold` не берёт flock, exec без обёртки [S] `launch.sh:34-38`), затем окно свернуть (`xdotool windowminimize`, xdotool в образе есть [S] `build-rootfs.sh:8`) или запустить с подсказкой WM и поднять только по тапу. Тап после этого — 0,6 с вместо 18,1 с [К] — **самый большой измеренный выигрыш всего раунда**.
  - RAM: xfce4-settings-manager + GTK-стек ≈ 15–30 МБ RSS [О; замерить по §5 п. 7].
  - Цена загрузки: 18 с CPU в фоне [К по длительности], после готовности стола; при nice 19 не мешает первым тапам заметно [Г].
  - Подводные камни:
    1. **Программы, выходящие при закрытии.** xfce4-settings-manager завершается, когда пользователь закрывает окно [Г: поведение штатное]; следующий тап — снова 18 с. Смягчение: не переучивать пользователя, а воспринимать «закрыл — холодный перезапуск» как приемлемое; либо резидентный ридер может молча перезапускать процесс без окна заранее (тот же prewarm-крюк).
    2. Окно предзапуска появляется на экране в момент загрузки — свернуть (minimize) обязательно, иначе стол «уезжает».
    3. `xfconfd` держит настройки в `~/.config` — home на tmpfs-upper, записи мелкие [S] `mount.sh:59` (bluetooth-store как опция сохранения).
    4. Не поднимать минимизированное окно нельзя из-за `find_window` по заголовку — заголовок у Settings стабилен (`^Settings$` [S] `launch.sh:39-45`).
- **Предзапуск браузера — НЕ в дефолт.** WebKitGTK держит 150–400 МБ [О/Г: типичный RSS web+net процессов на простых страницах] и его старт 40+ с CPU; предзапуск при каждой загрузке съест и память, и фоновое время. При этом повторные тапы браузера и так быстры (0,55–1,06 с [К]) — браузер уже «резидент после первого открытия». Допустимый режим «киоск» флагом в `session.sh`, если владельцу нужно.
- **Файлы.** `session.sh` (+2–3 строки после блока `input-ready`), при желании флаг в `launch.sh` (--no-resident для отладки). `focus.py`/`input.py` не меняются.
- **Откат.** Убрать блок из `session.sh`.

### 2.5. (E) Обрезка: меньше файлов — меньше читать и меньше строить

- **Пакеты base** (`build-rootfs.sh:8`): кандидаты из L7 (ITOGI:1450) — `xterm` (в меню jwmrc:13), `matchbox-keyboard` (jwmrc:12), `x11-utils` (xdotool — отдельный пакет, не x11-utils, проверять), `xauth`, `squashfs-tools` (нужен только на ПК сборки — но он ставится в chroot образа; выкинуть из образа), `curl`. Меню править вместе: `jwmrc:12-13`.
- **Шрифты/иконки/локали**: `xfonts-base` (~9 МБ, нужен только xterm'у и классическим X-шрифтам [Г]) против `fonts-dejavu-core`, который реально читает GTK через fontconfig; локали и доки — `dpkg-path-exclude` при сборке образа [Г: стандартный приём, требуется проверка образа]. Иконки hicolor от unavoidably нужных пакетов не чистить точечно — опасно; вместо этого предсобрать кэш.
- **Предсобранные кэши при сборке** (сейчас строятся при первом старте на камере, попадая в tmpfs-upper и CPU): `fc-cache -f`, `gtk-update-icon-cache /usr/share/icons/hicolor`, `gdk-pixbuf-query-loaders --update-cache`, контроль, что GStreamer-реестр уже в home-tmpfs (`GST_REGISTRY`, [S] `launch.sh:18`). Это одновременно минус CPU из (c) и минус записи в 192-МБ tmpfs.
- **Выигрыш [О].** −20…−50 МБ образа (ITOGI:1452) = −4…−11 с чтения при 4,5 МБ/с и −1…−3 с на холодный старт (меньше распаковки и меньше файлов в пути); фаза X минус 1–3 с [О/Г: fontconfig-скан] — совпадает с наблюдением, что X-фаза выросла вместе с пакетами (ITOGI:1349-1352).
- **Риск.** Низкий при smoke-прогоне каждого кита; главный риск — отрезать то, чем пользуются (например, xkb-data!). Откат — пересборка из текущего `build-rootfs.sh` (образ воспроизводим, карта не меняется).

### 2.6. (F) Прочее, что усиливает RAM-резидентность

- **readahead** 128 → 512–1024 КиБ на `mmcblk0` и loop-устройства: [Г +5–15 %] на последовательных чтениях; место — `mount.sh` (busybox `blockdev --setra`), см. L8 ITOGI:1463-1465. Ускоряет и прогрев (C), и фоновую копию (A).
- **squashfs `-b 1M -no-xattrs`**: XATTR в ядре выключен [КК ITOGI:1889], `-b 1M` обычно −5–10 % размера и меньше метаданных [О/Г]; место — строка mksquashfs в сборщике base-образа (в `build-app-layer.sh:15-17` — для media; для base — её аналог в ПК-сборке DESK93). `DECOMP_SINGLE` не менять: одновременных читателей всё равно нет.
- **Такт SD 12,5 → 25 МГц**: вне рамок (L3, ITOGI:1408-1420), но замечает: `max-frequency=<25000000>` в DT уже стоит [S] `release\board.dts:14` (узел z50-sd), ограничивает драйвер (`core/4`). Ускоряет ВСЁ чтение с карты, включая prewarm.
- **zram/swap**: `CONFIG_SWAP` выключен [S] kernel.config:625, zram нет; сборка ядра + CPU-цена компрессии на 400 МГц без NEON. Не в дефолт: предохранитель §3 решает ту же задачу дешевле. Пересмотреть, только если браузер начнёт OOM-ить [Г].
- **Не делать**: upx для Go-бинарника, cpufreq (драйвера нет) — уже отвергнуто ITOGI:280, 1472-1479.

---

## 3. Бюджет памяти (вопрос 3)

### 3.1. Точка отсчёта: r99, рабочий стол, без приложений [К] `r99-live-timing:41-83`

| Статья | Значение | Комментарий |
|---|---|---|
| MemTotal | 2 046 МБ | [К] :42 |
| MemFree | 1 257 МБ | [К] :43 |
| Cached (page cache + tmpfs-файлы) | 669 МБ | [К] :46; включает ~215 МБ base, прочитанного верификацией [О] |
| Shmem (tmpfs) | 112 МБ | [К] :66; media-sfs копия 80 МБ + Xvfb fb 1,4 МБ + мелочь [О] |
| AnonPages | 100 МБ | [К] :64; Go PID 1 + сессия |
| HighTotal / LowTotal | 1 284 / 762 МБ | [К] :56-58; VMSPLIT_3G [S] kernel.config:378 |
| Committed_AS / CommitLimit | 602 / 1 023 МБ | [К] :77-78; второй сигнал для монитора |
| Резервации DT | дисплей 4 МБ + radio 6,1 МБ + bt + 16 КиБ | [S] `release\board.dts:14` (reserved-memory) |
| Декодерный пул 320 МБ @ 0xa9000000 | **в r102 его нет**; заявлен только для декодерных китов | [Г] по брифу координатора; [К] в `board.dts:14` r102 отсутствует |

### 3.2. Прогноз для рекомендуемой комбинации [О]

База расчёта: «использовано» сегодня ≈ 790 МБ (MemTotal − MemFree, [О: 2046−1257]).

| Статья | Сегодня | С комбинацией (стол+Settings, без браузера) | + открытый браузер |
|---|---|---|---|
| Go PID 1 (init+exe+exe) | ≈ 117 МБ [К `r99-live-processes:1`] | то же | то же |
| tmpfs (media 80 + upper ~10 + Xvfb 1,4) | ≈ 92 МБ [О от Shmem 112 [К]] | то же | +web-cache, десятки МБ [О] |
| Anon сессии (Xvfb/jwm/2×python3/xfsettingsd/xfconfd) | ≈ 100 МБ [К AnonPages] | то же | +net/web процесс WebKit |
| Page cache base после верификации | ≤ 215 МБ, вытесняемый [О] | ≤ 215 МБ, вытесняемый | вытесняется браузером — это нормально |
| Прогрев (C) | — | +60–130 МБ page cache (вытесняемый) | частично вытеснен |
| Резидентный Settings (D) | — | +15–30 МБ [О] | +15–30 МБ |
| Браузер (WebKit net+web, 1–2 простых страницы) | — | — | +150–400 МБ [О/Г] |
| **Итого «использовано»** | ≈ 790 МБ | ≈ 865–945 МБ | ≈ 1030–1375 МБ |
| **MemFree (без декодерного пула)** | 1 257 МБ [К] | ≈ 1100–1180 МБ | ≈ 670–1015 МБ |
| **MemFree (с пулом 320 МБ, [Г])** | 937 МБ | ≈ 780–860 МБ | ≈ 350–695 МБ |

Комбинация почти не меняет профиль RAM: прогрев заменяет равный объём кэша, Settings — размер одного GTK-приложения. Худший реалистичный случай «браузер открыт, декодерный пул зарезервирован» оставляет ~350–700 МБ свободными [О].

### 3.3. Правило безопасности

- **Что мониторить**: горутина в Go (`xdesktop_linux.go`, уже есть фоновые горутины :462-479) раз в 10 с читает `/proc/meminfo`, пишет строку `stage=mem MemAvailable=… Committed_AS=…` в boot-журнал (журнал и так собирается с камеры — измерение бесплатно). Порог внимания **MemAvailable ≥ 300 МБ** (при открытом браузере) и **≥ 500 МБ** в декодерных китах [О: браузер 150–400 МБ + запас]. Также логировать `CommitPeak`-подобное: `Committed_AS` как опережающий сигнал [Г].
- **Что сбрасывать, по порядку**:
  1. `echo 1 > /proc/sys/vm/drop_caches` — первым делом: прогрев (C) и кэш base уйдут мгновенно и безболезненно (они по построению восстановимы с карты/tmpfs);
  2. закрыть резидентный Settings (`pkill xfce4-settings-manager`) — −15–30 МБ, тап станет холодным (18 с) — приемлемая цена;
  3. закрыть браузер (его WebKitWebProcess/WebKitNetworkProcess) — −150–400 МБ; следующий тап — холодный 46,8 с [К→О];
  4. последняя ступень — перезапуск сессии (есть штатная ветка «desktop session ended», [S] `xdesktop_linux.go:492-493`).
- **PID 1 не убивать никогда**: OOM-киллер держать подальше от `init` (`oom_score_adj = -1000` при старте [Г: стандартный механизм], тогда жертвой станет наименее нужное из пользовательского). Swap/zram отсутствуют [S] kernel.config:625, поэтому контроль должен срабатывать заранее, а не в момент OOM.
- COMPACTION выключен [S] kernel.config:648 → фрагментация highmem со временем; ещё одна причина держать постоянные резервы (A) скромными и измерять MemAvailable, а не MemFree.

---

## 4. Рекомендуемая комбинация и план внедрения (вопрос 4)

**Рекомендация: C + D(Settings) + E + F(readahead, -b 1M). A — эксперимент/опция по результатам замера вытеснения; B — отвергнут; предзапуск браузера — только как режим киоска.**

Связка с загрузочным раундом: сегодня верификация base (46,6 с [К]) бесплатно прогревает page cache, и первые запуски «полутёплые». Если будет принят L1 (маунт до верификации, ITOGI:1386), этот прогрев исчезнет — и (C) станет **обязательным компаньоном** L1, а не оптимизацией. Об этом стоит сказать владельцу сразу.

Важно про ожидания: **ни один шаг этого плана не ускоряет путь до `x11-ready` (~122 с, [К] `r99-live-timing:27`)** — критический путь загрузки и вопрос «когда станет доступен стол» — домен идей L1/L2/L3 предыдущего раунда (ITOGI:1386-1420). Этот план ускоряет то, что происходит **после** появления стола: тап по ярлыку и первое окно каждой программы. Итоговые ожидания комбинации:

| Сценарий | Сегодня | После шагов 1–3 | Основание ожидания |
|---|---|---|---|
| Тап Settings сразу после загрузки | 18,1 с [К] | **0,55–0,61 с** | резидентное окно, замер r100 [К] |
| Тап Settings после того, как окно закрыли | 18,1 с [К] | 12–15 с | прогрев (C) минус (a) 2,2–5,6 с [О] |
| Первый тап браузера за сессию | 46,8 с [К] | 29–38 с | прогрев минус (a) 9–18 с [О] |
| Повторные тапы браузера/Settings | 0,55–1,06 с [К] | без изменений | уже быстро [К] |
| Повторные запуски после давления памяти | могут снова читать с SD [Г] | без изменений / +A | page cache вытесняем; гейт шаг 5 |
| `x11-ready` | ~122 с [К] | без изменений | вне рамок (L1/L2) |

| Шаг | Что делаем | Файлы | Замер на камере | Ожидание [О] |
|---|---|---|---|---|
| 0 | Базовые замеры (§5 п.1–8) | ничего | существующий харнесс r100 + diskstats | цифры (a)–(d) для Settings и браузера |
| 1 | Захват hot-set на камере (inotify-хелпер, один ручной прогон программ) + список в кит; прогреватель `prewarm.py` + хук в `session.sh` после `input-ready` | `session.sh`, новый `prewarm.py`, `build_lcd_release.py:227-234` | харнесс: холодный запуск Settings/браузера до/после; diskstats-дельта | Settings 18,1 → 12–15 с; браузер 46,8 → 29–38 с |
| 2 | Резидентный Settings: предзапуск `launch.sh --cold settings` после `input-ready`, сворачивание окна | `session.sh` (+2–3 строки) | харнесс: тап Settings при открытом окне (метод r100) | тап 0,55–0,61 с [К-метод]; RAM +15–30 МБ |
| 3 | Обрезка base: пакеты из §2.5, локали/доки, предсобранные fontconfig/icon/pixbuf кэши при сборке | `build-rootfs.sh`, `jwmrc:12-13`, ПК-скрипт сборки base | размер образа в manifest; X-фаза; холодный Settings | −20…−50 МБ образа; −1…−3 с холодный старт; −1…−3 с X-фаза |
| 4 | `blockdev --setra 1024` в `mount.sh`; mksquashfs `-b 1M -no-xattrs` при следующей пересборке base | `mount.sh`, ПК-сборщик base | `sha256` 16-МиБ части с `drop_caches`; время прогрева шага 1 | +5–15 % поток [Г]; −5–10 % размера [О/Г] |
| 5 (гейт) | Эксперимент с вытеснением: открыть браузер на 10 мин, замерить повторный Settings | разовый скрипт | если повторный запуск заметно дольше тёплого (разница > 3 с) | решить судьбу (A): RAM +215 МБ за стабильность |

Каждый шаг откатывается удалением/заменой одной строки в `session.sh` или пересборкой образа; карта и камера вне угрозы.

---

## 5. Что измерить до принятия решений (вопрос 5)

Всё — с USB-консоли или крошечным python3-хелпером в стиле `*_smoke.py`; ничего не меняем.

1. **Истинный холодный поток карты**: `echo 3 > /proc/sys/vm/drop_caches`, затем `sha256 /run/z50-log/DESK93.SFS` (или `dd` 16 МиБ части) — честные МБ/с против «perf sd» 10,7 МБ/с, которая подозрительно тёплая [К] `r99-live-timing:37`; метод уже предложен (ITOGI:1532).
2. **Холодный и тёплый запуск Settings/браузера**: харнесс r100 (`settings request` → `launcher returned`, [К] `r100-live-focus.txt:14-15`) с `drop_caches` перед холодным и без — перед тёплым. Даёт (a)+(b) по разности.
3. **Дельта `/proc/diskstats`** (`mmcblk0`, секторы) вокруг каждого запуска — байты, реально ушедшие с карты: проверка того, что prewarm (C) покрывает именно их.
4. **CPU-часть старта**: `utime+stime` из `/proc/<pid>/stat` (процесс + дети) против wall — отделяет (c) от ожиданий.
5. **Срез фона перед замером**: `/proc/loadavg` + top-срез (формат [К] `r99-live-processes.txt:1`) — чтобы сравнивать замеры при одинаковом фоне.
6. **Размеры пакетов**: `dpkg-query -W -f '${Package} ${Installed-Size}\n' | sort -n | tail -25` и `du -s /usr/share/{fonts,icons,locale,doc}` в образе — цели для (E) и проверка оценки распакованного дерева для (B).
7. **RSS приложений**: `/proc/<pid>/smaps_rollup` (или `ps -o rss`) для Settings и браузера при открытых окнах — фактические числа вместо [О] 15–30 и 150–400 МБ.
8. **Наличие inotify/fanotify в ядре**: `ls /proc/sys/fs/inotify` / `grep FANOTIFY /proc/config.gz` — выбор инструмента захвата hot-set.
9. **Повторный запуск после давления**: браузер открыт 10 минут → замер тапа Settings — гейт для (A) (шаг 5 плана).
10. **Подробные метки X-фазы** — уже в списке ITOGI:1533-1535, не дублирую содержимое, только напоминаю, что (c)-часть X-фазы измеряется тем же методом п. 4.

---

## Открытые вопросы

1. Завершает ли `xfce4-settings-manager` процесс при закрытии окна пользователем, и если да — перезапускать ли его проактивно (подводный камень 1 §2.4). Проверить на камере один раз.
2. Влезет ли RAM-копия base (215 МБ) в расширенный до 256 МБ tmpfs вместе с upper-нагрузкой при открытом браузере — зависит от замера MemAvailable (§5 п. 9).
3. Кто строит base-образ DESK93.SFS на ПК (строка mksquashfs для base не найдена в прочитанных файлах; найдена только для MEDIA97 в `build-app-layer.sh:15-17`) — там же ставить `-b 1M -no-xattrs` (шаг 4 плана).
4. Считать ли «режим киоска» с предзапущенным браузером нужным владельцу (RAM +150–400 МБ при каждой загрузке).

## Что не проверено

- [Г] Объём hot-set Settings/браузера (10–25 и 40–80 МБ файлов) — оценка из installed-size типов Debian, не из образа; закрывается замерами §5 п. 3 и 6.
- [Г] Скорость zlib-распаковки на A7 400 МГц (20–40 МБ/с) — взята из типичных цифр, на камере не измерялась.
- [Г] RSS WebKitGTK-процессов на этой сборке (150–400 МБ) — типовые значения, не камерные.
- [Г] Наличие `CONFIG_INOTIFY_USER`/`CONFIG_FANOTIFY` в r102-ядре.
- [Г] Декодерный пул 320 МБ @ 0xa9000000: в прочитанном `board.dts` r102 его нет; заявлен координатором только для «новерных» декодерных китов.
- [Г] Что xdotool корректно сворачивает окно, поднимаемое потом через `_NET_ACTIVE_WINDOW` от `focus.py` (минимизация — стандартная, но не проверена на этой паре).
- Не читались: `browser.py`, `youtube.py`, `lcd_video.py`, `smoke*.py` (не критичны для RAM-дизайна), ПК-скрипт сборки base-образа (не найден за бюджет).

## Файлы-доказательства (все пути от `Z:\proshivka\`)

- [`линукс\out\camera-runs\r99-live-timing-73285116-c375-4bad-9115-1c51e9ac2b9a.txt`](../linux-r1-r102/out/camera-runs/r99-live-timing-73285116-c375-4bad-9115-1c51e9ac2b9a.txt) — хронология загрузки :5-27, loadavg :38-39, meminfo :41-83, perf sd :37.
- [`линукс\out\camera-runs\r100-live-focus.txt`](../linux-r1-r102/out/camera-runs/r100-live-focus.txt) — холодный Settings 18,1 с :14-15; активация открытых окон :34-39; `polls=0` :3.
- [`линукс\out\camera-runs\r98-live-cpu.txt`](../linux-r1-r102/out/camera-runs/r98-live-cpu.txt) — фон в простое :2-21.
- `линукс\out\camera-runs\r99-live-processes.txt` — RSS/CPU срез после старта X :1.
- [`линукс\out\linux-r102\src-desktop\mount.sh`](../linux-r1-r102/out/linux-r102/src-desktop/mount.sh) — tmpfs 192 МБ :8, squashfs-маунты :11-18, overlay :19, YT и карта :73-99.
- [`линукс\out\linux-r102\src-desktop\session.sh`](../linux-r1-r102/out/linux-r102/src-desktop/session.sh) — Xvfb/JWM/риders/xfsettingsd :7-33, маркер готовности :27.
- [`линукс\out\linux-r102\src-desktop\launch.sh`](../linux-r1-r102/out/linux-r102/src-desktop/launch.sh) — один инстанс/flock :30-33, `--cold` :4-11,34-38, Settings :23, поиск окна :39-51.
- [`линукс\out\linux-r102\src-desktop\focus.py`](../linux-r1-r102/out/linux-r102/src-desktop/focus.py) — WindowLauncher, WM_CLASS, `_NET_ACTIVE_WINDOW`, cold-Popen :51-73.
- [`линукс\out\linux-r102\src-desktop\input.py`](../linux-r1-r102/out/linux-r102/src-desktop/input.py) — диспетчер `open`, маркер `input-ready` :53-73, задержки клика :79-80.
- `линукс\out\linux-r102\src-desktop\build-rootfs.sh:8` — список пакетов base; `build-app-layer.sh:8-17` — media-слой и mksquashfs.
- `линукс\out\linux-r102\src-desktop\jwmrc:4-14,21` — ярлыки и их команды.
- [`линукс\xdesktop_linux.go`](../linux-r1-r102/xdesktop_linux.go) — верификация :401-428, assembleDesktop :238-302 (tmpfs-файл :242), media :439-456, маунт :457-461, сессия :480-481, фоновые горутины :462-479.
- `линукс\build_lcd_release.py:357-371` — DESK93/YT и нарезка media на 16 МиБ.
- [`линукс\out\linux-r102\release\kernel.config`](../linux-r1-r102/out/linux-r102/release/kernel.config) — PREEMPT_NONE :100-101, `-Os` :167, PERF_EVENTS off :203, VMSPLIT_3G :378, HZ_100 :388, HIGHMEM :403, SWAP off :625, COMPACTION off :648, MMC_SDHCI_MILBEAUT :1564, SQUASHFS-блок (FILE_CACHE/DECOMP_SINGLE/zlib+xz).
- `линукс\out\linux-r102\release\board.dts:14` — reserved-memory без 320-МБ пула; max-frequency 25 МГц в узле SD.
- [`isledovania\2026-12-06-LINUX-GEVG-ACCEL-ITOGI-RU.md`](2026-12-06-LINUX-GEVG-ACCEL-ITOGI-RU.md) — §0.2 (хронология :47-58), §0.3 (статусы :88-104), §0.8 (первоочередные :258-282), часть IV (L1-L8 :1386-1477, U1-U10 :1490-1501, замеры :1529-1538), состав комплекта r102 :34-44, «нет NEON/VFP в кремнии» :368, браузер 46,8 с :1485.




---

## Часть III. Максимальное ускорение загрузки камеры и открытия окон — отчёт агента B2 (дословно)

> Приведён дословно; расхождения с проверкой координатора перечислены в §0.4.

# B2: ускорение загрузки камеры и открытия окон (Nikon Z50, Linux r102 → r103…r106)

**Статус: итоговая версия (2026-12-06).**

Агент B2, раунд дизайна 2026-12-06. Только чтение дерева; камера не затрагивалась; ничего вне своей папки не менялось.
Темы M1 (RAM-резидентность, прогрев page cache, предзапуск) — не проектируются, только ссылки.

Метки: [К] — подтверждено камерным логом/файлом (файл:строка); [S] — из исходников (файл:строка); [О] — оценка с арифметикой; [Г] — гипотеза/не проверено.

---

## 0. Резюме (итог и порядок шагов)

1. **r103 — измерения, без изменений поведения**: `sh`/`user`-команды в USB-консоли (сейчас на камере нечем мерить ничего), разбор BOOTLOG.BIN загрузчика (метки 48 МГц уже пишутся), `initcall_debug`-загрузка, срезы CPU по процессам, холодная скорость SD. Нулевой риск.
2. **r104 — критический путь загрузки**: маунт до проверки (проверка — фоном, с ограничением темпа), медиа-слой **одним файлом** с карты вместо сборки в tmpfs, X-сессия стартует сразу после маунта. Ожидаемо: готовый стол ≈ **55–60 с от kernel.enter вместо ~122 с** [О].
3. **r105 — простой и отзывчивость**: адаптивная пауза exmcu-цикла 250 мкс→4 мс, damage-прямоугольники вместо полного сравнения кадра, клик 12/65→5/15 мс, panel-touch и usb-poll реже, сессия без xfconf/xfsettingsd, один компилированный хелпер ввода вместо двух python3, меню настроек подменю JWM / страница камеры-меню. Ожидаемо: суммарный простой минус ~60–70 % одного ядра, клик −57 мс, X-фаза −5…−15 с [О].
4. **r106 — ядро и путь кадра**: `-O2`, `PREEMPT_VOLUNTARY`, `HZ_250`, `PERF_EVENTS` (Thumb-2 отдельным шагом), кэшируемое отображение LCD + cacheflush, `/run/lcd-mode` в X-пути (тест rgba), readahead. Ожидаемо: −2…−6 с старта, кадр −3…−6 мс [О].
5. **Реалистичный итог**: питание→готовый стол ≈ **45–60 с** (сейчас ≈122 с от kernel.enter + не таймстампированный загрузчик [К/Г]); список программ — мгновенно (меню), холодный запуск диалога/браузера — за счёт фоновой проверки и прогрева (M1) примерно вдвое-втрое быстрее; теплое переключение окон уже 0,55–0,61 с [К: r100-live-focus.txt:34-39].
6. **Не лечится софтом**: JavaScript на 400 МГц без FPU (google.com `finished` +119 с [К: ui-perf §3.2]), тяжёлые страницы, отсутствие L2 и троттлинг 25 кадров/с, который держится CPU-бюджетом кадра.

---

## 1. База фактов

### 1.1 Хронология загрузки (kit r99/r100) [К]

Источник: `линукс\out\camera-runs\r99-live-timing-*.txt`, `r100-physical-*.log` (сводка в ITOGI §0.2.2 и B1 §1.1, часть IV `2026-12-06-LINUX-GEVG-ACCEL-ITOGI-RU.md:1317-1327`).

| Этап | Длительность | Чем подтверждён |
|---|---|---|
| Загрузчик (SAPP→LNXSTG→ядро) | не таймстампировано, [Г] 8–15 с | ITOGI:1319; BOOTLOG-метки есть, но не читались |
| kernel.enter → init.enter | 6,0 с | [К] B1 §1.1 |
| init.enter → карта найдена | 1,0 с | [К] `r99-live-timing:16` |
| SHA-256 базового слоя 215,4 МБ | 46,6 с (4,5 МБ/с) | [К] B1 §1.1 |
| Сборка apps-слоя 83,8 МБ в tmpfs + SHA | 21,6 с (3,9 МБ/с) | [К] B1 §1.1 |
| Маунты (tmpfs 192 МБ, 2 squashfs, overlay, bind) | 3,9 с | [К] B1 §1.1 |
| X-фаза (dbus-run-session→Xvfb→jwm→2×python3→xfsettingsd→xfconf→input-ready) | 42,7 с (QEMU 38,8 с) | [К] B1 §1.2 |
| **Итого kernel.enter → x11-ready** | **~122 с** | [К] |

Холодный запуск Settings: **887,80 → 905,91 = 18,1 с** [К: `camera-runs\r100-live-focus.txt:14-15`]; переключение фокуса на уже открытое окно 0,55–0,61 с, браузер 0,55–1,06 с [К: :34-39] (замер не в холостую: браузер был открыт).

### 1.2 Ключевые места кода (проверено чтением)

| Что | Где |
|---|---|
| Загрузчик: чтение 3 файлов по 128 Б через ROM FAT `0xd38f` | [S] `sapp\build_sapp_linux.py:1887-1915` (`load_file`/`lf_read`) |
| CRC32 побитовый (8 итераций/байт, кэши выключены) | [S] `build_sapp_linux.py:1973-1991` (`crc32`); таблицный вариант уже есть в `checksum` :1450-1469 |
| KERNLOG.BIN: 512 секторов читаются целиком каждую загрузку (2048 запросов по 128 Б) | [S] `build_sapp_linux.py:147` (`KLOG_SECTORS=512`), `:1710-1752` (`klog_locate`) |
| Метка времени 48 МГц пишется на каждом checkpoint | [S] `build_sapp_linux.py:1993-2013` (`checkpoint`, `[7,#56]` = `mrrc c14`); per-файл: open/read/crc = stage+0/+1/+2 :1875,1936,1946 |
| Прямой несжатый Image с карты (без декомпрессора) | [S] `build_sapp_linux.py:161-171, 2104-2111` (`card_kernel_format == 'Image'`) |
| Проверка базового слоя до маунта | [S] `xdesktop_linux.go:406-428` (`startXDesktop`), блоками 1 МиБ, 2 воркера :303-354 |
| Сборка apps-слоя в tmpfs /run | [S] `xdesktop_linux.go:438-456`, `assembleDesktop` :238-299 |
| X-фаза | [S] `session.sh:7-33` (Xvfb, jwm, 2×python3 input.py, xfsettingsd, setxkbmap, xfconf-query) |
| PID1 стартует десктоп-сессию в отдельном namespace | [S] `xdesktop_linux.go:480-483` (`CLONE_NEWNS`), `pivotDesktop` :212-233 |
| Ожидание wm-ready/input-ready, открытие damage | [S] `xdesktop_linux.go:512-533` |
| Опрос `camera-menu` каждые 500 мс → скрыть X, показать своё меню | [S] `xdesktop_linux.go:545-556` (`os.Remove(xRuntime+"/camera-menu")` :552) |
| Damage — только 4-байтовый счётчик поколений | [S] `input.py:32-43`, `xdesktop_linux.go:86-102` (`needsScan`, sweep 350 мс :97) |
| Полное сравнение кадра 2,76 МБ в `render` | [S] `xdesktop_linux.go:104-156` (построчно `bytes.Equal`, трим 32-Б блоками) |
| Бюджет скана 10 мс / троттлинг 15/25/6 fps | [S] `xdesktop_linux.go:113-122`, `main_linux.go:401-409` |
| Задержки клика 12/65 мс | [S] `input.py:79-80` |
| exmcu-цикл: `time.Sleep(250 * time.Microsecond)` в `readCameraButtons()` | [S] `exmcu_linux.go:135` (функция), `:452-453` (сон), dispatch `main_linux.go:521-526` (`exmcu-rx`) |
| panel-touch: опрос I2C каждые 32 мс, busy-wait внутри | [S] `panel_touch_linux.go:112-133` (сон :113), `wait` :34-46 |
| usb-recovery: опрос sysfs раз в 1 с | [S] `usb_recovery_linux.go:19-45` |
| LCD: 4 МиБ reserved DDR `0xdfc00000`, mmap через `/dev/mem` **O_SYNC** (некэшируемый) | [S] `lcd_linux.go:228-238`; DT: `release\board.dts:14` (`region@dfc00000 … no-map`) |
| `lcd-mode rgba` существует (GRCH0 RGBA, stride 2880), но X-путь всегда пишет `presentCamera(…, "yyuv", "ui")` | [S] `lcd_diagnostic_linux.go:85-135`; жёсткий yyuv: `xdesktop_linux.go:165-166`; `/run/lcd-mode` читает только меню `menu_render_linux.go:145-150` |
| Камеры-меню: страницы-табы System/Input/Bluetooth | [S] `ui.go:104-145` (`pageLines`, titles :132), клик по табам `ui.go:180-201`, «Open desktop» :181-184 |
| JWM: пункт «Camera controls» = `touch /run/user/1000/camera-menu` | [S] `src-desktop\jwmrc:14` |
| Консоль: только perf/tap/dmesg/cat/ls/write/peek/poke/mcu/sha256/bt/wifi/upload/activate/reboot | [S] `debugshell_linux.go:116-268` |

### 1.3 Конфиг ядра и DT [S]

`out\linux-r102\release\kernel.config`: `PREEMPT_NONE=y`, `CC_OPTIMIZE_FOR_SIZE=y`, `HZ_100=y`, `VFP/NEON=y` (в кремнии NEON нет [К: docs/08]), `# THUMB2_KERNEL is not set`, `PERF_EVENTS` не задан (grep пуст), FTRACE/KPROBES — grep пуст, **GPIOLIB/GPIO_SYSFS/PINCTRL_MILBEAUT — grep пуст** (важно для прерываний, §4.1), `SQUASHFS` только zlib+xz, `OVERLAY_FS=y`, `BLK_DEV_LOOP=y`, `RD_GZIP=y` (RD_XZ нет — initramfs сжатие менять нельзя без пересборки).

`release\board.dts:9`: bootargs `rdinit=/init loglevel=3 … z50.testcpus=2 z50_stages.pgdump=0 z50_stages.sd_handover_ms=3000 z50_stages.lcd_mode=0 z50.logdev=/dev/mmcblk0p1`; :14 — mmc `max-frequency=<25000000>` (не действует: драйвер режет до core/4 = 12,5 МГц [К: B1 §L3]).

`release\z50-sd-handover-time.patch:9-17`: kthread `z50_sd_handover` держит PIO-консоль на карте `msleep(sd_handover_ms)`, clamp **1000…60000**; до handover sdhci картой владеть не может.

---

## 2. Q1. Загрузчик и ядро до /init

### 2.1. Сначала измерить: метки BOOTLOG (новое — обязательный первый шаг)

Фаза загрузчика — единственная не таймстампированная часть загрузки. При этом механизм уже есть: каждый `checkpoint` пишет 48-МГц счётчик в `report[56]` [S: `build_sapp_linux.py:1993-2013`] и PIO-записывает отчёт в односекторный журнал BOOTLOG.BIN [S: `fl.CHECKPOINT_SOFT`, `pio_write`, `:2017`]. После загрузки FAT-раздел монтируется в `/run/z50-log` [S: `journal_linux.go` `mountLogCard`; в r99 логи лежали в `/run/z50-log/Z50LINUX/boot-*.log`], значит `cat /run/z50-log/BOOTLOG.BIN` работает уже сегодня [Г: имя файла на смонтированном разделе уточнить в r103].

**Изменение (r103, только документирование):** прочитать BOOTLOG.BIN консолью, декодировать пары (stage, counter) и получить таблицу «метка → секунды от старта загрузчика». Уже стоящие метки покрывают: DDR-проверку (0x21), каждый файл (open/read/crc = stage+0/+1/+2), KERNLOG (0x8c+n), шаги питания EG (0xA1–0xA9), hand-over (0x90–0x92) [S: :1875,1936,1946,1580-1584,2129-2144,1616-1626]. **Если каких-то меток не хватает — добавить 2–3 checkpoint'а в `stage2_asm` (nоль риска, журнал уже умеет).**

- Выигрыш: не ускоряет, но превращает «[Г] 8–15 с» в числа и решает, что из §2.2–2.5 делать.
- Риск: ноль. Проверка: разница `(counter_end − counter_start)/48e6` между метками согласуется с суммой фаз.

### 2.2. Размер ROM-запроса: 128 → 512 Б (эксперимент с дешёвым откатом)

- Где: `build_sapp_linux.py:1887-1915` (`lf_read`: `movs r2,#128`, ROM-чтение `movw r12,#0xd38f`) и `:1726-1739` (`kl_read`, то же для KERNLOG).
- Суть: комментарий «never a full-sector direct transfer» [S: `build_sapp_linux.py:14`] фиксирует 128 Б исторически (файлог-r3, проверено на камере). Неизвестно, кэширует ли ROM хвост сектора между запросами. Если **не кэширует** — каждый запрос читает 512-байтный сектор заново: трафик 4×17,95 ≈ 70 МБ ≈ 15,6 с при 4,5 МБ/с [О]. Если кэширует — фаза ≈ 4 с + накладные [О]. Метки §2.1 ответят до эксперимента.
- Изменение: `movs r2,#512` (и логика хвоста `cmp r6,#512 / it lo movlo r2,r6`); буфер назначения продвигается на прочитанное (`add r5,r0`) — код готов к 512 без иных правок [S: :1902-1903].
- Выигрыш: до **−12 с** фазы при худшем сценарии, 0 при лучшем [Г].
- Риск: ROM может отвергнуть длину >128 → LED-код 10 (`ERR_READ`) в первую же загрузку [S: `:141,1959-1961`]. Откат: прежний kit.
- Проверка: CRC всех трёх файлов проходит (LED 4/5/…/без мигания ошибок), метки §2.1 показывают падение времени чтения.

### 2.3. CRC32: таблицный метод вместо побитового

- Где: `crc32` `:1973-1991` — 8 итераций/байт (`lsrs/eorcs/subs` ×8 ≈ 35–45 инструкций/байт). В том же файле уже есть таблицный nibble-вариант `checksum` (`:1450-1469`, 2 подстановки из 16-словной таблицы на байт).
- Арифметика [О]: 17,95 МБ × 40 инстр ≈ 720 млн инстр ≈ 1,2–1,8 с при 400 МГц; nibble-таблица ≈ ×2–3 быстрее → **−0,5…−1,2 с**; срез-by-4 (4 таблицы по 256 слов, +4 КиБ в stage, лимит <0x8000 не нарушается [S: `:2057`]) ≈ 6–8 инстр/байт → **−1,0…−1,6 с**.
- Слияние с чтением невозможно: ROM-вызов синхронный, CRC остаётся аддитивным [Г — следствие однопоточности stage].
- Риск: низкий (чистая арифметика, ошибки CRC немедленно видны LED 12). Порядок: только после §2.1 покажет долю CRC в фазе.

### 2.4. KERNLOG.BIN (256 КиБ, 2048 запросов)

- Читать целиком нужно: `klog_watch` проверяет трейлер каждого сектора при поточном чтении [S: `:1803-1862`] — это доказательство непрерывности файла для параметра `z50log=`. Сократить объём: `KLOG_SECTORS 512 → 64` (32 КиБ журнал) — **−0,2 с** [О: 256 КиБ ≈ 6 % от 17,95 МБ при 4,5 МБ/с ≈ 57 мс чтения + 1536 ROM-вызовов накладных]. Требует синхронной правки ядра (`z50-stages.c`) и reseed'а. Это уже числилось в B1 §1.5 — приоритет низкий; делать попутно с любой другой пересборкой загрузчика.

### 2.5. Сжатое ядро и initramfs

- Прямой Image уже выбран и уже снял ~8 с старого пути [К: B1 §1.4 «Прямой Image … убрал ~8 с»]. Обратно к zImage-gzip: чтение −2,7…−3,4 МБ ≈ −0,6…−0,75 с при 4,5 МБ/с, плюс декомпрессия ~6,6 МБ gzip на A7 ≈ +0,15…0,4 с ЦП [О/Г] → чистыми **−0,3…−0,5 с**. Не стоит усилий при живом конвейере (правка bundle/profile, CRC-пути). **Рекомендация: не делать.**
- initramfs gzip 11,07 МБ [К: manifest] → xz дал бы −3…−4 МБ чтения (−0,7…−0,9 с), но `CONFIG_RD_XZ` не задан [S: kernel.config grep], распаковка xz 11 МБ на A7 мягко +1…+3 с [Г] — вероятный чистый минус. **Не делать.**

### 2.6. Конфиг ядра: -O2, вытеснение, HZ, PERF, NEON, Thumb-2

Это пункт L4 из B1 (ITOGI :1421-1429) — здесь только уточнения и порядок, без повтора:

- Первый пакет (одна пересборка): `CC_OPTIMIZE_FOR_PERFORMANCE`, `PREEMPT_VOLUNTARY` (не полный PREEMPT — меньше RT-инфраструктуры при allnoconfig-базе), `HZ_250`, `PERF_EVENTS=y` (даст честный perf; PMU-счётчик в SoC есть [К: ITOGI §0.7]).
- `NEON=n`: опция управляет поддержкой в ядре; в кремнии NEON нет, значит `NEON=y` лишних инструкций не генерирует, но и не помогает — поменять попутно, эффект ≈ 0 [О]. Не отдельным шагом.
- Thumb-2 — **отдельным шагом после первого пакета**: вход в ядро из stage идёт `bx r3` в ARM-состоянии [S: `build_sapp_linux.py:1616-1626`]; у head.S ARM-код и переключение на Thumb внутри [Г: стандартное поведение arch/arm]. Требует одной контрольной загрузки; риск средний.
- Ожидаемо: −5…15 % от ядровой фазы и X-фазы (L4) [О]; главное — предсказуемость ввода (джиттер hrtimer [К: ui-perf §4 п.12]).

### 2.7. Из чего состоят 6 с kernel.enter → init.enter и как их измерить

Состав (по [К] r75/r99): ~3 с ждёт kthread handover (`msleep(3000)` [S: patch:17]); selftest `z50.testcpus=2` 0,9–1,6 с [К: B1 L5]; initcalls; старт Go ~0,5 с [К: ui-perf §1.1]. Разрыв `exec-init → Run /init` 4,66 с, который был при loglevel=7, в r99/r100 не виден [К: B1 §1.2].

- **Измерение initcalls**: одна отладочная загрузка с `initcall_debug printk.time=1` в bootargs (board.dts:9), затем консолью `dmesg 200` — каждая initcall с метками. Кандидаты на долгие: mmc/sdhci, DWC3-гаджёт (`usb.console` historically к 25-й с [К: ui-perf §1.1]), Wi-Fi-SDIO. Ноль риска, откат — bootargs.
- **`sd_handover_ms=3000 → 1000`**: clamp допускает 1000 [S: patch:17]. Экономия до **−2 с** [О], ценой — ранние printk между 1-й и 3-й секундой не попадут на карту (при loglevel=3 их мало). Откат: bootargs.
- **`z50.testcpus=2` убрать из bootargs** (L5, согласен): −1…−1,6 с, риск нулевой.

---

## 3. Q2. От /init до готового стола: новая последовательность

### 3.1. Что сейчас тормозит (и что уже хорошо)

Уже хорошо и трогать не надо: X-сессия стартует горутиной сразу [S: `main_linux.go:562-567`], LCD-инициализация параллельно [S: `main_linux.go:556`], mount.sh умеет работать без apps-слоя [S: `mount.sh:13-18, 69-71`].

Плохо:
1. 46,6 с SHA-256 базового слоя **до** маунта [S: `xdesktop_linux.go:406-428`];
2. 21,6 с сборки apps-слоя в tmpfs **до** маунта [S: `:438-456`] — притом что apps-слой не нужен X-фазе (все её процессы в базовом слое; xfsettingsd/xfconf условны [S: `session.sh:17,22,28`]);
3. обе проверки блокируют X сильнее, чем нужно: стрим читается с той же карты, с которой X потом будет читать squashfs.

### 3.2. Новый порядок (r104): маунт до проверки, медиа одним файлом, проверка фоном с темпом

Это сплав L1+L2 из B1 и «медиа-слой одним файлом» из ITOGI §0.8.2 — новое здесь: (а) конкретная новая схема `startXDesktop`, (б) темпирование фоновой проверки, (в) политика отказа, (г) таблица сроков.

**Условие:** паковщик (`build_lcd_release.py`) кладёт apps-слой **одним файлом** `APPS93.SFS` на карту (вместо `M22A9C5A.000-.004`); base уже одним файлом [К: `DESK93.SFS` в составе kit'а].

```
startXDesktop (новый порядок):
  1. дождаться /run/z50-log/DESK93.SFS            (как сейчас, :370-375)
  2. дождаться /run/z50-log/APPS93.SFS            (то же, с таймаутом: нет файла → режим «без apps», ветка уже есть)
  3. sh mount.sh DESK93.SFS APPS93.SFS            (mount.sh:11,16-19 — оба squashfs прямо с карты;
                                                   tmpfs для upper: 192m → 32m, mount.sh:8)
  4. spawn desktop-session (X-фаза)               (:480-483 — без изменений)
  5. go verifyPaced(DESK93.SFS, index)            (новая горутина, см. ниже)
  6. go verifyPaced(APPS93.SFS, index)
  7. готово: x11-ready больше не зависит ни от SHA, ни от сборки слоёв
```

**verifyPaced — та же проверка блоками, но с темпом** (новое):

```go
func verifyPaced(path string, size int64, index []byte) error {
    // verifyDesktopBlocks как есть (xdesktop_linux.go:303-354), но:
    // после каждого прочитанного 1 МиБ-блока — пауза:
    time.Sleep(4 * time.Millisecond)   // ~20% duty по I/O: карта отдывается X
    // при несовпадении блока:
    //   os.Create("/run/z50-x/verify-failed" + блока) + лог; рабочий стол продолжает работать,
    //   баннер рисует меню-рендерер (menuRenderer.refresh по файлу-маркеру)
}
```

- Арифметика [О]: суммарный фоновой поток 299 МБ при 4,5 МБ/с ≈ 66 с чистого I/O; при ~25 %-duty в первые 43 с (X-фаза) проверка завершается к ~100–130 с, X не голодает. Совпадение блоков не меняется (index уже в initramfs [S: `build_lcd_release.py:190-193`]).
- Политика отказа: битый блок больше не убивает загрузку (сейчас — `return err` → `stage=desktop.failed`, стола нет [S: `:425-427, 563-566`]); вместо этого баннер + продолжение. Это **изменение контракта**: принести владельцу отдельно.
- Ветку `assembleDesktop` (tmpfs-сборка частей) сохраняем как fallback для старых карт с частями [S: `:369-390`] — код не удалять, только переставить приоритет пути.

**Риск:** средний. (а) squashfs с карты читается лениво — холодные запуски приложений в первые ~2 минуты идут по карте с конкуренцией от фоновой проверки; лечится темпом и (для ощущения) прогревом M1. (б) битые блоки всплывут позже — баннер обязателен. (в) 192→32 МБ tmpfs: в upper-слое живут только настройки и мелкие кэши — 32 МБ достаточно, web-cache и так в XDG_RUNTIME_DIR [S: `launch.sh:17`].

**Проверка:** пары загрузок: `desktop.x11-ready` в журнале раньше `image-verified`-фона; `perf` во время X-фазы (не замедлилась ли); инъекция битого блока в копии APPS93.SFS → баннер.

### 3.3. Новая таблица сроков

| Этап | r99/r100 [К] | r104 [О] | r105+106 [О] |
|---|---|---|---|
| Загрузчик → kernel.enter | [Г] 8–15 (не таймстампировано) | то же + метки; возможно −0…−12 (§2.2) | −0,5…−1,5 (CRC-таблица §2.3) |
| kernel.enter → init.enter | 6,0 | 4,0–5,0 (handover 1000, без testcpus) | 3,5–4,5 (-O2/PREEMPT) |
| карта найдена | +1,0 | +1,0 | +1,0 |
| проверка base (SHA) | +46,6 | **фоном** | фоном |
| сборка apps в tmpfs | +21,6 | **0** (маунт файла) | 0 |
| маунты | +3,9 | +3–4 | +3–4 |
| X-фаза | +42,7 | +42,7 | +28–33 (−python/xfconf, -O2) |
| **x11-ready от kernel.enter** | **+121,8** | **+52…+58** | **+38…+45** |
| плюс загрузчик [Г] | +8–15 | +8–15 | +2…+13 |

**Реалистичная цель: готовый стол (первый тап принимается) ≈ 60–73 с от подачи питания на r104 и ≈ 40–58 с на r106** [О/Г], против ≈130–137 с сейчас [О: 122 + [Г] 8–15].

### 3.4. Сессия: убрать python-хелперы и xfconf (детали к U4/U5 из B1)

- `session.sh:20-21` стартует **два** python3 (XDamage-наблюдатель + инжектор XTest). Заменить **одним** статическим C-хелпером `zinput` (сборка в debian-armel chroot, того же конвейера, что bluetoothd [S: `mount.sh:44-53`]): один процесс читает pointer-FIFO (XTest, задержки параметром), ведёт XDamage и пишет файл damage-прямоугольников (формат §4.3). Каркас:

```c
/* zinput.c — один процесс вместо input.py ×2 (session.sh:20-21) */
/* потоки: (1) reader FIFO: click/move/tab/key/open/ready; (2) XDamage → /run/user/1000/damage */
/* XTestFakeButtonEvent(dpy,1,1,press_ms); … (0,release_ms); press/release из argv (5/15 по умолчанию) */
/* 'ready': ждать _XSETTINGS_S0 ТОЛЬКО если xfsettingsd запущен, иначе сразу input-ready */
```

- Ожидаемо: X-фаза **−5…−15 с** [О: U4, два старта python3+ctypes-Xlib по 3–8 с], минус один постоянный процесс.
- xfconf/xfsettingsd: не ставить в base (U5): `session.sh` уже живёт без них [S: `:17,22,28`], jwmrc-ветка уже есть [S: `mount.sh:69-71`]. Минус xfconfd 4,7 % CPU [К: r98-live-cpu] и −1…−2 с X-фазы. Риск: GTK без xsettings — шрифты по умолчанию; проверить визуально.
- `setxkbmap` и xfconf-query в `session.sh:25-32` — убрать вместе с xfconf; раскладка us уже дефолт [Г: проверить, что клавиатура BT-пэда не ломается — smoke].

---

## 4. Q3. Простой и отзывчивость

### 4.1. (a) exmcu-цикл 250 мкс: адаптивная пауза (прерывание недоступно)

Что ждёт цикл [S: `exmcu_linux.go:452-563`]: GPIO-бит готовности MCU `read32(gpio,off)&0x400` (:555), флаг «SPI занят» (:560), и таймерные события: `modeDeadline` (:454), `releaseAt` (подсветка, ~103 мс, :458), `observeAt` (:480), `btReplyCode` (:487), очередь bt-действий с шагом 20 мс (:499-526), `restorePin`+SPI-ready `0x200` (:469).

**Прерывание сейчас недоступно**: в kernel.config нет ни GPIOLIB, ни GPIO_SYSFS, ни PINCTRL_MILBEAUT (grep пуст [S]) — нечего epoll-ить; линия готовности MCU теоретически может приходить на IRQ-пин, но пин-мут под наше ядро не описан [Г]. Работа через модуль z50-stages возможна, но это ядерная линия работ — не сейчас.

**Изменение (два состояния сна):**

```go
// exmcu_linux.go, readCameraButtons(), вместо безусловного Sleep(250µs) (:452-453):
busy := btReplyCode != 0 || len(btQueue) > 0 || btBusy || !modeDeadline.IsZero() ||
        !releaseAt.IsZero() || !observeAt.IsZero() || pending || restorePin != nil
if busy {
    time.Sleep(250 * time.Microsecond) // активный обмен MCU/SPI — как сейчас
} else {
    time.Sleep(4 * time.Millisecond)   // тишина: кнопка всё равно квантуется MCU
}
```

- Латентность: тап кнопки → готовность → ответ ≤4 мс вместо ≤0,25 мс — на человеческих масштабах незаметно; `releaseAt` (подсветка) дрожит ±4 мс при типе ~103 мс [Г: приемлемо, проверить фото-фейд]; чек радиостатуса раз в 20 мс сохраняется (4 мс — делитель).
- Арифметика [О]: 49 % ядра = 4000 пробуждений/с × ~122 мкс [К-база: ui-perf §3.1]; в простое 250/с → **~3–6 %** в паузах между событиями; освобождается ~43 % одного ядра.
- Риск: пропустить короткий флаг готовности при 4 мс окне — флаг держится до ответа (протокол MCU с подтверждением) [Г: сверить по `mcu`-трейсу до/после].
- Проверка: `mcu` в консоли (трейс кадров не должен потерять кадры), срез `/proc/<pid exmcu>/stat` дважды за 60 с.

### 4.2. (b) panel-touch и usb-recovery

- panel-touch [S: `panel_touch_linux.go:112-133`]: 32 мс опрос + busy-wait `wait()` с дедлайном 30 мс (:34-46). Изменение: адаптив 32 мс в течение 1 с после последнего изменения контакта → 64 мс в тишине (чип сам ведёт скан-цикл; регистр 2 отдаёт актуальное состояние). Арифметика [О]: 7 % → ~3,5–4 % ядра. Риск: +до 32 мс к старту тапа в простое — измерить «тап→событие» из §6. Альтернатива-интерцепт: у FT-чипов есть INT-линия, но GPIO-инфраструктуры в ядре нет (§4.1) — не сейчас.
- usb-recovery [S: `usb_recovery_linux.go:19-45`]: выход из ожидания `/dev/ttyGS0` по 1 с — ок; рабочий цикл тоже 1 с → 3 с, а лог состояния печатать только при смене (уже так, :42-45). 11,5 % [К r98] объяснялись не частотой, а, вероятно, чтением sysfs UDC, дёргающего DWC3 [Г: ui-perf §3.1] — поэтому: кэшировать state, читать `/sys/.../state` раз в 3 с, MMIO-страницу (:53) читать только когда `usbEnumerationPending`. Ожидаемо 11,5 % → 1–3 % [Г — обязательно сверить cmdline/comm процесса в r103, ui-perf §6.1].
- irq/31-dwc3 6 % [К: r98] — это консольный трафик; не трогаем (нужна для измерений).

### 4.3. (c) Damage-прямоугольники вместо полного сравнения

Сейчас: `input.py --damage` пишет 4-байтовый счётчик поколений [S: `input.py:32-43`]; Go при каждом поколении делает полный проход сравнения строк с бюджетом 10 мс и докаткой по 8 строк [S: `xdesktop_linux.go:113-122`] — это и есть ~40 % PID 1 в простое при вращающемся damage [Г: ui-perf §2.5].

**Формат файла /damage (расширение, не сломать старый Go):** 4-байтовая головка `head` (как сейчас), затем кольцо 255 записей по 16 Б:

```
offset 0:      u32 head         (монотонный номер последней записи, 0 = пусто)
offset 4+16*k: u32 seq, u16 x, u16 y, u16 w, u16 h, u16 pad, u16 pad   (k = (seq-1) mod 255)
```

`input.py` (заменяется на zinput, §3.4 — логика та же):

```python
class DamageNotify(c.Structure):
    # 32-битный ARM: type@0, serial@4, send_event@8, display@12, damage@16,
    # drawable@20, x@24, y@28, width@32, height@36, timestamp@40
    _fields_ = [("type", c.c_int), ("serial", c.c_ulong), ("send_event", c.c_int),
                ("display", c.c_void_p), ("damage", c.c_ulong), ("drawable", c.c_ulong),
                ("x", c.c_int), ("y", c.c_int), ("width", c.c_int), ("height", c.c_int)]
# на каждое событие: seq += 1; запись 16 Б в слот; затем head=seq (последней — чтобы Go не читал полупись)
```

Go (`xdesktop_linux.go`):

```go
// needsScan (:86-102): читать head; если head > f.damageSeq — прочитать записи
// seq = f.damageSeq+1 .. head, объединить в union прямоугольников (x0,y0,x1,y1),
// f.damageSeq = head; вернуть true. 350-мс полный sweep оставить как есть (:97).
// render (:104-156): если есть union — вместо цикла y:=startRow..uiHeight
//   идти y:=union.minY..union.maxY и кодировать в encodeXRows только пересечение строки с union
//   (лево/право-трим уже есть, :130-137); f.rects = nil после прохода.
// Курсор: расширить union на cursorBounds — уже делается через cursorDirty.
```

- Ожидаемо [О]: простой стол без событий damage → проходы сравнения исчезают; PID 1 41 % → <8 %; частичные обновления — сравнение только строк union'а (например меню-окно 400×300 = 26 % кадра).
- Риск: событие потеряно/пропущено → 350-мс sweep и флаг `first` уже страхуют [S: :97, :381]; полупись записи → head пишется последним; mmap-файл растёт 4→4100 Б — открыть заново (Go открывает после input-ready [S: :532], порядок уже верный).
- Проверка: `perf` (frames/cursor) до/после; 10 замеров счётчика damage по 2 с (ui-perf §6.3); визуально — прокрутка, клипы.

### 4.4. (d) Задержки клика: 12/65 → 5/15 (+ холодный случай)

- Где: `input.py:79-80` (в zinput — параметры). Фиксированная цена клика 77 мс → 20 мс: **−57 мс на каждый клик** [О].
- Комментарий в коде [S: :77-79] объясняет 65 мс: WM должен успеть take pointer grab при холодном старте. Оставить 65 мс только для клика по пункту меню при ещё не появившемся окне (cold-launch, флаг от launch.sh пути `open`) — в остальных случаях 5/15. Проще: сначала глобально 5/15 + прогон smoke (в т.ч. холодный Settings по tray) — если ловим потерянные клики, вернуть 65 только для `open`.
- Проверка: 10 тапов с ПК-метками (как r100-live-focus), время «тап→damage»; холодный запуск не теряет клик.

### 4.5. (e) Почему Xvfb занят в простое и как выяснить

Замер r98 (21 %) брался в сессии с открытыми thunar/браузером [К: ui-perf §3.1] — поэтому «Xvfb жуёт в простое» может оказаться артефактом сессии. Известные постоянные потребители Xvfb: перерисовки окон приложений (GTK-анимации отключены [S: `session.sh:30-32`]), часы JWM (раз в минуту), XTest/XDamage-обслуживание.

Метод (после r103, без догадок):
1. Свежая загрузка, 60 с без касаний: `perf`, `cat /proc/$(pidof Xvfb)/stat` ×2, дельты счётчика /damage (10×2 с) — «есть ли события в простое».
2. Если damage крутится: `user xwininfo -root -tree` и `user xlsclients -l` (x11-utils в base [S: build-rootfs.sh:8]) — найти окно, чьи координаты совпадают с зоной перерисовки (зону взять из прямоугольников §4.3 — появится лог rect'ов).
3. Если damage стоит, а Xvfb ест: снимать `/proc/<xvfb>/stat` (utime/stime отдельно) и `perf` — тогда это обслуживание 25 Гц-опросов нашего же кода (needsScan pread) — лечится §4.3 и снижением частоты опроса при отсутствии событий.

Решение принимается по данным r103; предвыдвигать «фикс Xvfb» нельзя.

### 4.6. (f) Путь кадра: кэшируемый LCD + cacheflush; rgba; GEVG

**Порядок: сначала кэш, потом rgba, GEVG — только после них** (GEVG-карта — ITOGI §0.5/§0.6, не повторяю).

1. **Кэшируемое отображение framebuffer** (новое поверх B1 §4 п.11 — уточнено чтением `lcd_linux.go`):
   - Сейчас: `openCameraScreen` mmap `0xdfc00000` c **O_SYNC** → некэшируемые записи, каждый сторе — отдельная транзакция DDR [S: `lcd_linux.go:228-237`].
   - Изменение: открыть второй fd `/dev/mem` **без O_SYNC** для framebuffer-диапазона (mmap кэшируемый), писать кадр в него, после каждой порции — clean по диапазону ARM-сисколлом:

```go
const __ARM_NR_cacheflush = 0x0f0002 // ARM Linux private syscall (clean+invalidate D-line range)
syscall.Syscall(__ARM_NR_cacheflush,
    uintptr(unsafe.Pointer(&cameraMap[start])),
    uintptr(unsafe.Pointer(&cameraMap[end])), 0)
```

   - Арифметика [О: из B1 §4 п.11]: копия полного кадра 691 КиБ из некэша ≈ 4,6–6,9 мс → cached memcpy ~1,7–2,6 мс + flush 1–2 мс → **−2…−4 мс на полный кадр**, ещё больше на курсорных.
   - Риск: scanout-контроллер читает DDR напрямую — кадр обязан быть вычищен до конца каждой подачи; частичные подачи чистить по диапазонам `copyLCDRect` (уже есть границы [S: `menu_render_linux.go:28-33`]). Разрыв кадра (tearing) — как сегодня (5–7 мс копии < 33 мс кадра [К: ui-perf §2.6]).
   - Проверка: `perf max_cursor_us` до/после + глаз (полосы/артефакты); откаты — вернуть O_SYNC-вариант.

2. **rgba в X-пути** (то, чего в прежних планах не было зафиксировано: команда есть, но **X-путь жёстко пишет yyuv** [S: `xdesktop_linux.go:165-166`]; `/run/lcd-mode` читает только меню [S: `menu_render_linux.go:145-150`]):
   - Шаг 1: `xdesktop_linux.go:165` → `mode, pattern := lcdSettings()` (или кэш + проверка раз в секунду) — тогда `write /run/lcd-mode rgba ui` + тап проверяет **настоящую** команду без пересборки.
   - Шаг 2 (если картинка верна на камере): в режиме rgba `encodeXRows` заменяется прямой копией BGRA-строк (порядок байт в GRCH0 `0x03000102` [S: `lcd_diagnostic_linux.go:94-95`] — сверить с фактическим порядком Xvfb BGRA на стенде/в QEMU).
   - Осторожно с арифметикой: rgba пишет 1,38 МБ вместо 0,69 МБ [К-замечание: ITOGI §0.10] — **выигрыш появляется только вместе с кэшируемым отображением** (п.1). После п.1 rgba убирает YCbCr-энкодер целиком: −10…−15 мс на полный кадр [О: ITOGI §0.6 таблица].
   - Риск: альфа-плоскость A8 уже поддержана [S: `lcd_diagnostic_linux.go:62-71`]; цвета/матрица — проверить на изображение-эталон.
   - Проверка: `write /run/lcd-mode rgba ui` из консоли, `tap`, фото экрана; откат — `write /run/lcd-mode yyuv ui` (режим волатильный [S: `lcd_diagnostic_linux.go:17-19`]).

3. **GEVG** — ссылка: карта внедрения и оценки в ITOGI §0.5–§0.6; в мой план входит только как «после §4.6 п.1–2» (останутся копирование в scanout и курсор). Здесь не проектируется.

4. Троттлинг 15/25/6 fps [S: `main_linux.go:401-409`] поднимать **только после** §4.3+§4.6.1–2 (иначе чаще гоняем дорогой кадр). Критерий: `perf max_cursor_us` < 12 мс на полном кадре → поднять потолок 25→30.

---

## 5. Q4. Открытие программ: структурно, без RAM-резидентности (граница с M1)

M1 делает прогрев/резидентность. Ниже — только структура запуска.

### 5.1. Чем является холодный запуск сейчас [К]

Settings = `launch.sh settings` → `xfce4-settings-manager` [S: `launch.sh:23`]: **18,1 с** холодных [К: r100-live-focus.txt:14-15]. Состав [Г + О]: чтение бинарника+библиотек GTK/xfce из squashfs базового слоя по карте (лениво, 4,5 МБ/с) + init GTK + xfconf-клиент + отрисовка. Теплое переключение на уже открытое окно — 0,55–0,61 с [К: :34-39].

### 5.2. Список — мгновенно: JWM-подменю и/или страница камеры-меню

**Вариант A — подменю JWM** (минимальная правка `jwmrc`):

```xml
<Menu label="Settings" height="12">
  <Program label="Display">sh /opt/z50/launch.sh settings-display</Program>
  <Program label="Keyboard">sh /opt/z50/launch.sh settings-keyboard</Program>
  <Program label="Mouse">sh /opt/z50/launch.sh settings-mouse</Program>
  <Program label="All settings">sh /opt/z50/launch.sh settings</Program>
</Menu>
```

`launch.sh` — новые case'ы, exec **диалога** напрямую (`xfce4-display-settings`, `xfce4-keyboard-settings`, `xfce4-mouse-settings`; наличие проверить в r103: `user ls /usr/bin/xfce4-*settings*`). Список открывается мгновенно (jwm рисует меню сам), а тяжёлый старт несёт только выбранный диалог. Выигрыш по «времени до осмысленного действия» — секунды ожидания списка исчезают [О]; сам диалог холодный — те же GTK-затраты (см. §5.4/M1).

**Вариант B — страница камеры-меню** (наш рендер, без X вообще):

Механика страницы [S]: страницы = табы в `menuRenderer`; тексты `pageLines()` (`ui.go:104-127`, titles `:132`), тап по табу `click()` (`ui.go:185-201`, границы `tabBounds`), строки по y=216+i×58 (`ui.go:141-143`). Камеры-меню видно, когда `xVisible=false` — это делает опрос `camera-menu` [S: `xdesktop_linux.go:545-556`] и пункт jwmrc:14.

Добавление 4-го таба «Settings»:
1. `ui.go:132`: `titles := []string{"System", "Input", "Bluetooth", "Settings"}` (4 таба влезают: ширина таба/4);
2. `ui.go:104`: `case 3:` — строки-плитки («Display», «Keyboard», «Mouse», «Wi-Fi», «Bluetooth», «Files», «All settings»);
3. `ui.go:185`: цикл `i < 3` → `i < 4`;
4. обработка тапа по строке страницы 3: **перейти в X и передать команду запуска** — PID 1 уже умеет писать в pointer-FIFO [S: `frame.send` `xdesktop_linux.go:78-82`; `frame.input` открывается :500-503], а warm-путь launch.sh читает `open <app> 0` [S: `launch.sh:8-11`] и `WindowLauncher.open` [S: `focus.py:51-60`]. Значит: `xVisible.Store(true)` + `frame.send("open", …)`. Требуется расширить словарь `open` в zinput (§3.4) с `settings` на полный список.

Выигрыш варианта B: список появляется за ~1 кадр Go-рендера (~10–20 мс), до этого пользователь и так был в камеры-меню. Риск: строка запуска обходит jwm — тот же launch.sh, значит поведение (flock, один инстанс) сохраняется [S: `launch.sh:30-33`].

**Рекомендация: делать A и B как одну работу** (один словарь команд, два входа: тап-меню jwm и страница камеры-меню).

### 5.3. Диалоги вместо менеджера

Отдельный диалог — тот же пакет xfce4-settings, меньше собственной логики, тот же набор библиотек [Г]. Честная арифметика: выигрыш против менеджера небольшой (менеджер лёгкий сам — 18 с это в основном GTK+библиотеки с карты). Настоящая экономия в связке: (а) список мгновенен, (б) запускается только нужный диалог, (в) после фоновой проверки (r104) и прогрева M1 чтение библиотек из page cache. Измерить в r105: холодный `settings-display` vs `settings` — данные решат, оставлять ли менеджер в меню вообще.

### 5.4. Прочее структурное

- **Один zinput вместо 2×python3** — уже §3.4 (это и старт сессии, и постоянный минус ~2 процесса).
- **Не оборачивать GTK-программы в python без нужды**: `browser.py` использует gi-биндинги — python обязателен в его пути [Г: по импортам; заменять на C-обвязку WebKit не проектирую]. А вот обёртки типа `wifi`/`bt` (тоже python [S: `launch.sh:21-22`]) запускаются редко — не приоритет.
- **`launch.sh` cold-path уже без xdotool** [S: `:34-38`] — не трогать; wait-цикл с `sleep 1` (:57-64) остаётся только на warm-пути: снизить шаг до 0,2 с — окно активируется раньше на ~0,8 с [О].

---

## 6. Q5. Измерения первыми: минимальное расширение USB-консоли

### 6.1. Код: `sh` (initramfs, root) и `user` (desktop root, uid 1000), с таймаутом

`debugshell_linux.go` — добавить в `shellCommand` два case (структура switch уже есть, :116-268; peek/poke уже показывают паттерн child-exec :204-209):

```go
case "sh": // одна строка шелла в initramfs-корне, root, таймаут 10 с
    if len(f) < 2 {
        fmt.Fprintln(w, "usage: sh COMMAND")
        return
    }
    ctx, cancel := context.WithTimeout(context.Background(), 10*time.Second)
    defer cancel()
    c := exec.CommandContext(ctx, "/bin/busybox", "sh", "-c", strings.Join(f[1:], " "))
    out, err := c.CombinedOutput() // stdout+stderr в консоль
    if len(out) > 32<<10 {
        out = out[:32<<10]
    }
    w.Write(out)
    fmt.Fprintln(w)
    if ctx.Err() != nil {
        fmt.Fprintln(w, "[timeout 10s]")
    } else if err != nil {
        fmt.Fprintln(w, "["+err.Error()+"]")
    }

case "user": // одна строка внутри desktop-root как uid 1000, таймаут 20 с
    if len(f) < 2 {
        fmt.Fprintln(w, "usage: user COMMAND")
        return
    }
    ctx, cancel := context.WithTimeout(context.Background(), 20*time.Second)
    defer cancel()
    c := exec.CommandContext(ctx, "/bin/busybox", "chroot", xRoot,
        "/usr/bin/setpriv", "--reuid=1000", "--regid=1000", "--clear-groups",
        "/bin/sh", "-c", strings.Join(f[1:], " "))
    c.Env = []string{"PATH=/usr/bin:/bin", "HOME=/home/desktop", "USER=desktop",
        "DISPLAY=:0", "XDG_RUNTIME_DIR=/run/user/1000", "LANG=C.UTF-8"}
    out, err := c.CombinedOutput()
    if len(out) > 32<<10 {
        out = out[:32<<10]
    }
    w.Write(out)
    fmt.Fprintln(w)
    if ctx.Err() != nil {
        fmt.Fprintln(w, "[timeout 20s]")
    } else if err != nil {
        fmt.Fprintln(w, "["+err.Error()+"]")
    }
```

Примечания: `xRoot` уже есть (`xdesktop_linux.go:28` = `/run/z50-x/root`), PID 1 живёт в initramfs-пространстве и видит этот путь [S: `pivotDesktop` переносит только child `desktop-session`, `:480-483`]; `setpriv` в корне есть (pivotDesktop его использует :232); busybox chroot уже в ходу (`mount.sh`). help-строку дополнить. Риск: `sh` — это root-доступ по USB — консоль и так умеет poke/write; ничего нового в модели угроз. Таймаут обязателен (застрявшая команда вешает консольный обработчик; usbShell однопоточен :287-289).

### 6.2. Список измерений (до/после каждого шага; каждый пункт — отдельная загрузка, boot_id различает)

| # | Измерение | Как (консоль/ПК-метки) | Для какого шага |
|---|---|---|---|
| M1 | Разметка фазы загрузчика | `cat /run/z50-log/BOOTLOG.BIN`, декод (stage,counter)→с | §2.1; решает §2.2/2.3 |
| M2 | Ядровые метки | boot-журнал + `dmesg 200`; раз: `initcall_debug printk.time=1` | §2.7 |
| M3 | Холодная скорость SD | `sh echo 3 > /proc/sys/vm/drop_caches`; ПК-таймер вокруг `sha256 /run/z50-log/DESK93.SFS` | база для L3, r104 |
| M4 | CPU по процессам в простое | `sh cat /proc/1/stat` и `…/exmcu|panel|usb/stat` ×2 за 60 с, дельты utime+stime; comm через `sh cat /proc/N/cmdline` | §4.1–4.3, 4.5 |
| M5 | Частота damage в простое | 10× `cat /run/z50-x/root/run/user/1000/damage` через 2 с | §4.3, 4.5(e) |
| M6 | Кадры | `perf` после x11-ready и через 60 с (frames, cursor_frames, max_cursor_us) | §4.3, 4.6 |
| M7 | Тап→окно | ПК-метка вокруг `tap X Y`; затем `user sh -c 'i=0; until xdotool search --name "^Settings$"; do i=$((i+1)); [ $i -lt 100 ] || break; sleep 0.2; done'` | §4.4, 5.2 |
| M8 | Холодный/тёплый запуск программы | протокол r100-live-focus (tap + `Settings request/launcher returned`), отдельные загрузки для cold | §5.1–5.3 |
| M9 | X-фаза по составу | во время X-фазы `sh cat /proc/*/stat` срезы каждые 5 с (что ест: python3, jwm, Xvfb, dbus) | §3.4 |
| M10 | Сегментация X-фазы | добавить временные `log.Printf("stage=session.<маркер>")` в session.sh-обвязку (готово в r104) | §3.4 |

Критерии раунда (по образцу ui-perf §6): x11-ready ≤ 60 с (r104), init/exmcu в простое < 10 % каждый (r105), клик ≤ 30 мс до damage (r105), sha256 DESK93 холодный ≥ 4,5 МБ/с без деградации.

---

## 7. Q6. Пошаговый план китов

| Кит | Содержимое | Ожидаемые числа | Проверка на камере | Откат |
|---|---|---|---|---|
| **r103** | `sh`/`user` в debugshell; разбор BOOTLOG; `initcall_debug`-загрузка; срезы CPU (M4, M9); холодный SD (M3); наличие `xfce4-*-settings`; warm-мёртвых процессов comm | фаза загрузчика из [Г] → числа; списки виновников Xvfb/usb-poll | все M1–M9 базовые | перезапись карточки прежним kit'ом (никаких изменений поведения в kit'е нет) |
| **r104** | маунт до проверки + verifyPaced; APPS93.SFS одним файлом; bootargs: `sd_handover_ms=1000`, без `testcpus`; маркеры X-фазы | x11-ready 122 → **~55 с** [О]; питание→стол ≈ 60–73 с | пары загрузок (журнал), баннер при инъекции битого блока, M3/M6 | прежний kit; bootargs — правка board.dts назад |
| **r105** | exmcu адаптив 4 мс; damage-rects (zinput+Go); клик 5/15; panel 32/64; usb 3 с; сессия: zinput вместо 2×python3, без xfconf/xfsettingsd; подменю/страница настроек; launch.sh шаг 0,2 с | простой: exmcu ~5 %, init <8 %, клик −57 мс; X-фаза −5…−15 с; список настроек мгновенен | M4–M8; smoke полного дня (BT, Wi-Fi, браузер, видео) | пофазно: каждый пункт — отдельный commit/kit-флаг; риск-пункт один — zinput (fallback: вернуть input.py) |
| **r106** | ядро: -O2/PREEMPT_VOLUNTARY/HZ_250/PERF_EVENTS (+отдельно Thumb-2); cached fb+cacheflush; `/run/lcd-mode` в X-пути + rgba-тест; readahead 512–1024 КиБ; (отдельная линия координатора: такт SD 25 МГц, L3) | X-фаза ещё −2…−6 с; полный кадр −3…−6 мс; холодные запуски быстрее | M6/M8 до-после; `dmesg` на hrtimer/mmc; откат конфига | конфиг-флаги и файл lcd_linux.go/xdesktop_linux.go по одному |

**Реалистичный конечный итог [О/Г]:** питание→готовый стол ≈ **45–60 с** (сейчас ≈130–137 с [О: 122+загрузчик]); первое осмысленное окно настроек: список мгновенно, диалог холодный ≈ 8–14 с (r104) → 4–8 с с прогревом M1; тёплое переключение окон остаётся ~0,6 с (уже быстро); клик −57 мс; свободные ~60–70 % ядра уходят браузеру/декодеру.

**Не лечится софтом:** исполнение JavaScript на 400 МГц soft-float без эффективного JIT (google.com: `finished` +119,3 с [К: ui-perf §3.2]); тяжёлые современные страницы; отсутствие L2/FPU; потолок карты 4,5 МБ/с без L3; артефакты tearing на полном кадре без двойной буферизации (отдельная линия L1 §2 S1/S2).

---

## 8. Открытые вопросы

1. Кэширует ли ROM FAT API хвост сектора между запросами по 128 Б — решается метками BOOTLOG (r103), потом эксперимент 512 Б (§2.2).
2. Держится ли флаг готовности MCU ≥4 мс (для адаптивного сна exmcu) — трейс `mcu` до/после (§4.1).
3. Кто генерирует damage в «простое» сессии с открытыми окнами — измерение M5 + xwininfo (§4.5).
4. Поведение `sd_handover_ms=1000` с ранними printk (теряются ли нужные записи консоли на карту) (§2.7).
5. Наличие отдельных `xfce4-*-settings` в слое (r103: `user ls /usr/bin`).
6. Семантика ошибки фоновой проверки: достаточно ли баннера, или нужна перемонтировка/сообщение на старте каждого приложения (§3.2).
7. Куда писать «запуск приложения» из страницы камеры-меню: расширять словарь `open` в zinput или прокладывать launch.sh-обвязку (§5.2).
8. Thumb-2 + прямой Image: подтверждение входа одной загрузкой (§2.6).

## 9. Что не проверено

- Ничего из перечисленного не выполнялось на камере (по правилам раунда); все эффекты — [О]/[Г].
- `lcd-mode rgba` на железе не подтверждён (в логах r49 только записи регистров [К: ITOGI §0.3]); X-путь до r106 его вообще не читает.
- Формат BOOTLOG.BIN-журнала (раскладка записей, где хвост) не декодирован по факту — r103.
- Состав X-фазы по процессам на камере (M9) никогда не снимался.
- Cached-fb + cacheflush: когерентность с scanout-контроллером на этом SoC не проверялась (dirty/pte атрибуты /dev/mem-mmap без O_SYNC).
- Взаимодействие zinput с `_XSETTINGS_S0`-ожиданием при удалённом xfsettingsd (ветка не отрабатывалась с r102).

## 10. Файлы-доказательства

| Файл | Строки | Что доказывает |
|---|---|---|
| [`линукс\linux_stage.py`](../linux-r1-r102/linux_stage.py) | 35-90 | stage читает zImage/dtb/initramfs через read_exact, побитовый crc32, вход `bx r3` |
| [`линукс\sapp\build_sapp_linux.py`](../linux-r1-r102/sapp/build_sapp_linux.py) | 14, 147, 161-171, 1710-1752, 1803-1862, 1866-1991, 1993-2013, 2104-2111 | 128-Б ROM-чтения, KERNLOG 512 секторов+watch, побитовый CRC, checkpoint 48 МГц, прямой Image |
| [`линукс\out\linux-r102\release\kernel.config`](../linux-r1-r102/out/linux-r102/release/kernel.config) | grep | PREEMPT_NONE, -Os, HZ_100, NEON=y, нет RD_XZ/GPIOLIB/FTRACE/KPROBES/PERF_EVENTS |
| [`линукс\out\linux-r102\release\board.dts`](../linux-r1-r102/out/linux-r102/release/board.dts) | 9, 14 | bootargs (testcpus, handover 3000, loglevel=3), mmc 25 МГц, fb-region no-map |
| `линукс\out\linux-r102\release\z50-sd-handover-time.patch` | 9-17 | handover kthread, clamp 1000-60000 |
| [`линукс\out\linux-r102\src\xdesktop_linux.go`](../linux-r1-r102/out/linux-r102/src/xdesktop_linux.go) | 28, 78-102, 104-194, 212-233, 238-299, 303-354, 356-557 | damage-протокол, render, verify-before-mount, assemble, mount, X-ожидание, camera-menu |
| [`линукс\out\linux-r102\src\main_linux.go`](../linux-r1-r102/out/linux-r102/src/main_linux.go) | 393-409, 546-583 | троттлинг fps, порядок старта PID 1 |
| [`линукс\out\linux-r102\src\exmcu_linux.go`](../linux-r1-r102/out/linux-r102/src/exmcu_linux.go) | 135, 452-453, 454-563 | 250-мкс цикл и что он ждёт |
| [`линукс\out\linux-r102\src\panel_touch_linux.go`](../linux-r1-r102/out/linux-r102/src/panel_touch_linux.go) | 34-46, 112-133 | 32-мс опрос, busy-wait |
| [`линукс\out\linux-r102\src\usb_recovery_linux.go`](../linux-r1-r102/out/linux-r102/src/usb_recovery_linux.go) | 19-45 | 1-с опрос UDC |
| [`линукс\out\linux-r102\src\lcd_linux.go`](../linux-r1-r102/out/linux-r102/src/lcd_linux.go) | 30-64, 133-138, 224-238 | O_SYNC-маппинг LCD, async lcd-init |
| [`линукс\out\linux-r102\src\lcd_diagnostic_linux.go`](../linux-r1-r102/out/linux-r102/src/lcd_diagnostic_linux.go) | 20-83, 85-135 | режимы presentCamera, rgba-конфигурация GRCH0 |
| [`линукс\out\linux-r102\src\menu_render_linux.go`](../linux-r1-r102/out/linux-r102/src/menu_render_linux.go) | 28-33, 99-112, 139-211 | copyLCDRect, /run/lcd-mode только в меню, pageLine-рендер |
| [`линукс\out\linux-r102\src\ui.go`](../linux-r1-r102/out/linux-r102/src/ui.go) | 104-145, 180-201 | страницы камеры-меню, табы, «Open desktop» |
| [`линукс\out\linux-r102\src\debugshell_linux.go`](../linux-r1-r102/out/linux-r102/src/debugshell_linux.go) | 93-114, 116-268, 270-294 | текущие команды консоли, паттерн child-exec |
| [`линукс\out\linux-r102\src-desktop\session.sh`](../linux-r1-r102/out/linux-r102/src-desktop/session.sh) | 3-33 | состав X-фазы, xfconf, XSETTINGS-ожидание |
| [`линукс\out\linux-r102\src-desktop\input.py`](../linux-r1-r102/out/linux-r102/src-desktop/input.py) | 32-43, 61-73, 77-93 | damage-счётчик, XSETTINGS-wait, задержки 12/65 |
| [`линукс\out\linux-r102\src-desktop\launch.sh`](../linux-r1-r102/out/linux-r102/src-desktop/launch.sh) | 4-11, 23, 30-64 | warm/cold пути, settings→manager, flock |
| [`линукс\out\linux-r102\src-desktop\mount.sh`](../linux-r1-r102/out/linux-r102/src-desktop/mount.sh) | 8-19, 21-33, 44-71, 72-117 | tmpfs, два squashfs, overlay, jwmrc-ветки, VLC |
| `линукс\out\linux-r102\src-desktop\jwmrc` | 3-15, 20-33 | RootMenu, Camera controls, tray-кнопки |
| [`линукс\out\linux-r102\src-desktop\focus.py`](../linux-r1-r102/out/linux-r102/src-desktop/focus.py) | 51-60 | словарь open (web/settings) |
| [`линукс\out\camera-runs\r100-live-focus.txt`](../linux-r1-r102/out/camera-runs/r100-live-focus.txt) | 14-15, 34-39 | cold Settings 18,1 с; тёплый фокус 0,55-1,06 с |
| [`isledovania\2026-12-06-LINUX-GEVG-ACCEL-ITOGI-RU.md`](2026-12-06-LINUX-GEVG-ACCEL-ITOGI-RU.md) | 88-104, 159-222, 254-282, 1280-1506 | что уже сделано/спланировано (L1-L8, U1-U10), GEVG-карта |
| [`isledovania\2026-12-04-perf-overclock\ui-perf\REPORT-RU.md`](2026-12-04-perf-overclock/ui-perf/REPORT-RU.md) | 45-141, 193-283, 287-345, 348-387 | хронология r98, кто ест CPU, ranked, C1-C4, план измерений |

