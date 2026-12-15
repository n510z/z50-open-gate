"""linux-r35: r29c kernel/DTB (rampd=0, pgdump=1) + loader mode 'usbdom'."""
import hashlib
import shutil
import sys
from pathlib import Path

OUT = Path(r'Z:\proshivka\линукс\out')
REL, KIT = OUT / 'release-sapp2-r29c', OUT / 'linux-r35'
SCRATCH = Path(__file__).resolve().parent
SAPP = Path(r'Z:\proshivka\линукс\sapp')

shutil.copyfile(SCRATCH / 'test_r35_usbdom.py', SAPP / 'test_r35_usbdom.py')
if KIT.exists():
    sys.exit('linux-r35 exists already')
sys.path.insert(0, str(SAPP))
import build_sapp_linux as b  # noqa: E402
card = b.write_kit(REL, KIT, powerup='usbdom', kit='linux-r35')
s = (OUT / 'linux-r29c' / 'prepare-card.ps1').read_text(encoding='utf-8-sig').replace('linux-r29c', 'linux-r35')
(KIT / 'prepare-card.ps1').write_text(s, encoding='utf-8-sig')
for name, data in card.items():
    print(f'{name:12} {len(data):9} {hashlib.sha256(data).hexdigest()}')
