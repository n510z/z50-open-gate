/* SPDX-License-Identifier: GPL-2.0-or-later */
/*
 * encmodel.h — ПРОТОТИП У3: модель регистра управления/статуса кодера H.264 Nikon Z50 (блок 0x24070000).
 *
 * Зачем: сейчас в эмуляторе блок 0x24070000 — только чтение записанного (emulator/qemu/nikon-z50-v6-models.h:1371-1410,
 * «never assert encoded data or completion»). Чтобы прошивка сама дошла до записи MOV, нужен кодер, который
 * отвечает прошивке и отдаёт кадры на кодирование хосту. Этот файл — ядро такой модели без зависимостей от QEMU:
 * регистры, состояние, статус/IRQ. Его можно включить в модель проекта (static inline, как nikon-z50-v6-models.h).
 *
 * ПРАВИЛО ПРОЕКТА (AGENTS.md:18): «Never turn an unmodeled peripheral/service into an unreported success stub».
 * Поэтому: (1) у каждого регистра стоит класс доказательства; (2) всё неподтверждённое для Z50 помечено ГИПОТЕЗОЙ
 * и берётся из модели того же блока у Z6II (sources/abaeyens_qemu-expeed/qemu/expeed6_h264.c); (3) неизвестная
 * команда НЕ выполняется, отсутствующая конфигурация — отказ, а не успех; нет кадра — нет ни статуса, ни IRQ;
 (4) ошибка кодера не превращается в «успешный пустой кадр».
 *
 * КЛАССЫ ДОКАЗАТЕЛЬСТВА
 *   [Z50-исп]   исполнено на стоковом EG Z50 C2.60 в Unicorn: emulator/encoder_geometry_lab.py → out\enc\encoder-lab.json
 *   [Z50-трасса] видно в трассе QEMU на записи: emulator/README-RU.md:390-394, 410-413
 *   [Z6II]      только из модели abaeyens (другая прошивка, EG1850): для Z50 НЕ проверено
 *
 * ЧТО ЗДЕСЬ НЕ МОДЕЛИРУЕТСЯ (честно): тактирование и сброс (+0x4F0), регистры входного буфера YUV, банки
 * битстрима, кольцо дескрипторов NAL, номер прерывания в GIC, реальное время кодирования, сам H.264.
 * Забор кадра из гостевой RAM и кодирование делают колбэки pick_frame / encode_frame (их пишет интегратор:
 * QEMU-клей модели или тестовая заглушка).
 */
#ifndef A2_Z50_ENCMODEL_H
#define A2_Z50_ENCMODEL_H

#include <stdarg.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#define Z50E_BASE       0x24070000u
#define Z50E_SIZE       0x1000u
#define Z50E_WORDS      (Z50E_SIZE / 4u)

/* --- конфигурация последовательности: [Z50-исп] -------------------------------------------- */
#define Z50E_REG_WIDTH   0x0E00u   /* 0x8000|W: 0x8F00 = 3840                                              */
#define Z50E_REG_HEIGHT  0x0E04u   /* 2160 / 2560                                                          */
#define Z50E_REG_MB      0x0C80u   /* макроблоков на кадр: 32400 / 38400                                   */
#define Z50E_REG_FPS     0x0E0Cu   /* код частоты, какой передан конструктору (29 / 23)                     */
#define Z50E_REG_GOP     0x0E10u   /* 0x100F: младшие 12 бит = GOP 15                                       */
#define Z50E_REG_PROFILE 0x0E30u   /* 100 = High                                                           */
#define Z50E_REG_LEVEL   0x0E34u   /* 41 / 51                                                              */

/* --- управление и статус -------------------------------------------------------------------- */
#define Z50E_REG_CMD     0x0C00u   /* запись 0x800 [Z50-трасса], смысл неизвестен; 0x2000 = конец [Z6II]     */
#define Z50E_REG_IRQ_EN  0x0C24u   /* запись 0x1FFEB0 [Z50-трасса]; маска прерываний [Z6II]                   */
#define Z50E_REG_CLOCK   0x04F0u   /* чтение, биты 0->8->0xA->0xB->0xF [Z50-трасса]: «тактирование и сброс»    */
#define Z50E_REG_ENDREQ  0x04FCu   /* запись 0 [Z50-трасса]; бит 0x1000 = конец потока [Z6II]                 */
#define Z50E_REG_STATUS  0x0C28u   /* статус [Z6II]                                                         */
#define Z50E_REG_ACK     0x0C30u   /* W1C статуса [Z6II]                                                    */
#define Z50E_REG_ENABLE  0x0454u   /* 1 = пуск, 2 = стоп [Z6II]                                             */

/* биты статуса — ВСЕ [Z6II], для Z50 не проверены (expeed6_h264.c:18-24, 347-365) */
#define Z50E_ST_SYNC     0x00000080u
#define Z50E_ST_FRAME    0x00001000u
#define Z50E_ST_END      0x00008000u
#define Z50E_ST_BANK0    0x00010000u
#define Z50E_ST_BANK1    0x00020000u

#define Z50E_CMD_SETUP   0x00000800u   /* единственное значение команды, увиденное у Z50 */

enum { Z50E_IDLE, Z50E_ARMED, Z50E_RUNNING, Z50E_ENDING, Z50E_STOPPED };
enum { Z50E_OK = 0, Z50E_ERR_UNCONFIGURED = 1, Z50E_ERR_INCONSISTENT = 2, Z50E_ERR_NO_FRAME = 3,
       Z50E_ERR_ENCODER = 4, Z50E_ERR_DISABLED = 5 };

/* Кадр на входе кодера: адреса ГАСТЕВОЙ RAM + геометрия. Формат плоскостей (NV12/планарный) НЕ подтверждён. */
typedef struct Z50EFrame {
    uint64_t y_addr, c_addr;
    uint32_t width, height, y_stride, c_stride, index;
} Z50EFrame;

typedef struct Z50EModel {
    uint32_t reg[Z50E_WORDS];
    uint32_t status;
    uint32_t irq_en;
    int      last_error;
    unsigned state;
    unsigned frames_encoded, frames_starved, unknown_writes, unknown_commands, ticks;
    bool     hypothesis;             /* всегда true: модель содержит неподтверждённое */
    bool     mask_zero_means_all;    /* [Z6II] expeed6_h264.c:66: маска 0 = разрешено всё (до программирования)   */
    void *ctx;
    /* «заглушки» интегратора: */
    int  (*pick_frame)(void *ctx, Z50EFrame *out);                         /* 1 = входной буфер YUV готов */
    int  (*encode_frame)(void *ctx, const Z50EFrame *in, uint32_t *bytes);  /* кодирование на хосте; 0 = успех */
    void (*log)(void *ctx, const char *line);
} Z50EModel;

static inline void z50e_log(Z50EModel *m, const char *fmt, ...)
{
    if (!m->log) { return; }
    char line[320];
    va_list ap;
    va_start(ap, fmt);
    vsnprintf(line, sizeof line, fmt, ap);
    va_end(ap);
    m->log(m->ctx, line);
}

static inline void z50e_init(Z50EModel *m, void *ctx,
                             int (*pick_frame)(void *ctx, Z50EFrame *out),
                             int (*encode_frame)(void *ctx, const Z50EFrame *in, uint32_t *bytes),
                             void (*log)(void *ctx, const char *line))
{
    memset(m, 0, sizeof *m);
    m->hypothesis = true;
    m->mask_zero_means_all = true;
    m->ctx = ctx;
    m->pick_frame = pick_frame;
    m->encode_frame = encode_frame;
    m->log = log;
}

static inline bool z50e_modeled(uint32_t off)
{
    switch (off) {
    case Z50E_REG_WIDTH: case Z50E_REG_HEIGHT: case Z50E_REG_MB: case Z50E_REG_FPS: case Z50E_REG_GOP:
    case Z50E_REG_PROFILE: case Z50E_REG_LEVEL: case Z50E_REG_CMD: case Z50E_REG_IRQ_EN:
    case Z50E_REG_CLOCK: case Z50E_REG_ENDREQ: case Z50E_REG_STATUS: case Z50E_REG_ACK:
    case Z50E_REG_ENABLE:
        return true;
    default:
        return false;
    }
}

static inline unsigned z50e_width(const Z50EModel *m)
{
    uint32_t v = m->reg[Z50E_REG_WIDTH / 4];
    return (v & 0x8000u) ? (v & 0x7fffu) : 0;          /* без бита 15 ширина не задана */
}

static inline unsigned z50e_height(const Z50EModel *m)
{
    return m->reg[Z50E_REG_HEIGHT / 4] & 0xffffu;
}

/* Проверка конфигурации по исполненным фактам: MB (0xC80) == (W/16)*(H/16) (encoder-lab.json). */
static inline int z50e_check(const Z50EModel *m)
{
    unsigned w = z50e_width(m), h = z50e_height(m);
    if (!w || !h) { return Z50E_ERR_UNCONFIGURED; }
    if ((w | h) % 16u || w > 8192 || h > 8192) { return Z50E_ERR_INCONSISTENT; }
    if (m->reg[Z50E_REG_MB / 4] != (w / 16u) * (h / 16u)) { return Z50E_ERR_INCONSISTENT; }
    return Z50E_OK;
}

/* Справочно (H.264, таблица уровней A-24, MaxFS в макроблоках): не запрет, а флаг для журнала.
 * На камере 3840x2560 (38 400 МБ > 36 864) записывается с level_idc 51 [К, mv10/docs/25 §1.2]. */
static inline bool z50e_frame_fits_level(unsigned w, unsigned h, unsigned level_idc)
{
    unsigned mb = (w / 16u) * (h / 16u), limit;
    if (level_idc <= 42) { limit = 8192; }
    else if (level_idc == 50) { limit = 22080; }
    else if (level_idc == 51) { limit = 36864; }
    else { limit = 110400; }
    return mb <= limit;
}

static inline uint32_t z50e_irq_level(const Z50EModel *m)
{
    uint32_t mask = (m->irq_en || !m->mask_zero_means_all) ? m->irq_en : ~0u;
    return (m->status & mask) ? 1u : 0u;
}

static inline const char *z50e_state_name(const Z50EModel *m)
{
    static const char *const names[] = { "IDLE", "ARMED", "RUNNING", "ENDING", "STOPPED" };
    return names[m->state % 5u];
}

/* Запись регистра. 1 = обработано этим блоком, 0 = вне блока. */
static inline int z50e_write(Z50EModel *m, uint32_t off, uint32_t val)
{
    if ((off & 3u) || off >= Z50E_SIZE) { return 0; }
    m->reg[off / 4] = val;                       /* как текущая модель Z50: записанное читается обратно */
    if (!z50e_modeled(off)) {
        m->unknown_writes++;
        z50e_log(m, "Z50E_WRITE_UNKNOWN off=0x%03x value=0x%08x retained=1 executed=0 hypothesis=1", off, val);
        return 1;
    }
    switch (off) {
    case Z50E_REG_IRQ_EN:
        m->irq_en = val;
        break;
    case Z50E_REG_ACK:                           /* [Z6II] W1C */
        m->status &= ~val;
        break;
    case Z50E_REG_CMD:
        if (val == Z50E_CMD_SETUP) {             /* [Z50-трасса] единственная виденная команда; смысл неизвестен */
            m->last_error = z50e_check(m);
            m->state = (m->last_error == Z50E_OK) ? Z50E_ARMED : Z50E_IDLE;
            z50e_log(m, "Z50E_CMD value=0x%x check=%d state=%s hypothesis=1", val, m->last_error, z50e_state_name(m));
        } else {                                 /* неизвестная команда НЕ выполняется */
            m->unknown_commands++;
            z50e_log(m, "Z50E_CMD_UNKNOWN value=0x%x executed=0", val);
        }
        break;
    case Z50E_REG_ENABLE:                        /* [Z6II] */
        if (val == 1) {
            m->last_error = z50e_check(m);
            m->state = (m->last_error == Z50E_OK) ? Z50E_RUNNING : Z50E_IDLE;
        } else if (val == 2) {
            m->state = Z50E_STOPPED;
        }
        z50e_log(m, "Z50E_ENABLE value=%u state=%s hypothesis=1", val, z50e_state_name(m));
        break;
    case Z50E_REG_ENDREQ:
        if (val & 0x1000u) {                     /* [Z6II] */
            if (m->state == Z50E_RUNNING) { m->state = Z50E_ENDING; }
            m->reg[Z50E_REG_ENDREQ / 4] |= 0x8000u;
        }
        break;
    case Z50E_REG_CLOCK:                         /* только хранение: готовность тактирования не выдумывается */
    default:
        break;
    }
    return 1;
}

/* Чтение регистра. 1 = обработано, 0 = вне блока. Незаданные регистры читаются как 0 (сброс). */
static inline int z50e_read(Z50EModel *m, uint32_t off, uint32_t *val)
{
    if ((off & 3u) || off >= Z50E_SIZE) { return 0; }
    *val = (off == Z50E_REG_STATUS) ? m->status : m->reg[off / 4];
    return 1;
}

/* Один такт кадрового таймера. Вызывает QEMU-клей (или тест). Возвращает Z50E_*.
 * Нет кадра -> ничего не меняется, кроме счётчика (ни статуса, ни IRQ). */
static inline int z50e_tick(Z50EModel *m)
{
    m->ticks++;
    if (m->state != Z50E_RUNNING && m->state != Z50E_ENDING) {
        m->last_error = Z50E_ERR_DISABLED;
        return Z50E_ERR_DISABLED;
    }
    int e = z50e_check(m);
    if (e != Z50E_OK) { m->last_error = e; m->state = Z50E_STOPPED; return e; }
    Z50EFrame f;
    memset(&f, 0, sizeof f);
    if (!m->pick_frame || !m->pick_frame(m->ctx, &f)) {
        m->frames_starved++;
        if (m->state == Z50E_ENDING) {           /* кадров больше нет: поток закончен */
            m->status |= Z50E_ST_END;
            m->state = Z50E_STOPPED;
            m->last_error = Z50E_OK;
            z50e_log(m, "Z50E_STREAM_END frames=%u status=0x%08x hypothesis=1", m->frames_encoded, m->status);
            return Z50E_OK;
        }
        m->last_error = Z50E_ERR_NO_FRAME;
        return Z50E_ERR_NO_FRAME;
    }
    if (f.width != z50e_width(m) || f.height != z50e_height(m) || !f.y_addr) {
        m->last_error = Z50E_ERR_INCONSISTENT;
        z50e_log(m, "Z50E_FRAME_REJECTED frame=%ux%u configured=%ux%u y=0x%llx",
                 f.width, f.height, z50e_width(m), z50e_height(m), (unsigned long long)f.y_addr);
        return Z50E_ERR_INCONSISTENT;
    }
    uint32_t bytes = 0;
    if (!m->encode_frame || m->encode_frame(m->ctx, &f, &bytes) != 0 || !bytes) {
        m->last_error = Z50E_ERR_ENCODER;        /* «never a zero-byte successful picture» */
        z50e_log(m, "Z50E_ENCODE_FAILED index=%u", f.index);
        return Z50E_ERR_ENCODER;
    }
    m->frames_encoded++;
    m->status |= Z50E_ST_SYNC | Z50E_ST_FRAME | ((m->frames_encoded & 1u) ? Z50E_ST_BANK0 : Z50E_ST_BANK1);
    m->last_error = Z50E_OK;
    z50e_log(m, "Z50E_FRAME index=%u bytes=%u total=%u status=0x%08x irq=%u hypothesis=1",
             f.index, bytes, m->frames_encoded, m->status, z50e_irq_level(m));
    return Z50E_OK;
}

#endif
