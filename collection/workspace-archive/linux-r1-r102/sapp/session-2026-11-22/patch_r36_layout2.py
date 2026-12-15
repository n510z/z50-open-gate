from pathlib import Path
p = Path(r'Z:\proshivka\линукс\sapp\build_sapp_linux.py')
s = p.read_text(encoding='utf-8')
old = ("paths + '''\n        .word 0x534d5953, locate_log, led_pulses, fail_code, report, captured\n'''"
       " + ('        .align 2\\n' + eg_powerup_asm(powerup) if powerup == 'stockall' else '')\n")
assert s.count(old) == 1, s.count(old)
new = ("paths + ('        .align 2\\n' + eg_powerup_asm(powerup) if powerup == 'stockall' else '') + '''\n"
       "        .align 2\n        .word 0x534d5953, locate_log, led_pulses, fail_code, report, captured\n'''\n")
s = s.replace(old, new)
p.write_text(s, encoding='utf-8')
print('ok')
