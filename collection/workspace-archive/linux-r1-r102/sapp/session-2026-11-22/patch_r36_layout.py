"""linux-r36 layout fix: keystone encodes an out-of-range adr.w silently; with the r36 block in the middle the
stage start's `adr.w r7, report` (limit 4095) missed the report. 'stockall' puts the power-up block after the
data; older modes keep their bytes. build_stage2 now refuses a stage whose report is out of adr.w reach."""
from pathlib import Path

P = Path(r'Z:\proshivka\линукс\sapp\build_sapp_linux.py')
src = P.read_text(encoding='utf-8')
assert 'ADR_REACH' not in src

old = "''' + eg_powerup_asm(powerup) + f'''\n"
assert src.count(old) == 1
src = src.replace(old, "''' + ('' if powerup == 'stockall' else eg_powerup_asm(powerup)) + f'''\n")

old = "        .word 0x534d5953, locate_log, led_pulses, fail_code, report, captured\n'''\n"
assert src.count(old) == 1
src = src.replace(old, "        .word 0x534d5953, locate_log, led_pulses, fail_code, report, captured\n'''" +
                  " + ('        .align 2\\n' + eg_powerup_asm(powerup) if powerup == 'stockall' else '')\n")

old = '''    stage = fl.assemble(stage2_asm(images, timing, powerup), fl.STAGE2)
    stage += bytes(-len(stage) % 4)
    assert len(stage) < 0x8000, hex(len(stage))
    return stage
'''
assert src.count(old) == 1
src = src.replace(old, '''    stage = fl.assemble(stage2_asm(images, timing, powerup), fl.STAGE2)
    stage += bytes(-len(stage) % 4)
    assert len(stage) < 0x8000, hex(len(stage))
    # keystone encodes an out-of-range adr.w without an error (linux-r36 first build): the stage start
    # takes `adr.w r7, report`, so the report must stay within ADR_REACH of the stage
    at = stage.find(struct.pack('<I', 0x534d5953))
    report = struct.unpack_from('<4I', stage, at + 4)[3]
    assert at > 0 and report - fl.STAGE2 < ADR_REACH, f'report at +{report - fl.STAGE2:#x}: out of adr.w reach'
    return stage
''')
old = "def build_stage2(images, timing=fl.LED_TIMING, powerup=False):\n"
assert src.count(old) == 1
src = src.replace(old, "ADR_REACH = 0xf00\n\n\n" + old)
P.write_text(src, encoding='utf-8')
print('ok')
