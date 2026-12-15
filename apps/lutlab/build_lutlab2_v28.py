"""Build LUTLAB 2.8->v28 (video tone curves: Log, looks, .cube, LUT FROM ZERO) with the project's NKA builder
build_nka.py — a workspace-only dependency (not included): point the Z50_EMU_TOOLS environment
variable at the emulator tools folder that contains it. Run lutlab/make_luts.py first: it makes
lutlab/lut_builtin.h. Usage: python build_lutlab2_v28.py [output]
(default: apps/out/lutlab2_v28/SNAKE.NKA, the name the camera loader wants)"""
import hashlib, json, os, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent          # apps/lutlab
sys.dont_write_bytecode = True
EMU_TOOLS = os.environ.get('Z50_EMU_TOOLS', '')
if not EMU_TOOLS or not Path(EMU_TOOLS).is_dir():
    raise SystemExit('workspace-only dependency (not included): build_nka.py — set Z50_EMU_TOOLS '
                     'to the emulator tools folder that contains it')
sys.path.insert(0, EMU_TOOLS)
import build_nka
build_nka.APPS['lutlab2_v28'] = ([HERE/'lutlab2_v28.c'], 'lutlab_main', 'LUTLAB')
data, info = build_nka.build_app('lutlab2_v28')
out = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent/'out'/'lutlab2_v28'/'SNAKE.NKA'
out.parent.mkdir(parents=True, exist_ok=True)
out.write_bytes(data)
print(json.dumps(dict(file=str(out), bytes=len(data), sha256=hashlib.sha256(data).hexdigest(), **info)))
