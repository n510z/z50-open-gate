/* Nikon Z50 C2.60 H.264 decode register interface. */
#ifndef Z50_H264_REGS_H
#define Z50_H264_REGS_H
#ifdef __KERNEL__
#include <linux/io.h>
#include <linux/types.h>
typedef void __iomem *z50_codec_regs;
#else
#include <stdint.h>
typedef uint32_t u32;
typedef uint16_t u16;
typedef volatile u32 *z50_codec_regs;
#endif

struct z50_codec_patch {
    u16 coefficients[34];
};

enum z50_codec_raw_irq {
    Z50_CODEC_SLOT_ACK = 1u << 7,
    Z50_CODEC_FRAME_READY = 1u << 11,
    Z50_CODEC_DECODE_ERROR = 1u << 13,
    Z50_CODEC_AXI_ERROR = 1u << 14,
};

struct z50_codec_input {
    u32 bytes, dma_base;
};
#define Z50_CODEC_WORK_BYTES 0xc00000u

/* Caller owns an already powered decoder and serializes command submission. */
/* table_dma must belong to this Linux decoder session. The word after the
 * stock coefficients is an RTOS address and must never be replayed. */
int z50_codec_patch(z50_codec_regs regs, const struct z50_codec_patch *patch,
                    u32 table_dma);
int z50_codec_stream(z50_codec_regs regs, unsigned int index, const struct z50_codec_input *input);
u32 z50_codec_ack_irq(z50_codec_regs regs);
u32 z50_codec_normalize_irq(u32 raw);

struct z50_codec_bank {
    u32 dma_base, bytes, pitch;
};
struct z50_codec_frame {
    u32 bank, coded_width, coded_height, coded_bytes, y_dma, c_dma;
};
/* Single decoder context, C2.60 0x104ed6f2. DMA buffers must be owned by
 * the caller and mapped for this device for the whole decode session.
 * work_words are read from the object pointed to by the stock field at ctx+8.
 * A submission timeout requires recovery before the buffers can be released. */
struct z50_codec_session {
    u32 work_words[2];
    struct z50_codec_input input[2];
    u32 chroma_offset, pitch, coded_height, bank_count;
    const struct z50_codec_bank *banks;
    u32 mode_flag, options_enabled, options_mask, option_word;
};

int z50_codec_configure(z50_codec_regs regs, const struct z50_codec_session *session);
int z50_codec_start_first(z50_codec_regs regs, const struct z50_codec_session *session,
                          const struct z50_codec_input work[2]);
/* C2.60 0x104d5f3e, progressive slot zero. Wait for its next ACK
 * between the two calls, as the RTOS event wait does at 0x102bf50e. */
void z50_codec_select_picture(z50_codec_regs regs);
void z50_codec_submit_picture(z50_codec_regs regs);
/* The caller supplies the settle delay for the powered codec after reset. */
int z50_codec_reset(z50_codec_regs regs, void (*settle)(void));
void z50_codec_set_local_flags(z50_codec_regs regs, int set);
/* gate_word points at the shared CLKSTOP register 0x04280080. Caller must
 * own the codec and serialize against every writer to the shared register. */
void z50_codec_set_clocks(z50_codec_regs gate_word, int running);
/* Base of the 0x04281000 resource controller. The caller must own all
 * three H.264 lines. These are the C2.60 acquire/release alias writes. */
void z50_codec_set_resource_lines(z50_codec_regs controller, int acquire);
/* The caller owns the idle PM controller for the full transaction. */
void z50_codec_pd1_submit(z50_codec_regs pm, int on);
void z50_codec_pd1_ack(z50_codec_regs pm);

/* On a frame event, consume one completion in progressive 8-bit 4:2:0 mode. */
int z50_codec_frame_from_status(z50_codec_regs regs, u32 status,
                                const struct z50_codec_bank *banks, unsigned int count,
                                struct z50_codec_frame *frame);
int z50_codec_take_frame(z50_codec_regs regs, const struct z50_codec_bank *banks,
                         unsigned int count, struct z50_codec_frame *frame);
#endif
