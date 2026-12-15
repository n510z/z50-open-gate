"""Build the LCD reference capture for the existing Z50 NKA menu."""
from pathlib import Path
import sys

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parents[1] / "emulator/tools"))
import build_nka

if __name__ == "__main__":
    build_nka.APPS["lcdref"] = ([here / "lcdref.c"], "lcdref_main", "LCDREF")
    image, _ = build_nka.build_app("lcdref")
    dest = here.parent / "out/lcdref/SNAKE.NKA"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(image)
    print(dest, len(image))
