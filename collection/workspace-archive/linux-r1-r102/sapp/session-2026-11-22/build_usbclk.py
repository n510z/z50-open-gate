"""Build USBCLK.NKA with the project's NKA builder (emulator/tools/build_nka.py), app source in mv10/apps/usbclk."""
import hashlib
import shutil
import sys
from pathlib import Path

SCRATCH = Path(__file__).resolve().parent
APP = Path(r'Z:\proshivka\mv10\apps\usbclk')
APP.mkdir(exist_ok=True)
shutil.copyfile(SCRATCH / 'usbclk.c', APP / 'usbclk.c')
sys.path.insert(0, r'Z:\proshivka\emulator\tools')
import build_nka as b  # noqa: E402

b.APPS['usbclk'] = ([APP / 'usbclk.c'], 'usbclk_main', 'USBCLK')
data, info = b.build_app('usbclk')
out = APP / 'out'
out.mkdir(exist_ok=True)
(out / 'SNAKE.NKA').write_bytes(data)
print(info, len(data), hashlib.sha256(data).hexdigest())
