from pathlib import Path
p = Path(r'Z:\proshivka\линукс\sapp\build_sapp_linux.py')
s = p.read_text(encoding='utf-8')
old = """    dwprobe:
        push {r4-r6,lr}
        add r6,r7,r0
"""
assert s.count(old) == 1
s = s.replace(old, """    dwprobe:
        push {r4-r6,lr}
        add r6,r7,r0
        mov.w r5,#0x28000000
        movs r0,#0xf
        str r0,[r5]
        dsb sy
""")
old = """        ldr.w r0,[r4,#0x110]
        str r0,[r6,#32]
        pop {r4-r6,pc}
"""
assert s.count(old) == 1
s = s.replace(old, """        ldr.w r0,[r4,#0x110]
        str r0,[r6,#32]
        movs r0,#7
        str r0,[r5]
        dsb sy
        pop {r4-r6,pc}
""")
old = "P1 at +364, P2 at +400, +436 = 0xc1c20037.\n"
assert s.count(old) == 1
s = s.replace(old, old + """linux-r38 (after linux-r37 on camera: hung at 0xE1, the first DWC3 access): the probe opens the bus gate
0x28000000 = 0xF first (EG FUN_103303c2; bit 3 = USB, the loader keeps 7 = card only) and writes 7 back after.
""")
p.write_text(s, encoding='utf-8')
t = Path(r'C:\Users\user\AppData\Local\Temp\claude\Z--proshivka\77baa8ee-a53a-4723-abcc-be85440500df\scratchpad\test_r37_stockprobe.py').read_text(encoding='utf-8')
t = t.replace("r37 loader = r36 without RAM_PD + DWC3 write probes P1/P2", "r38 loader = r36 without RAM_PD + DWC3 write probes P1/P2 behind the bus gate")
t = t.replace("'linux-r37'", "'linux-r38'").replace('test_real_r37_kit', 'test_real_r38_kit')
t = t.replace("""        self.dwc = []
        u.hook_add(UC_HOOK_MEM_WRITE, lambda uc, a, addr, size, v, d: self.dwc.append((addr, v & 0xffffffff)),
                   begin=0x2aa0c000, end=0x2aa0cfff)
""", """        self.dwc, self.gate_at_dwc = [], []
        u.hook_add(UC_HOOK_MEM_WRITE, self.dwc_write, begin=0x2aa0c000, end=0x2aa0cfff)

    def dwc_write(self, uc, access, addr, size, value, data):
        self.dwc.append((addr, value & 0xffffffff))
        self.gate_at_dwc.append(struct.unpack('<I', uc.mem_read(0x28000000, 4))[0])
""")
t = t.replace("""        self.assertEqual(m.dwc, probe * 2)
""", """        self.assertEqual(m.dwc, probe * 2)
        self.assertEqual(set(m.gate_at_dwc), {0xf})          # every DWC3 access behind the open USB gate
        self.assertEqual(struct.unpack('<I', m.u.mem_read(0x28000000, 4))[0], 0)   # loader hand-over unchanged
""")
Path(r'Z:\proshivka\линукс\sapp\test_r38_stockprobe.py').write_text(t, encoding='utf-8')
print('ok')
