"""S173 t51: opt-in per-frame FE/PPC ISP interrupt model (Z50_PPC_FRAME_MODEL=1) + sub-flags.

Based on s172_trace50.py (same firmware/env). Configs (argv[1]):
  base   : no PPC model (control, same binary)
  ppc    : Z50_PPC_FRAME_MODEL=1
  sdes   : + Z50_PPC_FRAME_SDES=1
  bank7  : + Z50_PPC_FRAME_SDES=1 + Z50_PPC_FRAME_BANK7=1
  ppcb7  : + Z50_PPC_FRAME_BANK7=1 (no SDES)
Phase A (no breakpoints): sample RAM every 2 s wall for 40 s after checkpoint 0x10035708.
Phase B: count ISR / callback breakpoint hits for 20 s wall.
Then: grep devices.log for model / unmodeled / abort lines. JSON -> C:\\tmp\\z50-sessions\\s173-t51-<cfg>.json
"""
import json, re, socket, struct, sys, time
from pathlib import Path
sys.path.insert(0, r'Z:\proshivka\emulator\emulator')
import boot_health, z50_input
from session_z50 import Session, sd_copy, discard_sd_copy

BP = {'isr86': 0x1011740a, 'isr87': 0x101173e0, 'isr88': 0x101173cc, 'isr89': 0x100d92fe, 'isr90': 0x100d92e4,
      'isr91': 0x100d92a2, 'isr92': 0x100d928a, 'isr93': 0x100d924c, 'isr94': 0x10116b3e, 'isr95': 0x10116aec,
      'isr96': 0x10116a86, 'isr97': 0x10116a22, 'isr99': 0x1011078c, 'isr101': 0x1018c1c0, 'isr103': 0x1008f372,
      'dec94_101165e0': 0x101165e0, 'cb92_10109303': 0x10109302}
cfg = sys.argv[1] if len(sys.argv) > 1 else 'ppc'
extra = {'base': {}, 'ppc': {'Z50_PPC_FRAME_MODEL': '1'},
         'sdes': {'Z50_PPC_FRAME_MODEL': '1', 'Z50_PPC_FRAME_SDES': '1'},
         'bank7': {'Z50_PPC_FRAME_MODEL': '1', 'Z50_PPC_FRAME_SDES': '1', 'Z50_PPC_FRAME_BANK7': '1'},
         'ppcb7': {'Z50_PPC_FRAME_MODEL': '1', 'Z50_PPC_FRAME_BANK7': '1'}}[cfg]
tag = f's173-t51-{cfg}'
out = Path(rf'C:\tmp\z50-sessions\{tag}'); out.mkdir(parents=True, exist_ok=True)
sd_img = sd_copy(Path(r'C:\tmp\sd-4gb.img'), tag)
env = z50_input.shooting_env(full_battery=True, tft_normal=True)
env.update(boot_health.calibration_nor()[0])
env.update({'Z50_IMP_MODEL': '1', 'Z50_SDES_MODEL': '1', 'Z50_EXMCU_SERIAL_IDLE_TEST': '1',
            'Z50_EXMCU_CAPTURE_SYNC_TEST': '1', 'Z50_EXMCU_IMAGE_CONTROL_TEST': '1',
            'Z50_EXMCU_LV_START_ACK': '1', 'Z50_EXMCU_LV_VR_POLL': '1',
            'Z50_TIMER_CLOCK0_HZ': '50000000'})
env.update(extra)
s = Session(tag, firmware=Path(r'Z:\proshivka\mv10\apps\out\usbw\EG1630WO.BIN'), sd_image=sd_img,
            sd_writable=True, frame_video='synthetic', h264_model=True, lcd_live_bridge=True,
            copy_fill_model=True, device_env=env, output=out)
r = s.remote
res = dict(config=cfg, extra_env=extra, samples=[], qemu=s.provenance.get('qemu') if isinstance(s.provenance, dict) else None)


def u32(a): return struct.unpack('<I', r.memory(a, 4))[0]


def sample(t):
    d = dict(t=t, lv_lock=u32(0xc182c8dc), startlv_pipe=r.memory(0xc18dd8f8, 0x10).hex(),
             startlv_step=r.memory(0xc18dd8f8, 2)[1], startlv_cb3c=hex(u32(0xc18dd8f8 + 0x3c)),
             mode_fc_c18c05fb=r.memory(0xc18c05fb, 1)[0], movie_prep_c18c0609=r.memory(0xc18c0609, 1)[0],
             event_flags1_c20115b0=r.memory(0xc20115b0, 4).hex(), lvsvc_c23879a4=r.memory(0xc23879a4, 8).hex(),
             flag_c296e85c=hex(u32(0xc296e85c)))
    res['samples'].append(d)
    print(json.dumps(d), flush=True)


try:
    t_boot = time.monotonic()
    s.run_to(0x10035708, seconds=180)
    res['checkpoint_wall_s'] = round(time.monotonic() - t_boot, 1)
    sample(0)
    for i in range(20):
        s.run_for(2.0)
        sample((i + 1) * 2)
    res['sdes_registry_c1806be0'] = r.memory(0xc1806be0, 0x20).hex()
    for name, a in BP.items():
        assert r.command('Z0,%x,2' % a) == 'OK', name
    hits = {k: 0 for k in BP}; first = {}
    inv = {v: k for k, v in BP.items()}
    t0 = time.monotonic(); deadline = t0 + 20
    stop_other = None
    while time.monotonic() < deadline:
        r.send('c'); r.sock.settimeout(max(.05, deadline - time.monotonic()))
        try: pkt = r.receive()
        except socket.timeout:
            r.sock.sendall(b'\x03'); r.sock.settimeout(5); r.receive(); break
        if 'thread:' in pkt: r.command('Hg' + pkt.split('thread:')[1].split(';')[0])
        pc = int(r.registers()['r15'], 16) & ~1
        name = inv.get(pc)
        if name is None:
            if pkt.startswith('T02'):
                continue
            stop_other = dict(packet=pkt, pc=hex(pc)); print('stop', pkt, hex(pc)); break
        hits[name] += 1; first.setdefault(name, round(time.monotonic() - t0, 2))
        r.command('z0,%x,2' % pc); r.send('s'); r.sock.settimeout(5); r.receive()
        if hits[name] < 200: r.command('Z0,%x,2' % pc)
    for a in BP.values(): r.command('z0,%x,2' % a)
    res['bp_hits_20s'] = hits; res['bp_first_hit_s'] = first; res['bp_stop_other'] = stop_other
    res['bp_cap_note'] = 'per-breakpoint count capped at 200 (breakpoint removed after 200th hit)'
    sample(-1)
finally:
    s.close(); discard_sd_copy(sd_img)
    log = (out / 'devices.log').read_text(encoding='utf-8', errors='replace').splitlines()
    pats = ['Z50_PPC_FRAME_MODEL', 'Z50_PPC_FRAME_START', 'Z50_PPC_FRAME_STOP', 'Z50_PPC_FRAME seq',
            'Z50_PPC_FRAME_SDES ', 'Z50_PPC_FRAME_SDES_SKIPPED', 'Z50_SDES_ARMED', 'Z50_SDES_MODE_REQUEST',
            'Z50_SDES_MODE_COMPLETE', 'Z50_SDES_SEQUENCE', 'Z50_LAB_UNMODELED', 'UNMODELED', 'Z50_DEBUG_UNMAPPED',
            'abort', 'Data Abort', 'Prefetch', 'exception', 'Z50_ISP_STOP', 'Z50_CAPTURE_DRAINED', 'Z50_SEQUENCE_STOP',
            'Z50_RESIZER', 'Z50_IMP', 'hypothesis=1']
    res['log_counts'] = {p: sum(p in l for l in log) for p in pats}
    keep = [l for l in log if any(k in l for k in ('Z50_PPC_FRAME_START', 'Z50_PPC_FRAME_STOP', 'Z50_PPC_FRAME_MODEL',
                                                     'UNMODELED', 'abort', 'Abort', 'Z50_SDES_ARMED', 'Z50_SDES_MODE'))]
    res['log_key_lines'] = keep[:80]
    res['log_ppc_first'] = [l for l in log if 'Z50_PPC_FRAME' in l][:20]
    res['log_tail'] = log[-25:]
    Path(rf'C:\tmp\z50-sessions\{tag}.json').write_text(json.dumps(res, indent=1), encoding='utf-8')
    print(json.dumps({k: res.get(k) for k in ('bp_hits_20s', 'log_counts')}, indent=1))
