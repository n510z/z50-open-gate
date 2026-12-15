"""Multi-breakpoint trace of the LV start path (soft Z0 + one Z2 write watch)."""
import socket, struct, sys, time
from pathlib import Path
sys.path.insert(0, r'Z:\proshivka\emulator\emulator')
import boot_health, z50_input
from session_z50 import Session, sd_copy, discard_sd_copy

POINTS = {
    0x10145c5e: 'JOB',
    0x10145cbc: 'r10145cbc',
    0x10145cc6: 'r10145cc6',
    0x10145cd0: 'r10145cd0',
    0x10145cd6: 'r10145cd6',
    0x10145cf4: 'r10145cf4',
    0x10145d00: 'r10145d00',
    0x10145d04: 'r10145d04',
    0x10145d0e: 'r10145d0e',
    0x10145d18: 'r10145d18',
    0x10145d20: 'r10145d20',
    0x10145d2a: 'r10145d2a',
    0x10145d48: 'r10145d48',
    0x10145d62: 'r10145d62',
    0x10145d68: 'r10145d68',
    0x10145d78: 'r10145d78',
    0x10145d92: 'r10145d92',
    0x10145d9c: 'r10145d9c',
    0x10145daa: 'r10145daa',
    0x10145db0: 'r10145db0',
    0x10145dc0: 'r10145dc0',
    0x10145dc8: 'r10145dc8',
    0x10145de2: 'r10145de2',
    0x10145e04: 'r10145e04',
    0x10145e0a: 'r10145e0a',
    0x10145e12: 'r10145e12',
    0x10145e1c: 'r10145e1c',
    0x10145e24: 'r10145e24',
    0x10145e32: 'r10145e32',
    0x10145e3a: 'r10145e3a',
    0x10145e48: 'r10145e48',
    0x10145e4e: 'r10145e4e',
    0x10145e58: 'r10145e58',
    0x10145e66: 'r10145e66',
    0x10145e7e: 'r10145e7e',
    0x10145e88: 'r10145e88',
    0x10145e98: 'r10145e98',
    0x10145eac: 'r10145eac',
    0x10145eb6: 'r10145eb6',
    0x10145eba: 'r10145eba',
    0x10145ede: 'r10145ede',
    0x10145ee8: 'r10145ee8',
    0x10145f10: 'r10145f10',
    0x10145f18: 'r10145f18',
    0x10145f1c: 'r10145f1c',
    0x10145f3e: 'r10145f3e',
}
SEEN = set()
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
        key = (pc, hits.get(pc,0))
        if key not in SEEN and len(SEEN) < 260:
            SEEN.add(key)
            sm = r.memory(0xc18dd8f8, 4).hex()
            lv = r.memory(0xc23879a4, 2).hex()
            print(f'{el:6.1f}s {name} r0={regs["r0"]} r1={regs["r1"]} r2={regs["r2"]} lr={regs["r14"]} sm={sm} lvsvc={lv}', flush=True)
            if pc == 0x1005f31c: print('     slot=', r.memory(0xc2387e74 + 4*int(regs['r0'],16), 4).hex(), flush=True)
            if pc in (0x1013c8f4,0x101460e4,0x10075912,0x1007590c): print('     svc15 obj60/40=', r.memory(0xc18c05f8+0x60,4).hex(), r.memory(0xc18c05f8+0x40,4).hex(), flush=True)
            if pc == 0x102f3f74: print('     flag1=', r.memory(0xc20115b0, 4).hex(), flush=True)
        # step over the soft breakpoint
        r.command('z0,%x,2' % pc)
        r.send('s'); r.sock.settimeout(5); r.receive()
        if pc in POINTS and hits[pc] < 3000:
            r.command('Z0,%x,2' % pc)
    print('hit counts:', {POINTS.get(k, hex(k)): v for k, v in hits.items()})
    print('svc15 obj[0x60..0x68]=', r.memory(0xc18c05f8+0x60,8).hex(), 'obj[0..8]=', r.memory(0xc18c05f8,8).hex())
    print('final pwr', z50_input.power_state(s)[0], 'lv_lock', struct.unpack('<I', r.memory(WATCH, 4))[0],
          'lvsvc', r.memory(0xc23879a4, 2).hex(), 'sm', r.memory(0xc18dd8f8, 8).hex())
finally:
    s.close()
    discard_sd_copy(sd_img)













