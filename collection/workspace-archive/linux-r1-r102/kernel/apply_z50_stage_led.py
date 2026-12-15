"""Apply the Z50 LED stage marks to a Linux 6.1.176 tree that already has kernel-stages.patch.

python3 apply_z50_stage_led.py LINUX_TREE          (copies kernel/src/* and applies r1 + r2 edits)
python3 apply_z50_stage_led.py LINUX_TREE --r5     (tree has r1-r4: copy src, r5 edits)
python3 apply_z50_stage_led.py LINUX_TREE --r2     (tree already has the r1 edits: copy src, r2 edits)
The result is kept as z50-stage-led.patch (git diff) next to this script.

r2 (linux-r2): card marks through the SAPP loader's boot-mark service (asm/z50-stage.h
z50_card_mark, sapp/z50_service.py) in the decompressor and head.S, 1:1 sections for the
service in __create_page_tables, C marks and the early card console in start_kernel/setup_arch.
"""
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def edit(path, old, new, count=1):
    text = path.read_text()
    if text.count(old) < count:
        raise SystemExit(f"{path}: anchor not found: {old!r}")
    path.write_text(text.replace(old, new, count))


def copy_src(tree):
    for src in (HERE / "src").rglob("*"):
        if src.is_file():
            dst = tree / src.relative_to(HERE / "src")
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)


IDENTITY = """#ifdef CONFIG_Z50_STAGE_LED
	/*
	 * Z50 (linux-r2): 1:1 sections for the SAPP boot-mark service until paging_init:
	 * DDR 0xA00 (mailbox + service, kernel memory flags), LED 0x042, gate 0x280, SD host 0x2a1.
	 */
	mrc	p15, 4, r0, c15, c0, 0		@ CBAR
	movw	r3, #0
	movt	r3, #0x0430
	cmp	r0, r3
	bne	9f
	ldr	r7, [r10, #PROCINFO_MM_MMUFLAGS]
	movw	r6, #0
	movt	r6, #0xa000
	orr	r6, r6, r7
	movw	r3, #(0xa00 << PMD_ENTRY_ORDER)
	str	r6, [r4, r3]
	ldr	r7, [r10, #PROCINFO_IO_MMUFLAGS]
	orr	r7, r7, #PMD_SECT_XN
	movw	r6, #0
	movt	r6, #0x0420
	orr	r6, r6, r7
	movw	r3, #(0x042 << PMD_ENTRY_ORDER)
	str	r6, [r4, r3]
	movw	r6, #0
	movt	r6, #0x2800
	orr	r6, r6, r7
	movw	r3, #(0x280 << PMD_ENTRY_ORDER)
	str	r6, [r4, r3]
	movw	r6, #0
	movt	r6, #0x2a10
	orr	r6, r6, r7
	movw	r3, #(0x2a1 << PMD_ENTRY_ORDER)
	str	r6, [r4, r3]
9:
#endif
"""


def r2(tree):
    c = tree / "arch/arm/boot/compressed/head.S"
    edit(c, "\t\tz50_mark_phys 1, r0, r1, r2, r3", "\t\tz50_card_mark 0x11\n\t\tz50_mark_phys 1, r0, r1, r2, r3")
    edit(c, "\t\tmov\tr0, r4\n\t\tmov\tr1, sp\t\t\t@ malloc space above stack\n",
         "\t\tz50_card_mark 0x12\n\t\tmov\tr0, r4\n\t\tmov\tr1, sp\t\t\t@ malloc space above stack\n")
    edit(c, "\t\tbl\tdecompress_kernel\n", "\t\tbl\tdecompress_kernel\n\t\tz50_card_mark 0x13\n")
    edit(c, "__enter_kernel:\n", "__enter_kernel:\n\t\tz50_card_mark 0x14\n")
    h = tree / "arch/arm/kernel/head.S"
    edit(h, "\tz50_mark_phys 2, r3, r4, r5, r6", "\tz50_card_mark 0x21\n\tz50_mark_phys 2, r3, r4, r5, r6")
    text = h.read_text()
    at = text.index("ENTRY(stext)")
    anchor = "\tbeq\t__error_p"
    pos = text.index("\n", text.index(anchor, at)) + 1
    text = text[:pos] + "\tz50_card_mark 0x22\n" + text[pos:]
    text = text.replace("1:\tb\t__enable_mmu\n", "1:\tz50_card_mark 0x23\n\tb\t__enable_mmu\n", 1)
    end = text.index("ENDPROC(__create_page_tables)")
    lpae = text.rindex("#ifdef CONFIG_ARM_LPAE\n\tsub\tr4, r4, #0x1000", 0, end)
    text = text[:lpae] + IDENTITY + text[lpae:]
    h.write_text(text)
    edit(tree / "arch/arm/kernel/head-common.S", "__mmap_switched:\n", "__mmap_switched:\n\tz50_card_mark 0x24\n")
    st = tree / "arch/arm/kernel/setup.c"
    edit(st, "#include <asm/setup.h>\n", "#include <asm/setup.h>\n#include <linux/z50-stage.h>\n")
    edit(st, "\tif (__atags_pointer)\n\t\tatags_vaddr = FDT_VIRT_BASE(__atags_pointer);\n\n\tsetup_processor();\n",
         "\tz50_early_mark(0x32, 0);\n\tz50_early_console();\n"
         "\tif (__atags_pointer)\n\t\tatags_vaddr = FDT_VIRT_BASE(__atags_pointer);\n\n\tsetup_processor();\n"
         "\tz50_early_mark(0x33, read_cpuid_id());\n")
    edit(st, "\tmachine_desc = mdesc;\n", "\tz50_early_mark(0x34, __atags_pointer);\n\tmachine_desc = mdesc;\n")
    edit(st, "\tearly_ioremap_init();\n", "\tearly_ioremap_init();\n\tz50_early_mark(0x35, 0);\n\tz50_early_fixmap();\n")
    i = tree / "init/main.c"
    edit(i, "\tchar *after_dashes;\n\n\tset_task_stack_end_magic(&init_task);\n",
         "\tchar *after_dashes;\n\n\tz50_early_mark(0x31, 0);\n\tset_task_stack_end_magic(&init_task);\n")


def r5(tree):
    """linux-r5 (camera run 4): core 1 has its own CNTVOFF (about 8513 s apart from core 0), so a virtual
    counter clocksource jumps when a task migrates. DT "nikon,z50-global-counter" makes the clocksource,
    sched_clock and delay loop read CNTPCT (one system counter for both cores); timer events stay per-CPU."""
    t = tree / "drivers/clocksource/arm_arch_timer.c"
    edit(t, "static bool arch_counter_suspend_stop __ro_after_init;\n",
         "static bool arch_counter_suspend_stop __ro_after_init;\n"
         "static bool arch_timer_z50_cntpct __ro_after_init;\n")
    edit(t, "\t\tif ((IS_ENABLED(CONFIG_ARM64) && !is_hyp_mode_available()) ||\n",
         "\t\tif (arch_timer_z50_cntpct) {\n\t\t\trd = arch_counter_get_cntpct;\n"
         "\t\t} else if ((IS_ENABLED(CONFIG_ARM64) && !is_hyp_mode_available()) ||\n")
    edit(t, "\t\tarch_timer_read_counter = rd;\n\t\tclocksource_counter.vdso_clock_mode = vdso_default;\n",
         "\t\tarch_timer_read_counter = rd;\n\t\tclocksource_counter.vdso_clock_mode = vdso_default;\n"
         "\t\tif (arch_timer_z50_cntpct) {\n\t\t\tclocksource_counter.vdso_clock_mode = VDSO_CLOCKMODE_NONE;\n"
         "\t\t\tpr_notice(\"z50: clocksource reads CNTPCT (counter shared by all cores)\\n\");\n\t\t}\n")
    edit(t, '\tarch_timer_c3stop = !of_property_read_bool(np, "always-on");\n',
         '\tarch_timer_c3stop = !of_property_read_bool(np, "always-on");\n'
         '\tarch_timer_z50_cntpct = of_property_read_bool(np, "nikon,z50-global-counter");\n')


def main(tree):
    copy_src(tree)
    m = tree / "arch/arm/mach-milbeaut"
    edit(m / "Kconfig", "\nendif\n", """
config Z50_STAGE_LED
	bool "Nikon Z50 bring-up: boot stage marks on the card LED"
	depends on ARCH_MILBEAUT_M10V
	help
	  Pulse the Z50 card LED at early boot stages and blink it on panic.
	  Physical marks run only on a CPU whose CBAR is 0x04300000; the
	  C marks need z50led=<phys> on the command line.

endif
""")
    edit(m / "Makefile", "obj-$(CONFIG_SMP) += platsmp.o\n",
         "obj-$(CONFIG_SMP) += platsmp.o\nobj-$(CONFIG_Z50_STAGE_LED) += z50-stages.o\n")
    c = tree / "arch/arm/boot/compressed/head.S"
    edit(c, "#include <asm/assembler.h>\n", "#include <asm/assembler.h>\n#include <asm/z50-stage.h>\n")
    edit(c, "\t\tmsr\tspsr_cxsf, r9\t\t@ Save the CPU boot mode in\n\t\t\t\t\t\t@ SPSR\n#endif\n",
         "\t\tmsr\tspsr_cxsf, r9\t\t@ Save the CPU boot mode in\n\t\t\t\t\t\t@ SPSR\n#endif\n"
         "\t\tz50_mark_phys 1, r0, r1, r2, r3\t@ r7/r8/r9 hold the boot arguments\n")
    h = tree / "arch/arm/kernel/head.S"
    edit(h, "#include <asm/assembler.h>\n", "#include <asm/assembler.h>\n#include <asm/z50-stage.h>\n")
    text = h.read_text()
    at = text.index("ENTRY(stext)")
    anchor = "\tsafe_svcmode_maskall r9\n"
    pos = text.index(anchor, at) + len(anchor)
    h.write_text(text[:pos] + "\tz50_mark_phys 2, r3, r4, r5, r6\t@ r0-r2 are the boot arguments\n" + text[pos:])
    edit(tree / "arch/arm/include/asm/fixmap.h", "\tFIX_EARLYCON_MEM_BASE,\n",
         "\tFIX_EARLYCON_MEM_BASE,\n#ifdef CONFIG_Z50_STAGE_LED\n\tFIX_Z50_SD,\n\tFIX_Z50_GATE,\n#endif\n")
    i = tree / "init/main.c"
    edit(i, "#include <linux/init.h>\n", "#include <linux/init.h>\n#include <linux/z50-stage.h>\n")
    edit(i, '\tpr_notice("stage=kernel.arch-ready\\n");\n',
         '\tpr_notice("stage=kernel.arch-ready\\n");\n\tz50_boot_stage(4);\n')
    edit(i, '\tpr_notice("stage=kernel.irq-init-returned\\n");\n',
         '\tpr_notice("stage=kernel.irq-init-returned\\n");\n\tz50_boot_stage(5);\n')
    edit(i, '\tpr_notice("stage=kernel.time-init-returned\\n");\n',
         '\tpr_notice("stage=kernel.time-init-returned\\n");\n\tz50_boot_stage(6);\n')
    edit(i, "\tif (ramdisk_execute_command) {\n\t\tret = run_init_process(ramdisk_execute_command);\n",
         "\tif (ramdisk_execute_command) {\n\t\tpr_notice(\"stage=kernel.exec-init\\n\");\n"
         "\t\tz50_boot_stage(7);\n\t\tret = run_init_process(ramdisk_execute_command);\n")
    r2(tree)
    r5(tree)


if __name__ == "__main__":
    if sys.argv[2:] == ["--r5"]:
        copy_src(Path(sys.argv[1]))
        r5(Path(sys.argv[1]))
    elif sys.argv[2:] == ["--r2"]:
        copy_src(Path(sys.argv[1]))
        r2(Path(sys.argv[1]))
    else:
        main(Path(sys.argv[1]))
