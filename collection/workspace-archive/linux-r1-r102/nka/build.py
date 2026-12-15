"""Build a matched SD test set and an NKA menu application."""
import argparse
import shutil
import sys
import tempfile
import zlib
from pathlib import Path

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parents[1] / "emulator/tools"))
import build_nka

def build(output):
    source = here.parent / "out"
    assets = {"BOARD.DTB": source/"z50-bringup.dtb", "INITRD.GZ": source/"initramfs.cpio.gz",
              "DDRTEST.BIN": source/"sd-ddr-probe-v1/DDRTEST.BIN"}
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        rows = []
        for name, path in assets.items():
            data = path.read_bytes()
            rows.append(r'{"A:\\Z50LINUX\\NKATEST\\%s",%du,0x%08xu}' %
                        (name, len(data), zlib.crc32(data)))
        (work/"card_files.h").write_text(
            "static const struct { const char *path; uint32_t size,crc; } files[] = {"
            + ",".join(rows) + "};", encoding="ascii")
        build_nka.APPS["card"] = ([here/"card.c"], "card_main", "Z50SDTEST", ["-I"+str(work)])
        image, _ = build_nka.build_app("card")
        dest = output/"Z50LINUX"/"NKATEST"
        dest.mkdir(parents=True, exist_ok=True)
        for name,path in assets.items():
            shutil.copyfile(path,dest/name)
        (output/"SNAKE.NKA").write_bytes(image)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    build(parser.parse_args().output)
