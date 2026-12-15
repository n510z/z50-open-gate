"""Package a camera kernel with a measured placement map. Integers may be hex strings."""
import argparse
import hashlib
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROFILES = {"single": (1, 0xe0000000, 0x17000000),
            "smp": (2, 0xe0000000, 0x17000000),
            "full": (2, 0x80000000, 0x80000000),
            # SAPP path without the firmware DDR set-up: the loader's own DDR (resume-r5 scan)
            "sapp1": (1, 0xa0000000, 0x40000000),
            # sapp1 + core 1 from the boot ROM park loop (kernel z50-stages.c "nikon,z50-rom-park");
            # MPIDR 0xf00 measured on camera run 3 (2026-11-21), core 1 assumed 0xf01
            "sapp2": (2, 0xa0000000, 0x40000000)}

def num(value):
    return int(str(value), 0)

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def tree(profile, facts, sizes):
    cpus, start, length = PROFILES[profile]
    regions = []
    def add(name, base, size):
        end = base + size
        if size <= 0 or base < start or end > start + length:
            raise ValueError(f"{name}: outside profile DDR")
        for other, lo, hi in regions:
            if base < hi and lo < end:
                raise ValueError(f"{name} overlaps {other}")
        regions.append((name, base, end))
    if not facts.get("memory_survey", "").strip():
        raise ValueError("missing board memory survey reference")
    reservations = []
    for i, area in enumerate(facts["reserved"]):
        if not area["owner"].strip() or not area["evidence"].strip():
            raise ValueError("unidentified DDR owner")
        base, size = num(area["base"]), num(area["size"])
        add(f"reserved-{i}", base, size)
        reservations.append(f"region@{base:x} {{ reg = <{base:#x} {size:#x}>; no-map; }};")
    for name, size in sizes.items():
        base = num(facts["placement"][name])
        if base % 8:
            raise ValueError(f"{name}: unaligned")
        add(name, base, size)
    dts = (HERE/"z50-bringup.dts").read_text()
    dts = dts.replace("single CPU", profile).replace("memory@e0000000", f"memory@{start:x}")
    dts = dts.replace("0xe0000000 0x17000000", f"{start:#x} {length:#x}")
    root = ""
    if reservations:
        root += "reserved-memory { #address-cells=<1>; #size-cells=<1>; ranges; " + " ".join(reservations) + " };"
    if profile == "sapp2":
        nodes = ['enable-method="nikon,z50-rom-park";']
        nodes.extend(f'cpu@{v:x} {{ device_type="cpu"; compatible="arm,cortex-a7"; reg=<{v:#x}>; }};' for v in (0xf00, 0xf01))
        dts = re.sub(r'cpu@0 \{[^}]*\};', "\n".join(nodes), dts, count=1)
        dts = dts.replace("0x108","0x308")
        dts = dts.replace("clock-frequency = <48000000>;", "clock-frequency = <48000000>; nikon,z50-global-counter;", 1)
        root += ('z50-usb { compatible = "nikon,z50-usb-glue"; #address-cells = <1>; #size-cells = <1>; ranges; '
                 'usb@2aa00000 { compatible = "snps,dwc3"; reg = <0x2aa00000 0x10000>; interrupts = <0 204 4>; '
                 'dr_mode = "peripheral"; maximum-speed = "high-speed"; snps,dis_u3_susphy_quirk; snps,dis_u2_susphy_quirk; }; };')
        # no console=ttyGS0: while USB is not up it leaves init without /dev/console (camera run 7)
        root += ('framebuffer@dfc00000 { compatible = "simple-framebuffer"; reg = <0xdfc00000 0xa8c00>; '
                 'width = <720>; height = <480>; stride = <1440>; format = "r5g6b5"; };')
        root += ('z50-sd { compatible = "nikon,z50-sd-handover"; #address-cells = <1>; #size-cells = <1>; ranges; '
                 'mmc@2a100000 { compatible = "socionext,milbeaut-m10v-sdhci-3.0"; reg = <0x2a100000 0x1000>; '
                 'interrupts = <0 198 4>; bus-width = <4>; non-removable; no-1-8-v; cap-sd-highspeed; '
                 'max-frequency = <25000000>; disable-wp; no-sdio; no-mmc; }; };')
    elif cpus==2:
        ids = [num(v) for v in facts["mpidr_affinity"]]
        if len(ids)!=2 or len(set(ids))!=2 or any(not 0<=v<=0xffffff for v in ids) or [v & 255 for v in ids]!=[0,1]:
            raise ValueError("expected two measured ARM affinity IDs with slots 0 and 1")
        base = num(facts["smp_sram_base"])
        if base%4 or not 0<=base<=0xfffffff8 or not facts["smp_evidence"].strip():
            raise ValueError("missing or invalid measured two-slot SRAM resource")
        if base<start+length and start<base+8:
            raise ValueError("SMP SRAM overlaps profile DDR")
        root += f'smp-sram@{base:x} {{ compatible="socionext,milbeaut-smp-sram"; reg=<{base:#x} 8>; }};'
        nodes = ['enable-method="socionext,milbeaut-m10v-smp";']
        nodes.extend(f'cpu@{v:x} {{ device_type="cpu"; compatible="arm,cortex-a7"; reg=<{v:#x}>; }};' for v in ids)
        dts = re.sub(r'cpu@0 \{[^}]*\};',"\n".join(nodes),dts,count=1)
        dts = dts.replace("0x108","0x308")
    high = " z50.highbase=0xc0000000" if profile=="full" else ""
    dts = dts.replace("loglevel=7",f"loglevel=7 z50.testcpus={cpus}{high}")
    if profile in ("sapp1", "sapp2"):
        # card LED register for the kernel stage marks (kernel/z50-stage-led.patch);
        # z50log is a fixed-width placeholder the SAPP loader fills in (KERNLOG.BIN sectors)
        dts = dts.replace("loglevel=7", "loglevel=7 printk.devkmsg=on z50log=00000000,000,000 z50led=0x04282020")
    dev = facts.get("logdev")
    if dev:
        if not re.fullmatch(r"/dev/mmcblk\d+(p\d+)?",dev):
            raise ValueError("invalid SD device")
        dts = dts.replace("loglevel=7","loglevel=7 z50.logdev="+dev)
    seconds = facts.get("soak_seconds", 0)
    if seconds:
        if profile != "full" or not dev or type(seconds) is not int or not 1 <= seconds <= 3600:
            raise ValueError("soak requires full profile, logdev and 1..3600 seconds")
        dts = dts.replace("loglevel=7", f"loglevel=7 z50.soakseconds={seconds}")
    if "initramfs" in sizes:
        base = num(facts["placement"]["initramfs"])
        end = base + sizes["initramfs"]
        if end >= 1<<32:
            raise ValueError("initrd exclusive end cannot fit one DT address cell")
        dts = dts.replace("chosen {",f"chosen {{ linux,initrd-start=<{base:#x}>; linux,initrd-end=<{end:#x}>;")
    return dts.replace("    cpus {",root+"\n    cpus {"), regions

def package(a):
    facts=json.loads(a.measurements.read_text(encoding="utf-8-sig"))
    config=a.build/".config"
    flags=set(config.read_text().splitlines())
    for flag in "CPU_V7 ARCH_MILBEAUT_M10V SMP HIGHMEM BLK_DEV_INITRD RD_GZIP DEVTMPFS PROC_FS SYSFS ARM_ARCH_TIMER ARM_GIC PROC_PAGE_MONITOR EXFAT_FS VFAT_FS".split():
        if f"CONFIG_{flag}=y" not in flags:
            raise ValueError("missing built-in CONFIG_"+flag)
    for flag in ("HOTPLUG_CPU","SUSPEND"):
        if f"CONFIG_{flag}=y" in flags: raise ValueError("unexpected CONFIG_"+flag)
    zimage=a.build/"arch/arm/boot/zImage"
    if zimage.read_bytes()[36:40]!=bytes.fromhex("18286f01"):
        raise ValueError("invalid ARM zImage header")
    initrd=HERE/"out/initramfs.cpio.gz"
    # The BSS is absent from Image. Include it using the linked kernel map.
    symbols={}
    for line in (a.build/"System.map").read_text().splitlines():
        fields=line.split()
        if len(fields)==3 and fields[2] in ("_text","_end"):
            symbols[fields[2]]=int(fields[0],16)
    unpacked=symbols["_end"]-symbols["_text"]
    sizes={"zImage":zimage.stat().st_size,"kernel":unpacked,"initramfs":initrd.stat().st_size}
    if unpacked <= 0 or unpacked < (a.build/"arch/arm/boot/Image").stat().st_size:
        raise ValueError("unexpected expanded kernel footprint")
    if a.output.exists():raise FileExistsError(a.output)
    a.output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=a.output.parent) as tmp:
        dest=Path(tmp)/"bundle";dest.mkdir()
        dts,_=tree(a.profile,facts,sizes)
        if facts.get("logdev"):
            dts=dts.replace("loglevel=7","loglevel=7 z50.logsha256="+digest(initrd))
        (dest/"board.dts").write_text(dts,encoding="ascii")
        subprocess.run(["dtc","-I","dts","-O","dtb","-o",str(dest/"board.dtb"),str(dest/"board.dts")],check=True)
        sizes["dtb"]=(dest/"board.dtb").stat().st_size
        _,regions=tree(a.profile,facts,sizes)
        for src,name in [(zimage,"zImage"),(initrd,"initramfs.cpio.gz"),(config,"kernel.config"),(a.measurements,"measurements.json")]:
            shutil.copyfile(src,dest/name)
        manifest={"target":"nikon-z50","hardware_validation":"pending","profile":a.profile,
                  "kernel_revision":a.revision,"smp_patch_sha256":digest(HERE/"milbeaut-smp-bounds.patch"),
                  "kernel_stages_patch_sha256":digest(HERE/"kernel-stages.patch"),
                  "regions_end_exclusive":regions,"files":{p.name:{"bytes":p.stat().st_size,"sha256":digest(p)} for p in sorted(dest.iterdir())}}
        (dest/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
        dest.rename(a.output)

if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("profile",choices=PROFILES)
    for field in ("measurements","output","build"): ap.add_argument(field,type=Path)
    ap.add_argument("revision")
    package(ap.parse_args())
