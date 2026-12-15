"""S172j: dump T-Kernel interrupt table + GIC distributor state (fp-style IRQ table comparison)."""
import json, struct, sys, time
from pathlib import Path
sys.path.insert(0, r'Z:\proshivka\emulator\emulator')
import boot_health, z50_input
from session_z50 import Session, sd_copy, discard_sd_copy
tag = sys.argv[1] if len(sys.argv) > 1 else 's172-t49'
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
res = {}
def snap(label):
    ptr = struct.unpack('<I', r.memory(0xc1800024, 4))[0]
    tbl = r.memory(ptr, 0xe0 * 0x10) if ptr else b''
    d = dict(ptr=hex(ptr), table=tbl.hex())
    for name, a, n in (('isenabler', 0x2c001100, 0x20), ('ispendr', 0x2c001200, 0x20),
                       ('isactiver', 0x2c001300, 0x20), ('gicd_ctlr_typer', 0x2c001000, 8),
                       ('isp_irq', 0x20068200, 0x100)):
        try: d[name] = r.memory(a, n).hex()
        except ValueError as e: d[name] = 'ERR ' + str(e)
    d['lv_lock'] = r.memory(0xc182c8dc, 4).hex(); d['cm'] = r.memory(0xc18db25c, 1).hex()
    res[label] = d
    print(label, 'ptr', hex(ptr), 'en', d['isenabler'], 'pend', d['ispendr'], flush=True)
try:
    s.run_to(0x10035708, seconds=180)
    for k in range(4):
        r.send('c'); time.sleep(10); r.sock.sendall(b'\x03'); r.sock.settimeout(5); r.receive()
        snap(f't{(k+1)*10}')
    json.dump(res, open(rf'C:\tmp\z50-sessions\{tag}-irqtable.json', 'w'), indent=1); print('SAVED')
finally:
    s.close(); discard_sd_copy(sd_img)

