from pathlib import Path
p = Path(r'Z:\proshivka\emulator\tools\z50_usb\z50_debug.py')
t = p.read_text(encoding='utf-8')
if 'LV_STATE' not in t:
    block = '''IRQ = [('override_before',0xd0396000,0x40,'ram'),'''
    new = '''# S172g LV-state profile (2026-12-11): the RAM variables of the emulator's lv_lock
# chain (S172..S172f), read as plain RAM in movie mode. Compare camera vs emulator
# (--emu) one to one. Read-only; addresses are C2.60 stock RAM (unchanged by S70R+).
LV_STATE = [('lv_lock',0xc182c8d8,0x10,'ram'),             # +4 = lv_lock (0x10374574)
            ('lv_service',0xc23879a0,0x20,'ram'),          # a4 LV state, b0 mode, b1 sub-state
            ('lv_request',0xc23878c8,0x40,'ram'),          # request object (+4 dispatch fn, +8 mask)
            ('release_ctl',0xc2388660,0x80,'ram'),         # +0xc mask, +0x12 automaton state
            ('capture_module',0xc18db258,0x80,'ram'),      # +4 automaton state (0x100799be)
            ('capture_flags',0xc255903c,0x40,'ram'),       # flag objects c255905c / c2559070
            ('svc15_object',0xc18c05f8,0x100,'ram'),       # +0x25 sub-state, +0x60, +0xc0
            ('svc15_slots',0xc23874fc,0x80,'ram'),         # svc15 one-shot callback slots
            ('svc10_slots',0xc2387e74,0x80,'ram'),         # svc10 one-shot callback slots
            ('svc15_queue',0xc237f724,0x20,'ram'),         # 60-entry job ring header
            ('startlv_pipeline',0xc18dd8f8,0x40,'ram'),    # [1] last op, +0x3c callback
            ('app_lv_object',0xc2387c80,0x50,'ram'),
            ('isp_irq',0x20068200,0x100,'words')]       # bank n: enable +0x20n, status +0x20n+0x10
IRQ = [('override_before',0xd0396000,0x40,'ram'),'''
    assert block in t
    t = t.replace(block, new, 1)
    t = t.replace("else IMP_DEEP if profile=='imp-deep' else PLAYBACK if profile=='playback'",
                  "else IMP_DEEP if profile=='imp-deep' else PLAYBACK if profile=='playback'\n              else LV_STATE if profile=='lv-state'", 1)
    t = t.replace("choices=('quick','full','calibration','irq','imp-deep','playback')",
                  "choices=('quick','full','calibration','irq','imp-deep','playback','lv-state')", 1)
    assert t.count('LV_STATE') == 2 and "'lv-state')" in t
    p.write_text(t, encoding='utf-8', newline='')
    print('patched')
else:
    print('already')

