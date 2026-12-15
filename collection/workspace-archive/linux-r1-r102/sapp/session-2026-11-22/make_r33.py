"""linux-r33: r29c kernel/DTB (rampd=0, pgdump=1) + loader mode 'clkstock'."""
import hashlib
import shutil
import sys
from pathlib import Path

OUT = Path(r'Z:\proshivka\линукс\out')
REL, KIT = OUT / 'release-sapp2-r29c', OUT / 'linux-r33'
SCRATCH = Path(__file__).resolve().parent
SAPP = Path(r'Z:\proshivka\линукс\sapp')

shutil.copyfile(SCRATCH / 'test_r33_clkstock.py', SAPP / 'test_r33_clkstock.py')
if KIT.exists():
    sys.exit('linux-r33 exists already')
sys.path.insert(0, str(SAPP))
import build_sapp_linux as b  # noqa: E402
card = b.write_kit(REL, KIT, powerup='clkstock', kit='linux-r33')
s = (OUT / 'linux-r29c' / 'prepare-card.ps1').read_text(encoding='utf-8-sig').replace('linux-r29c', 'linux-r33')
(KIT / 'prepare-card.ps1').write_text(s, encoding='utf-8-sig')
for name, data in card.items():
    print(f'{name:12} {len(data):9} {hashlib.sha256(data).hexdigest()}')
