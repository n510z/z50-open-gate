#include "z50_h264_regs.h"

#ifdef __KERNEL__
#include <linux/iopoll.h>
#include <linux/errno.h>
#define REG(base, off) ((u8 __iomem *)(base) + (off))
#define WRITE(base, off, value) writel((value), REG(base, off))
#define READ(base, off) readl(REG(base, off))
#else
#include <errno.h>
#define WRITE(base, off, value) ((base)[(off)/4] = (value))
#define READ(base, off) ((base)[(off)/4])
#endif

static int wait_clear(z50_codec_regs regs, unsigned int off, u32 mask, unsigned int timeout_us)
{
#ifdef __KERNEL__
    u32 value;
    return readl_poll_timeout(REG(regs, off), value, !(value & mask), 10, timeout_us);
#else
    /* Instruction-bounded wait for the ARM register tests. */
    (void)timeout_us;
    for (unsigned int i = 0; i < 2048; i++)
        if (!(READ(regs, off) & mask))
            return 0;
    return -ETIMEDOUT;
#endif
}

/* Nikon C2.60 0x102bf530 restores the four low bits individually,
 * re-reading the live value after reset for each saved bit. */
int z50_codec_reset(z50_codec_regs regs, void (*settle)(void))
{
    u32 saved, bit;

    if (!settle)
        return -EINVAL;
    saved = READ(regs, 0x4f0);
    WRITE(regs, 0xc00, 0x800);
    settle();
    for (bit = 8; bit; bit >>= 1)
        if (saved & bit)
            WRITE(regs, 0x4f0, READ(regs, 0x4f0) | bit);
    WRITE(regs, 0xc24, 0x1ffeb0);
    WRITE(regs, 0x4fc, 0);
    return 0;
}

/* C2.60 0x104d5d4e (set) and 0x104d5d6c (clear). Boot calls the clear
 * sequence after reset. The stock clear masks also discard upper bits. */
static void update_local_flag(z50_codec_regs regs, u32 bit, int set)
{
    u32 value = READ(regs, 0x4f0);
    WRITE(regs, 0x4f0, set ? value | bit : value & (15 ^ bit));
}

/* C2.60 104d63fc/104d647a issue three individually locked operations on
 * IDs 46h, 47h, 48h. Preserve unrelated gates on every transition. */
void z50_codec_set_clocks(z50_codec_regs gate_word, int running)
{
    u32 bit;
    for (bit = 1u << 6; bit <= (1u << 8); bit <<= 1) {
        u32 value = READ(gate_word, 0);
        WRITE(gate_word, 0, running ? value & ~bit : value | bit);
    }
}

void z50_codec_set_resource_lines(z50_codec_regs controller, int acquire)
{
    unsigned int offset = acquire ? 0x240 : 0x140;
    WRITE(controller, offset, 1u << 28);
    WRITE(controller, offset, 1u << 30);
    WRITE(controller, offset, 1u << 31);
}

void z50_codec_set_local_flags(z50_codec_regs regs, int set)
{
    update_local_flag(regs, 8, set);
    update_local_flag(regs, 2, set);
    update_local_flag(regs, 1, set);
    update_local_flag(regs, 4, set);
}

/* Stock 0x10117b02, request 0x10001. Each update rereads the selector. */
void z50_codec_pd1_submit(z50_codec_regs pm, int on)
{
    u32 value = READ(pm, 0);
    WRITE(pm, 0, on ? value | 0x100 : value & ~0x100u);
    WRITE(pm, 0, READ(pm, 0) & ~0xfu);
    WRITE(pm, 0, (READ(pm, 0) & ~0xf0u) | 0x10);
    WRITE(pm, 0, (READ(pm, 0) & ~0x7000u) | 0x1000);
    WRITE(pm, 8, 1);
    WRITE(pm, 0x10, 0xa1);
}

/* Stock interrupt handler 0x10117aa8 acknowledges before waking the owner. */
void z50_codec_pd1_ack(z50_codec_regs pm)
{
    WRITE(pm, 4, 1);
}

static int valid_input(const struct z50_codec_input *input)
{
    return input && input->bytes && !(input->dma_base & 1) &&
           input->bytes - 1 <= ~input->dma_base;
}

int z50_codec_patch(z50_codec_regs regs, const struct z50_codec_patch *p,
                    u32 table_dma)
{
    unsigned int i;
    int err;

    if (!p)
        return 0; /* Firmware skips this entire transaction for a missing key. */
    if (!table_dma || (table_dma & 31))
        return -EINVAL;
    WRITE(regs, 0x4b8, table_dma);
    WRITE(regs, 0xc00, 0x400);
    /* C2.60 102bf7f2 waits for bit 4 with no deadline. Keep a finite
     * deadline for Linux so an unresponsive table DMA can be reported. */
    err = wait_clear(regs, 0xc20, 1u << 4, 1000000);
    if (err)
        return err;
    for (i = 0; i < 16; i++)
        WRITE(regs, 0xa40 + 4*i, p->coefficients[i]);
    for (i = 0; i < 16; i++)
        WRITE(regs, 0xc40 + 4*i, p->coefficients[i + 16]);
    WRITE(regs, 0xce0, p->coefficients[32]);
    WRITE(regs, 0xddc, p->coefficients[33]);
    return 0;
}

int z50_codec_stream(z50_codec_regs regs, unsigned int index, const struct z50_codec_input *input)
{
    unsigned int command;
    int err;

    if (index > 1 || !valid_input(input))
        return -EINVAL;
    command = 0x490 + 8*index;
    WRITE(regs, command, input->dma_base);
    err = wait_clear(regs, command, 1, 20000);
    if (err)
        return err;
    WRITE(regs, command + 4, input->bytes);
    return 0;
}

/* Arguments are checked before any MMIO. Both spans must already be valid
 * 32-bit DMA ranges. Subtraction handles an allocation ending at 4 GiB. */
static int overlap(u32 a, u32 size_a, u32 b, u32 size_b)
{
    return a <= b ? b - a < size_a : a - b < size_b;
}

static int validate_session(const struct z50_codec_session *s)
{
    unsigned int i, j;

    /* The C2.60 context stores the bank array at +0x14 and the first
     * input descriptor at +0x8c, leaving space for 30 addresses. */
    if (!s || !s->banks || !s->bank_count || s->bank_count > 30 ||
        !s->pitch || !s->coded_height || (s->coded_height & 15) ||
        s->pitch > s->chroma_offset / s->coded_height ||
        s->mode_flag > 1 || s->options_enabled > 1 || s->options_mask > 255 ||
        !valid_input(&s->input[0]) || !valid_input(&s->input[1]) ||
        overlap(s->input[0].dma_base, s->input[0].bytes,
                s->input[1].dma_base, s->input[1].bytes))
        return -EINVAL;
    for (i = 0; i < s->bank_count; i++) {
        const struct z50_codec_bank *b = &s->banks[i];

        if (!b->bytes || b->bytes - 1 > ~b->dma_base || b->pitch != s->pitch ||
            s->chroma_offset > b->bytes ||
            b->pitch > (b->bytes - s->chroma_offset) / (s->coded_height / 2))
            return -EINVAL;
        for (j = 0; j < 2; j++)
            if (overlap(b->dma_base, b->bytes, s->input[j].dma_base, s->input[j].bytes))
                return -EINVAL;
        for (j = 0; j < i; j++)
            if (overlap(b->dma_base, b->bytes, s->banks[j].dma_base, s->banks[j].bytes))
                return -EINVAL;
    }
    return 0;
}

static int configure_session(z50_codec_regs regs, const struct z50_codec_session *s)
{
    unsigned int i;
    int err;

    WRITE(regs, 0x4d4, s->chroma_offset);
    WRITE(regs, 0x400, s->work_words[0]);
    WRITE(regs, 0x404, s->work_words[1]);
    for (i = 0; i < 2; i++) {
        err = z50_codec_stream(regs, i, &s->input[i]);
        if (err)
            return err;
    }
    WRITE(regs, 0x4a4, 0);
    for (i = 0; i < s->bank_count; i++) {
        WRITE(regs, 0x438, i);
        WRITE(regs, 0x43c, s->banks[i].dma_base);
    }
    WRITE(regs, 0xf14, 0xff81);
    WRITE(regs, 0xf18, 0xd8ff);
    WRITE(regs, 0xf1c, s->bank_count);
    WRITE(regs, 0xd00, 6 | (s->mode_flag << 15));
    WRITE(regs, 0xd1c, s->options_enabled ? 0x100 | s->options_mask : 0);
    if (s->options_enabled)
        WRITE(regs, 0x4a0, s->option_word);
    return 0;
}

int z50_codec_configure(z50_codec_regs regs, const struct z50_codec_session *s)
{
    int err = validate_session(s);
    return err ? err : configure_session(regs, s);
}

/* C2.60 0x104d5ffc, single progressive decoder, first hardware slot.
 * The caller owns the slot, completed boot/patch, armed the IRQ handler,
 * and made all DMA input and descriptor data visible to the device. */
int z50_codec_start_first(z50_codec_regs regs, const struct z50_codec_session *s,
                          const struct z50_codec_input work[2])
{
    unsigned int i, j;
    int err = validate_session(s);
    if (err)
        return err;
    /* C2.60 0x10518784 reports two 12 MiB banks in the allocation table. */
    if (!work || !valid_input(&work[0]) || !valid_input(&work[1]) ||
        overlap(work[0].dma_base, work[0].bytes, work[1].dma_base, work[1].bytes))
        return -EINVAL;
    for (i = 0; i < 2; i++) {
        if (work[i].bytes < Z50_CODEC_WORK_BYTES || work[i].dma_base != s->work_words[i])
            return -EINVAL;
        for (j = 0; j < 2; j++)
            if (overlap(work[i].dma_base, work[i].bytes, s->input[j].dma_base,
                        s->input[j].bytes))
                return -EINVAL;
        for (j = 0; j < s->bank_count; j++)
            if (overlap(work[i].dma_base, work[i].bytes, s->banks[j].dma_base,
                        s->banks[j].bytes))
                return -EINVAL;
    }
    WRITE(regs, 0x440, 0x7f000000);
    WRITE(regs, 0xc00, 0x1000);
    WRITE(regs, 0xc24, 0x1ffeb0);
    WRITE(regs, 0x464, 0);
    err = configure_session(regs, s);
    if (err)
        return err;
    WRITE(regs, 0x454, 2);
    return 0;
}

void z50_codec_select_picture(z50_codec_regs regs)
{
    WRITE(regs, 0xc00, 0x1000);
    WRITE(regs, 0x464, 0);
    WRITE(regs, 0x454, 1);
}

void z50_codec_submit_picture(z50_codec_regs regs)
{
    WRITE(regs, 0xc00, 0x4000);
}

u32 z50_codec_ack_irq(z50_codec_regs regs)
{
    u32 raw = READ(regs, 0xc28);
    WRITE(regs, 0xc30, raw);
    return raw;
}

u32 z50_codec_normalize_irq(u32 raw)
{
    u32 flags = 0;
    unsigned int i;

    for (i = 4; i <= 20; i++)
        if (raw & (1u << i))
            flags |= 1u << (31-i);
    return flags;
}

int z50_codec_frame_from_status(z50_codec_regs regs, u32 status,
                                const struct z50_codec_bank *banks, unsigned int count,
                                struct z50_codec_frame *frame)
{
    const struct z50_codec_bank *b;
    u32 index, size, width, height, chroma;

    if (!banks || !frame || !count || count > 32)
        return -EINVAL;
    index = status & 31;
    if (index >= count)
        return -EIO;
    b = &banks[index];
    size = READ(regs, 0xd08);
    /* HC06: the stock 3840x2160 movie reports 0xef86. */
    width = (((size >> 8) & 255) + 1) * 16;
    height = ((size & 255) + 1) * 16;
    chroma = READ(regs, 0x4d4);
    /* Account for pitch padding in both planes and 32-bit DMA wraparound.
     * Division avoids overflow even with a malformed pitch or offset. */
    if (!b->bytes || b->bytes-1 > ~b->dma_base || b->pitch < width ||
        chroma > b->bytes || b->pitch > chroma / height ||
        b->pitch > (b->bytes - chroma) / (height / 2))
        return -EIO;
    frame->bank = index;
    frame->coded_width = width;
    frame->coded_height = height;
    frame->coded_bytes = width * height * 3 / 2;
    frame->y_dma = b->dma_base;
    frame->c_dma = b->dma_base + chroma;
    return 0;
}

int z50_codec_take_frame(z50_codec_regs regs, const struct z50_codec_bank *banks,
                         unsigned int count, struct z50_codec_frame *frame)
{
    if (!banks || !frame || !count || count > 32)
        return -EINVAL;
    return z50_codec_frame_from_status(regs, READ(regs, 0xfc0), banks, count, frame);
}
