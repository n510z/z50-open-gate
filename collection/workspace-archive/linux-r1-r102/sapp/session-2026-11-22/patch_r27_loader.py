"""Apply the linux-r27 change to linux/sapp/build_sapp_linux.py (EG 0x10053884 power-up in the loader)."""
import shutil
import sys
from pathlib import Path

P = Path(r'Z:\proshivka\линукс\sapp\build_sapp_linux.py')
src = P.read_text(encoding='utf-8')
if 'eg_powerup' in src:
    sys.exit('already patched')
shutil.copyfile(P, P.with_suffix('.py.r26.bak'))


def sub(old, new, count=1):
    global src
    if src.count(old) != count:
        raise SystemExit(f'pattern count {src.count(old)} != {count}: {old[:60]!r}')
    src = src.replace(old, new)


sub('''linux-r3 (after linux-r2 on camera, 2026-11-21: marks up to 0x32, then nothing; all marks at the same
counter value): ROM 0x6b4 restarts the system counter that 0x6ec stopped (CNTCR at [0x7f000004]),
right after the 0x92 entry; the service cleans its mailbox cache lines after every record.
"""''', '''linux-r3 (after linux-r2 on camera, 2026-11-21: marks up to 0x32, then nothing; all marks at the same
counter value): ROM 0x6b4 restarts the system counter that 0x6ec stopped (CNTCR at [0x7f000004]),
right after the 0x92 entry; the service cleans its mailbox cache lines after every record.

linux-r27 (after linux-r26 on camera, 2026-11-22: PLL 0x153b0803 and RAM_PD 0x58/5C = 0, the DWC3 RAM
window 0x2AA10000 still reads 0 and drops writes, as an isolated power domain does; stock shows data
there): the loader runs what EG 0x10053884 does at its start and SAPP never did, after the files are
loaded and before the hand-over, with a BOOTLOG checkpoint after every step:
  0xA1 PLL [0x04264000]=0x21, [+0x20]=0x153b0803 (EG 0x1002bda4), report[52] = [0x0426A000]
  0xA2 set aliases 0x04281138-14C (EG values), report[44] = [0x04281044]
  0xA3 power domain 0x04281028: clear bits 1,16,17, bit 2 (power), wait 0x12c0 ticks of 0x04266008
       (1 s limit), bit 3 (isolation); report[24]/[28] = word before/after, [32] = tick delta
       (bit 31: limit hit), [36] = [0x04281030]
  0xA4 clock enables 0x04280078-88 = 0x73ffffff, ~0, 0x01ffc1ff, 0x31ffffff, 0x4ee; report[40] = [+0x84]
  0xA5 mailbox 0x04287000 commands 0, 1, 3 (100 ms limit each); report[48] bit n = command n answered
Pin functions 0x04281000-14/24 (EG writes them between 0xA3 and 0xA4) are left as the boot ROM set them.
"""''')

sub('''        movs r1,#0x8c
        add r1,r0
        bl checkpoint
        movs r1,#0x90
        bl checkpoint''', '''        movs r1,#0x8c
        add r1,r0
        bl checkpoint
        {'bl eg_powerup' if powerup else ''}
        movs r1,#0x90
        bl checkpoint''')

sub('''def stage2_asm(images, timing=fl.LED_TIMING):''', '''def stage2_asm(images, timing=fl.LED_TIMING, powerup=False):''')

sub('''    load_failed:
        mov r4,r0
        movs r1,#0xee
        bl checkpoint
        mov r0,r4
        b fail_code
''', '''    load_failed:
        mov r4,r0
        movs r1,#0xee
        bl checkpoint
        mov r0,r4
        b fail_code
''' + "''' + (EG_POWERUP_ASM if powerup else '') + f'''" + '''
''')

sub('''def build_stage2(images, timing=fl.LED_TIMING):
    file_table(images)
    stage = fl.assemble(stage2_asm(images, timing), fl.STAGE2)''', '''def build_stage2(images, timing=fl.LED_TIMING, powerup=False):
    file_table(images)
    stage = fl.assemble(stage2_asm(images, timing, powerup), fl.STAGE2)''')

sub('''def write_kit(bundle, out):
    images, manifest = load_bundle(bundle)
    stage = build_stage2(images)''', '''def write_kit(bundle, out, powerup=False, kit=None):
    images, manifest = load_bundle(bundle)
    stage = build_stage2(images, powerup=powerup)''')

sub(''''kit': 'linux-r26' if manifest['profile'] == 'sapp2' else 'linux-r3', ''',
    ''''kit': kit or ('linux-r26' if manifest['profile'] == 'sapp2' else 'linux-r3'), 'eg_powerup': powerup, ''')

sub('''    p.add_argument('output', type=Path)
    a = p.parse_args()
    for name, data in write_kit(a.bundle, a.output).items():''', '''    p.add_argument('output', type=Path)
    p.add_argument('--eg-powerup', action='store_true', help='linux-r27: EG 0x10053884 power-up before the jump')
    p.add_argument('--kit', help='kit name for manifest.json')
    a = p.parse_args()
    for name, data in write_kit(a.bundle, a.output, a.eg_powerup, a.kit).items():''')

EG_POWERUP = r"""
# linux-r27: what EG 0x10053884 (and 0x1002bda4 for the PLL) does at its start; r7 = report.
EG_POWERUP_ASM = '''
    eg_powerup:
        push {r4-r6,lr}
        movw r4,#0x4000
        movt r4,#0x0426
        movs r0,#0x21
        str r0,[r4]
        ldr r0,=0x153b0803
        str r0,[r4,#0x20]
        dsb sy
        movw r1,#48000
        bl eg_delay
        movw r4,#0xa000
        movt r4,#0x0426
        ldr r0,[r4]
        str r0,[r7,#52]
        movs r1,#0xa1
        bl checkpoint

        movw r4,#0x1000
        movt r4,#0x0428
        ldr r0,=0x860b70
        str.w r0,[r4,#0x138]
        ldr r0,=0x1f1f0052
        str.w r0,[r4,#0x13c]
        ldr r0,=0xdd9b6b7f
        str.w r0,[r4,#0x140]
        ldr r0,=0xbb7db08a
        str.w r0,[r4,#0x144]
        ldr r0,=0x30004480
        str.w r0,[r4,#0x148]
        ldr r0,=0x30bbbbbb
        str.w r0,[r4,#0x14c]
        dsb sy
        ldr r0,[r4,#0x44]
        str r0,[r7,#44]
        movs r1,#0xa2
        bl checkpoint

        movw r4,#0x1000
        movt r4,#0x0428
        ldr r0,[r4,#0x28]
        str r0,[r7,#24]
        ldr r1,=0xfffcfffd
        ands r0,r1
        str r0,[r4,#0x28]
        ldr r0,[r4,#0x28]
        bic r0,r0,#4
        str r0,[r4,#0x28]
        dsb sy
        movw r5,#0x6000
        movt r5,#0x0426
        ldr r6,[r5,#8]
        mrrc p15,0,r2,r3,c14
    egp_dom_wait:
        ldr r0,[r5,#8]
        subs r0,r0,r6
        movw r1,#0x12c0
        cmp r0,r1
        bhs egp_dom_done
        mrrc p15,0,r1,r3,c14
        subs r1,r1,r2
        ldr r3,=48000000
        cmp r1,r3
        blo egp_dom_wait
        orr r0,r0,#0x80000000
    egp_dom_done:
        str r0,[r7,#32]
        ldr r0,[r4,#0x28]
        bic r0,r0,#8
        str r0,[r4,#0x28]
        dsb sy
        movw r1,#48000
        bl eg_delay
        ldr r0,[r4,#0x28]
        str r0,[r7,#28]
        ldr r0,[r4,#0x30]
        str r0,[r7,#36]
        movs r1,#0xa3
        bl checkpoint

        movw r4,#0x0000
        movt r4,#0x0428
        ldr r0,=0x73ffffff
        str r0,[r4,#0x78]
        mov.w r0,#-1
        str r0,[r4,#0x7c]
        ldr r0,=0x01ffc1ff
        str.w r0,[r4,#0x80]
        ldr r0,=0x31ffffff
        str.w r0,[r4,#0x84]
        movw r0,#0x4ee
        str.w r0,[r4,#0x88]
        dsb sy
        movw r1,#48000
        bl eg_delay
        ldr r0,[r4,#0x84]
        str r0,[r7,#40]
        movs r1,#0xa4
        bl checkpoint

        movw r4,#0x7000
        movt r4,#0x0428
        movs r5,#0
        movs r0,#0
        bl eg_mbox
        movs r0,#1
        bl eg_mbox
        movs r0,#3
        bl eg_mbox
        str r5,[r7,#48]
        movs r1,#0xa5
        bl checkpoint
        pop {r4-r6,pc}

    @ r0 = command, r4 = 0x04287000: the EG 0x1005392e handshake with a 100 ms limit; bit r0 of r5 = answered
    eg_mbox:
        push {r6,lr}
        mov r6,r0
        lsls r1,r0,#12
        str r1,[r4]
        movs r1,#0xa1
        str r1,[r4,#0x10]
        dsb sy
        mrrc p15,0,r2,r3,c14
    egp_mb_wait:
        ldr r0,[r4,#4]
        lsls r0,r0,#31
        bne egp_mb_ok
        mrrc p15,0,r1,r3,c14
        subs r1,r1,r2
        ldr r3,=4800000
        cmp r1,r3
        blo egp_mb_wait
        pop {r6,pc}
    egp_mb_ok:
        movs r0,#1
        str r0,[r4,#4]
        lsls r0,r6
        orrs r5,r0
        pop {r6,pc}

    @ r1 = generic-timer ticks (48 MHz) to wait
    eg_delay:
        mrrc p15,0,r2,r3,c14
    egp_delay_loop:
        mrrc p15,0,r0,r3,c14
        subs r0,r0,r2
        cmp r0,r1
        blo egp_delay_loop
        bx lr
        .align 2
        .ltorg
'''

"""
sub('''

def stage2_asm(images, timing=fl.LED_TIMING, powerup=False):''', EG_POWERUP + '''

def stage2_asm(images, timing=fl.LED_TIMING, powerup=False):''')

P.write_text(src, encoding='utf-8')
print('patched', P)
