"""S172j: SDES/ISP callback registries + ISR hit counts (IRQ 86..99) in emulator."""
import json, socket, struct, sys, time
from pathlib import Path
sys.path.insert(0, r'Z:\proshivka\emulator\emulator')
import boot_health, z50_input
from session_z50 import Session, sd_copy, discard_sd_copy
ISR = {86:0x1011740a,87:0x101173e0,88:0x101173cc,89:0x100d92fe,90:0x100d92e4,91:0x100d92a2,92:0x100d928a,
       93:0x100d924c,94:0x10116b3e,95:0x10116aec,96:0x10116a86,97:0x10116a22,99:0x1011078c,101:0x1018c1c0,103:0x1008f372}
tag = sys.argv[1] if len(sys.argv) > 1 else 's172-t50'
out = Path(rf'C:\tmp\z50-sessions\{tag}'); out.mkdir(parents=True, exist_ok=True)
sd_img = sd_copy(Path(r'C:\tmp\sd-4gb.img'), tag)
env = z50_input.shooting_env(full_battery=True, tft_normal=True)
env.update(boot_health.calibration_nor()[0])
env.update({'Z50_IMP_MODEL': '1', 'Z50_SDES_MODEL': '1', 'Z50_EXMCU_SERIAL_IDLE_TEST': '1',
            'Z50_EXMCU_CAPTURE_SYNC_TEST': '1', 'Z50_EXMCU_IMAGE_CONTROL_TEST': '1',
            'Z50_EXMCU_LV_START_ACK': '1', 'Z50_EXMCU_LV_VR_POLL': '1',
            'Z50_TIMER_CLOCK0_HZ': '50000000'})
s = Session(tag, firmware=Path(r'Z:\proshivka\mv10\apps\out\usbw\EG1630WO.BIN'), sd_image=sd_img,
            sd_writable=True, frame_video='synthetic', h264_model=True, lcd_live_bridge=True,
            copy_fill_model=True, device_env=env, output=out)
r = s.remote; res = {}
try:
    s.run_to(0x10035708, seconds=180)
    r.send('c'); time.sleep(30); r.sock.sendall(b'\x03'); r.sock.settimeout(5); r.receive()
    res['sdes_registry_c1806be0'] = r.memory(0xc1806be0, 0x20).hex()
    res['lv_lock'] = r.memory(0xc182c8dc, 4).hex()
    for irq, a in ISR.items(): assert r.command('Z0,%x,2' % a) == 'OK', irq
    hits = {k: 0 for k in ISR}; first = {}
    t0 = time.monotonic(); deadline = t0 + 25
    inv = {v: k for k, v in ISR.items()}
    while time.monotonic() < deadline:
        r.send('c'); r.sock.settimeout(max(.05, deadline - time.monotonic()))
        try: pkt = r.receive()
        except socket.timeout:
            r.sock.sendall(b'\x03'); r.sock.settimeout(5); r.receive(); break
        if 'thread:' in pkt: r.command('Hg' + pkt.split('thread:')[1].split(';')[0])
        pc = int(r.registers()['r15'], 16) & ~1
        irq = inv.get(pc)
        if irq is None: print('stop', hex(pc)); break
        hits[irq] += 1; first.setdefault(irq, round(time.monotonic() - t0, 2))
        r.command('z0,%x,2' % pc); r.send('s'); r.sock.settimeout(5); r.receive()
        if hits[irq] < 200: r.command('Z0,%x,2' % pc)
    res['isr_hits_25s'] = hits; res['first_hit_s'] = first
    print(json.dumps(res, indent=1))
    json.dump(res, open(rf'C:\tmp\z50-sessions\{tag}-isr.json', 'w'), indent=1)
finally:
    s.close(); discard_sd_copy(sd_img)
