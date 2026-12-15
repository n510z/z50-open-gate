# V1: теория — как сделать V4L2 для аппаратного H.264-декодера Nikon Z50

Дата: 2026-12-06. Автор: агент V1 (дизайн-раунд). Задача: спроектировать стандартный V4L2 stateful-интерфейс
над драйвером декодера `nikon,z50-h264` (0x24070000). Создан один файл: этот отчёт; ничего вне
[`Z:\proshivka\isledovania\2026-12-06-ui-speed-design\V1-v4l2\`](./).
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

- Драйвер (read-only): [`Z:\proshivka\линукс\kernel\z50_h264_regs.c`](../../../linux-r1-r102/kernel/z50_h264_regs.c) (317), `z50_h264_regs.h` (81),
  `z50_h264_platform.c` (733), [`Z:\proshivka\линукс\kernel\buildvm\h264-probe.sh`](../../../linux-r1-r102/kernel/buildvm/h264-probe.sh).
- DT: [`Z:\proshivka\линукс\out\h264-linux-sequence8\board.dts`](../../../linux-r1-r102/out/h264-linux-sequence8/board.dts) (узел 63-70, пул 14-21).
- Отчёты: [`Z:\proshivka\isledovania\2026-12-06-dsp-status\ST1-h264-state\REPORT-RU.md`](../../2026-12-06-dsp-status/ST1-h264-state/REPORT-RU.md) (ссылки на все
  камерные логи `линукс\out\camera-runs\*`; успех 19:22 — first-picture-857fbbba.txt:48-77) и
  [`Z:\proshivka\isledovania\2026-12-04-VIDEO-PLAYBACK-ITOGI-RU.md`](../../2026-12-04-VIDEO-PLAYBACK-ITOGI-RU.md) (протокол SDK/стока, L-слой, IRQ 78).
- Userspace: [`Z:\proshivka\линукс\out\linux-r102\src-desktop\lcd_video.py`](../../../linux-r1-r102/out/linux-r102/src-desktop/lcd_video.py).
- Референс ядра (только Read): `Z:\proshivka\mv10\sources\hypoxic_GP2-linux-4.19.124\` —
  `drivers\media\Kconfig`, `drivers\media\v4l2-core\Kconfig`, `drivers\media\common\videobuf2\Kconfig`,
  `include\media\v4l2-mem2mem.h`, `drivers\media\platform\coda\coda-common.c`,
  `drivers\media\platform\samsung\s5p-mfc\s5p_mfc_dec.c`, `Documentation\media\uapi\v4l\vidioc-decoder-cmd.rst`.
