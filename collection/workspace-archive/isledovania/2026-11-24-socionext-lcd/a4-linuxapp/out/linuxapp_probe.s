	.cpu cortex-a7
	.arch armv7-a
	.arch_extension virt
	.arch_extension idiv
	.arch_extension sec
	.arch_extension mp
	.fpu softvfp
	.eabi_attribute 20, 1
	.eabi_attribute 21, 1
	.eabi_attribute 23, 3
	.eabi_attribute 24, 1
	.eabi_attribute 25, 1
	.eabi_attribute 26, 1
	.eabi_attribute 30, 4
	.eabi_attribute 34, 1
	.eabi_attribute 18, 4
	.file	"linuxapp.c"
	.text
	.section	.text.tk_sus_tsk,"ax",%progbits
	.align	2
	.cpu cortex-a7
	.arch armv7-a
	.arch_extension virt
	.arch_extension idiv
	.arch_extension sec
	.arch_extension mp
	.fpu softvfp
	.syntax unified
	.arm
	.type	tk_sus_tsk, %function
tk_sus_tsk:
	@ Naked Function: prologue and epilogue provided by programmer.
	@ args = 0, pretend = 0, frame = 0
	@ frame_needed = 0, uses_anonymous_args = 0
	.syntax unified
@ 25 "Z:/proshivka/emulator/tools/nka/exclusive.h" 1
	push {r4}
 add r4, sp, #4
 push {lr}
 ldr ip, =0x80180100
 svc #6
 pop {lr}
 pop {r4}
 bx lr
 .ltorg
@ 0 "" 2
	.arm
	.syntax unified
	.size	tk_sus_tsk, .-tk_sus_tsk
	.section	.text.tk_rsm_tsk,"ax",%progbits
	.align	2
	.syntax unified
	.arm
	.type	tk_rsm_tsk, %function
tk_rsm_tsk:
	@ Naked Function: prologue and epilogue provided by programmer.
	@ args = 0, pretend = 0, frame = 0
	@ frame_needed = 0, uses_anonymous_args = 0
	.syntax unified
@ 31 "Z:/proshivka/emulator/tools/nka/exclusive.h" 1
	push {r4}
 add r4, sp, #4
 push {lr}
 ldr ip, =0x80190100
 svc #6
 pop {lr}
 pop {r4}
 bx lr
 .ltorg
@ 0 "" 2
	.arm
	.syntax unified
	.size	tk_rsm_tsk, .-tk_rsm_tsk
	.section	.text.z50_keys,"ax",%progbits
	.align	1
	.cpu cortex-a7
	.arch armv7-a
	.arch_extension virt
	.arch_extension idiv
	.arch_extension sec
	.arch_extension mp
	.fpu softvfp
	.syntax unified
	.thumb
	.thumb_func
	.type	z50_keys, %function
z50_keys:
	@ args = 0, pretend = 0, frame = 0
	@ frame_needed = 0, uses_anonymous_args = 0
	ldr	r2, .L9
	movs	r3, #0
	push	{r4, r5, r6, lr}
	movs	r5, #1
	ldr	r6, [r0, #80]
	mov	r0, r3
.L5:
	ldrb	r1, [r2]	@ zero_extendqisi2
	adds	r2, r2, #2
	ldr	r4, [r6, r1, lsl #2]
	ldrb	r1, [r2, #-1]	@ zero_extendqisi2
	lsrs	r4, r4, r1
	lsl	r1, r5, r3
	tst	r4, #1
	orr	r1, r1, r0
	add	r3, r3, #1
	it	ne
	movne	r0, r1
	cmp	r3, #16
	bne	.L5
	pop	{r4, r5, r6, pc}
.L10:
	.align	2
.L9:
	.word	Z50_KEYMAP
	.size	z50_keys, .-z50_keys
	.section	.text.z50_open_read,"ax",%progbits
	.align	1
	.syntax unified
	.thumb
	.thumb_func
	.type	z50_open_read, %function
z50_open_read:
	@ args = 0, pretend = 0, frame = 0
	@ frame_needed = 0, uses_anonymous_args = 0
	push	{r4, r5, r6, lr}
	mov	r4, r1
	ldr	r3, [r0, #20]
	mov	r5, r0
	mov	r6, r2
	mov	r0, r4
	movs	r1, #48
	blx	r3
	ldr	r3, [r5, #56]
	mov	r1, r6
	mov	r0, r4
	blx	r3
	ldr	r3, [r5, #60]
	movs	r2, #0
	mov	r1, r2
	mov	r0, r4
	blx	r3
	ldr	r3, .L12
	subs	r3, r0, r3
	rsbs	r0, r3, #0
	adcs	r0, r0, r3
	pop	{r4, r5, r6, pc}
.L13:
	.align	2
.L12:
	.word	70844544
	.size	z50_open_read, .-z50_open_read
	.section	.text.arm_mpidr,"ax",%progbits
	.align	2
	.cpu cortex-a7
	.arch armv7-a
	.arch_extension virt
	.arch_extension idiv
	.arch_extension sec
	.arch_extension mp
	.fpu softvfp
	.syntax unified
	.arm
	.type	arm_mpidr, %function
arm_mpidr:
	@ Naked Function: prologue and epilogue provided by programmer.
	@ args = 0, pretend = 0, frame = 0
	@ frame_needed = 0, uses_anonymous_args = 0
	.syntax unified
@ 114 "src/linuxapp.c" 1
	mrc p15, 0, r0, c0, c0, 5
 bx lr
@ 0 "" 2
	.arm
	.syntax unified
	.size	arm_mpidr, .-arm_mpidr
	.section	.text.arm_cbar,"ax",%progbits
	.align	2
	.syntax unified
	.arm
	.type	arm_cbar, %function
arm_cbar:
	@ Naked Function: prologue and epilogue provided by programmer.
	@ args = 0, pretend = 0, frame = 0
	@ frame_needed = 0, uses_anonymous_args = 0
	.syntax unified
@ 118 "src/linuxapp.c" 1
	mrc p15, 4, r0, c15, c0, 0
 bx lr
@ 0 "" 2
	.arm
	.syntax unified
	.size	arm_cbar, .-arm_cbar
	.section	.text.arm_clidr,"ax",%progbits
	.align	2
	.syntax unified
	.arm
	.type	arm_clidr, %function
arm_clidr:
	@ Naked Function: prologue and epilogue provided by programmer.
	@ args = 0, pretend = 0, frame = 0
	@ frame_needed = 0, uses_anonymous_args = 0
	.syntax unified
@ 122 "src/linuxapp.c" 1
	mrc p15, 1, r0, c0, c0, 1
 bx lr
@ 0 "" 2
	.arm
	.syntax unified
	.size	arm_clidr, .-arm_clidr
	.section	.text.arm_sctlr,"ax",%progbits
	.align	2
	.syntax unified
	.arm
	.type	arm_sctlr, %function
arm_sctlr:
	@ Naked Function: prologue and epilogue provided by programmer.
	@ args = 0, pretend = 0, frame = 0
	@ frame_needed = 0, uses_anonymous_args = 0
	.syntax unified
@ 126 "src/linuxapp.c" 1
	mrc p15, 0, r0, c1, c0, 0
 bx lr
@ 0 "" 2
	.arm
	.syntax unified
	.size	arm_sctlr, .-arm_sctlr
	.section	.text.arm_cntpct_lo,"ax",%progbits
	.align	2
	.syntax unified
	.arm
	.type	arm_cntpct_lo, %function
arm_cntpct_lo:
	@ Naked Function: prologue and epilogue provided by programmer.
	@ args = 0, pretend = 0, frame = 0
	@ frame_needed = 0, uses_anonymous_args = 0
	.syntax unified
@ 130 "src/linuxapp.c" 1
	isb
 mrrc p15, 0, r0, r1, c14
 bx lr
@ 0 "" 2
	.arm
	.syntax unified
	.size	arm_cntpct_lo, .-arm_cntpct_lo
	.section	.text.arm_irq_off,"ax",%progbits
	.align	2
	.syntax unified
	.arm
	.type	arm_irq_off, %function
arm_irq_off:
	@ Naked Function: prologue and epilogue provided by programmer.
	@ args = 0, pretend = 0, frame = 0
	@ frame_needed = 0, uses_anonymous_args = 0
	.syntax unified
@ 135 "src/linuxapp.c" 1
	cpsid if
 bx lr
@ 0 "" 2
	.arm
	.syntax unified
	.size	arm_irq_off, .-arm_irq_off
	.section	.text.arm_irq_on,"ax",%progbits
	.align	2
	.syntax unified
	.arm
	.type	arm_irq_on, %function
arm_irq_on:
	@ Naked Function: prologue and epilogue provided by programmer.
	@ args = 0, pretend = 0, frame = 0
	@ frame_needed = 0, uses_anonymous_args = 0
	.syntax unified
@ 139 "src/linuxapp.c" 1
	cpsie if
 bx lr
@ 0 "" 2
	.arm
	.syntax unified
	.size	arm_irq_on, .-arm_irq_on
	.section	.text.gic_base,"ax",%progbits
	.align	1
	.cpu cortex-a7
	.arch armv7-a
	.arch_extension virt
	.arch_extension idiv
	.arch_extension sec
	.arch_extension mp
	.fpu softvfp
	.syntax unified
	.thumb
	.thumb_func
	.type	gic_base, %function
gic_base:
	@ args = 0, pretend = 0, frame = 0
	@ frame_needed = 0, uses_anonymous_args = 0
	push	{r3, lr}
	blx	(arm_cbar)
	bfc	r0, #0, #16
	cmp	r0, #0
	it	eq
	moveq	r0, #70254592
	pop	{r3, pc}
	.size	gic_base, .-gic_base
	.section	.text.put_s,"ax",%progbits
	.align	1
	.syntax unified
	.thumb
	.thumb_func
	.type	put_s, %function
put_s:
	@ args = 0, pretend = 0, frame = 0
	@ frame_needed = 0, uses_anonymous_args = 0
	@ link register save eliminated.
	subs	r1, r1, #1
.L24:
	ldrb	r3, [r1, #1]!	@ zero_extendqisi2
	cbnz	r3, .L25
	strb	r3, [r0]
	bx	lr
.L25:
	strb	r3, [r0], #1
	b	.L24
	.size	put_s, .-put_s
	.section	.text.put_d,"ax",%progbits
	.align	1
	.syntax unified
	.thumb
	.thumb_func
	.type	put_d, %function
put_d:
	@ args = 0, pretend = 0, frame = 16
	@ frame_needed = 0, uses_anonymous_args = 0
	push	{r4, r5, r6, r7, lr}
	sub	sp, sp, #20
	add	r2, sp, #4
	movs	r3, #0
	mov	r6, r2
	movs	r7, #10
.L27:
	udiv	r5, r1, r7
	mls	r4, r7, r5, r1
	cmp	r1, #9
	add	r3, r3, #1
	add	r4, r4, #48
	mov	r1, r5
	strb	r4, [r6], #1
	bhi	.L27
	add	r2, r2, r3
	add	r3, r3, r0
.L28:
	ldrb	r1, [r2, #-1]!	@ zero_extendqisi2
	strb	r1, [r0], #1
	cmp	r0, r3
	bne	.L28
	movs	r3, #0
	strb	r3, [r0]
	add	sp, sp, #20
	@ sp needed
	pop	{r4, r5, r6, r7, pc}
	.size	put_d, .-put_d
	.section	.text.park_asm,"ax",%progbits
	.align	2
	.cpu cortex-a7
	.arch armv7-a
	.arch_extension virt
	.arch_extension idiv
	.arch_extension sec
	.arch_extension mp
	.fpu softvfp
	.syntax unified
	.arm
	.type	park_asm, %function
park_asm:
	@ Naked Function: prologue and epilogue provided by programmer.
	@ args = 0, pretend = 0, frame = 0
	@ frame_needed = 0, uses_anonymous_args = 0
	.syntax unified
@ 331 "src/linuxapp.c" 1
	 cpsid   aif
 mrc     p15, 1, r0, c0, c0, 1
 mov     r3, #0
1:
 mov     r2, r3, lsl #1
 add     r2, r2, r3
 mov     r1, r0, lsr r2
 and     r1, r1, #7
 cmp     r1, #2
 blt     4f
 mov     r2, r3, lsl #1
 mcr     p15, 2, r2, c0, c0, 0
 isb
 mrc     p15, 1, r1, c0, c0, 0
 and     r2, r1, #7
 add     r2, r2, #4
 mov     r6, #0x3ff
 and     r6, r6, r1, lsr #3
 clz     r5, r6
 mov     r4, #0x7fff
 and     r4, r4, r1, lsr #13
 mov     r8, r6
2:
 mov     r7, r4
3:
 orr     r9, r3, r8, lsl r5
 orr     r9, r9, r7, lsl r2
 mcr     p15, 0, r9, c7, c14, 2
 subs    r7, r7, #1
 bge     3b
 subs    r8, r8, #1
 bge     2b
4:
 add     r3, r3, #1
 cmp     r3, #7
 ble     1b
 dsb     sy
 mov     r0, #0
 mcr     p15, 0, r0, c8, c7, 0
 mcr     p15, 0, r0, c7, c5, 0
 mcr     p15, 0, r0, c7, c5, 6
 dsb     sy
 isb
 mrc     p15, 0, r0, c1, c0, 0
 bic     r0, r0, #5
 bic     r0, r0, #0x1000
 mcr     p15, 0, r0, c1, c0, 0
 isb
 ldr     r3, =0x04008fe0
 ldr     r4, =0x5041524b
 str     r4, [r3]
 ldr     pc, =0x04008c00
 .ltorg

@ 0 "" 2
	.arm
	.syntax unified
	.size	park_asm, .-park_asm
	.section	.text.handoff_asm,"ax",%progbits
	.align	2
	.syntax unified
	.arm
	.type	handoff_asm, %function
handoff_asm:
	@ Naked Function: prologue and epilogue provided by programmer.
	@ args = 0, pretend = 0, frame = 0
	@ frame_needed = 0, uses_anonymous_args = 0
	.syntax unified
@ 402 "src/linuxapp.c" 1
	 cpsid   aif
 ldr     r10, =0x04300000
 mov     r0, #0
 mov     r1, #0x2000
 str     r0, [r10, r1]
 mov     r1, #0x1000
 str     r0, [r10, r1]
 dsb     sy
 mrc     p15, 1, r0, c0, c0, 1
 mov     r3, #0
1:
 mov     r2, r3, lsl #1
 add     r2, r2, r3
 mov     r1, r0, lsr r2
 and     r1, r1, #7
 cmp     r1, #2
 blt     4f
 mov     r2, r3, lsl #1
 mcr     p15, 2, r2, c0, c0, 0
 isb
 mrc     p15, 1, r1, c0, c0, 0
 and     r2, r1, #7
 add     r2, r2, #4
 mov     r6, #0x3ff
 and     r6, r6, r1, lsr #3
 clz     r5, r6
 mov     r4, #0x7fff
 and     r4, r4, r1, lsr #13
 mov     r8, r6
2:
 mov     r7, r4
3:
 orr     r9, r3, r8, lsl r5
 orr     r9, r9, r7, lsl r2
 mcr     p15, 0, r9, c7, c14, 2
 subs    r7, r7, #1
 bge     3b
 subs    r8, r8, #1
 bge     2b
4:
 add     r3, r3, #1
 cmp     r3, #7
 ble     1b
 dsb     sy
 mov     r0, #0
 mcr     p15, 0, r0, c8, c7, 0
 mcr     p15, 0, r0, c7, c5, 0
 mcr     p15, 0, r0, c7, c5, 6
 dsb     sy
 isb
 mrc     p15, 0, r0, c1, c0, 0
 bic     r0, r0, #5
 bic     r0, r0, #0x1000
 mcr     p15, 0, r0, c1, c0, 0
 isb
 msr     cpsr_c, #0xd3
 mov     r0, #0
 mvn     r1, #0
 ldr     r2, =0xa8000000
 ldr     r3, =0xa2000000
 bx      r3
 .ltorg

@ 0 "" 2
	.arm
	.syntax unified
	.size	handoff_asm, .-handoff_asm
	.section	.text.log_line,"ax",%progbits
	.align	1
	.cpu cortex-a7
	.arch armv7-a
	.arch_extension virt
	.arch_extension idiv
	.arch_extension sec
	.arch_extension mp
	.fpu softvfp
	.syntax unified
	.thumb
	.thumb_func
	.type	log_line, %function
log_line:
	@ args = 0, pretend = 0, frame = 0
	@ frame_needed = 0, uses_anonymous_args = 0
	push	{r4, r5, r6, r7, lr}
	movw	r2, #6140
	ldr	r5, .L43
	ldr	r3, [r5]
	cmp	r3, r2
	bhi	.L33
	ldr	r1, .L43+4
	subs	r0, r0, #1
	mov	r2, r3
	movs	r4, #0
	movw	r7, #6141
.L35:
	ldrb	r6, [r0, #1]!	@ zero_extendqisi2
	cbnz	r6, .L36
	cmp	r4, r6
	it	ne
	movne	r3, r2
.L37:
	movs	r2, #13
	strb	r2, [r1, r3]
	adds	r2, r3, #2
	add	r1, r1, r3
	movs	r3, #10
	str	r2, [r5]
	strb	r3, [r1, #1]
.L33:
	pop	{r4, r5, r6, r7, pc}
.L38:
	strb	r6, [r1, r2]
	movs	r4, #1
	adds	r2, r2, #1
	b	.L35
.L36:
	cmp	r2, r7
	bne	.L38
	cmp	r4, #0
	it	ne
	movne	r3, r2
	b	.L37
.L44:
	.align	2
.L43:
	.word	log_used
	.word	log_text
	.size	log_line, .-log_line
	.section	.text.park_isr,"ax",%progbits
	.align	1
	.syntax unified
	.thumb
	.thumb_func
	.type	park_isr, %function
park_isr:
	@ args = 0, pretend = 0, frame = 0
	@ frame_needed = 0, uses_anonymous_args = 0
	ldr	r3, .L47
	push	{r4, lr}
	ldr	r4, [r3]
	cbnz	r4, .L45
	bl	gic_base
	add	r0, r0, #8192
	str	r4, [r0]
	pop	{r4, lr}
	b	park_asm
.L45:
	pop	{r4, pc}
.L48:
	.align	2
.L47:
	.word	lz_abort
	.size	park_isr, .-park_isr
	.section	.text.put_x.constprop.0,"ax",%progbits
	.align	1
	.syntax unified
	.thumb
	.thumb_func
	.type	put_x.constprop.0, %function
put_x.constprop.0:
	@ args = 0, pretend = 0, frame = 0
	@ frame_needed = 0, uses_anonymous_args = 0
	push	{r4, r5, lr}
	movs	r3, #28
	ldr	r5, .L52
	mov	r4, r0
.L50:
	lsr	r2, r1, r3
	subs	r3, r3, #4
	and	r2, r2, #15
	ldrb	r2, [r5, r2]	@ zero_extendqisi2
	strb	r2, [r4], #1
	adds	r2, r3, #4
	bne	.L50
	movs	r3, #0
	strb	r3, [r0, #8]!
	pop	{r4, r5, pc}
.L53:
	.align	2
.L52:
	.word	HEX.0
	.size	put_x.constprop.0, .-put_x.constprop.0
	.section	.rodata.log_hex.str1.1,"aMS",%progbits,1
.LC0:
	.ascii	" \000"
	.section	.text.log_hex,"ax",%progbits
	.align	1
	.syntax unified
	.thumb
	.thumb_func
	.type	log_hex, %function
log_hex:
	@ args = 0, pretend = 0, frame = 96
	@ frame_needed = 0, uses_anonymous_args = 0
	push	{r4, r5, lr}
	sub	sp, sp, #100
	mov	r5, r1
	mov	r1, r0
	mov	r0, sp
	mov	r4, r2
	bl	put_s
	ldr	r1, .L55
	bl	put_s
	mov	r1, r5
	bl	put_x.constprop.0
	ldr	r1, .L55
	bl	put_s
	mov	r1, r4
	bl	put_x.constprop.0
	mov	r0, sp
	bl	log_line
	add	sp, sp, #100
	@ sp needed
	pop	{r4, r5, pc}
.L56:
	.align	2
.L55:
	.word	.LC0
	.size	log_hex, .-log_hex
	.section	.text.crc32_mem.constprop.0,"ax",%progbits
	.align	1
	.syntax unified
	.thumb
	.thumb_func
	.type	crc32_mem.constprop.0, %function
crc32_mem.constprop.0:
	@ args = 0, pretend = 0, frame = 0
	@ frame_needed = 0, uses_anonymous_args = 0
	push	{r4, r5, lr}
	movs	r2, #0
	add	r1, r1, r0
	ldr	r5, .L60
.L58:
	cmp	r0, r1
	bne	.L59
	mvns	r0, r2
	pop	{r4, r5, pc}
.L59:
	bic	r3, r0, #3
	and	r4, r0, #3
	adds	r0, r0, #1
	ldr	r3, [r3]
	lsls	r4, r4, #3
	lsrs	r3, r3, r4
	eors	r3, r3, r2
	uxtb	r3, r3
	ldr	r3, [r5, r3, lsl #2]
	eor	r2, r3, r2, lsr #8
	b	.L58
.L61:
	.align	2
.L60:
	.word	crc_table
	.size	crc32_mem.constprop.0, .-crc32_mem.constprop.0
	.section	.text.text_line.constprop.0,"ax",%progbits
	.align	1
	.syntax unified
	.thumb
	.thumb_func
	.type	text_line.constprop.0, %function
text_line.constprop.0:
	@ args = 4, pretend = 0, frame = 8
	@ frame_needed = 0, uses_anonymous_args = 0
	push	{r0, r1, r2, r4, r5, r6, r7, r8, r9, r10, fp, lr}
	mov	r9, r3
	lsls	r1, r1, #5
	ldrh	r10, [r0, #8]
	add	r3, r1, #32
	str	r3, [sp, #4]
	movs	r3, #0
.L72:
	ldrb	r5, [r2]	@ zero_extendqisi2
	cmp	r5, #0
	beq	.L73
	sub	r6, r5, #97
	mov	r4, r5
	cmp	r6, #25
	bhi	.L64
	sub	r4, r5, #32
.L63:
	subs	r4, r4, #32
.L65:
	add	ip, r3, #24
	cmp	r10, ip
	bcc	.L66
	ldrh	r5, [r0, #10]
	ldr	r6, [sp, #4]
	cmp	r6, r5
	bhi	.L66
	ldrh	lr, [r0, #12]
	movs	r7, #0
	ldr	r5, [r0]
	rsb	r4, r4, r4, lsl #3
	mla	r5, lr, r1, r5
	add	r5, r5, r3, lsl #1
.L70:
	cmp	r7, #27
	add	fp, r5, #4
	itett	ls
	addls	r3, r4, r7, lsr #2
	movhi	r8, #0
	ldrls	r6, .L84
	ldrbls	r8, [r6, r3]	@ zero_extendqisi2
	movs	r6, #0
.L69:
	movs	r3, #16
	lsrs	r3, r3, r6
	tst	r3, r8
	ldr	r3, [sp, #48]
	it	ne
	movne	r3, r9
	str	r3, [fp, r6, lsl #3]
	str	r3, [r5, r6, lsl #3]
	adds	r6, r6, #1
	cmp	r6, #6
	bne	.L69
	add	r5, r5, lr
	adds	r7, r7, #1
	cmp	r7, #32
	bne	.L70
.L66:
	ldrb	r3, [r2]	@ zero_extendqisi2
	cbz	r3, .L71
	adds	r2, r2, #1
.L71:
	cmp	ip, #720
	bne	.L78
	add	sp, sp, #12
	@ sp needed
	pop	{r4, r5, r6, r7, r8, r9, r10, fp, pc}
.L78:
	mov	r3, ip
	b	.L72
.L64:
	cmp	r5, #126
	beq	.L74
	subs	r5, r5, #32
	cmp	r5, #63
	bls	.L63
	movs	r4, #31
	b	.L65
.L73:
	movs	r4, #32
	b	.L63
.L74:
	movs	r4, #94
	b	.L63
.L85:
	.align	2
.L84:
	.word	TEXT_FONT
	.size	text_line.constprop.0, .-text_line.constprop.0
	.section	.rodata.log_save.isra.0.str1.1,"aMS",%progbits,1
.LC1:
	.ascii	"A:\\LNXAPP.TXT\000"
	.section	.text.log_save.isra.0,"ax",%progbits
	.align	1
	.syntax unified
	.thumb
	.thumb_func
	.type	log_save.isra.0, %function
log_save.isra.0:
	@ args = 0, pretend = 0, frame = 56
	@ frame_needed = 0, uses_anonymous_args = 0
	ldr	r3, .L88
	movs	r1, #48
	push	{r4, r5, r6, lr}
	sub	sp, sp, #56
	ldr	r4, [r3]
	movs	r6, #0
	ldr	r3, .L88+4
	add	r0, sp, #8
	str	r6, [sp, #4]
	ldr	r5, [r3]
	ldr	r3, [r4, #20]
	blx	r3
	ldr	r3, [r4, #56]
	add	r0, sp, #8
	ldr	r1, .L88+8
	blx	r3
	ldr	r3, [r4, #60]
	mov	r2, r6
	movw	r1, #769
	add	r0, sp, #8
	blx	r3
	ldr	r3, .L88+12
	cmp	r0, r3
	bne	.L86
	ldr	r3, [r4, #28]
	mov	r1, r5
	ldr	r0, .L88+16
	blx	r3
	ldr	r6, [r4, #68]
	add	r3, sp, #4
	ldr	r1, .L88+16
	mov	r2, r5
	ldr	r0, [sp, #16]
	blx	r6
	ldr	r3, [r4, #72]
	add	r0, sp, #8
	blx	r3
.L86:
	add	sp, sp, #56
	@ sp needed
	pop	{r4, r5, r6, pc}
.L89:
	.align	2
.L88:
	.word	services
	.word	log_used
	.word	.LC1
	.word	70844544
	.word	log_text
	.size	log_save.isra.0, .-log_save.isra.0
	.section	.text.z50_osd.isra.0,"ax",%progbits
	.align	1
	.syntax unified
	.thumb
	.thumb_func
	.type	z50_osd.isra.0, %function
z50_osd.isra.0:
	@ args = 0, pretend = 0, frame = 0
	@ frame_needed = 0, uses_anonymous_args = 0
	add	r2, r0, #8192
	mov	r3, r1
	push	{r4, r5, r6, r7, r8, lr}
	ldr	r5, [r2, #516]
	ldr	r6, [r2, #1088]
	ldr	r1, [r2, #1216]
	uxth	ip, r5
	ldr	lr, [r2, #1280]
	ldr	r7, [r2, #1344]
	ldr	r0, [r2, #272]
	uxth	r4, lr
	str	r5, [r3, #8]
	uxth	r7, r7
	strh	r4, [r3, #12]	@ movhi
	ands	r0, r0, #1
	lsr	r8, r5, #16
	strh	r7, [r3, #14]	@ movhi
	strd	r6, r1, [r3]
	beq	.L90
	ldr	r3, [r2, #512]
	uxtb	r3, r3
	cmp	r3, #6
	bne	.L102
	sub	r3, ip, #64
	cmp	r3, #960
	bhi	.L102
	sub	r8, r8, #64
	cmp	r8, #704
	bhi	.L102
	cmp	r4, ip, lsl #1
	bcc	.L102
	cmp	r4, #4096
	bhi	.L102
	and	r0, ip, #1
	and	r4, r4, #3
	orrs	r0, r0, r4
	bne	.L102
	cmp	ip, r7
	bhi	.L90
	cmp	r7, #2048
	bhi	.L90
	cmp	r6, #1073741824
	bcc	.L102
	cmp	r1, #1073741824
	bcc	.L102
	orrs	r6, r6, r1
	tst	r6, #3
	ite	eq
	moveq	r0, #1
	movne	r0, #0
.L90:
	pop	{r4, r5, r6, r7, r8, pc}
.L102:
	movs	r0, #0
	b	.L90
	.size	z50_osd.isra.0, .-z50_osd.isra.0
	.section	.rodata.screen.str1.1,"aMS",%progbits,1
.LC2:
	.ascii	"\000"
.LC3:
	.ascii	" LINUXAPP  Z50\000"
	.section	.text.screen,"ax",%progbits
	.align	1
	.syntax unified
	.thumb
	.thumb_func
	.type	screen, %function
screen:
	@ args = 0, pretend = 0, frame = 24
	@ frame_needed = 0, uses_anonymous_args = 0
	push	{r4, r5, r6, r7, r8, r9, r10, fp, lr}
	sub	sp, sp, #36
	ldr	r7, .L118
	mov	r10, r0
	mov	r8, r1
	add	r1, sp, #16
	ldr	r3, [r7]
	mov	r9, r2
	ldr	r0, [r3, #84]
	bl	z50_osd.isra.0
	cmp	r0, #0
	beq	.L103
	ldr	fp, .L118+4
	movs	r1, #0
	ldr	r4, .L118+8
.L105:
	ldr	r5, [fp]
	add	r0, sp, #16
	ldr	r6, [r4]
	ldr	r2, .L118+12
	mov	r3, r5
	str	r6, [sp]
	str	r1, [sp, #12]
	bl	text_line.constprop.0
	ldr	r1, [sp, #12]
	adds	r1, r1, #1
	cmp	r1, #15
	bne	.L105
	ldr	r2, .L118+16
	mov	r3, r6
	str	r5, [sp]
	movs	r1, #0
	movs	r4, #0
	bl	text_line.constprop.0
.L106:
	ldr	r2, [r10, r4, lsl #2]
	adds	r1, r4, #2
	cmp	r4, #0
	ite	ne
	movne	r3, r5
	moveq	r3, r9
	add	r0, sp, #16
	str	r6, [sp]
	adds	r4, r4, #1
	bl	text_line.constprop.0
	cmp	r8, r4
	bne	.L106
	movs	r3, #0
	movs	r0, #255
	b	.L107
.L111:
	ldrh	r1, [sp, #30]
	ldr	r2, [sp, #20]
	mla	r2, r3, r1, r2
	movs	r1, #0
.L109:
	ldrh	r4, [sp, #24]
	cmp	r4, r1
	bhi	.L110
	adds	r3, r3, #1
.L107:
	ldrh	r2, [sp, #26]
	cmp	r2, r3
	bhi	.L111
	ldr	r4, [r7]
	ldrh	r1, [sp, #28]
	ldr	r3, [r4, #28]
	muls	r1, r2, r1
	ldr	r0, [sp, #16]
	blx	r3
	ldrh	r2, [sp, #30]
	ldrh	r1, [sp, #26]
	ldr	r3, [r4, #28]
	muls	r1, r2, r1
	ldr	r0, [sp, #20]
	blx	r3
.L103:
	add	sp, sp, #36
	@ sp needed
	pop	{r4, r5, r6, r7, r8, r9, r10, fp, pc}
.L110:
	strb	r0, [r2], #1
	adds	r1, r1, #1
	b	.L109
.L119:
	.align	2
.L118:
	.word	services
	.word	ink
	.word	paper
	.word	.LC2
	.word	.LC3
	.size	screen, .-screen
	.section	.text.wait_key,"ax",%progbits
	.align	1
	.syntax unified
	.thumb
	.thumb_func
	.type	wait_key, %function
wait_key:
	@ args = 0, pretend = 0, frame = 8
	@ frame_needed = 0, uses_anonymous_args = 0
	push	{r0, r1, r2, r4, r5, r6, r7, lr}
	mov	r6, r0
	ldr	r4, .L130
	movs	r5, #90
.L121:
	ldr	r0, [r4]
	bl	z50_keys
	tst	r0, #48
	beq	.L124
	ldr	r3, [r4]
	movs	r0, #33
	ldr	r3, [r3, #44]
	blx	r3
	subs	r5, r5, #1
	bne	.L121
.L124:
	ldr	r5, .L130+4
	movs	r3, #0
	mov	r0, sp
	strd	r3, r3, [sp]
	blx	r5
	ldr	r7, [sp, #4]
.L122:
	ldr	r3, [r4]
	ldr	r3, [r3, #100]
	ldr	r3, [r3]
	cbz	r3, .L126
.L128:
	movs	r0, #0
.L120:
	add	sp, sp, #12
	@ sp needed
	pop	{r4, r5, r6, r7, pc}
.L126:
	strd	r3, r3, [sp]
	mov	r0, sp
	blx	r5
	ldr	r3, [sp, #4]
	subs	r3, r3, r7
	cmp	r3, r6
	bcs	.L128
	ldr	r0, [r4]
	bl	z50_keys
	ands	r0, r0, #48
	bne	.L120
	ldr	r3, [r4]
	movs	r0, #33
	ldr	r3, [r3, #44]
	blx	r3
	b	.L122
.L131:
	.align	2
.L130:
	.word	services
	.word	268657012
	.size	wait_key, .-wait_key
	.section	.rodata.linuxapp_main.str1.1,"aMS",%progbits,1
.LC4:
	.ascii	"  OK\000"
.LC5:
	.ascii	"  NO REFERENCE\000"
.LC6:
	.ascii	"  LOG A:\\LNXAPP.TXT\000"
.LC7:
	.ascii	"EXIT\000"
.LC8:
	.ascii	"LINUXAPP 1\000"
.LC9:
	.ascii	"MPIDR SCTLR\000"
.LC10:
	.ascii	"CLIDR CBAR\000"
.LC11:
	.ascii	"GICD_CTLR ISEN0\000"
.LC12:
	.ascii	"INTTBL15 INTTBL10\000"
.LC13:
	.ascii	"A:\\LNXCRC.TXT\000"
.LC14:
	.ascii	"VERIFY\000"
.LC15:
	.ascii	"  \000"
.LC16:
	.ascii	"OK = BOOT LINUX. THE CAMERA IS LINUX UNTIL POWER OF"
	.ascii	"F\000"
.LC17:
	.ascii	"MENU = EXIT. THE CAMERA IS NOT CHANGED\000"
.LC18:
	.ascii	"PLUG USB TO THE PC AFTER ONE MINUTE\000"
.LC19:
	.ascii	"PULL THE BATTERY IF NOTHING HAPPENS IN 3 MIN\000"
.LC20:
	.ascii	"HANDOFF: CORE 1 PARK, THEN LINUX\000"
.LC21:
	.ascii	"CODE \000"
.LC22:
	.ascii	"MENU = EXIT\000"
	.section	.text.linuxapp_main,"ax",%progbits
	.align	1
	.global	linuxapp_main
	.syntax unified
	.thumb
	.thumb_func
	.type	linuxapp_main, %function
linuxapp_main:
	@ args = 0, pretend = 0, frame = 472
	@ frame_needed = 0, uses_anonymous_args = 0
	push	{r4, r5, r6, r7, r8, r9, r10, fp, lr}
	mov	r5, r0
	ldr	r8, .L305
	sub	sp, sp, #476
	ldr	r3, [r0]
	str	r0, [r8]
	cmp	r3, #0
	beq	.L227
	ldr	r3, [r0, #44]
	mov	r0, #300
	blx	r3
	ldr	r1, .L305+4
	ldr	r0, [r5, #84]
	bl	z50_osd.isra.0
	cmp	r0, #0
	beq	.L228
	ldr	r3, .L305+8
	mov	r9, #0
	ldr	r2, .L305+12
	ldr	r1, .L305+16
	str	r2, [r3]
	sub	r2, r2, #65273856
	ldr	r3, .L305+20
	sub	r2, r2, #181248
	subs	r2, r2, #196
	str	r2, [r3]
	ldr	r3, .L305+24
	ldr	r2, .L305+28
	str	r2, [r3]
.L134:
	mov	r3, r9
	movs	r4, #8
.L135:
	ldr	r2, .L305+32
	subs	r4, r4, #1
	sbfx	r0, r3, #0, #1
	and	r2, r0, r2
	eor	r3, r2, r3, lsr #1
	bne	.L135
	str	r3, [r1], #4
	add	r9, r9, #1
	cmp	r9, #256
	bne	.L134
	bl	gic_base
	mov	r6, r0
	ldr	r0, .L305+36
	bl	log_line
	blx	(arm_mpidr)
	mov	r7, r0
	blx	(arm_sctlr)
	mov	r2, r0
	mov	r1, r7
	ldr	r0, .L305+40
	bl	log_hex
	blx	(arm_clidr)
	mov	r7, r0
	blx	(arm_cbar)
	mov	r2, r0
	mov	r1, r7
	ldr	r0, .L305+44
	bl	log_hex
	ldr	r0, .L305+48
	add	r3, r6, #4096
	add	r6, r6, #4352
	ldr	r1, [r3]
	ldr	r2, [r6]
	bl	log_hex
	ldr	r3, .L305+52
	ldr	r0, .L305+56
	ldr	r1, [r3, #3812]
	ldr	r2, [r3, #3792]
	bl	log_hex
	bl	log_save.isra.0
	ldr	r3, [r5, #8]
	mov	r1, r4
	mov	r0, #16384
	blx	r3
	mov	r6, r0
	cmp	r0, #0
	beq	.L229
	ldr	r7, .L305+60
	add	r1, sp, #184
	ldr	r0, [r8]
	ldr	r2, .L305+64
	str	r4, [sp, #52]
	strd	r4, r4, [r7]
	strd	r4, r4, [r7, #8]
	strd	r4, r4, [r7, #16]
	bl	z50_open_read
	cbz	r0, .L137
	ldr	r3, [r8]
	mov	r1, r9
	mov	r0, r6
	ldr	r3, [r3, #24]
	blx	r3
	add	r3, sp, #52
	mov	r2, r9
	ldr	r9, .L305+68
	mov	r1, r6
	add	r0, sp, #184
	blx	r9
	ldr	r3, .L305+72
	cmp	r0, r3
	bne	.L139
	ldr	lr, [sp, #52]
	cmp	lr, #0
	beq	.L139
	mov	r0, r4
	mov	r2, r4
	add	r9, sp, #88
.L152:
	ldrb	r3, [r6, r2]	@ zero_extendqisi2
	cmp	r3, #48
	bne	.L232
	adds	r3, r2, #1
	cmp	lr, r3
	bls	.L232
	ldrb	r3, [r6, r3]	@ zero_extendqisi2
	orr	r3, r3, #32
	cmp	r3, #120
	bne	.L232
	adds	r2, r2, #2
	cmp	lr, r2
	bhi	.L152
.L143:
	cmp	r0, #6
	beq	.L151
.L139:
	ldr	r3, [r8]
	add	r0, sp, #184
	ldr	r3, [r3, #72]
	blx	r3
.L137:
	ldr	r3, .L305+76
	ldr	fp, .L305+80
	str	r3, [sp, #20]
	ldr	r3, .L305+84
	str	r3, [sp, #44]
	ldr	r3, .L305+80
	str	r3, [sp, #16]
	ldr	r3, .L305+88
	str	r3, [sp, #32]
	ldr	r3, .L305+92
	str	r3, [sp, #36]
	ldr	r3, .L305+84
	str	r3, [sp, #28]
	ldr	r3, .L305+76
	str	r3, [sp, #24]
	movs	r3, #0
	str	r3, [sp, #8]
.L173:
	ldr	r3, .L305+96
	ldr	r2, [sp, #8]
	ldr	r9, [r3, r2, lsl #3]
	ldr	r3, [sp, #24]
	ldr	r3, [r3]
	str	r3, [sp, #4]
	cmp	r9, #0
	bne	.L153
.L157:
	ldr	r3, [sp, #36]
	movs	r7, #0
	ldr	r8, .L305
	add	r1, sp, #184
	ldr	r3, [r3]
	ldr	r0, [r8]
	str	r3, [sp, #40]
	ldr	r3, [sp, #32]
	strd	r7, r7, [fp]
	ldr	r2, [r3]
	bl	z50_open_read
	cmp	r0, #0
	beq	.L233
	str	r7, [sp, #12]
	mov	r9, r7
	mov	r7, #-1
.L155:
	ldr	r2, [sp, #40]
	mov	r10, #0
	str	r10, [sp, #88]
	cmp	r2, r9
	bhi	.L158
	ldr	r3, [r8]
.L303:
	ldr	r3, [r3, #72]
	add	r0, sp, #184
	mvn	r7, #4
	blx	r3
	b	.L154
.L149:
	ldrb	r10, [r6, r2]	@ zero_extendqisi2
	sub	ip, r10, #48
	cmp	ip, #9
	bls	.L144
	orr	ip, r10, #32
	sub	r10, ip, #97
	cmp	r10, #5
	bls	.L145
	add	ip, sp, #88
	str	r3, [ip, r0, lsl #2]
	cmp	r1, #0
	beq	.L152
.L146:
	cmp	lr, r2
	add	r0, r0, #1
	bls	.L143
	cmp	r0, #6
	bne	.L152
.L151:
	ldr	r2, [sp, #88]
	ldr	r3, [sp, #108]
	str	r2, [r7]
	ldr	r2, [sp, #92]
	str	r3, [r7, #20]
	str	r2, [r7, #4]
	ldr	r2, [sp, #96]
	str	r2, [r7, #8]
	ldr	r2, [sp, #100]
	str	r2, [r7, #12]
	ldr	r2, [sp, #104]
	str	r2, [r7, #16]
	b	.L139
.L145:
	sub	ip, ip, #87
.L144:
	cmp	r1, #8
	beq	.L147
	add	r3, ip, r3, lsl #4
	adds	r1, r1, #1
	adds	r2, r2, #1
.L148:
	cmp	lr, r2
	bhi	.L149
	str	r3, [r9, r0, lsl #2]
	cmp	r1, #0
	bne	.L146
	b	.L139
.L232:
	movs	r3, #0
	mov	r1, r3
	b	.L148
.L147:
	str	r3, [r9, r0, lsl #2]
	b	.L146
.L153:
	ldr	r8, .L305
	mov	r1, r9
	ldr	r0, [sp, #4]
	ldr	r3, [r8]
	ldr	r3, [r3, #32]
	blx	r3
	ldr	r0, [sp, #4]
	mov	r1, r9
	bl	crc32_mem.constprop.0
	ldr	r3, [r8]
	mov	r7, r0
	mov	r0, #300
	ldr	r3, [r3, #44]
	blx	r3
	ldr	r3, [r8]
	mov	r1, r9
	ldr	r0, [sp, #4]
	ldr	r3, [r3, #32]
	blx	r3
	ldr	r0, [sp, #4]
	mov	r1, r9
	bl	crc32_mem.constprop.0
	cmp	r7, r0
	beq	.L157
	mvn	r7, #7
	b	.L156
.L306:
	.align	2
.L305:
	.word	services
	.word	saved+4
	.word	ink
	.word	-2139039014
	.word	crc_table
	.word	paper
	.word	mark
	.word	-1625570879
	.word	-306674912
	.word	.LC8
	.word	.LC9
	.word	.LC10
	.word	.LC11
	.word	-1030275072
	.word	.LC12
	.word	reference
	.word	.LC13
	.word	271464377
	.word	70844544
	.word	LZ_DST
	.word	loaded
	.word	LZ_NAMES
	.word	LZ_PATHS
	.word	LZ_LIMIT
	.word	reference+4
.L158:
	ldr	r2, [r8]
	mov	r1, #16384
	mov	r0, r6
	ldr	r2, [r2, #24]
	blx	r2
	ldr	ip, .L307
	add	r3, sp, #88
	mov	r2, #16384
	mov	r1, r6
	add	r0, sp, #184
	blx	ip
	ldr	r3, .L307+4
	cmp	r0, r3
	beq	.L160
	ldr	r3, [r8]
	add	r0, sp, #184
	mvn	r7, #3
	ldr	r3, [r3, #72]
	blx	r3
.L154:
	ldr	r3, [sp, #28]
	ldrd	r2, r1, [fp]
	ldr	r0, [r3]
	bl	log_hex
	bl	log_save.isra.0
	ldr	r3, [sp, #8]
	adds	r3, r3, #1
	str	r3, [sp, #8]
	cmp	r3, #3
	beq	.L156
	ldr	r3, [sp, #32]
	add	fp, fp, #8
	adds	r3, r3, #4
	str	r3, [sp, #32]
	ldr	r3, [sp, #36]
	adds	r3, r3, #4
	str	r3, [sp, #36]
	ldr	r3, [sp, #28]
	adds	r3, r3, #4
	str	r3, [sp, #28]
	ldr	r3, [sp, #24]
	adds	r3, r3, #4
	str	r3, [sp, #24]
	cmp	r7, #0
	beq	.L173
.L156:
	ldr	r3, [r5, #12]
	mov	r0, r6
	blx	r3
	cbnz	r7, .L174
	mov	r3, #-1577058304
	ldr	r2, [r3, #36]
	ldr	r3, .L307+8
	cmp	r2, r3
	bne	.L238
	ldr	r2, .L307+12
	mov	r3, #-1476395008
	ldr	r1, [r3]
	cmp	r1, r2
	bne	.L238
	ldr	r2, .L307+16
	ldr	r3, [r3, #4]
	ldr	r2, [r2, #12]
	rev	r3, r3
	cmp	r2, r3
	bne	.L238
	ldr	r3, .L307+20
	movw	r2, #35615
	ldr	r3, [r3]
	uxth	r3, r3
	cmp	r3, r2
	it	ne
	mvnne	r7, #5
.L174:
	ldr	r8, .L307+24
	movs	r6, #0
	ldr	r2, .L307+16
	mov	r3, r8
.L175:
	cmp	r7, #0
	beq	.L179
	movs	r5, #0
.L180:
	ldr	r1, .L307+28
	add	r8, sp, #88
	mov	r0, r8
	mov	fp, #48
	add	r10, sp, #184
	bl	put_s
	rsbs	r1, r7, #0
	bl	put_d
	ldr	r3, .L307+32
	ldr	r1, .L307+36
	cmn	r7, #100
	it	ne
	movne	r1, r3
	bl	put_s
	cmn	r7, #100
	ittet	ne
	addne	r2, r7, #14
	ldrne	r3, .L307+40
	ldreq	r3, .L307+44
	ldrne	r3, [r3, r2, lsl #2]
	strd	r3, r8, [sp, #52]
	add	r8, sp, #56
.L215:
	ldr	r3, [sp, #44]
	mla	r9, fp, r4, r10
	ldr	r1, [r3], #4
	adds	r4, r4, #1
	mov	r0, r9
	str	r3, [sp, #44]
	bl	put_s
	ldr	r3, [sp, #16]
	ldr	r1, [r3, #4]
	bl	put_d
	ldr	r1, .L307+48
	bl	put_s
	ldr	r3, [sp, #16]
	ldr	r1, [r3], #8
	str	r3, [sp, #16]
	bl	put_x.constprop.0
	str	r9, [r8, #4]!
	cmp	r4, #3
	bne	.L215
	ldr	r3, .L307+52
	cmn	r7, #100
	ite	ne
	movne	r1, #6
	moveq	r1, #2
	str	r3, [sp, #72]
	add	r0, sp, #52
	ldr	r3, .L307+56
	ldr	r2, [r3]
	bl	screen
	movw	r3, #15000
	movw	r0, #1500
	cmn	r7, #100
	it	ne
	movne	r0, r3
	bl	wait_key
	b	.L212
.L160:
	ldr	r2, [sp, #88]
	cmp	r2, #16384
	bhi	.L162
	ldr	r1, [sp, #40]
	add	r2, r2, r9
	cmp	r1, r2
	bcs	.L163
.L162:
	ldr	r3, .L307+60
	ldr	r3, [r3]
	b	.L303
.L165:
	ldrb	ip, [r0], #1	@ zero_extendqisi2
	lsl	ip, ip, r2
	adds	r2, r2, #8
	orr	r1, r1, ip
	cmp	r2, #32
	beq	.L164
.L167:
	cmp	r0, lr
	bne	.L165
.L164:
	ldr	r2, [sp, #4]
	str	r1, [r10, r2]
	add	r10, r10, #4
.L163:
	ldr	r2, [sp, #88]
	cmp	r10, r2
	add	lr, r6, r2
	bcs	.L166
	add	r0, r6, r10
	movs	r2, #0
	mov	r1, r2
	b	.L167
.L166:
	mvns	r1, r7
	mov	r0, r6
	ldr	r7, .L307+64
.L168:
	cmp	r0, lr
	bne	.L169
	ldr	r3, [r8]
	ldr	r3, [r3, #100]
	ldr	r10, [r3]
	cmp	r10, #0
	beq	.L170
	ldr	r3, [r8]
	add	r0, sp, #184
	mvn	r7, #13
	ldr	r3, [r3, #72]
	blx	r3
	b	.L154
.L169:
	ldrb	r3, [r0], #1	@ zero_extendqisi2
	eors	r3, r3, r1
	uxtb	r3, r3
	ldr	r3, [r7, r3, lsl #2]
	eor	r1, r3, r1, lsr #8
	b	.L168
.L170:
	mvns	r7, r1
	cmp	r2, #16384
	add	r9, r9, r2
	bne	.L171
	ldr	r3, [sp, #4]
	add	r3, r3, #16384
	str	r3, [sp, #4]
	ldr	r3, [sp, #12]
	adds	r3, r3, #1
	lsls	r1, r3, #28
	str	r3, [sp, #12]
	bne	.L155
	ldr	r3, [r8]
	movs	r0, #1
	ldr	r3, [r3, #44]
	blx	r3
	b	.L155
.L171:
	ldr	r3, [r8]
	add	r0, sp, #184
	ldr	r3, [r3, #72]
	blx	r3
	strd	r7, r9, [fp]
	mov	r7, r10
	b	.L154
.L233:
	mvn	r7, #2
	b	.L154
.L238:
	mvn	r7, #5
	b	.L174
.L308:
	.align	2
.L307:
	.word	271464377
	.word	70844544
	.word	24061976
	.word	-302117632
	.word	loaded
	.word	-1475346432
	.word	reference
	.word	.LC21
	.word	.LC6
	.word	.LC2
	.word	CSWTCH.135
	.word	.LC7
	.word	.LC15
	.word	.LC22
	.word	mark
	.word	services
	.word	crc_table
.L179:
	ldr	r0, [r3]
	cbnz	r0, .L176
	ldr	r1, [r3, #4]
	cbz	r1, .L177
.L176:
	ldr	r1, [r2]
	cmp	r0, r1
	bne	.L240
	ldr	r0, [r3, #4]
	ldr	r1, [r2, #4]
	cmp	r0, r1
	it	ne
	mvnne	r7, #6
.L177:
	adds	r6, r6, #1
	adds	r3, r3, #8
	cmp	r6, #3
	add	r2, r2, #8
	bne	.L175
	cmp	r7, #0
	bne	.L242
	ldr	r6, .L309
	ldr	r9, .L309+4
.L181:
	ldr	r1, [r9, r7, lsl #3]
	adds	r7, r7, #1
	ldr	r3, [r5, #24]
	ldr	r0, [r6], #4
	blx	r3
	cmp	r7, #3
	bne	.L181
	ldr	r3, [r5, #44]
	mov	r0, #300
	ldr	r7, .L309+8
	mov	r9, #0
	blx	r3
.L184:
	ldr	r3, [sp, #20]
	add	r9, r9, #1
	ldr	r1, [r7, #4]
	ldr	r6, [r3]
	ldr	r3, [r5, #32]
	mov	r0, r6
	blx	r3
	ldr	r1, [r7, #4]
	mov	r0, r6
	bl	crc32_mem.constprop.0
	ldr	r3, [r7]
	cmp	r0, r3
	ite	ne
	mvnne	r6, #7
	moveq	r6, #0
	cmp	r9, #3
	beq	.L183
	ldr	r3, [sp, #20]
	adds	r7, r7, #8
	adds	r3, r3, #4
	str	r3, [sp, #20]
	cmp	r6, #0
	beq	.L184
	mvn	r6, #7
.L183:
	ldr	r0, .L309+12
	movs	r2, #0
	mov	r1, r6
	bl	log_hex
	bl	log_save.isra.0
	cmp	r6, #0
	bne	.L244
	ldr	r7, .L309+16
	mov	r9, r6
	ldr	r10, .L309+20
	ldr	fp, .L309+24
.L197:
	ldr	r3, [r10, #3992]
	add	r2, r3, #1073741824
	cmp	r2, #268435456
	bcs	.L304
	lsls	r2, r3, #30
	beq	.L186
.L304:
	str	r9, [r7]
	b	.L187
.L240:
	mvn	r7, #6
	b	.L177
.L186:
	ldr	lr, [fp, r6, lsl #2]
	add	ip, r3, #55296
.L194:
	movs	r2, #0
.L188:
	adds	r1, r2, r3
	ldrb	r0, [lr, r2]	@ zero_extendqisi2
	ldrb	r1, [r1, #204]	@ zero_extendqisi2
	cmp	r0, #0
	beq	.L190
	cmp	r1, r0
	beq	.L191
.L192:
	adds	r3, r3, #216
	cmp	r3, ip
	bne	.L194
	movs	r0, #0
	b	.L193
.L191:
	adds	r2, r2, #1
	cmp	r2, #8
	bne	.L188
.L189:
	ldr	r0, [r3, #8]
.L193:
	str	r0, [r7]
	cmp	r0, #0
	ble	.L187
	blx	(tk_sus_tsk)
	cmp	r0, #0
	blt	.L304
.L187:
	adds	r6, r6, #1
	adds	r7, r7, #4
	cmp	r6, #6
	bne	.L197
	ldr	r9, .L309+28
	movs	r2, #1
	ldr	r3, .L309+32
	movs	r1, #0
	ldrh	r6, [r9, #16]
	ldrh	r7, [r9, #18]
	str	r2, [r3]
	ldrh	r3, [r9, #14]
	muls	r6, r3, r6
	muls	r7, r3, r7
	ldr	r3, [r5, #8]
	adds	r0, r6, r7
	blx	r3
	str	r0, [r9]
	cbz	r0, .L198
	ldr	r3, [r5, #16]
	mov	r2, r6
	ldr	r1, [r9, #4]
	blx	r3
	ldr	r0, [r9]
	mov	r2, r7
	ldr	r3, [r5, #16]
	ldr	r1, [r9, #8]
	add	r0, r0, r6
	blx	r3
.L198:
	ldr	r6, .L309+8
	movs	r5, #0
	ldr	r9, .L309+36
	add	r7, sp, #184
.L200:
	ldr	r1, [r9], #4
	movs	r0, #48
	mla	r0, r0, r5, r7
	bl	put_s
	ldr	r1, [r6, #4]
	bl	put_d
	ldr	r1, .L309+40
	bl	put_s
	ldr	r1, [r6]
	bl	put_x.constprop.0
	ldr	r3, [r8]
	cmp	r3, #0
	bne	.L245
	ldr	r3, [r8, #4]
	ldr	r1, .L309+44
	ldr	r2, .L309+48
	cmp	r3, #0
	it	eq
	moveq	r1, r2
.L199:
	adds	r5, r5, #1
	bl	put_s
	cmp	r5, #3
	add	r6, r6, #8
	add	r8, r8, #8
	bne	.L200
	ldr	r3, .L309+52
	movs	r1, #7
	add	r0, sp, #52
	str	r3, [sp, #52]
	ldr	r3, .L309+56
	strd	r3, r7, [sp, #56]
	add	r3, sp, #232
	str	r3, [sp, #64]
	add	r3, sp, #280
	str	r3, [sp, #68]
	ldr	r3, .L309+60
	str	r3, [sp, #72]
	ldr	r3, .L309+64
	str	r3, [sp, #76]
	ldr	r3, .L309+68
	ldr	r2, [r3]
	bl	screen
	ldr	r0, .L309+72
	bl	wait_key
	cmp	r0, #16
	bne	.L247
	ldr	r0, .L309+76
	bl	log_line
	bl	log_save.isra.0
	bl	gic_base
	add	r3, r0, #4096
	mov	r6, r0
	ldr	r3, [r3]
	lsls	r3, r3, #31
	bmi	.L201
.L207:
	movs	r5, #0
	mvn	r7, #9
	b	.L180
.L190:
	cmp	r1, #0
	bne	.L192
	cmp	r2, #0
	beq	.L192
	b	.L189
.L245:
	ldr	r1, .L309+44
	b	.L199
.L201:
	ldr	r3, .L309+80
	movs	r2, #0
	ldr	r1, .L309+84
	str	r2, [r3, #4080]
	add	r3, r3, #3072
	str	r2, [r3, #1016]
	str	r2, [r3, #992]
	ldr	r2, .L309+88
	mov	r0, r2
.L202:
	ldr	r5, [r0], #4
	str	r5, [r3], #4
	cmp	r3, r1
	bne	.L202
	ldr	r3, .L309+92
.L204:
	ldr	r5, [r3]
	ldr	r0, [r2]
	cmp	r5, r0
	bne	.L203
	adds	r3, r3, #4
	adds	r2, r2, #4
	cmp	r3, r1
	bne	.L204
	ldr	r8, .L309+96
	movs	r3, #1
	str	r3, [sp, #88]
	movs	r5, #15
	ldr	r3, .L309+100
	str	r3, [sp, #92]
.L206:
	add	r1, sp, #88
	mov	r0, r5
	blx	r8
	mov	r7, r0
	cbz	r0, .L205
	subs	r5, r5, #1
	cmp	r5, #9
	bne	.L206
	b	.L207
.L205:
	blx	(arm_irq_off)
	blx	(arm_mpidr)
	uxtb	r0, r0
	cmp	r0, #0
	beq	.L208
	blx	(arm_irq_on)
	mov	r1, r7
	mov	r0, r5
	mvn	r7, #10
	blx	r8
	b	.L180
.L310:
	.align	2
.L309:
	.word	LZ_DST
	.word	loaded+4
	.word	loaded
	.word	.LC14
	.word	ui
	.word	-1047531520
	.word	UI_TASKS
	.word	saved
	.word	ui_stopped
	.word	LZ_NAMES
	.word	.LC15
	.word	.LC4
	.word	.LC5
	.word	.LC16
	.word	.LC17
	.word	.LC18
	.word	.LC19
	.word	mark
	.word	120000
	.word	.LC20
	.word	67141632
	.word	67144768
	.word	LZ_PARK_CODE
	.word	67144704
	.word	268656640
	.word	park_isr
.L208:
	ldr	r9, .L311
	add	r3, r6, #5120
	add	r10, r3, r5
	movs	r2, #128
	ldrb	r8, [r3, r5]	@ zero_extendqisi2
	strb	r2, [r3, r5]
	blx	(arm_cntpct_lo)
	add	r2, r6, #7936
	orr	r3, r5, #16777216
	mov	fp, r0
	str	r3, [r2]
	ldr	r2, .L311+4
	ldr	r3, .L311+8
.L209:
	ldr	r0, [r2, #4064]
	cmp	r0, r3
	bne	.L211
	ldr	r3, .L311+12
	mov	r2, #33554944
	str	r2, [r3, #32]
	blx	(handoff_asm)
.L212:
	ldr	r8, .L311+16
	ldr	r3, [r8]
	cmp	r3, #0
	beq	.L219
	ldr	r4, .L311+20
	movs	r6, #60
.L218:
	ldr	r0, [r4]
	bl	z50_keys
	tst	r0, #48
	beq	.L223
	ldr	r3, [r4]
	movs	r0, #33
	ldr	r3, [r3, #44]
	blx	r3
	subs	r6, r6, #1
	bne	.L218
.L223:
	ldr	r6, [r4]
	ldr	r4, .L311+24
	ldrh	r3, [r4, #14]
	ldrh	r9, [r4, #18]
	ldr	r1, [r4]
	mul	r9, r3, r9
	cmp	r1, #0
	bne	.L220
	ldr	r3, [r6, #20]
	mov	r1, r9
	ldr	r0, [r4, #8]
	blx	r3
	b	.L224
.L211:
	blx	(arm_cntpct_lo)
	ldr	r1, .L311+28
	sub	r0, r0, fp
	cmp	r0, r1
	bcs	.L210
	ldr	r2, .L311+4
	subs	r9, r9, #1
	ldr	r3, .L311+8
	bne	.L209
.L210:
	ldr	r2, .L311+32
	movs	r3, #1
	add	r6, r6, #7968
	mvn	r7, #11
	str	r3, [r2]
	and	r2, r5, #3
	lsls	r2, r2, #3
	lsls	r3, r3, r2
	lsrs	r2, r5, #2
	str	r3, [r6, r2, lsl #2]
	strb	r8, [r10]
	blx	(arm_irq_on)
	ldr	r3, .L311+36
	movs	r1, #0
	mov	r0, r5
	blx	r3
	b	.L180
.L203:
	movs	r5, #0
	mvn	r7, #8
	b	.L180
.L242:
	movs	r5, #0
	mvn	r7, #6
	b	.L180
.L244:
	movs	r5, #0
	mvn	r7, #7
	b	.L180
.L247:
	movs	r5, #0
	mvn	r7, #99
	b	.L180
.L220:
	ldrh	r10, [r4, #16]
	ldr	r0, [r4, #4]
	mul	r10, r3, r10
	ldr	r3, [r6, #16]
	mov	r2, r10
	blx	r3
	ldr	r1, [r4]
	mov	r2, r9
	ldr	r3, [r6, #16]
	add	r1, r1, r10
	ldr	r0, [r4, #8]
	blx	r3
	ldr	r3, [r6, #12]
	ldr	r0, [r4]
	blx	r3
	movs	r3, #0
	str	r3, [r4]
.L224:
	ldrh	r2, [r4, #16]
	ldrh	r1, [r4, #14]
	ldr	r3, [r6, #28]
	muls	r1, r2, r1
	ldr	r0, [r4, #4]
	blx	r3
	ldrh	r2, [r4, #18]
	ldrh	r1, [r4, #14]
	ldr	r3, [r6, #28]
	ldr	r0, [r4, #8]
	movs	r4, #5
	muls	r1, r2, r1
	ldr	r6, .L311+40
	blx	r3
.L226:
	ldr	r0, [r6, r4, lsl #2]
	cmp	r0, #0
	ble	.L225
	blx	(tk_rsm_tsk)
.L225:
	subs	r4, r4, #1
	bcs	.L226
	movs	r3, #0
	str	r3, [r8]
.L219:
	ldr	r0, .L311+44
	mov	r2, r5
	mov	r1, r7
	bl	log_hex
	bl	log_save.isra.0
.L132:
	mov	r0, r7
	add	sp, sp, #476
	@ sp needed
	pop	{r4, r5, r6, r7, r8, r9, r10, fp, pc}
.L227:
	mov	r7, #-1
	b	.L132
.L228:
	mvn	r7, #1
	b	.L132
.L229:
	mvn	r7, #12
	b	.L132
.L312:
	.align	2
.L311:
	.word	3000001
	.word	67141632
	.word	1346458187
	.word	69738496
	.word	ui_stopped
	.word	services
	.word	saved
	.word	48000000
	.word	lz_abort
	.word	268656640
	.word	ui
	.word	.LC7
	.size	linuxapp_main, .-linuxapp_main
	.section	.rodata.str1.1,"aMS",%progbits,1
.LC23:
	.ascii	"STOPPED\000"
.LC24:
	.ascii	"OUT OF HEAP\000"
.LC25:
	.ascii	"CORE 1 DID NOT ANSWER\000"
.LC26:
	.ascii	"NOT ON CORE 0, TRY AGAIN\000"
.LC27:
	.ascii	"NO FREE SOFTWARE INTERRUPT\000"
.LC28:
	.ascii	"BOOT SRAM NOT RETAINED\000"
.LC29:
	.ascii	"DDR AREA IN USE OR UNSTABLE\000"
.LC30:
	.ascii	"CRC WRONG: KIT AND LINUXAPP DIFFER\000"
.LC31:
	.ascii	"BAD FILE FORMAT\000"
.LC32:
	.ascii	"FILE TOO LONG\000"
.LC33:
	.ascii	"CARD READ ERROR\000"
.LC34:
	.ascii	"FILE MISSING (ZIMAGE Z50.DTB INITRD.GZ)\000"
.LC35:
	.ascii	"OVERLAY NOT RECOGNISED\000"
.LC36:
	.ascii	"LOADER TOO OLD\000"
	.section	.rodata.CSWTCH.135,"a"
	.align	2
	.type	CSWTCH.135, %object
	.size	CSWTCH.135, 56
CSWTCH.135:
	.word	.LC23
	.word	.LC24
	.word	.LC25
	.word	.LC26
	.word	.LC27
	.word	.LC28
	.word	.LC29
	.word	.LC30
	.word	.LC31
	.word	.LC32
	.word	.LC33
	.word	.LC34
	.word	.LC35
	.word	.LC36
	.section	.rodata.HEX.0,"a"
	.type	HEX.0, %object
	.size	HEX.0, 17
HEX.0:
	.ascii	"0123456789ABCDEF\000"
	.section	.bss.lz_abort,"aw",%nobits
	.align	2
	.type	lz_abort, %object
	.size	lz_abort, 4
lz_abort:
	.space	4
	.section	.bss.reference,"aw",%nobits
	.align	2
	.type	reference, %object
	.size	reference, 24
reference:
	.space	24
	.section	.bss.loaded,"aw",%nobits
	.align	2
	.type	loaded, %object
	.size	loaded, 24
loaded:
	.space	24
	.section	.bss.saved,"aw",%nobits
	.align	2
	.type	saved, %object
	.size	saved, 20
saved:
	.space	20
	.section	.bss.ui_stopped,"aw",%nobits
	.align	2
	.type	ui_stopped, %object
	.size	ui_stopped, 4
ui_stopped:
	.space	4
	.section	.bss.ui,"aw",%nobits
	.align	2
	.type	ui, %object
	.size	ui, 24
ui:
	.space	24
	.section	.bss.mark,"aw",%nobits
	.align	2
	.type	mark, %object
	.size	mark, 4
mark:
	.space	4
	.section	.bss.paper,"aw",%nobits
	.align	2
	.type	paper, %object
	.size	paper, 4
paper:
	.space	4
	.section	.bss.ink,"aw",%nobits
	.align	2
	.type	ink, %object
	.size	ink, 4
ink:
	.space	4
	.section	.bss.services,"aw",%nobits
	.align	2
	.type	services, %object
	.size	services, 4
services:
	.space	4
	.section	.bss.log_used,"aw",%nobits
	.align	2
	.type	log_used, %object
	.size	log_used, 4
log_used:
	.space	4
	.section	.bss.log_text,"aw",%nobits
	.type	log_text, %object
	.size	log_text, 6144
log_text:
	.space	6144
	.section	.bss.crc_table,"aw",%nobits
	.align	2
	.type	crc_table, %object
	.size	crc_table, 1024
crc_table:
	.space	1024
	.section	.rodata.LZ_PARK_CODE,"a"
	.align	2
	.type	LZ_PARK_CODE, %object
	.size	LZ_PARK_CODE, 64
LZ_PARK_CODE:
	.word	-442564564
	.word	-442556372
	.word	-484380670
	.word	-176164769
	.word	-443543552
	.word	-514785278
	.word	452984826
	.word	-476049408
	.word	-444592128
	.word	-176164769
	.word	-442560500
	.word	-443482112
	.word	-516948208
	.word	67145720
	.word	-1161905474
	.word	67145712
	.section	.rodata.LZ_LIMIT,"a"
	.align	2
	.type	LZ_LIMIT, %object
	.size	LZ_LIMIT, 12
LZ_LIMIT:
	.word	41910272
	.word	524288
	.word	33554432
	.section	.rodata.LZ_DST,"a"
	.align	2
	.type	LZ_DST, %object
	.size	LZ_DST, 12
LZ_DST:
	.word	-1577058304
	.word	-1476395008
	.word	-1475346432
	.section	.rodata.str1.1
.LC37:
	.ascii	"ZIMAGE\000"
.LC38:
	.ascii	"DTB\000"
.LC39:
	.ascii	"INITRD\000"
	.section	.rodata.LZ_NAMES,"a"
	.align	2
	.type	LZ_NAMES, %object
	.size	LZ_NAMES, 12
LZ_NAMES:
	.word	.LC37
	.word	.LC38
	.word	.LC39
	.section	.rodata.str1.1
.LC40:
	.ascii	"A:\\ZIMAGE\000"
.LC41:
	.ascii	"A:\\Z50.DTB\000"
.LC42:
	.ascii	"A:\\INITRD.GZ\000"
	.section	.rodata.LZ_PATHS,"a"
	.align	2
	.type	LZ_PATHS, %object
	.size	LZ_PATHS, 16
LZ_PATHS:
	.word	.LC40
	.word	.LC41
	.word	.LC42
	.word	.LC13
	.section	.rodata.TEXT_FONT,"a"
	.type	TEXT_FONT, %object
	.size	TEXT_FONT, 448
TEXT_FONT:
	.ascii	"\000\000\000\000\000\000\000"
	.ascii	"\004\004\004\004\004\000\004"
	.ascii	"\012\012\012\000\000\000\000"
	.ascii	"\012\012\037\012\037\012\012"
	.ascii	"\004\017\024\016\005\036\004"
	.ascii	"\030\031\002\004\010\023\003"
	.ascii	"\014\022\024\010\025\022\015"
	.ascii	"\004\004\010\000\000\000\000"
	.ascii	"\002\004\010\010\010\004\002"
	.ascii	"\010\004\002\002\002\004\010"
	.ascii	"\000\004\025\016\025\004\000"
	.ascii	"\000\004\004\037\004\004\000"
	.ascii	"\000\000\000\000\014\004\010"
	.ascii	"\000\000\000\037\000\000\000"
	.ascii	"\000\000\000\000\000\014\014"
	.ascii	"\000\001\002\004\010\020\000"
	.ascii	"\016\021\023\025\031\021\016"
	.ascii	"\004\014\004\004\004\004\016"
	.ascii	"\016\021\001\002\004\010\037"
	.ascii	"\037\002\004\002\001\021\016"
	.ascii	"\002\006\012\022\037\002\002"
	.ascii	"\037\020\036\001\001\021\016"
	.ascii	"\006\010\020\036\021\021\016"
	.ascii	"\037\001\002\004\010\010\010"
	.ascii	"\016\021\021\016\021\021\016"
	.ascii	"\016\021\021\017\001\002\014"
	.ascii	"\000\014\014\000\014\014\000"
	.ascii	"\000\014\014\000\014\004\010"
	.ascii	"\002\004\010\020\010\004\002"
	.ascii	"\000\000\037\000\037\000\000"
	.ascii	"\010\004\002\001\002\004\010"
	.ascii	"\016\021\001\002\004\000\004"
	.ascii	"\016\021\001\015\025\025\016"
	.ascii	"\016\021\021\021\037\021\021"
	.ascii	"\036\021\021\036\021\021\036"
	.ascii	"\016\021\020\020\020\021\016"
	.ascii	"\034\022\021\021\021\022\034"
	.ascii	"\037\020\020\036\020\020\037"
	.ascii	"\037\020\020\036\020\020\020"
	.ascii	"\016\021\020\027\021\021\017"
	.ascii	"\021\021\021\037\021\021\021"
	.ascii	"\016\004\004\004\004\004\016"
	.ascii	"\007\002\002\002\002\022\014"
	.ascii	"\021\022\024\030\024\022\021"
	.ascii	"\020\020\020\020\020\020\037"
	.ascii	"\021\033\025\025\021\021\021"
	.ascii	"\021\021\031\025\023\021\021"
	.ascii	"\016\021\021\021\021\021\016"
	.ascii	"\036\021\021\036\020\020\020"
	.ascii	"\016\021\021\021\025\022\015"
	.ascii	"\036\021\021\036\024\022\021"
	.ascii	"\017\020\020\016\001\001\036"
	.ascii	"\037\004\004\004\004\004\004"
	.ascii	"\021\021\021\021\021\021\016"
	.ascii	"\021\021\021\021\021\012\004"
	.ascii	"\021\021\021\025\025\025\012"
	.ascii	"\021\021\012\004\012\021\021"
	.ascii	"\021\021\021\012\004\004\004"
	.ascii	"\037\001\002\004\010\020\037"
	.ascii	"\016\010\010\010\010\010\016"
	.ascii	"\000\020\010\004\002\001\000"
	.ascii	"\016\002\002\002\002\002\016"
	.ascii	"\000\000\010\025\002\000\000"
	.ascii	"\000\000\000\000\000\000\037"
	.section	.rodata.Z50_KEYMAP,"a"
	.type	Z50_KEYMAP, %object
	.size	Z50_KEYMAP, 32
Z50_KEYMAP:
	.ascii	"\000\005"
	.ascii	"\000\004"
	.ascii	"\000\006"
	.ascii	"\000\007"
	.ascii	"\001\000"
	.ascii	"\001\017"
	.ascii	"\000\016"
	.ascii	"\002\016"
	.ascii	"\001\012"
	.ascii	"\000\015"
	.ascii	"\001\035"
	.ascii	"\000\012"
	.ascii	"\001\016"
	.ascii	"\001\015"
	.ascii	"\000\037"
	.ascii	"\000\036"
	.section	.rodata.str1.1
.LC43:
	.ascii	"APPIDLE\000"
.LC44:
	.ascii	"APPMENU\000"
.LC45:
	.ascii	"APPPLAY\000"
.LC46:
	.ascii	"APPLV\000"
.LC47:
	.ascii	"APPMSG\000"
.LC48:
	.ascii	"APPTHUMB\000"
	.section	.rodata.UI_TASKS,"a"
	.align	2
	.type	UI_TASKS, %object
	.size	UI_TASKS, 24
UI_TASKS:
	.word	.LC43
	.word	.LC44
	.word	.LC45
	.word	.LC46
	.word	.LC47
	.word	.LC48
	.ident	"GCC: (xPack GNU Arm Embedded GCC x86_64) 15.2.1 20251203"
