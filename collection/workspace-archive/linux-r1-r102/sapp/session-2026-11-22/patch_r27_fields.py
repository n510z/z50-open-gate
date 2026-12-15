"""linux-r27: keep the power-up readbacks in report words 16..23 (+64..+92); checkpoint_soft owns +24..+36."""
import re
from pathlib import Path

P = Path(r'Z:\proshivka\линукс\sapp\build_sapp_linux.py')
src = P.read_text(encoding='utf-8')
a = src.index("EG_POWERUP_ASM = '''")
b = src.index("'''", a + len("EG_POWERUP_ASM = '''"))
asm = src[a:b]
MAP = {52: 92, 44: 84, 24: 64, 32: 72, 28: 68, 36: 76, 40: 80, 48: 88}
asm2 = re.sub(r'\[r7,#(\d+)\]', lambda m: f'[r7,#{MAP[int(m.group(1))]}]', asm)
assert asm2.count('[r7,#') == 8
src = src[:a] + asm2 + src[b:]

old_doc = '''  0xA1 PLL [0x04264000]=0x21, [+0x20]=0x153b0803 (EG 0x1002bda4), report[52] = [0x0426A000]
  0xA2 set aliases 0x04281138-14C (EG values), report[44] = [0x04281044]
  0xA3 power domain 0x04281028: clear bits 1,16,17, bit 2 (power), wait 0x12c0 ticks of 0x04266008
       (1 s limit), bit 3 (isolation); report[24]/[28] = word before/after, [32] = tick delta
       (bit 31: limit hit), [36] = [0x04281030]
  0xA4 clock enables 0x04280078-88 = 0x73ffffff, ~0, 0x01ffc1ff, 0x31ffffff, 0x4ee; report[40] = [+0x84]
  0xA5 mailbox 0x04287000 commands 0, 1, 3 (100 ms limit each); report[48] bit n = command n answered'''
new_doc = '''  0xA1 PLL [0x04264000]=0x21, [+0x20]=0x153b0803 (EG 0x1002bda4), report+92 = [0x0426A000]
  0xA2 set aliases 0x04281138-14C (EG values), report+84 = [0x04281044]
  0xA3 power domain 0x04281028: clear bits 1,16,17, bit 2 (power), wait 0x12c0 ticks of 0x04266008
       (1 s limit), bit 3 (isolation); report+64/+68 = word before/after, +72 = tick delta
       (bit 31: limit hit), +76 = [0x04281030]
  0xA4 clock enables 0x04280078-88 = 0x73ffffff, ~0, 0x01ffc1ff, 0x31ffffff, 0x4ee; report+80 = [+0x84]
  0xA5 mailbox 0x04287000 commands 0, 1, 3 (100 ms limit each); report+88 bit n = command n answered
The readbacks sit in report words 16..23 (outside the checksummed header; checkpoint_soft owns +24..+36).'''
assert src.count(old_doc) == 1
src = src.replace(old_doc, new_doc)
P.write_text(src, encoding='utf-8')
print('ok')
