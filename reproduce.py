"""Run the published EMBER 3D LUT through the fitter and compare its reference metrics."""
from pathlib import Path
import json
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parent
# Compare the archived MOV metadata and registration results. No original clips required.
lab = root / "tools/og-coverage"
meta = json.loads((lab / "extract.json").read_text(encoding="utf8"))
reg = json.loads((lab / "register.json").read_text(encoding="utf8"))
rows = json.loads((lab / "bottom.json").read_text(encoding="utf8"))
if len(reg["clips"]) != 5 or meta["DSC_0094.MOV"]["coded"] != [3840, 2560]:
    raise SystemExit("Unexpected Open Gate reference measurements")
for name, clip in reg["clips"].items():
    dimensions = meta[name + ".MOV"]["coded"]
    if dimensions != clip["coded"] or dimensions != rows[name]["size"]:
        raise SystemExit(f"Dimension mismatch: {name}")
    x0, y0, x1, y1 = clip["rect_photo_px"]
    width, height = reg["photo_size"]
    area = (x1 - x0) * (y1 - y0) / (width * height)
    if abs(area - clip["coverage_area"]) > 0.0002:
        raise SystemExit(f"Coverage mismatch: {name}")
    print(name, dimensions, f"area={area:.4f}", f"NCC={clip['ncc']}")
print("GEOMETRY-PASS 5 recorded frame measurements")

with tempfile.TemporaryDirectory(prefix="ember-") as temp:
    subprocess.run([sys.executable, "-B", "tools/cube-fit/cube_fit.py",
                    "collection/releases/luts-and-sd-addons/cube-sources/EMBER.cube",
                    "--out", temp, "--no-png"], cwd=root, check=True)
    result = json.loads((Path(temp) / "EMBER-report.json").read_text(encoding="utf-8"))
    stats = result["stats"]["overall"]
    if (result["size"] != 33 or stats["n"] != 35937
            or not 0.77 < stats["median"] < 0.80 or not 2.74 < stats["p95"] < 2.78
            or result["matrix_rgb_1024"] != [[855, 175, -6], [22, 997, 4], [15, 64, 945]]):
        raise SystemExit("FAIL: colour fit differs from the EMBER reference")
    print("EMBER-PASS 35937 samples, RGB matrix and colour errors checked")
