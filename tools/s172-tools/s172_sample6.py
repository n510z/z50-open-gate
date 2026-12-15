"""Multi-breakpoint trace of the LV start path (soft Z0 + one Z2 write watch)."""
import socket, struct, sys, time
from pathlib import Path
sys.path.insert(0, r'Z:\proshivka\emulator\emulator')
import boot_health, z50_input
from session_z50 import Session, sd_copy, discard_sd_copy

POINTS = {

    0x10145c5e: 'JOB',
    0x10145e66: 'JOBEND',
    0x10035e6c: 'k5e6c', 0x10035e94: 'k5e94', 0x10036090: 'k6090', 0x1003630c: 'k630c', 0x10036334: 'k6334', 0x10036440: 'k6440', 0x100364dc: 'k64dc', 0x10036528: 'k6528',
}
HELD = {}
import collections
SAMPLES = collections.Counter()
in_job = [False]
job_sp = [0]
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
        r.sock.settimeout(5 if in_job[0] else max(.05, deadline - time.monotonic()))
        try:
            packet = r.receive()
        except socket.timeout:
            r.sock.sendall(b'\x03'); r.sock.settimeout(5); packet = r.receive()
            if not in_job[0]: break
            regs = r.registers()
            SAMPLES[(regs['r15'], regs['r14'])] += 1
            continue
        regs = r.registers()
        pc = int(regs['r15'], 16) & ~1
        el = time.monotonic() - t0
        hits[pc] = hits.get(pc, 0) + 1
        sp = int(regs['r13'], 16)
        if pc == 0x10145c5e: job_sp[0] = sp
        if in_job[0] and pc not in (0x10145c5e, 0x10145e66) and job_sp[0] - 0x3000 < sp <= job_sp[0]: SAMPLES[(POINTS.get(pc, hex(pc)), regs['r0'], regs['r1'], regs['r2'], regs['r14'])] += 1
        if pc == 0x10145c5e: in_job[0] = True
        if pc == 0x10145e66: in_job[0] = False
        r.command('z0,%x,2' % pc)
        r.send('s'); r.sock.settimeout(5); r.receive()
        if pc in POINTS: r.command('Z0,%x,2' % pc)
    for k, v in SAMPLES.most_common(40): print(v, k)
    print('hit counts:', {POINTS.get(k, hex(k)): v for k, v in hits.items()})
    print('svc15 obj[0x60..0x68]=', r.memory(0xc18c05f8+0x60,8).hex(), 'obj[0..8]=', r.memory(0xc18c05f8,8).hex())
    print('final pwr', z50_input.power_state(s)[0], 'lv_lock', struct.unpack('<I', r.memory(WATCH, 4))[0],
          'lvsvc', r.memory(0xc23879a4, 2).hex(), 'sm', r.memory(0xc18dd8f8, 8).hex())
finally:
    s.close()
    discard_sd_copy(sd_img)





















