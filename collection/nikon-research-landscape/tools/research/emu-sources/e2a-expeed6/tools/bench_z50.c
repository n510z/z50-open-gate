/*
 * Хост-стенд: прогон последовательности регистров драйвера Z50 (C 2.60)
 * через порт модели abaeyens expeed6_h264.c.
 *
 * Последовательность снята статически с декомпиляции
 * (z50-fw-decomp: lib/efiutils + services/network + services/movie):
 *   104d5cea (инициализация задачи) -> 102bf530, 102bf410/43a/464/48e(1)
 *   104d5f92 (старт записи)         -> 102bf7d0, 0xc00=0x1000, 0x464,
 *                                      102ab4c0 (банки+0x440=N<<12),
 *                                      102bf91c ("FELST"), 102bf4c4 (0x454=2)
 *   104d6062 (каждый кадр)          -> 0xc00=0x1000, 0x464, 0xc00=0x8000,
 *                                      0x454=1, ожидание события
 *   IRQ 110  (102bed12)             -> чтение 0xc28, ack 0xc30
 *   104d5356 (задача, бит 12)       -> 0xea4, кольца NAL, разбор byte7
 *   104d60ba (стоп)                 -> 0xc00=0x2000, 0x464
 *   104d5842 (бит 15)               -> 0x4ac, 0x4a4
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include "h264_port.c"

static H264 s;
static uint8_t *ram;
#define RAM_SIZE (512u * 1024u * 1024u)

static int hangs; /* счёт зависаний на опросе */

static uint32_t rd(uint32_t off)
{
    uint32_t v = h264_read(&s, off);
    return v;
}

static void wr(uint32_t off, uint32_t val)
{
    h264_write(&s, off, val);
}

/* опрос регистра до бита, максимум N попыток (на реальном железе - вечно) */
static uint32_t poll_bit(uint32_t off, uint32_t mask, int max_tries, const char *where)
{
    for (int i = 0; i < max_tries; i++) {
        uint32_t v = rd(off);
        if (v & mask) {
            return v;
        }
    }
    hangs++;
    printf("  [РАСХОЖДЕНИЕ] опрос 0x%x бит 0x%x (%s): модель не выставляет - "
           "на реальной прошивке вечный цикл (прочитано 0)\n",
           off, mask, where);
    return rd(off);
}

/* 102ab374: банк (param_4=порт, param_1=флаг, param_2=номер банка) */
static void bank_upload(int flag, int bankno, uint32_t addr, uint32_t size, int port)
{
    uint32_t ra, sa;
    if (flag == 0) {
        ra = bankno == 0 ? 0x490 : 0x498;
    } else if (port == 1) {
        ra = bankno == 0 ? 0x470 : 0x474;
    } else {
        ra = bankno == 0 ? 0x478 : 0x47c;
    }
    sa = bankno == 0 ? 0x494 : 0x49c;
    wr(ra, addr);
    poll_bit(ra, 1, 4, "банковский регистр, бит0 (модель возвращает записанное - ок)");
    wr(sa, size);
}

/* 102ab2fa: окна дескрипторов 0x438/0x43c */
static void plane_upload(int port, int second, const uint32_t *desc, int nbuf, int typebit)
{
    for (int j = 0; j < nbuf; j++) {
        uint32_t win = (uint32_t)(second ? 0x20 : 0) | (uint32_t)typebit | (uint32_t)(4 * j);
        if (port == 0) {
            win |= 0x40;
        }
        wr(0x438, win);
        wr(0x43c, desc[j * 3 + 2]);
        wr(0x438, win + 1);
        wr(0x43c, desc[j * 3 + 3]);
    }
}

/* 102aac10 - сокращённо: только регистры, влияющие на модель/вывод */
static void params_serialize(int W, int H, uint32_t mb, uint32_t gop)
{
    wr(0xe00, 0x8000u | (uint32_t)W);
    wr(0xe04, (uint32_t)H);
    wr(0xe0c, 29);
    wr(0xe10, gop & 0xfff);
    wr(0xe30, 0x42);
    wr(0xe34, 51);
    wr(0xc80, mb);
    wr(0xc84, mb & 0xffff);
    wr(0xc88, (mb & 0x3fffff) >> 16);
}

static uint32_t bank0_addr = 0x08000000, bank0_size = 0x00800000;
static uint32_t bank1_addr = 0x04000000, bank1_size = 0x00400000;
static uint32_t ring0_addr = 0x10000000, ring1_addr = 0x10004000, ring_size = 0x4000;
static uint32_t Y_addr = 0x30000000, UV_addr = 0x30000000 + 3984u * 2178u;

/* 104d5cea: инициализация */
static void drv_init(void)
{
    printf("== drv_init (104d5cea) ==\n");
    /* 102bf530: чтение 0x4f0 и 0xc00=0x800 */
    (void)rd(0x4f0);
    wr(0xc00, 0x800);
    /* 102bf410(1)/102bf43a(1)/102bf464(1)/102bf48e(1): сброс битов 3,1,0,2 */
    uint32_t v = rd(0x4f0); wr(0x4f0, v & 0x7);
    v = rd(0x4f0); wr(0x4f0, v & 0xd);
    v = rd(0x4f0); wr(0x4f0, v & 0xe);
    v = rd(0x4f0); wr(0x4f0, v & 0xb);
    printf("  0x4f0 после очистки = 0x%x\n", rd(0x4f0));
}

/* 104d5f92: первый кадр/старт */
static void drv_record_start(int W, int H, uint32_t mb, uint32_t gop)
{
    printf("== drv_record_start (10293a8c -> 104d5f92) ==\n");
    /* 102bf7d0: 0x4b8, команда 0xc00=0x400, опрос 0xc20 бит 4 (0x10) */
    wr(0x4b8, 0x12345678);
    wr(0xc00, 0x400);
    poll_bit(0xc20, 0x10, 4, "102bf7d0: готовность после команды 0xc00=0x400");
    /* 32 слова таблиц 0xa40..0xa7c, 0xc40..0xc7c, 0xce0, 0xddc - как в 102bf7d0 */
    for (int i = 0; i < 16; i++) {
        wr(0xa40 + 4u * (uint32_t)i, 0x11111111u);
    }
    for (int i = 0; i < 16; i++) {
        wr(0xc40 + 4u * (uint32_t)i, 0x22222222u);
    }
    wr(0xce0, 0x33333333);
    wr(0xddc, 0x44444444);
    wr(0xc00, 0x1000);
    wr(0x464, 0x10); /* (режим==2?1:0)|0x10 */
    params_serialize(W, H, mb, gop);
    /* 102ab4c0 -> 102ab3d6(ctx, порт, 0): */
    wr(0x404, Y_addr);          /* опорный кадр Y */
    wr(0x408, UV_addr);         /* опорный кадр UV */
    wr(0x480, 3984 | 0x40000000u | (0xF90u << 14)); /* шаги */
    bank_upload(0, 0, bank0_addr, bank0_size, 0);
    bank_upload(0, 1, bank1_addr, bank1_size, 0);
    wr(0x4a4, 0);
    wr(0x4b0, ring0_addr);
    wr(0x4c4, ring_size);
    wr(0x4b4, ring1_addr);
    wr(0x4c8, ring_size);
    uint32_t desc[9]; /* 3 буфера по 3 слова: [размер, Y, UV] */
    for (int j = 0; j < 3; j++) {
        desc[j * 3 + 0] = 3984u * 2178u * 3u / 2u;
        desc[j * 3 + 1] = Y_addr + (uint32_t)j * (3984u * 2178u * 3u / 2u);
        desc[j * 3 + 2] = UV_addr + (uint32_t)j * (3984u * 2178u * 3u / 2u);
    }
    /* в декомпиляции пары идут как (desc[3k+2], desc[3k+3]) - сдвинуто:
       фактически 102ab2fa берёт param_3[j*3+2] и param_3[j*3+3] */
    plane_upload(0, 0, desc - 0, 3, 0);
    plane_upload(0, 1, desc - 0, 3, 0);
    /* запуск первого кадра: 0x440 = число буферов << 12 (102ab4c0) */
    wr(0x440, 1u << 12);
    printf("  0x440 = 0x%x (бит0=%u) - оригинальная модель стартует только при бите0\n",
           rd(0x440), rd(0x440) & 1);
    /* 102bf91c: 'F','E','L','S','T' */
    wr(0xbd0, 0x46); wr(0xbd4, 0x45); wr(0xbd8, 0x4c); wr(0xbdc, 0x53); wr(0xbe0, 0x54);
    /* 102bf4c4: 0x454 = 2 */
    wr(0x454, 2);
}

/* 104d6062: обычный кадр */
static void drv_next_frame(void)
{
    wr(0xc00, 0x1000);
    wr(0x464, 0x10);
    wr(0xc00, 0x8000);
    /* 102bf50e: 0x454 = 1, затем ожидание события (evf бит 1) */
    wr(0x454, 1);
}

/* 104d60ba: стоп */
static void drv_stop(void)
{
    wr(0xc00, 0x2000);
    wr(0x464, 0x10);
}

/* 102bed12 + задача: IRQ читает 0xc28, ack 0xc30, разбор кадра */
static void irq_and_task(void)
{
    uint32_t st = rd(0xc28); /* 102bed12: ldr r1,[0x24070000+0xc28] */
    if (!st) {
        return;
    }
    wr(0xc30, st);           /* ack: str r1,[0x24070c30] */
    if (st & 0x1000) {       /* бит 12: конец кадра */
        uint32_t nnal = rd(0xea4);
        printf("  IRQ: статус 0x%x, NAL=%u, записи кольца:\n", st, nnal);
        /* 104d5356: две головы колец ctx[0xB]/[0xE], записи 8 байт;
         * здесь просто читаем кольцо 0 с позиции 0 (стенд пишет его подряд) */
        static uint32_t roff;
        for (uint32_t i = 0; i < nnal; i++) {
            uint8_t rec[8];
            memcpy(rec, ram + ring0_addr + roff, 8);
            roff += 8;
            if (roff >= ring_size) {
                roff = 0;
            }
            uint32_t addr = rec[0] | rec[1] << 8 | rec[2] << 16 | (uint32_t)rec[3] << 24;
            uint32_t len = rec[4] | rec[5] << 8 | rec[6] << 16 | (uint32_t)(rec[7] & 7) << 24;
            unsigned type = rec[7] >> 3;
            const char *tn = type == 1 ? "P" : type == 5 ? "IDR" : type == 7 ? "SPS" :
                             type == 8 ? "PPS" : type == 9 ? "AUD" : "?";
            printf("    NAL тип %2u (%-3s) адрес 0x%08x длина %u (byte7=0x%02x)\n",
                   type, tn, addr, len, rec[7]);
            if (addr + len <= RAM_SIZE && len > 4) {
                if (!(ram[addr] == 0 && ram[addr + 1] == 0 && ram[addr + 2] == 0 && ram[addr + 3] == 1)) {
                    printf("    [РАСХОЖДЕНИЕ] в буфете нет стартового кода 00 00 00 01\n");
                }
            }
        }
    }
    if (st & 0x8000) { /* бит 15: завершение */
        uint32_t bytes = rd(0x4ac);
        uint32_t a4 = rd(0x4a4);
        printf("  IRQ: завершение (бит 15): 0x4ac=%u байт, 0x4a4=0x%x (выбор банка=%u)\n",
               bytes, a4, (a4 & 0x20) ? 1 : 0);
    }
}

int main(void)
{
    setvbuf(stdout, NULL, _IONBF, 0);
    ram = calloc(1, RAM_SIZE);
    memset(&s, 0, sizeof(s));
    s.ram = ram;
    s.ram_size = RAM_SIZE;
    s.encode = 1; /* = env EXPEED_H264_ENCODE=1 в оригинале */

    printf("--- прогон 1: оригинальная модель, 1920x1080 (как в модели), GOP 30 ---\n");
    drv_init();
    drv_record_start(1920, 1080, 8160, 30);
    printf("-- кадры 1..3 (104d6062 + tick + IRQ) --\n");
    for (int f = 0; f < 3; f++) {
        drv_next_frame();
        h264_tick(&s); /* период таймера EXPEED_H264=fe ~ 33 мс */
        irq_and_task();
    }
    printf("-- стоп (104d60ba) + tick --\n");
    drv_stop();
    h264_tick(&s);
    irq_and_task();

    printf("\n--- прогон 2: правки (статус всегда, размеры из 0xe00/e04), 3840x2160 ---\n");
    h264_use_cfg_dims = 1;
    memset(&s, 0, sizeof(s));
    s.ram = ram; s.ram_size = RAM_SIZE; s.encode = 1;
    memset(ram, 0, RAM_SIZE);
    drv_init();
    drv_record_start(3840, 2160, 32400, 30);
    for (int f = 0; f < 3; f++) {
        drv_next_frame();
        h264_tick(&s);
        irq_and_task();
    }
    drv_stop();
    h264_tick(&s);
    irq_and_task();

    printf("\n--- прогон 3: зависания: 0xc20, 0xfc0, 0xc28 при frame_ns=0 (оригинал) ---\n");
    memset(&s, 0, sizeof(s)); s.ram = ram; s.ram_size = RAM_SIZE; s.encode = 1;
    h264_use_cfg_dims = 0;
    printf("  чтение 0xc20 (ждёт бит 4): 0x%x\n", rd(0xc20));
    printf("  чтение 0xfc0 (ждёт бит 24): 0x%x\n", rd(0xfc0));
    h264_expose_status = 0; /* как в оригинале: frame_ns не задан */
    printf("  чтение 0xc28 без EXPEED_H264 (оригинал): 0x%x -> IRQ/задача не работают\n", rd(0xc28));
    h264_expose_status = 1;

    printf("\n--- прогон 4: путь 0x440|1 (102aa77a, перезапуск сессии, состояние 3) ---\n");
    memset(&s, 0, sizeof(s)); s.ram = ram; s.ram_size = RAM_SIZE; s.encode = 1;
    drv_init();
    drv_record_start(1920, 1080, 8160, 30);
    for (int f = 0; f < 3; f++) { drv_next_frame(); h264_tick(&s); irq_and_task(); }
    printf("  frames=%u; драйвер пишет 0x440 = (cfg|1) = 0x10244001 (102aa77a)\n", s.frames);
    wr(0x440, ((0x02u << 24) | (0x02u << 16) | (1u << 12)) | 1);
    printf("  после: frames=%u bank_off=0x%x ring_off=0x%x -> счётчик GOP сброшен\n",
           s.frames, s.bank_off, s.ring_off);
    h264_tick(&s);
    irq_and_task();

    printf("\nИТОГО зависаний на опросах: %d (каждое = вечный цикл на камере)\n", hangs);
    return 0;
}
