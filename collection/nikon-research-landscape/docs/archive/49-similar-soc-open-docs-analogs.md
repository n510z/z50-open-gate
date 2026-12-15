# 49. Related and similar processors: open documentation of the blocks and what it gives the Z50 (2026-11-24)

[Русская версия](49-similar-soc-open-docs-analogs.ru.md)

> Archival document. Original: [`Z:\proshivka\mv10\docs\49-SIMILAR-SOC-OPEN-DOCS-ANALOGS-RU.md`](https://github.com/n510z/z50-firmware-re/blob/main/mv10-workspace/docs/49-SIMILAR-SOC-OPEN-DOCS-ANALOGS-RU.md), 2026-11-24.


The user's idea: even if the processor is not the same one, similar processors (the same ARM cores, the same class of blocks) have public manuals and drivers — with them our blocks, for which there is no datasheet, can be read.

The result — two "dictionaries":
- **A. The same family.** In the GP2 kernel that was already on our disk there are official Socionext drivers for Milbeaut: they match the Z50 map bit for bit.
- **B. Similar processors.** Three open manuals (ARM Cortex-A7, Allwinner R40, TI AM335x) and 14 files of the mainline Linux kernel were downloaded as samples of "blocks of the same class".

Tags: **[GPL]** read in a GPL source, **[TRM]** read in a manual, **[STATIC]** the Z50 firmware, **[CAM]** the camera log, **[HYP]** a hypothesis. Nothing was executed on the camera.

Folders: `mv10\sources\linux-mainline-analogs-8d7fe988\` (the kernel files + `SOURCES.md`),
`isledovania\2026-11-24-socionext-lcd\a7-analogs\{pdf,txt}\` (the manuals and their text).

---

## 1. The outcome for our open questions

| The Z50 question | What someone else's documentation gives | What to do |
|---|---|---|
| The screen does not count (`DCORE.INTF` is always 0) | In every family analyzed the display engine comes alive only when three things happen at once: the bus clock of the block is enabled, a pixel clock from the PLL/divider is running, the reset is released. In the stock firmware the pixel clock is reconfigured every time via the "strobe" `0x04281030` | Experiment `t1` (the strobe) remains the first one; a read of the PLL capture status `0x0426a000` was added to `u0` and `t1` |
| What the "strobe" `0x04281030` means (`…02 → …03 → …02 → …00 → the selector`) | It is the usual handshake of a PLL reconfiguration: open the update window → write the parameters → close → wait for the capture. The Allwinner R40 does the same: `PLL_LOCK_CTRL_REG` bit 0 = 0 while the parameters are being written, = 1 to apply them, then wait for bit 28 (locked), a pause of 20 µs. Rockchip: moving the parent to the slow mode → writing the parameters → waiting for the capture → returning. i.MX: writing the divider → waiting for `LOCK` (bit 31) with a timeout | The `t1` order is confirmed; after the strobe the stock firmware has ~2–4 ms before DCORE starts — probably waiting for the capture. [HYP] Bit 4 in `0x0426a000` (stock `0x1F`, SAPP `0xF` per the r-series) — a candidate for "the screen PLL is captured" |
| The block `0x04287000` (a group, command + status + acknowledgment) | A typical domain controller: TI — write `MODULEMODE`, then poll `IDLEST` until it becomes 0 | The stock protocol in `u1` looks right; its value for the LCD is still in question |
| The backlight: the timer is enabled, does not count | The Broadcom PWM is "enabled" but does not run if its clock is not fed from the clock manager; at Allwinner there is the `PWM_CLK_GATING` bit and the ready bit `PWM_RDY` | `t4` (an inspection of the 12 channels: which clock byte the working ones have) — the right move |
| Register names and polarity | GPIO — a 1:1 match with the Z50; the clock gates — "1 = stopped"; the resets — different Milbeaut generations have different polarity | Trust only the code of the Z50 firmware itself; the SDK gives names, not meaning |
| LINUXAPP: the state of the cores at the handover | Cortex-A7 TRM: `ACTLR.SMP` must be 1 before the caches and the MMU are enabled and is cleared only when the core is shut down; a list of the cache/TLB maintenance operations | The Z50 on stock: `ACTLR = 0x6040` = L1PCTL `11b` (the reset value) + SMP = 1 — there is no L2 enable bit in the Cortex-A7 ACTLR |
| The USB fix "bit 3 in 0x2B000004" | The official EXIU driver: `+0x00` = the mask (1 = masked), `+0x04` = **EISRCSEL** (the selection of the input source) | It is not a mask but the selection of the source of the 3rd input of the external interrupt controller [HYP] |

---

## 2. Part A. The same family: the official Socionext drivers (already on disk)

Path: `mv10\sources\hypoxic_GP2-linux-4.19.124\` (GPL, Milbeaut M10V and M20V "Karine").

| File | What is in it | For the Z50 |
|---|---|---|
| `drivers/pinctrl/pinctrl-milbeaut.c` | `PDR 0x0` (data; `WE_OFFSET 16` — the upper 16 bits = the write mask), `PDR_S 0x50` / `PDR_C 0xA0`, `DDR 0x100` (direction), `EPCR 0x200` (function selection), `PUDER 0x300` (pull enable), `PUDCR 0x400` (pull control); M20V: 22 banks × 16 pins, M10V: 26 × 8 | **Exactly the Z50 map `0x04282000`** (16 pins per port). The official names: `EPCR` — what we called "func", `PUDER/PUDCR` — "pulls" |
| `drivers/irqchip/irq-sni-exiu.c` | EXIU (32 inputs): `EIMASK 0x00`, `EISRCSEL 0x04`, `EIREQSTA 0x08`, `EIRAWREQSTA 0x0C`, `EIREQCLR 0x10`, `EILVL 0x14`, `EIEDG 0x18`, `EISIR 0x1C`; init: clear everything, mask everything | The block `0x2B000000`: the write `[0x2B000010] = 0x1D1D` resembles a clearing of the requests (`EIREQCLR`). Then `0x2B000004` — `EISRCSEL`, and the USB fix = the selection of input source 3. It does not yet explain anything for the DWC3 — only the register name |
| `drivers/clk/clk-milbeaut.c` | M10V: `CLKSEL1 0x00`, `PLLCNT1 0x30`, `CLKSTOP1 0x54` (Z50: `0x04280024/54/78` — a match); all the gates are registered with `CLK_GATE_SET_TO_DISABLE` — **bit = 1 → the clock is stopped**; the mux/div tables: emmc, mclk400/200, aclk400/300, aclk, aclkexs, hclk, hclkbmh, pclk, uhs1clk0, uhs2clk, spi, uhs1clk1/2, nfclk; M20V: bus400m/200m/100m/50m, axi400m, ahb200m; the critical gates are marked `CLK_IS_CRITICAL` | It closes the dispute about the CLKSTOP polarity: 1 = stop. The bit names from the SDK are not bound to the Z50 — in the live state of the stock firmware almost all the `CLKSTOP3` bits are set, i.e. on the Z50 this is not IIP/LCD/DISP |
| `drivers/reset/reset-milbeaut.c` | The M20V resets: `EXS_NS_RSTX 0x200`, `EXS_UL_RSTX 0x400`, `EXS_P0X_RSTX 0x500`, `NF_RSTX 0x100`, `EM_SRSTX 0x0`; `writel_relaxed(!asserted, …)` — **1 = the reset is released, 0 = the block is in reset** | At M10V in the SDK (`dd_exs.c`) it is the reverse: 1 = the reset is asserted. The Z50 behaves by the M10V rule (in the code: 0 = the block is enabled, 1 = parked) — it matches conclusion A5 |
| `Documentation/driver-api/clk-m10v.rst` | A link `[4] SC2006A_LSI_Specification.pdf` — a list of the clocks; the phrase: "Linux does not touch clocks that are not listed, so they are controlled by another OS or a previous bootloader" | A confirmation from the manufacturer itself: the clocks are owned by the RTOS/bootloader, Linux does not touch them |
| `arch/arm64/boot/dts/socionext/milbeaut-{m20v,karine}*.dts*` | There are no display nodes at all | Linux in the official tree does not drive the display of this family |
| `drivers/pwm/pwm-milbeaut.c` | A different block: 4 channels of 16 bits, counting down; `GCN1` (a 4-bit TSEL: a software start / reload / external), `GCN2` (`EN/STOP/MASK` per channel), per channel `PTMR/PCSR/PDUT/PCN` (`CNTE`, `STGR`, `CKS`: 0/1/2/3 = no division / 4 / 16 / 64) | This is not the Z50 backlight (there it is 12 channels with a step of 0x100 — the SDK `timer32`); useful only as a PWM example of this manufacturer |
| `m10v_mono\linux-bsp\linux-4.4.15\drivers\clocksource\milbeaut-timer.c` | The FSL timer: `TMCSR/TMR/TMRLR1/TMRLR2`, a step of 0x10; `CNTE` bit 1, `TRG` bit 0, the clock selection — the `CSL` field | Also a different block (the Linux clock events) |

---

## 3. Part B. Similar processors: the downloaded manuals

| File (`a7-analogs\pdf\`) | What it is | What was taken |
|---|---|---|
| `arm-cortex-a7-mpcore-trm-r0p3-ddi0464.pdf` (2.0 MB; ARM DDI 0464D, a copy from the Internet Archive) | **The same core as in the Z50** | `ACTLR` (table 4-60): `[28] DDI`, `[15] DDVM`, `[14:13] L1PCTL` (reset `11b`), `[12] L1RADIS`, `[11] L2RADIS`, `[10] DODMBS`, `[6] SMP`; "ACTLR.SMP = 1 before the caches and the MMU are enabled, cleared only when the processor is shut down"; the maintenance operations: `ICIALLUIS`, `BPIALLIS`, `ICIALLU`, `BPIALL`, `ITLBIALL`. The section "MMU enabling and disabling" refers to the ARM ARM |
| `allwinner-r40-user-manual-v1.0.pdf` (11.3 MB; the Allwinner R40 — **4× Cortex-A7**, with a video encoder and an LCD controller) | The "camera" processor closest by core with an open manual | CCU: the PLL programming sequence (`PLL_LOCK_CTRL_REG`, capture bit 28, a pause of 20 µs), `BUS_CLK_GATING_REG0–2` (0x60–0x68); TCON: `TCON0_CTL_REG` (0x40), bit 31 EN — "performed at the beginning of the first blanking line"; GPIO: Configure Registers 0–3 (4 bits per pin), Data, Multi-Driving, Pull. Live links to the manuals of the A20/A31/A33/V3s (also Cortex-A7): `https://docs.kernel.org/arch/arm/sunxi.html` — the linux-sunxi server itself returned 521 on that day |
| `ti-am335x-trm-spruh73q.pdf` (24.4 MB; the AM335x — a Cortex-A8) | An open manual for the whole processor | PRCM, table 8-5: `MODULEMODE` `0x0` = Disabled (the idle request is asserted unconditionally, the clocks may be switched off), `0x2` = Enabled; LCDC: `RASTER_TIMING_0…2`, `LCDDMA_CTRL`, `LCDDMA_FB0_BASE` |

Failed: the BCM2835 (Cortex-A7 ×4; GPIO/PWM/clock manager) — both official addresses give 404, the Internet Archive gives 503.

### Mainline Linux kernel files as samples (`mv10\sources\linux-mainline-analogs-8d7fe988\`)

Commit `8d7fe9885c62`, 24.11.2026; the list is in `SOURCES.md`. Every file is the same class of block as the Z50's:

| The Z50 block | The sample | What to see |
|---|---|---|
| Display: the LCH/GRCH layers (position, size, addresses, alpha) + DCORE (timings, polarity, interface selection) + shadow registers (`RPGCTL`, `TRG`) | `drivers/gpu/drm/exynos/exynos_drm_fimd.c` (Samsung) | Windows with `VIDOSD_A–D`, `VIDWx_BUF_START/END/SIZE`, `VIDWnALPHA0/1`, the color key `WKEYCON`, the start `TRIGCON` — the same architecture of "several windows → one timing generator" |
| The strobe of the clock reconfiguration | `drivers/clk/rockchip/clk-pll.c`, `drivers/clk/imx/clk-pllv3.c` | `rockchip_rk3036_pll_set_params`: moving to the slow mode → `HIWORD_UPDATE` (**the upper 16 bits = the write mask** — the same convention as the Z50's in GPIO and in the "requests" `0x04281000–14`) → waiting for the capture; `clk_pllv3_set_rate` + `clk_pllv3_wait_lock` (`BM_PLL_LOCK` bit 31, a timeout) |
| Clock gates | `drivers/clk/imx/clk-gate2.c`, `drivers/clk/sunxi/clk-sunxi.c` | i.MX: a 2-bit field, 0 = off; Allwinner: bit = 1 → enabled; Milbeaut: bit = 1 → **disabled**. Every manufacturer has its own polarity |
| The "command + status" block (`0x04287000`) | `drivers/clk/ti/interface.c`, `drivers/clk/ti/clkctrl.c` | `_omap4_clkctrl_clk_enable`: write `MODULEMODE` (`0x2`), then `while (!_omap4_is_ready(…))` — a poll of `IDLEST` (`[17:16]`, 0 = working) with a timeout |
| The backlight PWM | `drivers/pwm/pwm-bcm2835.c`, `drivers/pwm/pwm-sun4i.c` | BCM: `devm_clk_get_enabled(dev, NULL)` — without a clock the PWM does not run; Allwinner: `PWM_CTRL_REG`: `PWM_EN`, `PWM_CLK_GATING`, `PWM_RDY(ch)`; the period/duty cycle `PWM_CH_PRD(ch)` |
| Resets | `drivers/reset/reset-berlin.c` | A pulse: write the mask → `udelay(10)` → release |
| MIPI DSI `0x2014C000` | `drivers/gpu/drm/bridge/synopsys/dw-mipi-dsi.c` | The Synopsys register offsets **match the A5 map one to one**: `VERSION 0x00`, `PWR_UP 0x04`, `CLKMGR_CFG 0x08`, `DPI_COLOR_CODING 0x10`, `DPI_CFG_POL 0x14`, `MODE_CFG 0x34`, `VID_MODE_CFG 0x38`, `GEN_HDR 0x6C`, `PHY_RSTZ 0xA0`, `PHY_IF_CFG 0xA4`. A ready-made template if the picture is to be output via DSI |
| The same family | `drivers/clk/socionext/clk-milbeaut.c`, `drivers/irqchip/irq-sni-exiu.c` | The mainline branch (for a comparison with GP2) |

---

## 4. What this changes in the experiments and plans

1. **`u0` and `t1` were extended with a read of `0x0426a000`** (the PLL capture status; this address was already read from Linux in the r-series).
   In the r-series it was: stock `0x1F`, SAPP `0xF`. If bit 4 sets after the strobe and at the same time the frame flag appears — the cause is found exactly: the screen pixel clock was not captured. The files were regenerated, the syntax checked.
2. **`t1` remains the first experiment.** The analogs confirm that the "strobe" is a normal reconfiguration protocol, not a
   random sequence.
3. **For a driver under Linux** the sample sequences: Exynos FIMD (windows, shadows), Allwinner TCON (enabling
   at blanking), TI LCDC (raster timings) — they can be used when writing `nikon-z50-fb.c`.
4. **For LINUXAPP**: `ACTLR.SMP` is already set on stock; at the handover it must not be cleared. A full analysis —
   with assistant A4.
5. **Names for the reports**: `EPCR`, `PUDER`, `PUDCR` (GPIO), `EIMASK/EISRCSEL` (EXIU) — they can be used officially.

---

## 5. What is still to be looked at (by the same idea)

- Samsung Exynos 4412 / S5PV210 (FIMD + PMU): the manual is not published officially — read it from the driver.
- NXP i.MX6 (the 2-bit gates `CCGR`, a PLL with bypass/lock, `IOMUXC`), i.MX28 (`LCDIF` — a parallel RGB screen):
  the manuals are public on the NXP site but are downloaded only via a form; not downloaded.
- HiSilicon Hi3516/Hi3559 and Ambarella (Cortex-A7/A53, "camera" SoCs with a GPL kernel): the sources are on the net,
  there are no register manuals; interesting as examples of AMP ("Linux + a second OS on a core") — not analyzed.
- ARM Architecture Reference Manual (the sequences of enabling/disabling the MMU) — not downloaded.
