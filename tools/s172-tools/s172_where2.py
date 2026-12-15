import struct, sys
from pathlib import Path
sys.path.insert(0, r'Z:\proshivka\emulator\emulator')
import boot_health, z50_input
from session_z50 import Session, sd_copy, discard_sd_copy

out = Path(r'C:\tmp\z50-sessions\s172-where'); out.mkdir(parents=True, exist_ok=True)
sd_img = sd_copy(Path(r'C:\tmp\sd-4gb.img'), 's172-where')
env = z50_input.shooting_env(full_battery=True, tft_normal=True)
env.update(boot_health.calibration_nor()[0])
env.update({'Z50_IMP_MODEL': '1', 'Z50_SDES_MODEL': '1', 'Z50_EXMCU_SERIAL_IDLE_TEST': '1',
            'Z50_EXMCU_CAPTURE_SYNC_TEST': '1', 'Z50_EXMCU_IMAGE_CONTROL_TEST': '1',
            'Z50_EXMCU_LV_START_ACK': '1', 'Z50_EXMCU_LV_VR_POLL': sys.argv[1] if len(sys.argv) > 1 else '1',
            'Z50_TIMER_CLOCK0_HZ': '50000000'})
s = Session('s172-where', firmware=Path(r'Z:\proshivka\mv10\apps\out\usbw\EG1630WO.BIN'), sd_image=sd_img,
            sd_writable=True, frame_video='synthetic', h264_model=True, lcd_live_bridge=True,
            copy_fill_model=True, device_env=env, output=out)

def m(a, n):
    return s.remote.memory(a, n)

def dump(tag):
    pipe = m(0xc18dd8f8, 0x40)
    print(f'[{tag}] pwr={z50_input.power_state(s)[0]} lv_lock={struct.unpack("<I", m(0xc182c8dc, 4))[0]} '
          f'lv_svc={m(0xc23879a4, 2).hex()} pipe={pipe[:8].hex()} cb={struct.unpack("<I", pipe[0x3c:0x40])[0]:#x}', flush=True)
    st = m(0xc292a34c, 0x20)
    ctx = m(0xc292a510, 0x120)
    print(f'   a34c: {st.hex()}  state18={st[0x18]} r1c={struct.unpack("<I", st[0x1c:0x20])[0]}')
    print(f'   a510: 0c={ctx[0xc]} 20={ctx[0x20]} 48={ctx[0x48]} b8={ctx[0xb8]} c8={ctx[0xc8]} 10f={ctx[0x10f]} 114={ctx[0x114]}')
    print(f'   shadow 00..2f: {m(0xc292c933, 0x30).hex()}')

try:
    for name, a, sec in (('step12_send_0x100d6ad8', 0x100d6ad8, 200), ('svc_cb_0x100d6a0a', 0x100d6a0a, 40),
                         ('lv_req_0x1008458e', 0x1008458e, 20), ('raw_0x10086346', 0x10086346, 20)):
        try:
            s.run_to(a, seconds=sec)
            r = s.remote.registers()
            print(f'HIT {name} r0={r["r0"]} r1={r["r1"]} r2={r["r2"]} lr={r["r14"]}', flush=True)
            dump(name)
            if a == 0x100d6ad8:
                print('   msg:', m(int(r['r0'], 16), 0x40).hex(), flush=True)
        except Exception as exc:
            print(f'MISS {name}: {str(exc)[:80]}', flush=True)
            try:
                s.remote.command('z1,%x,2' % a)
            except Exception:
                pass
    dump('end')
finally:
    s.close()
    discard_sd_copy(sd_img)
