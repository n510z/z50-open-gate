"""Multi-breakpoint trace of the LV start path (soft Z0 + one Z2 write watch)."""
import socket, struct, sys, time
from pathlib import Path
sys.path.insert(0, r'Z:\proshivka\emulator\emulator')
import boot_health, z50_input
from session_z50 import Session, sd_copy, discard_sd_copy

POINTS = {
    0x1009a114: 'scrLV',
}
WATCH = 0xc182c8dc
tag = sys.argv[1] if len(sys.argv) > 1 else 's172-trace'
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
r = s.remote
hits = {}
try:
    s.run_to(0x10035708, seconds=180)
    for a in POINTS:
        assert r.command('Z0,%x,2' % a) == 'OK', hex(a)
    pass
    t0 = time.monotonic(); deadline = t0 + float(sys.argv[2] if len(sys.argv) > 2 else 70)
    while time.monotonic() < deadline:
        r.send('c')
        r.sock.settimeout(max(.05, deadline - time.monotonic()))
        try:
            packet = r.receive()
        except socket.timeout:
            r.sock.sendall(b'\x03'); r.sock.settimeout(5); packet = r.receive()
            break
        if 'thread:' in packet:
            r.command('Hg' + packet.split('thread:')[1].split(';')[0])
        regs = r.registers()
        pc = int(regs['r15'], 16) & ~1
        el = time.monotonic() - t0
        if 'watch' in packet:
            val = struct.unpack('<I', r.memory(WATCH, 4))[0]
            print(f'{el:6.1f}s WATCH lv_lock={val} pc={pc:#x} lr={regs["r14"]}', flush=True)
            continue
        name = POINTS.get(pc, f'stop@{pc:#x}')
        hits[pc] = hits.get(pc, 0) + 1
        key=(pc, regs['r0']+' lr='+regs['r14'], r.memory(0xc23879b0,2).hex(), r.memory(int(regs['r1'],16),4).hex() if int(regs['r1'],16)>=0xc0000000 else regs['r1'])
        hits[key]=hits.get(key,0)+1
        if hits[key] <= 4:
            sm = 'cm=%s lvsub=%s s15_25=%s' % (r.memory(0xc18db25c,1).hex(), r.memory(0xc23879b0,4).hex(), r.memory(0xc18c061d,1).hex())
            lv = r.memory(0xc23879a4, 2).hex()
            print(f'{el:6.1f}s {name} r0={regs["r0"]} r1={regs["r1"]} r2={regs["r2"]} lr={regs["r14"]} sm={sm} lvsvc={lv}', flush=True)
            if pc == 0x1005f31c: print('     slot=', r.memory(0xc2387e74 + 4*int(regs['r0'],16), 4).hex(), flush=True)
            if pc in (0x1013c8f4,0x101460e4,0x10075912,0x1007590c): print('     svc15 obj60/40=', r.memory(0xc18c05f8+0x60,4).hex(), r.memory(0xc18c05f8+0x40,4).hex(), flush=True)
            if pc == 0x102f3f74: print('     flag1=', r.memory(0xc20115b0, 4).hex(), flush=True)
        # step over the soft breakpoint
        r.command('z0,%x,2' % pc)
        r.send('s'); r.sock.settimeout(5); r.receive()
        if pc in POINTS and hits[pc] < 100000:
            r.command('Z0,%x,2' % pc)
    print('hit counts:', {str(k): v for k, v in hits.items() if not isinstance(k, tuple)})
    print('keys:', {(POINTS.get(k[0], hex(k[0])), k[1]): v for k, v in hits.items() if isinstance(k, tuple)})
    tb = r.memory(0xc23879a4, 0x14)
    VT = {}
    for p in (0x11d28afc,0x11d28be4,0x11d28d10,0x11d28dfc,0x11d28ee4,0x11d28fcc,0x11d290dc,0x11d291c4,0x11d292d8):
        for k in range(0,0x60,4): VT[p-0x48-k] = (p, k)
    import struct as _st
    found = {}
    for base in range(0xc1800000, 0xc2900000, 0x8000):
        try: blk = r.memory(base, 0x8000)
        except Exception as e: continue
        for o in range(0, len(blk), 4):
            v = _st.unpack_from('<I', blk, o)[0]
            if v in VT: found.setdefault(v, []).append(hex(base+o))
    for v, lst in sorted(found.items()): print('VTREF', hex(v), VT[v], lst[:8], flush=True)
    print('VTSCAN done', len(found), flush=True)
    print('LVC', r.memory(0xc2388660,0x60).hex()); print('lvsvc a4..b8', tb.hex(), 'cm', r.memory(0xc18db25c,1).hex(), 's15_25', r.memory(0xc18c061d,1).hex())
    print('final pwr', z50_input.power_state(s)[0], 'lv_lock', struct.unpack('<I', r.memory(WATCH, 4))[0],
          'lvsvc', r.memory(0xc23879a4, 2).hex(), 'sm', r.memory(0xc18dd8f8, 8).hex())
finally:
    s.close()
    discard_sd_copy(sd_img)


























