/* SPDX-License-Identifier: GPL-2.0 */
/*
 * Nikon Z50 bring-up marks for the decompressor and the kernel entry.
 *
 * z50_mark_phys: LED pulses with the MMU and caches off (physical addresses).
 * Clobbers the four registers.
 *
 * z50_card_mark: one record on the SD card through the boot-mark service the SAPP loader
 * (linux-r2) leaves in DDR (sapp/z50_service.py): mailbox 0xA0001000 with magic 0x5A00005A,
 * entry 0xA0002040. Works wherever 0xA0000000 and the SD/gate registers are reachable at their
 * physical addresses: MMU off, the decompressor's 1:1 map, and the kernel until paging_init
 * (head.S adds 1:1 sections for them). Preserves every register and the flags: r0, lr and CPSR
 * are parked in TPIDRURW/TPIDRURO/TPIDRPRW (only used here before start_kernel sets the per-cpu
 * offset). Both run only when CBAR reads 0x04300000 (the Z50 GIC base measured on the camera),
 * so other machines, QEMU included, skip them.
 */
#ifndef __ASM_ARM_Z50_STAGE_H
#define __ASM_ARM_Z50_STAGE_H

#define Z50_MB_PHYS	0xa0001000
#define Z50_MB_MAGIC	0x5a00005a
#define Z50_SVC_ASM	0xa0002040
#define Z50_SVC_C	0xa0002044

#ifdef __ASSEMBLY__
	.macro	z50_mark_phys, n, ra, rb, rc, rd
#ifdef CONFIG_Z50_STAGE_LED
	mrc	p15, 4, \ra, c15, c0, 0		@ CBAR
	movw	\rb, #0
	movt	\rb, #0x0430
	cmp	\ra, \rb
	bne	9998f
	movw	\rb, #0x2020
	movt	\rb, #0x0428
	mov	\rc, #\n
9997:	mov	\ra, #0x02000000		@ LED off
	str	\ra, [\rb]
	movw	\rd, #0x8480
	movt	\rd, #0x1e
9995:	subs	\rd, \rd, #1
	bne	9995b
	movw	\ra, #0x0200
	movt	\ra, #0x0200			@ LED on
	str	\ra, [\rb]
	movw	\rd, #0x8480
	movt	\rd, #0x1e
9996:	subs	\rd, \rd, #1
	bne	9996b
	subs	\rc, \rc, #1
	bne	9997b
	movw	\rd, #0x1200
	movt	\rd, #0x7a
9994:	subs	\rd, \rd, #1
	bne	9994b
9998:
#endif
	.endm

	.macro	z50_card_mark, id
#ifdef CONFIG_Z50_STAGE_LED
	mcr	p15, 0, r0, c13, c0, 2		@ TPIDRURW = r0
	mcr	p15, 0, lr, c13, c0, 3		@ TPIDRURO = lr
	mrs	r0, cpsr
	mcr	p15, 0, r0, c13, c0, 4		@ TPIDRPRW = CPSR
	mrc	p15, 4, r0, c15, c0, 0		@ CBAR
	subs	r0, r0, #0x04300000
	bne	9990f
	mov	r0, #0xa0000000
	orr	r0, r0, #0x1000
	ldr	r0, [r0]			@ mailbox magic
	sub	r0, r0, #0x5a000000
	subs	r0, r0, #0x5a
	bne	9990f
	mov	r0, #0xa0000000
	orr	r0, r0, #0x2000
	orr	r0, r0, #0x40
	blx	r0				@ service returns past the id word
	.long	\id
9990:	mrc	p15, 0, r0, c13, c0, 4
	msr	cpsr_f, r0
	mrc	p15, 0, lr, c13, c0, 3
	mrc	p15, 0, r0, c13, c0, 2
#endif
	.endm
#endif

#endif
