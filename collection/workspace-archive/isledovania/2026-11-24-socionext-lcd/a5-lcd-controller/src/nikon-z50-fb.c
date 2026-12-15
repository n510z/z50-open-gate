// SPDX-License-Identifier: GPL-2.0
/*
 * nikon-z50-fb.c - skeleton fbdev driver for the Nikon Z50 built-in LCD (720x480).
 *
 * Status: SKELETON. Written from register traces and the Socionext M10V SDK headers
 * (JDSDISP3A / "disp3a"). Not yet compiled against a kernel tree, not run on the camera.
 * The declarative enable sequence (section "Z50FB_SEQ") is executed by
 * src/test_fb_sequence.py on a register model and compared with the stock firmware traces.
 *
 * Hardware (a5-lcd-controller/INTERIM-RU.md):
 *   display IP instance MAIN[1] at 0x20144000:
 *     LCH   +0x0000 video layer (left stopped by default)
 *     DCORE +0x1000 timing generator, compositor, parallel LCD output
 *     GRCH0 +0x2000 OSD0 = UI layer;  GRCH1 +0x3000 unused
 *   output: IFS=1 (LCD), DOMD=0x41 (YCbCr422 16 bit: 8 lines Y + 8 lines C),
 *           858x525 total, 720x480 active, HSYNC/VSYNC active low, DE active high.
 *   UI layer format: GRIDT.IFMT=6, YCbCr422 packed + separate 8 bit alpha plane.
 *     memory word with the stock GRIPO 0x02000301: [Y0][Y1][Cb][Cr]  (V4L2_PIX_FMT_YYUV)
 *     memory word with gripo=0x02030001:           [Y0][Cb][Y1][Cr]  (V4L2_PIX_FMT_YUYV)
 *   clocks/power (raw registers, no clock framework yet):
 *     0x04280080 bit 7     CLKSTOP gate, stock clears it for 4 ms at every display switch
 *     0x04281044 bits 1,3  power bits of the same unknown block (0 = enabled)
 *     0x04281030           display clock domain: bits 0,1 = "domain 8" (assert/release),
 *                         bits 8-18 config, bits 24-29 selector (9 = LCD, 4 = finder)
 *   vsync: DCORE.INTF bit 16 (write 1 to clear). IRQ 111 when IFS=1 (optional, from DT).
 *
 * Success criterion (docs/48): after the DCORE start INTF must report bit 16 within
 * 100 ms. If it does not, the timing generator has no clock and probe() returns -ETIMEDOUT.
 *
 * Safety (docs/46 s.9): the driver never touches 0x04281058 bit 29, 0x0428103C bits
 * 1/4/6 and never maps 0x2016xxxx. MAIN[0] (HDMI instance) is not touched.
 */

#include <linux/module.h>
#include <linux/kernel.h>
#include <linux/err.h>
#include <linux/iopoll.h>
#include <linux/io.h>
#include <linux/delay.h>
#include <linux/fb.h>
#include <linux/firmware.h>
#include <linux/dma-mapping.h>
#include <linux/interrupt.h>
#include <linux/mm.h>
#include <linux/platform_device.h>
#include <linux/of.h>
#include <linux/slab.h>
#include <linux/string.h>
#include <linux/wait.h>
#include <linux/videodev2.h>

#define Z50FB_XRES		720
#define Z50FB_YRES		480
#define Z50FB_STRIDE		(Z50FB_XRES * 2)	/* color plane, bytes */
#define Z50FB_ALPHA_STRIDE	Z50FB_XRES		/* alpha plane, bytes */

/* ------------------------------------------------------------------ */
/* Register map (offsets from the SDK headers __jdsdisp_lch/dcore/grch.h) */
/* ------------------------------------------------------------------ */

/* bank bases and sizes */
#define Z50_BASE_DISP		0x20140000u
#define Z50_SIZE_DISP		0x00010000u
#define Z50_BASE_CLK		0x04280000u
#define Z50_SIZE_CLK		0x00001000u
#define Z50_BASE_PWR		0x04281000u
#define Z50_SIZE_PWR		0x00001000u
#define Z50_BASE_SPI		0x2c0a0900u		/* USIO SPI channel 9: panel */
#define Z50_SIZE_SPI		0x00000100u
#define Z50_BASE_GPIO		0x04282000u
#define Z50_SIZE_GPIO		0x00001000u
#define Z50_BASE_TMR		0x2c010000u
#define Z50_SIZE_TMR		0x00002000u

/* display sub-blocks */
#define Z50_M1_LCH		0x4000u
#define Z50_M1_DCORE		0x5000u
#define Z50_M1_GR0		0x6000u
#define Z50_M1_GR1		0x7000u

/* LCH (video layer) */
#define Z50_L_SR		0x0000u		/* LRST.SR: 1 = hold reset */
#define Z50_L_TRG		0x0100u		/* 0 forced stop, 1 start, 2 frame stop, 3 nop */
#define Z50_L_RPGCTL		0x0110u		/* 1 = take shadow registers at vsync */
#define Z50_L_ALP		0x0500u		/* LALP: video layer alpha */

/* DCORE */
#define Z50_DC_SR		0x0000u
#define Z50_DC_IFS		0x0100u		/* 1 LCD, 2 HDMI, 3 MIPI; only in reset */
#define Z50_DC_TRG		0x0200u
#define Z50_DC_TGKST		0x0204u
#define Z50_DC_TOCTL		0x0208u		/* CON b0, CKOEN b7, CKICEN b8 */
#define Z50_DC_INTC		0x020cu		/* VFTMG: 3 = flag on both fields */
#define Z50_DC_INTE		0x0210u
#define Z50_DC_INTF		0x0214u		/* flags, write 1 to clear; b16 = frame (VF) */
#define Z50_DC_RPGCTL		0x0220u
#define Z50_DC_RPGEN		0x0224u
#define Z50_DC_POLSEL		0x0300u		/* VDPS b0, HDPS b4, VEPS b8, HEPS b12, CKEG b16 */
#define Z50_DC_TSL		0x0304u
#define Z50_DC_VCYC		0x0308u
#define Z50_DC_HCYC		0x030cu
#define Z50_DC_OVPW		0x0310u
#define Z50_DC_HPW		0x0314u
#define Z50_DC_VBLK		0x0318u
#define Z50_DC_HBLK		0x031cu
#define Z50_DC_VDLY		0x0320u
#define Z50_DC_HDLY		0x0324u
#define Z50_DC_OVSIZE		0x0328u
#define Z50_DC_OHSIZE		0x032cu
#define Z50_DC_VRFCTL		0x0330u
#define Z50_DC_HRFCTL		0x0338u
#define Z50_DC_DOMD		0x0400u		/* MODE b0-7, OBPSL b16, OBUSL b24-25 */
#define Z50_DC_BLANKDT0		0x0420u
#define Z50_DC_BLANKDT1		0x0424u
#define Z50_DC_BLDCTL		0x0480u
#define Z50_DC_R2Y0L		0x0490u
#define Z50_DC_R2Y0H		0x0494u
#define Z50_DC_R2Y1L		0x0498u
#define Z50_DC_R2Y1H		0x049cu
#define Z50_DC_R2Y2L		0x04a0u
#define Z50_DC_R2Y2H		0x04a4u
#define Z50_DC_YCALL		0x04b0u
#define Z50_DC_YCALH		0x04b4u
#define Z50_DC_YCLIP		0x04b8u
#define Z50_DC_CBCAL		0x04bcu
#define Z50_DC_CBCLIP		0x04c0u
#define Z50_DC_CRCAL		0x04c4u
#define Z50_DC_CRCLIP		0x04c8u
#define Z50_DC_DOCTL0		0x04d0u
#define Z50_DC_DOCTL1		0x04d4u
#define Z50_DC_DOCTL2		0x04d8u
#define Z50_DC_TRSCODE0		0x04e0u
#define Z50_DC_TRSCODE1		0x04e4u
#define Z50_DC_Y2R0L		0x04f0u
#define Z50_DC_Y2R0H		0x04f4u
#define Z50_DC_Y2R1L		0x04f8u
#define Z50_DC_Y2R1H		0x04fcu
#define Z50_DC_Y2R2L		0x0500u
#define Z50_DC_Y2R2H		0x0504u
#define Z50_DC_GHDSTA		0x0600u
#define Z50_DC_GVDSTA		0x0604u
#define Z50_DC_GLENGTH		0x0608u
#define Z50_DC_GWIDTH		0x060cu
#define Z50_DC_GITVL		0x0610u
#define Z50_DC_GNUM		0x0614u
#define Z50_DC_GDCTL		0x0618u

/* GRCH (OSD layer) */
#define Z50_G_SR		0x0000u
#define Z50_G_TRG		0x0100u
#define Z50_G_RPGCTL		0x0110u
#define Z50_G_GRIDT		0x0200u		/* IFMT b0-2 (6 = YCbCr422 + A8 plane), CACHE b16-19 */
#define Z50_G_GRTISIZE		0x0204u
#define Z50_G_GRTDSTA		0x0208u
#define Z50_G_GRIPO		0x0210u		/* IPOn b(2n-2..2n-1): component of byte n */
#define Z50_G_GRERCV		0x0218u
#define Z50_G_GRISIZE0		0x0400u
#define Z50_G_GRSA0		0x0440u		/* color plane address */
#define Z50_G_GRASA0		0x04c0u		/* alpha plane address */
#define Z50_G_GRHGA0		0x0500u		/* color stride, bytes */
#define Z50_G_GRAHGA0		0x0540u		/* alpha stride, bytes */
#define Z50_G_GRDSTA0		0x0580u
#define Z50_G_GRAREN		0x05c0u		/* bit 0 = area 0 visible */
#define Z50_G_GRBSL		0x05c4u
#define Z50_G_GRBLINK		0x05e0u
#define Z50_G_GRBINIT		0x0600u
#define Z50_G_GRBITRG		0x0604u
#define Z50_G_GRRSZ0		0x0810u
#define Z50_G_GRRSZ1		0x0814u
#define Z50_G_GRRSZ2		0x0818u
#define Z50_G_GRY2R0		0x0840u
#define Z50_G_GRY2R1		0x0844u
#define Z50_G_GRY2R2		0x0848u
#define Z50_G_GRALP		0x0880u		/* layer alpha value; stock keeps 0 with an alpha plane */

/* clock / power */
#define Z50_CLK_STOP3		0x0080u		/* one bit per gate: 0 = running, 1 = stopped */
#define Z50_PWR_EN(x)		(0x0200u + (x))	/* write 1 bits: block enabled (bit -> 0) */
#define Z50_PWR_PARK(x)		(0x0100u + (x))	/* write 1 bits: block parked (bit -> 1) */
#define Z50_PWR_WORD3		0x0044u
#define Z50_PWR_SPISEL		0x0014u		/* SPI channel 9 clock request */
#define Z50_PWR_CLKDOM		0x0030u		/* display clock domain control */

#define Z50_GPIO_DATA(p)	((p) * 4u)
#define Z50_GPIO_DIR(p)		(0x0100u + (p) * 4u)	/* 0 = output */
#define Z50_GPIO_FUNC(p)	(0x0200u + (p) * 4u)	/* 1 = peripheral function */
#define Z50_GPIO_P1		1u
#define Z50_GPIO_P4		4u
#define Z50_GPIO_P9		9u
#define Z50_PIN_PANEL_RESET	6u			/* p1 b6 */
#define Z50_PIN_PANEL_CS	8u			/* p4 b8 */
#define Z50_PIN_BACKLIGHT	1u			/* p9 b1 */

/* USIO SPI channel 9 */
#define Z50_SPI_TX		0x0000u
#define Z50_SPI_DIV		0x0008u
#define Z50_SPI_CTRL		0x000cu
#define Z50_SPI_AUX		0x0010u
#define Z50_SPI_ST		0x0014u		/* b0 = transfer in progress, b2 = TX empty */
#define Z50_SPI_INTEN		0x0020u
#define Z50_SPI_INTCLR		0x0028u
#define Z50_SPI_EN		0x003cu
#define Z50_SPI_CFG		0x0034u
#define Z50_SPI_WMK		0x004cu

/* timer bank: channel n at +0x1100 + n * 0x100 (12 channels) */
#define Z50_TMR_ENABLE		0x1000u		/* channel enable mask */
#define Z50_TMR_IRQMASK		0x100cu
#define Z50_TMR_CH(n)		(0x1100u + (n) * 0x100u)
#define Z50_TMR_CH_RESET	0x00u
#define Z50_TMR_CH_TICK		0x04u
#define Z50_TMR_CH_RELOAD	0x08u
#define Z50_TMR_CH_RUN		0x24u
#define Z50_TMR_CH_CMP0		0x2cu
#define Z50_TMR_CH_CMP1		0x30u

/* ------------------------------------------------------------------ */
/* Declarative register sequences (checked by test_fb_sequence.py)     */
/* ------------------------------------------------------------------ */

enum z50_bank_id {
	Z50_B_DISP,
	Z50_B_CLK,
	Z50_B_PWR,
	Z50_B_SPI,
	Z50_B_GPIO,
	Z50_B_TMR,
	Z50_B_COUNT
};

enum z50_step {
	Z50_STEP_W,		/* a = reg, b = constant value */
	Z50_STEP_W_GRIPO,	/* a = reg, value = runtime byte order (gripo) */
	Z50_STEP_W_DMA,		/* a = reg, b = index into z50fb.dma[] */
	Z50_STEP_RMW,		/* a = reg, b = clear mask, c = set mask */
	Z50_STEP_DELAY,		/* a = microseconds */
	Z50_STEP_POLL,		/* a = reg, b = mask, c = timeout ms */
};

/* Runtime values have their own step kinds: no magic value ranges, so any constant is safe. */
#define Z50_W(b, r, v)		{ Z50_STEP_W, Z50_B_##b, (r), (v), 0 }
#define Z50_W_GRIPO(b, r)	{ Z50_STEP_W_GRIPO, Z50_B_##b, (r), 0, 0 }
#define Z50_W_DMA(b, r, i)	{ Z50_STEP_W_DMA, Z50_B_##b, (r), (i), 0 }
#define Z50_RMW(b, r, clr, set)	{ Z50_STEP_RMW, Z50_B_##b, (r), (clr), (set) }
#define Z50_DELAY(us)		{ Z50_STEP_DELAY, Z50_B_DISP, (us), 0, 0 }
#define Z50_POLL(b, r, m, ms)	{ Z50_STEP_POLL, Z50_B_##b, (r), (m), (ms) }

struct z50_seq {
	enum z50_step	step;
	enum z50_bank_id bank;
	u32		a;
	u32		b;
	u32		c;
};

#define Z50_LC(r)		(Z50_M1_LCH + Z50_L_##r)
#define Z50_DC(r)		(Z50_M1_DCORE + Z50_DC_##r)
#define Z50_GR(r)		(Z50_M1_GR0 + Z50_G_##r)
#define Z50_GR1(r)		(Z50_M1_GR1 + Z50_G_##r)
#define Z50_INTF_ALL		0x0011f1f1u	/* only the flags defined in INTE */
#define Z50_INTF_VF		0x00010000u	/* frame flag */

/* ---- Z50FB_SEQ_BEGIN ---- */

/*
 * Optional: what the stock does at every display switch (FUN_1021a1d0 -> FUN_1008f48e): run the
 * clock gate 0x87 and the power bits of the video-pipeline block 0x20070000 for 4 ms, stop
 * its active parts, park it again. It is a side effect of stopping the video pipeline and
 * is not needed for the timing generator; kept for experiments only (wake_pulse=1).
 */
static const struct z50_seq z50fb_seq_wake[] = {
	Z50_RMW(CLK, Z50_CLK_STOP3, BIT(7), 0),
	Z50_W(PWR, Z50_PWR_EN(Z50_PWR_WORD3), 0xa),
	Z50_DELAY(4000),
	Z50_W(PWR, Z50_PWR_PARK(Z50_PWR_WORD3), 0xa),
	Z50_RMW(CLK, Z50_CLK_STOP3, 0, BIT(7)),
};

/* Stop: video layer, timing generator (stock order at 3990 ms), then OSD0. */
static const struct z50_seq z50fb_seq_stop[] = {
	Z50_W(DISP, Z50_LC(TRG), 0x2),
	Z50_W(DISP, Z50_DC(TRG), 0x2),
	Z50_W(DISP, Z50_DC(TOCTL), 0),
	Z50_W(DISP, Z50_DC(INTC), 0),
	Z50_W(DISP, Z50_DC(INTE), 0),
	Z50_W(DISP, Z50_DC(INTF), Z50_INTF_ALL),
	Z50_W(DISP, Z50_DC(RPGCTL), 0),
	Z50_W(DISP, Z50_DC(DOMD), 0),
	Z50_W(DISP, Z50_GR(TRG), 0x2),
	Z50_W(DISP, Z50_GR(GRIDT), 0),
	Z50_W(DISP, Z50_GR(GRTISIZE), 0),
	Z50_W(DISP, Z50_GR(GRIPO), 0x03020100),
	Z50_W(DISP, Z50_GR(GRERCV), 0),
	Z50_W(DISP, Z50_LC(ALP), 0xff),	/* stock value; the video layer stays stopped */
};

/* Soft reset of MAIN[1]; IFS is written only while DCORE is held in reset
 * (stock FUN_10266606 / FUN_102665bc). */
static const struct z50_seq z50fb_seq_reset[] = {
	Z50_W(DISP, Z50_LC(SR), 1),
	Z50_W(DISP, Z50_GR(SR), 1),
	Z50_W(DISP, Z50_GR1(SR), 1),
	Z50_W(DISP, Z50_DC(SR), 1),
	Z50_DELAY(10),
	Z50_W(DISP, Z50_DC(IFS), 1),
	Z50_W(DISP, Z50_LC(SR), 0),
	Z50_DELAY(1000),
	Z50_W(DISP, Z50_GR1(SR), 0),
	Z50_DELAY(1000),
	Z50_W(DISP, Z50_GR(SR), 0),
	Z50_DELAY(1000),
	Z50_W(DISP, Z50_DC(SR), 0),
	Z50_DELAY(1000),
};

/* Timing generator and output, shadow control, interrupts (stock values). */
static const struct z50_seq z50fb_seq_config[] = {
	Z50_W(DISP, Z50_DC(DOMD), 0x41),
	Z50_W(DISP, Z50_DC(TGKST), 0),
	Z50_W(DISP, Z50_DC(POLSEL), 0x11),
	Z50_W(DISP, Z50_DC(TOCTL), 0x100),
	Z50_W(DISP, Z50_DC(TSL), 0),
	Z50_W(DISP, Z50_DC(VCYC), 0x020d020d),
	Z50_W(DISP, Z50_DC(HCYC), 0x35a),
	Z50_W(DISP, Z50_DC(OVPW), 0x00010001),
	Z50_W(DISP, Z50_DC(HPW), 1),
	Z50_W(DISP, Z50_DC(VBLK), 0x1515),
	Z50_W(DISP, Z50_DC(HBLK), 0x51),
	Z50_W(DISP, Z50_DC(VDLY), 0),
	Z50_W(DISP, Z50_DC(HDLY), 0),
	Z50_W(DISP, Z50_DC(OVSIZE), 0x1e0),
	Z50_W(DISP, Z50_DC(OHSIZE), 0x2d0),
	Z50_W(DISP, Z50_DC(VRFCTL), 0),
	Z50_W(DISP, Z50_DC(HRFCTL), 0),
	Z50_W(DISP, Z50_DC(DOCTL0), 0x2310),
	Z50_W(DISP, Z50_DC(DOCTL1), 0),
	Z50_W(DISP, Z50_DC(DOCTL2), 0),
	Z50_W(DISP, Z50_DC(TRSCODE0), 0),
	Z50_W(DISP, Z50_DC(TRSCODE1), 0),
	Z50_W(DISP, Z50_DC(BLANKDT0), 0),
	Z50_W(DISP, Z50_DC(BLANKDT1), 0),
	Z50_W(DISP, Z50_DC(BLDCTL), 0x2310),
	Z50_W(DISP, Z50_DC(R2Y0L), 0x26001300),
	Z50_W(DISP, Z50_DC(R2Y0H), 0x0700),
	Z50_W(DISP, Z50_DC(R2Y1L), 0xeb00f500),
	Z50_W(DISP, Z50_DC(R2Y1H), 0x2000),
	Z50_W(DISP, Z50_DC(R2Y2L), 0xe5002000),
	Z50_W(DISP, Z50_DC(R2Y2H), 0xfb00),
	Z50_W(DISP, Z50_DC(YCALL), 0x00010000),
	Z50_W(DISP, Z50_DC(YCALH), 0),
	Z50_W(DISP, Z50_DC(YCLIP), 0xffff),
	Z50_W(DISP, Z50_DC(CBCAL), 0x8000),
	Z50_W(DISP, Z50_DC(CBCLIP), 0xffff),
	Z50_W(DISP, Z50_DC(CRCAL), 0x8000),
	Z50_W(DISP, Z50_DC(CRCLIP), 0xffff),
	Z50_W(DISP, Z50_DC(Y2R0L), 0x4000),
	Z50_W(DISP, Z50_DC(Y2R0H), 0x5a00),
	Z50_W(DISP, Z50_DC(Y2R1L), 0xea004000),
	Z50_W(DISP, Z50_DC(Y2R1H), 0xd200),
	Z50_W(DISP, Z50_DC(Y2R2L), 0x71004000),
	Z50_W(DISP, Z50_DC(Y2R2H), 0),
	Z50_W(DISP, Z50_DC(GHDSTA), 0x00780000),
	Z50_W(DISP, Z50_DC(GVDSTA), 0xb4),
	Z50_W(DISP, Z50_DC(GLENGTH), 0x01e002d0),
	Z50_W(DISP, Z50_DC(GWIDTH), 0x00020002),
	Z50_W(DISP, Z50_DC(GITVL), 0x00b40078),
	Z50_W(DISP, Z50_DC(GNUM), 0x00020002),
	Z50_W(DISP, Z50_DC(GDCTL), 0x01000000),
	Z50_W(DISP, Z50_DC(BLDCTL), 0x2310),
	Z50_W(DISP, Z50_LC(RPGCTL), 1),
	Z50_W(DISP, Z50_GR(RPGCTL), 1),
	Z50_W(DISP, Z50_GR1(RPGCTL), 1),
	Z50_W(DISP, Z50_DC(RPGCTL), 1),
	Z50_W(DISP, Z50_DC(RPGEN), 1),
	Z50_W(DISP, Z50_DC(INTC), 3),
	Z50_W(DISP, Z50_DC(INTF), Z50_INTF_ALL),
	Z50_W(DISP, Z50_DC(INTE), Z50_INTF_ALL),
};

/* Restart the display clock domain the way the stock does before every LCD start
 * (FUN_1024d00c(0)): assert bit 1, then bit 0, rewrite the configuration while
 * asserted, release bit 0, release bit 1, select the LCD clock. */
static const struct z50_seq z50fb_seq_strobe[] = {
	Z50_W(PWR, Z50_PWR_CLKDOM, 0x09032c02),
	Z50_W(PWR, Z50_PWR_CLKDOM, 0x09032c03),
	Z50_DELAY(1000),
	Z50_W(PWR, Z50_PWR_CLKDOM, 0x09032c03),
	Z50_W(PWR, Z50_PWR_CLKDOM, 0x09032c02),
	Z50_DELAY(1000),
	Z50_W(PWR, Z50_PWR_CLKDOM, 0x09032c00),
};

/* Start the timing generator; the frame flag must appear within 100 ms. */
static const struct z50_seq z50fb_seq_start[] = {
	Z50_W(DISP, Z50_DC(TRG), 0x11),
	Z50_POLL(DISP, Z50_DC(INTF), Z50_INTF_VF, 100),
	Z50_W(DISP, Z50_DC(INTF), Z50_INTF_ALL),
};

/* UI layer: descriptor and start. The stock configures OSD0 only after the timing generator
 * runs (camera trace 4124 ms, emulator sequence) and sends the panel init words before it. */
static const struct z50_seq z50fb_seq_layers[] = {
	/* OSD0 = UI layer: YCbCr422 + 8 bit alpha plane, whole screen, no scaling */
	Z50_W(DISP, Z50_GR(GRALP), 0),
	Z50_W(DISP, Z50_GR(GRIDT), 0x00030006),
	Z50_W(DISP, Z50_GR(GRTISIZE), 0x01e002d0),
	Z50_W(DISP, Z50_GR(GRTDSTA), 0),
	Z50_W_GRIPO(DISP, Z50_GR(GRIPO)),
	Z50_W(DISP, Z50_GR(GRERCV), 1),
	Z50_W(DISP, Z50_GR(GRISIZE0), 0x01e002d0),
	Z50_W_DMA(DISP, Z50_GR(GRSA0), 0),
	Z50_W_DMA(DISP, Z50_GR(GRASA0), 1),
	Z50_W(DISP, Z50_GR(GRHGA0), 0x5a0),
	Z50_W(DISP, Z50_GR(GRAHGA0), 0x2d0),
	Z50_W(DISP, Z50_GR(GRDSTA0), 0),
	Z50_W(DISP, Z50_GR(GRAREN), 1),
	Z50_W(DISP, Z50_GR(GRRSZ0), 0),
	Z50_W(DISP, Z50_GR(GRRSZ1), 0x0101),
	Z50_W(DISP, Z50_GR(GRRSZ2), 0x0101),
	Z50_W(DISP, Z50_GR(GRY2R0), 0x005a0040),
	Z50_W(DISP, Z50_GR(GRY2R1), 0x00d2ea40),
	Z50_W(DISP, Z50_GR(GRY2R2), 0x00007140),
	Z50_W(DISP, Z50_GR(GRBSL), 0),
	Z50_W(DISP, Z50_GR(GRBLINK), 0),
	Z50_W(DISP, Z50_GR(GRBINIT), 0),
	Z50_W(DISP, Z50_GR(GRBITRG), 1),
	Z50_W(DISP, Z50_GR(TRG), 0x1),
};

static const struct z50_seq z50fb_seq_off[] = {
	Z50_W(DISP, Z50_GR(TRG), 0x2),
	Z50_W(DISP, Z50_LC(TRG), 0x2),
	Z50_W(DISP, Z50_DC(INTE), 0),
	Z50_W(DISP, Z50_DC(TRG), 0x2),
	Z50_W(DISP, Z50_DC(INTF), Z50_INTF_ALL),
};

/* ---- Z50FB_SEQ_END ---- */

/* ------------------------------------------------------------------ */
/* Driver state                                                        */
/* ------------------------------------------------------------------ */

struct z50fb {
	struct device		*dev;
	void __iomem		*base[Z50_B_COUNT];
	struct fb_info		*info;
	void			*buf[2];	/* 0 color plane, 1 alpha plane */
	dma_addr_t		dma[2];
	size_t			size[2];
	u32			gripo;
	u32			fourcc;
	u32			pos[4];		/* byte position of Cb, Y0, Cr, Y1 in a word */
	bool			on;
	u32			frame;
	wait_queue_head_t	vsync_wait;
};

static bool clock_strobe = true;
module_param(clock_strobe, bool, 0444);
MODULE_PARM_DESC(clock_strobe, "restart the display clock domain (0x04281030) before the DCORE start");

static bool wake_pulse;
module_param(wake_pulse, bool, 0444);
MODULE_PARM_DESC(wake_pulse,
		 "4 ms wake-up of the video-pipeline block 0x20070000 that the stock does at every display switch (side effect, off by default)");

static bool soft_reset = true;
module_param(soft_reset, bool, 0444);
MODULE_PARM_DESC(soft_reset, "hold the MAIN[1] units in reset while the LCD interface is selected");

static bool panel_init;
module_param(panel_init, bool, 0444);
MODULE_PARM_DESC(panel_init, "send the panel init words (firmware z50-lcd-init.bin) before the UI layer starts");

static uint gripo = 0x02000301;
module_param(gripo, uint, 0444);
MODULE_PARM_DESC(gripo, "GRIPO byte order: 0x02000301 stock [Y0 Y1 Cb Cr], 0x02030001 YUYV");

static uint backlight_pwm;
module_param(backlight_pwm, uint, 0444);
MODULE_PARM_DESC(backlight_pwm, "0 = GPIO on/off, 1 = timer channel 0 (register layout from the emulator model, unverified)");

static const struct of_device_id z50fb_of_match[] = {
	{ .compatible = "nikon,z50-fb" },
	{ }
};
MODULE_DEVICE_TABLE(of, z50fb_of_match);

/* ------------------------------------------------------------------ */
/* Register access                                                     */
/* ------------------------------------------------------------------ */

static u32 z50_read(struct z50fb *fb, enum z50_bank_id bank, u32 off)
{
	return readl(fb->base[bank] + off);
}

static void z50_write(struct z50fb *fb, enum z50_bank_id bank, u32 off, u32 val)
{
	writel(val, fb->base[bank] + off);
}

static void z50_rmw(struct z50fb *fb, enum z50_bank_id bank, u32 off, u32 clr, u32 set)
{
	z50_write(fb, bank, off, (z50_read(fb, bank, off) & ~clr) | set);
}

/* Execute a declarative sequence. Returns -ETIMEDOUT if a poll does not succeed. */
static int z50fb_run(struct z50fb *fb, const struct z50_seq *seq, unsigned int n)
{
	unsigned int i;
	int ret = 0;

	for (i = 0; i < n; i++) {
		const struct z50_seq *s = &seq[i];
		u32 val;

		switch (s->step) {
		case Z50_STEP_W:
			z50_write(fb, s->bank, s->a, s->b);
			break;
		case Z50_STEP_W_GRIPO:
			z50_write(fb, s->bank, s->a, fb->gripo);
			break;
		case Z50_STEP_W_DMA:
			z50_write(fb, s->bank, s->a, lower_32_bits(fb->dma[s->b & 1]));
			break;
		case Z50_STEP_RMW:
			z50_rmw(fb, s->bank, s->a, s->b, s->c);
			break;
		case Z50_STEP_DELAY:
			fsleep(s->a);
			break;
		case Z50_STEP_POLL:
			ret = readl_poll_timeout(fb->base[s->bank] + s->a, val,
						 (val & s->b) != 0, 500, s->c * 1000);
			if (ret)
				dev_err(fb->dev, "step %u: 0x%08x&0x%x stayed 0 (INTF=0x%08x TRG=0x%08x)\n",
					i, s->a, s->b,
					z50_read(fb, Z50_B_DISP, Z50_DC(INTF)),
					z50_read(fb, Z50_B_DISP, Z50_DC(TRG)));
			break;
		}
		if (ret)
			break;
	}
	return ret;
}

/* ------------------------------------------------------------------ */
/* GPIO helpers (data register: bits 16..31 = write mask)              */
/* ------------------------------------------------------------------ */

static void z50_gpio_func(struct z50fb *fb, unsigned int port, unsigned int bit, bool peripheral)
{
	z50_rmw(fb, Z50_B_GPIO, Z50_GPIO_FUNC(port), BIT(bit), peripheral ? BIT(bit) : 0);
}

static void z50_gpio_output(struct z50fb *fb, unsigned int port, unsigned int bit)
{
	z50_rmw(fb, Z50_B_GPIO, Z50_GPIO_DIR(port), BIT(bit), 0);
}

static void z50_gpio_set(struct z50fb *fb, unsigned int port, unsigned int bit, bool on)
{
	z50_write(fb, Z50_B_GPIO, Z50_GPIO_DATA(port), (BIT(bit) << 16) | (on ? BIT(bit) : 0));
}

/* ------------------------------------------------------------------ */
/* Panel: USIO SPI channel 9, chip select on GPIO p4 b8                 */
/* ------------------------------------------------------------------ */

static int z50fb_spi_word(struct z50fb *fb, u16 word)
{
	u32 val;
	int ret;

	z50_gpio_set(fb, Z50_GPIO_P4, Z50_PIN_PANEL_CS, false);
	z50_write(fb, Z50_B_SPI, Z50_SPI_EN, 1);
	z50_write(fb, Z50_B_SPI, Z50_SPI_TX, word);
	ret = readl_poll_timeout(fb->base[Z50_B_SPI] + Z50_SPI_ST, val,
				 (val & 1) == 0 && (val & 4) != 0, 10, 100000);
	z50_write(fb, Z50_B_SPI, Z50_SPI_EN, 0);
	z50_gpio_set(fb, Z50_GPIO_P4, Z50_PIN_PANEL_CS, true);
	return ret;
}

/*
 * Panel init words are per-camera calibration data (brightness table and six gamma
 * pages that the stock firmware reads from its calibration area), so they are taken
 * from a firmware file: little endian pairs (u16 word, u16 delay in ms after the word).
 * Without the file the panel is assumed to be already initialised.
 */
static int z50fb_panel_init(struct z50fb *fb)
{
	const struct firmware *fw;
	const __le32 *pairs;
	unsigned int i, n;
	int ret;

	/* channel clock request, then the stock channel configuration */
	z50_write(fb, Z50_B_PWR, Z50_PWR_SPISEL, 0x00980009);
	z50_write(fb, Z50_B_SPI, Z50_SPI_DIV, 0x31);
	z50_write(fb, Z50_B_SPI, Z50_SPI_CTRL, 0x3f);
	z50_write(fb, Z50_B_SPI, Z50_SPI_AUX, 0xf08);
	z50_write(fb, Z50_B_SPI, Z50_SPI_CFG, 0x9f60);
	z50_write(fb, Z50_B_SPI, Z50_SPI_INTEN, 0);
	z50_write(fb, Z50_B_SPI, Z50_SPI_INTCLR, 0x1ff);
	z50_write(fb, Z50_B_SPI, Z50_SPI_WMK, 0x801);

	z50_gpio_output(fb, Z50_GPIO_P1, Z50_PIN_PANEL_RESET);
	z50_gpio_output(fb, Z50_GPIO_P4, Z50_PIN_PANEL_CS);
	z50_gpio_set(fb, Z50_GPIO_P4, Z50_PIN_PANEL_CS, true);

	if (!panel_init)
		return 0;

	ret = request_firmware_direct(&fw, "z50-lcd-init.bin", fb->dev);
	if (ret) {
		dev_warn(fb->dev, "no z50-lcd-init.bin (%d), panel left as is\n", ret);
		return 0;
	}
	if (fw->size & 3) {
		dev_err(fb->dev, "z50-lcd-init.bin size %zu is not a multiple of 4\n", fw->size);
		release_firmware(fw);
		return -EINVAL;
	}

	/* panel reset: p1 b6 low for 10 ms */
	z50_gpio_set(fb, Z50_GPIO_P1, Z50_PIN_PANEL_RESET, false);
	fsleep(10000);
	z50_gpio_set(fb, Z50_GPIO_P1, Z50_PIN_PANEL_RESET, true);
	fsleep(10000);

	pairs = (const __le32 *)fw->data;
	n = fw->size / 4;
	for (i = 0; i < n; i++) {
		u32 pair = le32_to_cpu(pairs[i]);

		ret = z50fb_spi_word(fb, pair & 0xffff);
		if (ret) {
			dev_err(fb->dev, "SPI transfer of word %u timed out (%d)\n", i, ret);
			break;
		}
		if (pair >> 16)
			msleep(pair >> 16);
	}
	release_firmware(fw);
	return ret;
}

/* ------------------------------------------------------------------ */
/* Backlight                                                           */
/* ------------------------------------------------------------------ */

/* GPIO mode is what works today. Timer mode follows the register layout of the
 * emulator model and the stock snapshot; the tick value 0x31 is a hypothesis
 * (INTERIM-RU.md section 13) and has not been tried on the camera. */
static void z50fb_backlight(struct z50fb *fb, bool on)
{
	if (backlight_pwm) {
		unsigned int ch = Z50_TMR_CH(0);

		z50_write(fb, Z50_B_TMR, ch + Z50_TMR_CH_TICK, 0x31);
		z50_write(fb, Z50_B_TMR, ch + Z50_TMR_CH_RELOAD, 0x712);
		z50_write(fb, Z50_B_TMR, ch + Z50_TMR_CH_CMP0, 0x378);
		z50_write(fb, Z50_B_TMR, ch + Z50_TMR_CH_CMP1, 0x378);
		z50_write(fb, Z50_B_TMR, ch + Z50_TMR_CH_RUN, 1);
		z50_write(fb, Z50_B_TMR, ch + Z50_TMR_CH_RESET, 1);
		z50_write(fb, Z50_B_TMR, ch + Z50_TMR_CH_RESET, 0);
		z50_write(fb, Z50_B_TMR, Z50_TMR_IRQMASK, 0xfff);
		z50_rmw(fb, Z50_B_TMR, Z50_TMR_ENABLE, BIT(0), on ? BIT(0) : 0);
		z50_gpio_func(fb, Z50_GPIO_P9, Z50_PIN_BACKLIGHT, true);
	} else {
		z50_gpio_func(fb, Z50_GPIO_P9, Z50_PIN_BACKLIGHT, false);
		z50_gpio_output(fb, Z50_GPIO_P9, Z50_PIN_BACKLIGHT);
		z50_gpio_set(fb, Z50_GPIO_P9, Z50_PIN_BACKLIGHT, on);
	}
}

/* ------------------------------------------------------------------ */
/* Framebuffer operations                                              */
/* ------------------------------------------------------------------ */

static inline struct z50fb *to_z50fb(struct fb_info *info)
{
	return info->par;
}

/* component codes of GRIPO for YCbCr422 (SDK): 0 = Cb, 1 = Y0, 2 = Cr, 3 = Y1 */
static u32 z50fb_pack(const struct z50fb *fb, u8 y, u8 cb, u8 cr)
{
	const u8 comp[4] = { cb, y, cr, y };
	u32 word = 0;
	unsigned int n;

	for (n = 0; n < 4; n++)
		word |= (u32)comp[(fb->gripo >> (2 * n)) & 3] << (8 * n);
	return word;
}

/* write a horizontal run with one color; chroma is written with the even pixels */
static void z50fb_hline(struct z50fb *fb, u32 *line, unsigned int x, unsigned int len, u32 color)
{
	u8 y = (color >> (8 * fb->pos[1])) & 0xff;
	u8 cb = (color >> (8 * fb->pos[0])) & 0xff;
	u8 cr = (color >> (8 * fb->pos[2])) & 0xff;

	while (len--) {
		u32 *word = line + (x >> 1);
		unsigned int shift = 8 * fb->pos[(x & 1) ? 3 : 1];

		*word = (*word & ~(0xffu << shift)) | ((u32)y << shift);
		if (!(x & 1)) {
			*word &= ~((0xffu << (8 * fb->pos[0])) | (0xffu << (8 * fb->pos[2])));
			*word |= ((u32)cb << (8 * fb->pos[0])) | ((u32)cr << (8 * fb->pos[2]));
		}
		x++;
	}
}

static u32 *z50fb_line(const struct fb_info *info, unsigned int y)
{
	return (u32 *)((u8 *)info->screen_base + y * Z50FB_STRIDE);
}

static void z50fb_fillrect(struct fb_info *info, const struct fb_fillrect *rect)
{
	struct z50fb *fb = to_z50fb(info);
	u32 color = info->pseudo_palette[rect->color & 15];
	unsigned int y, dy = rect->dy, dx = rect->dx;
	unsigned int w = min(rect->width, (unsigned int)Z50FB_XRES - min(dx, (unsigned int)Z50FB_XRES));
	unsigned int h = min(rect->height, (unsigned int)Z50FB_YRES - min(dy, (unsigned int)Z50FB_YRES));

	for (y = 0; y < h; y++)
		z50fb_hline(fb, z50fb_line(info, dy + y), dx, w, color);
}

static void z50fb_copyarea(struct fb_info *info, const struct fb_copyarea *area)
{
	unsigned int sx = area->sx & ~1u, dx = area->dx & ~1u;
	unsigned int words = (min((u32)area->width, (u32)Z50FB_XRES - min(sx, (u32)Z50FB_XRES)) + 1) / 2;
	unsigned int h = min((u32)area->height, (u32)Z50FB_YRES - min((u32)area->dy, (u32)Z50FB_YRES));
	unsigned int y, step, from;

	if (dx + words * 2 > Z50FB_XRES)
		words = (Z50FB_XRES - dx) / 2;
	if (!words)
		return;
	/* copy downwards from the bottom when the areas overlap and the source is above */
	if (area->sy < area->dy) {
		from = h;
		step = (unsigned int)-1;
	} else {
		from = 0;
		step = 1;
	}
	for (y = 0; y < h; y++) {
		unsigned int row = from + y * step;

		if (area->sy + row < Z50FB_YRES && area->sx < Z50FB_XRES)
			memmove(z50fb_line(info, area->dy + row) + dx / 2,
				z50fb_line(info, area->sy + row) + sx / 2, words * 4);
	}
}

static void z50fb_imageblit(struct fb_info *info, const struct fb_image *image)
{
	struct z50fb *fb = to_z50fb(info);
	u32 fg = info->pseudo_palette[image->fg_color & 15];
	u32 bg = info->pseudo_palette[image->bg_color & 15];
	unsigned int x, y;

	if (image->depth != 1)
		return;

	for (y = 0; y < image->height && image->dy + y < Z50FB_YRES; y++) {
		const u8 *src = image->data + y * ((image->width + 7) / 8);
		u32 *line = z50fb_line(info, image->dy + y);
		unsigned int run_x = 0, run_len = 0;
		u32 run_color = 0;

		for (x = 0; x < image->width && image->dx + x < Z50FB_XRES; x++) {
			u32 color = (src[x >> 3] >> (7 - (x & 7))) & 1 ? fg : bg;

			if (x && color != run_color) {
				z50fb_hline(fb, line, image->dx + run_x, run_len, run_color);
				run_x = x;
			}
			run_len = x - run_x + 1;
			run_color = color;
		}
		if (run_len)
			z50fb_hline(fb, line, image->dx + run_x, run_len, run_color);
	}
}

static int z50fb_check_var(struct fb_var_screeninfo *var, struct fb_info *info)
{
	if (var->xres != Z50FB_XRES || var->yres != Z50FB_YRES ||
	    var->xres_virtual != Z50FB_XRES || var->yres_virtual != Z50FB_YRES ||
	    var->bits_per_pixel != 16 || var->nonstd)
		return -EINVAL;
	var->xoffset = 0;
	var->yoffset = 0;
	var->grayscale = to_z50fb(info)->fourcc;	/* FB_VISUAL_FOURCC: format in var.grayscale */
	var->red.length = var->green.length = var->blue.length = 0;
	var->transp.length = 0;
	return 0;
}

/* The geometry is fixed: re-apply the layer descriptor and wait for one frame. */
static int z50fb_set_par(struct fb_info *info)
{
	struct z50fb *fb = to_z50fb(info);
	u32 val;

	z50_write(fb, Z50_B_DISP, Z50_GR(GRISIZE0), 0x01e002d0);
	z50_write(fb, Z50_B_DISP, Z50_GR(GRTISIZE), 0x01e002d0);
	z50_write(fb, Z50_B_DISP, Z50_GR(GRHGA0), Z50FB_STRIDE);
	z50_write(fb, Z50_B_DISP, Z50_GR(GRAHGA0), Z50FB_ALPHA_STRIDE);
	if (!fb->on)
		return 0;
	return readl_poll_timeout(fb->base[Z50_B_DISP] + Z50_DC(INTF), val,
				  (val & Z50_INTF_VF) != 0, 1000, 100000);
}

static int z50fb_setcolreg(unsigned int regno, unsigned int red, unsigned int green,
			   unsigned int blue, unsigned int transp, struct fb_info *info)
{
	struct z50fb *fb = to_z50fb(info);
	/* BT.601 limited range */
	int y = ((77 * (red >> 8) + 150 * (green >> 8) + 29 * (blue >> 8)) >> 8) + 16;
	int cb = ((-43 * (red >> 8) - 85 * (green >> 8) + 128 * (blue >> 8)) >> 8) + 128;
	int cr = ((128 * (red >> 8) - 107 * (green >> 8) - 21 * (blue >> 8)) >> 8) + 128;

	if (regno > 15)
		return -EINVAL;
	info->pseudo_palette[regno] = z50fb_pack(fb, clamp_t(int, y, 16, 235),
						 clamp_t(int, cb, 16, 240), clamp_t(int, cr, 16, 240));
	return 0;
}

static int z50fb_blank(int blank, struct fb_info *info)
{
	z50fb_backlight(to_z50fb(info), blank == FB_BLANK_UNBLANK);
	return 0;
}

static int z50fb_ioctl(struct fb_info *info, unsigned int cmd, unsigned long arg)
{
	struct z50fb *fb = to_z50fb(info);
	u32 frame;
	long t;

	switch (cmd) {
	case FBIO_WAITFORVSYNC:
		frame = fb->frame;
		t = wait_event_interruptible_timeout(fb->vsync_wait, fb->frame != frame,
						     msecs_to_jiffies(100));
		if (t == 0)
			return -ETIMEDOUT;
		if (t < 0)
			return (int)t;
		if (copy_to_user((void __user *)arg, &frame, sizeof(frame)))
			return -EFAULT;
		return 0;
	default:
		return -ENOTTY;
	}
}

/* write-combined mapping on both kernel and user side: no cache flushes needed */
static int z50fb_mmap(struct fb_info *info, struct vm_area_struct *vma)
{
	unsigned long len = vma->vm_end - vma->vm_start;

	if ((vma->vm_pgoff << PAGE_SHIFT) + len > info->fix.smem_len)
		return -EINVAL;
	vma->vm_page_prot = pgprot_writecombine(vm_get_page_prot(vma->vm_flags));
	return vm_iomap_memory(vma, info->fix.smem_start, info->fix.smem_len);
}

static const struct fb_ops z50fb_ops = {
	.owner		= THIS_MODULE,
	.fb_check_var	= z50fb_check_var,
	.fb_set_par	= z50fb_set_par,
	.fb_setcolreg	= z50fb_setcolreg,
	.fb_blank	= z50fb_blank,
	.fb_fillrect	= z50fb_fillrect,
	.fb_copyarea	= z50fb_copyarea,
	.fb_imageblit	= z50fb_imageblit,
	.fb_ioctl	= z50fb_ioctl,
	.fb_mmap	= z50fb_mmap,
};

/* ------------------------------------------------------------------ */
/* Vsync                                                               */
/* ------------------------------------------------------------------ */

static irqreturn_t z50fb_irq(int irq, void *data)
{
	struct z50fb *fb = data;
	u32 flags = z50_read(fb, Z50_B_DISP, Z50_DC(INTF));

	z50_write(fb, Z50_B_DISP, Z50_DC(INTF), flags & Z50_INTF_ALL);
	if (flags & Z50_INTF_VF) {
		fb->frame++;
		wake_up(&fb->vsync_wait);
	}
	return IRQ_HANDLED;
}

/* ------------------------------------------------------------------ */
/* Pixel bus pins                                                      */
/* ------------------------------------------------------------------ */

/*
 * Pixel bus = 22 pads: p2 b8-b15, p3 b0-b7, p4 b0-3,b5,b7 (LCDSNAP BEFORE func words
 * 0xFF04 / 0x00FF / 0x2CAF; DOMD 0x41 needs 16 data + PCLK/HS/VS/DE + 2 unnamed).
 * Ports 2-4 also carry other peripherals (p2 b2, p4 b10/11/13), so the other function
 * bits are kept as the bootloader left them (read-modify-write, bus bits set to 1).
 */
static void z50fb_bus_pins(struct z50fb *fb)
{
	static const struct { unsigned int port; u32 mask; } bus[] = {
		{ 2, 0xFF00 }, { 3, 0x00FF }, { 4, 0x00AF },
	};
	unsigned int i;

	for (i = 0; i < ARRAY_SIZE(bus); i++)
		z50_rmw(fb, Z50_B_GPIO, Z50_GPIO_FUNC(bus[i].port), bus[i].mask, bus[i].mask);
	(void)0;
}

/* ------------------------------------------------------------------ */
/* Enable / disable                                                    */
/* ------------------------------------------------------------------ */

static int z50fb_enable(struct z50fb *fb)
{
	int ret;

	z50fb_bus_pins(fb);
	if (wake_pulse) {
		ret = z50fb_run(fb, z50fb_seq_wake, ARRAY_SIZE(z50fb_seq_wake));
		if (ret)
			return ret;
	}
	ret = z50fb_run(fb, z50fb_seq_stop, ARRAY_SIZE(z50fb_seq_stop));
	if (ret)
		return ret;
	if (soft_reset) {
		ret = z50fb_run(fb, z50fb_seq_reset, ARRAY_SIZE(z50fb_seq_reset));
		if (ret)
			return ret;
	}
	if (clock_strobe) {
		ret = z50fb_run(fb, z50fb_seq_strobe, ARRAY_SIZE(z50fb_seq_strobe));
		if (ret)
			return ret;
	}
	ret = z50fb_run(fb, z50fb_seq_config, ARRAY_SIZE(z50fb_seq_config));
	if (ret)
		return ret;
	ret = z50fb_run(fb, z50fb_seq_start, ARRAY_SIZE(z50fb_seq_start));
	if (ret) {
		dev_err(fb->dev, "timing generator gives no frame flag: no display clock\n");
		return ret;
	}
	ret = z50fb_panel_init(fb);
	if (ret)
		return ret;
	ret = z50fb_run(fb, z50fb_seq_layers, ARRAY_SIZE(z50fb_seq_layers));
	if (ret)
		return ret;
	z50fb_backlight(fb, true);
	fb->on = true;
	dev_info(fb->dev, "display on (INTF=0x%08x)\n", z50_read(fb, Z50_B_DISP, Z50_DC(INTF)));
	return 0;
}

static void z50fb_disable(struct z50fb *fb)
{
	z50fb_backlight(fb, false);
	z50fb_run(fb, z50fb_seq_off, ARRAY_SIZE(z50fb_seq_off));
	fb->on = false;
}

/* ------------------------------------------------------------------ */
/* Probe / remove                                                      */
/* ------------------------------------------------------------------ */

static int z50fb_probe(struct platform_device *pdev)
{
	static const u32 base[Z50_B_COUNT] = {
		[Z50_B_DISP] = Z50_BASE_DISP, [Z50_B_CLK] = Z50_BASE_CLK,
		[Z50_B_PWR] = Z50_BASE_PWR, [Z50_B_SPI] = Z50_BASE_SPI,
		[Z50_B_GPIO] = Z50_BASE_GPIO, [Z50_B_TMR] = Z50_BASE_TMR,
	};
	static const resource_size_t size[Z50_B_COUNT] = {
		[Z50_B_DISP] = Z50_SIZE_DISP, [Z50_B_CLK] = Z50_SIZE_CLK,
		[Z50_B_PWR] = Z50_SIZE_PWR, [Z50_B_SPI] = Z50_SIZE_SPI,
		[Z50_B_GPIO] = Z50_SIZE_GPIO, [Z50_B_TMR] = Z50_SIZE_TMR,
	};
	struct device *dev = &pdev->dev;
	struct z50fb *fb;
	struct fb_info *info;
	unsigned int i;
	int irq, ret;

	fb = devm_kzalloc(dev, sizeof(*fb), GFP_KERNEL);
	if (!fb)
		return -ENOMEM;
	fb->dev = dev;
	platform_set_drvdata(pdev, fb);

	for (i = 0; i < Z50_B_COUNT; i++) {
		resource_size_t start = base[i];
		struct resource *res = platform_get_resource(pdev, IORESOURCE_MEM, i);

		if (res)
			start = res->start;
		fb->base[i] = devm_ioremap(dev, start, size[i]);
		if (!fb->base[i])
			return dev_err_probe(dev, -ENOMEM, "cannot map 0x%pa\n", &start);
	}

	switch (gripo) {
	case 0x02000301:
		fb->fourcc = V4L2_PIX_FMT_YYUV;
		break;
	case 0x02030001:
		fb->fourcc = V4L2_PIX_FMT_YUYV;
		break;
	default:
		return dev_err_probe(dev, -EINVAL, "gripo=0x%08x is not a YCbCr422 byte order\n", gripo);
	}
	fb->gripo = gripo;
	for (i = 0; i < 4; i++)
		fb->pos[(gripo >> (2 * i)) & 3] = i;

	ret = dma_set_coherent_mask(dev, DMA_BIT_MASK(32));
	if (ret)
		return ret;
	fb->size[0] = Z50FB_STRIDE * Z50FB_YRES;
	fb->size[1] = Z50FB_ALPHA_STRIDE * Z50FB_YRES;

	info = framebuffer_alloc(0, dev);
	if (!info)
		return -ENOMEM;
	fb->info = info;
	info->par = fb;
	info->fbops = &z50fb_ops;
	info->flags = FBINFO_VIRTFB;
	info->pseudo_palette = kmalloc(sizeof(u32) * 16, GFP_KERNEL);
	if (!info->pseudo_palette) {
		ret = -ENOMEM;
		goto err_info;
	}

	strscpy(info->fix.id, KBUILD_MODNAME, sizeof(info->fix.id));
	info->fix.type = FB_TYPE_PACKED_PIXELS;
	info->fix.visual = FB_VISUAL_FOURCC;		/* the fourcc itself is in var.grayscale */
	info->fix.line_length = Z50FB_STRIDE;
	info->fix.accel = FB_ACCEL_NONE;

	info->var.xres = Z50FB_XRES;
	info->var.yres = Z50FB_YRES;
	info->var.xres_virtual = Z50FB_XRES;
	info->var.yres_virtual = Z50FB_YRES;
	info->var.bits_per_pixel = 16;
	info->var.grayscale = fb->fourcc;
	info->var.activate = FB_ACTIVATE_NOW;
	info->var.pixclock = 37037;
	info->var.left_margin = 80;
	info->var.right_margin = 57;
	info->var.upper_margin = 21;
	info->var.lower_margin = 23;
	info->var.hsync_len = 1;
	info->var.vsync_len = 1;
	info->var.width = -1;
	info->var.height = -1;

	for (i = 0; i < 2; i++) {
		fb->buf[i] = dma_alloc_wc(dev, fb->size[i], &fb->dma[i], GFP_KERNEL);
		if (!fb->buf[i]) {
			ret = -ENOMEM;
			goto err_dma;
		}
	}
	info->screen_base = fb->buf[0];
	info->screen_size = fb->size[0];
	info->fix.smem_start = fb->dma[0];
	info->fix.smem_len = fb->size[0];
	memset(fb->buf[1], 0xff, fb->size[1]);			/* alpha: opaque */

	init_waitqueue_head(&fb->vsync_wait);

	ret = z50fb_enable(fb);
	if (ret)
		goto err_dma;

	/* black screen (palette entry 0) */
	z50fb_setcolreg(0, 0, 0, 0, 0, info);
	z50fb_fillrect(info, &(struct fb_fillrect){
		.dx = 0, .dy = 0, .width = Z50FB_XRES, .height = Z50FB_YRES, .color = 0 });
	z50fb_setcolreg(15, 0xffff, 0xffff, 0xffff, 0, info);

	irq = platform_get_irq_optional(pdev, 0);
	if (irq > 0) {
		ret = devm_request_irq(dev, irq, z50fb_irq, 0, KBUILD_MODNAME, fb);
		if (ret)
			dev_warn(dev, "no vsync irq (%d): FBIO_WAITFORVSYNC will time out\n", ret);
	}

	ret = register_framebuffer(info);
	if (ret)
		goto err_on;
	dev_info(dev, "fb: %ux%u, fourcc %c%c%c%c, color %pad, alpha %pad\n",
		 Z50FB_XRES, Z50FB_YRES,
		 fb->fourcc & 0xff, (fb->fourcc >> 8) & 0xff,
		 (fb->fourcc >> 16) & 0xff, (fb->fourcc >> 24) & 0xff,
		 &fb->dma[0], &fb->dma[1]);
	return 0;

err_on:
	z50fb_disable(fb);
err_dma:
	for (i = 0; i < 2; i++)
		if (fb->buf[i])
			dma_free_wc(dev, fb->size[i], fb->buf[i], fb->dma[i]);
	kfree(info->pseudo_palette);
err_info:
	framebuffer_release(info);
	return ret;
}

static int z50fb_remove(struct platform_device *pdev)
{
	struct z50fb *fb = platform_get_drvdata(pdev);
	struct fb_info *info = fb->info;
	unsigned int i;

	unregister_framebuffer(info);
	if (fb->on)
		z50fb_disable(fb);
	for (i = 0; i < 2; i++)
		dma_free_wc(fb->dev, fb->size[i], fb->buf[i], fb->dma[i]);
	kfree(info->pseudo_palette);
	framebuffer_release(info);
	return 0;
}

static void z50fb_shutdown(struct platform_device *pdev)
{
	struct z50fb *fb = platform_get_drvdata(pdev);

	if (fb->info && fb->on)
		z50fb_disable(fb);
}

static struct platform_driver z50fb_driver = {
	.probe		= z50fb_probe,
	.remove		= z50fb_remove,
	.shutdown	= z50fb_shutdown,
	.driver	= {
		.name		= KBUILD_MODNAME,
		.of_match_table	= z50fb_of_match,
	},
};

module_platform_driver(z50fb_driver);

MODULE_DESCRIPTION("Framebuffer skeleton for the Nikon Z50 built-in LCD (JDSDISP3A)");
MODULE_LICENSE("GPL");
