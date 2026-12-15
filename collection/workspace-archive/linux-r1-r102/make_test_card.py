"""Create a temporary exFAT fixture for smoke.py in its isolated work directory."""
import sys
from pathlib import Path
work=Path.cwd()
card=work/"card"/"Z50LINUX"
if (work/"card.raw").exists() or not (card/"LOG.ENABLE").is_file():
    raise ValueError("expected a fresh smoke-test directory")
from FATtools import Volume
with (work/"card.raw").open("wb") as disk:
    disk.truncate(32<<20)
import subprocess
subprocess.run([sys.executable,"-c","from FATtools.scripts import mkfat; mkfat.call(mkfat.create_parser(parser_create_args=[]).parse_args())","-p","mbr","-t","exfat","card.raw"],check=True)
volume=Volume.vopen(str(work/"card.raw"),"r+b")
content=volume.mkdir("Z50LINUX")
for item in card.iterdir():
    handle=content.create(item.name)
    handle.write(item.read_bytes())
    handle.close()
if sys.argv[1]=="full":
    fill=volume.create("FILL")
    fill.write(bytes(volume.getdiskspace()[1]))
    fill.close()
    assert volume.getdiskspace()[1]==0
volume.flush()
volume.boot.stream.close()
