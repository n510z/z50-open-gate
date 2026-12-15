import struct
import sys
from pathlib import Path
from PIL import Image

sys.path.insert(0, r'Z:\proshivka\emulator\emulator')
import boot_health
import z50_input
from session_z50 import Session, sd_copy, discard_sd_copy

out = Path(r'C:\tmp\z50-sessions\s172-poll2')
out.mkdir(parents=True, exist_ok=True)
sd_img = sd_copy(Path(r'C:\tmp\sd-4gb.img'), 's172-poll3')

env = z50_input.shooting_env(full_battery=True, tft_normal=True)
env.update(boot_health.calibration_nor()[0])
env.update({
    'Z50_IMP_MODEL': '1',
    'Z50_SDES_MODEL': '1',
    'Z50_EXMCU_SERIAL_IDLE_TEST': '1',
    'Z50_EXMCU_CAPTURE_SYNC_TEST': '1',
    'Z50_EXMCU_IMAGE_CONTROL_TEST': '1',
    'Z50_EXMCU_LV_START_ACK': '1',
    'Z50_EXMCU_LV_VR_POLL': '1',
    'Z50_TIMER_CLOCK0_HZ': '50000000',
})

s = Session(
    's172-poll3',
    firmware=Path(r'Z:\proshivka\mv10\apps\out\usbw\EG1630WO.BIN'),
    sd_image=sd_img,
    sd_writable=True,
    frame_video='synthetic',
    h264_model=True,
    lcd_live_bridge=True,
    copy_fill_model=True,
    mipu_lut_model=True,
    mipu_lut_file=Path(r'Z:\proshivka\emulator\reports\s170-evidence\hncs_z50.mipulut'),
    device_env=env,
    output=out,
)
try:
    s.run_to(0x10035708, seconds=180)
    osd_ok = False
    for i in range(20):
        s.run_for(2.0)
        pwr = z50_input.power_state(s)
        lcd = z50_input.lcd(s)
        lv_lock = struct.unpack('<I', s.remote.memory(0xc182c8dc, 4))[0]
        s_lv = s.remote.memory(0xc23879a4, 4)
        s_pipe = s.remote.memory(0xc18dd8f8, 4)
        fc = s.remote.memory(0xc18c05fb, 1)[0]
        mp = s.remote.memory(0xc18c0609, 1)[0]
        if not osd_ok and pwr[0] == 4 and lcd['osd_on'] == '0x1':
            aa = int(lcd['osd_alpha'], 16)
            if aa >= 0xc0000000 and any(s.remote.memory(aa, 720 * 100)):
                osd_ok = True
        print(f't={i*2+2:2d}s pwr={pwr[0]} osd={int(osd_ok)} lv_lock={lv_lock} lv_svc={s_lv[0]:02x}/{s_lv[1]:02x} pipe=0x{s_pipe[1]:02x} fc={fc} mp={mp}', flush=True)
        q = s.remote.memory(0xc237f724, 0x14); import struct as _s; qcap, qcnt, qrd = _s.unpack_from('<III', q, 8)
        print(f'      svc15q cnt={qcnt}/{qcap} rd={qrd} svc15[0..8]={s.remote.memory(0xc18c05f8,8).hex()} ready60={s.remote.memory(0xc18c0658,4).hex()}', flush=True)
        print(f'      flag1={s.remote.memory(0xc20115b0,4).hex()} c80_44={s.remote.memory(0xc2387cc4,4).hex()} c80_0={s.remote.memory(0xc2387c80,8).hex()} lvsvc={s.remote.memory(0xc23879a4,8).hex()}', flush=True)

    for cand in ('gui-latest.ppm', 'lcd-latest.ppm'):
        if (s.graphics / cand).exists():
            Image.open(s.graphics / cand).save(out / '00-liveview.png')
            break

    if lv_lock == 0:
        print('=== AUTONOMOUS lv_lock == 0 ACHIEVED! Testing physical i key ===', flush=True)
        z50_input.live_key(s, 'i')
        for k in range(8):
            s.run_for(2.0)
            sub_i = s.remote.memory(0xc182c574, 1)[0]
            print(f'  i-key +{k*2+2:2d}s substate={sub_i}', flush=True)
        for cand in ('gui-latest.ppm', 'lcd-latest.ppm'):
            if (s.graphics / cand).exists():
                Image.open(s.graphics / cand).save(out / '01-autonomous-imenu.png')
                break
        if sub_i == 3:
            z50_input.live_key(s, 'i')
            s.run_for(3.0)
        print('=== Testing AUTONOMOUS physical REC key ===', flush=True)
        z50_input.live_key(s, 'rec')
        for k in range(6):
            s.run_for(2.0)
            fc2 = s.remote.memory(0xc18c05fb, 1)[0]
            mp2 = s.remote.memory(0xc18c0609, 1)[0]
            sub_r = s.remote.memory(0xc182c574, 1)[0]
            lv2 = struct.unpack('<I', s.remote.memory(0xc182c8dc, 4))[0]
            print(f'  rec +{k*2+2:2d}s sub={sub_r} lv_lock={lv2} fc={fc2} mp={mp2}', flush=True)
        for cand in ('gui-latest.ppm', 'lcd-latest.ppm'):
            if (s.graphics / cand).exists():
                Image.open(s.graphics / cand).save(out / '02-after-rec.png')
                break
finally:
    s.close()
    discard_sd_copy(sd_img)



