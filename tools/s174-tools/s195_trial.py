"""Reversible S195 Z50 USBW 148 hardware trial. Run from the workspace root.

Keep the camera stationary in idle video mode with a card. Only the firmware
constructs the four subregions, including at REC and STOP. No flash writes.
This is a hardware experiment. Avoid all concurrent USB sessions.
"""

import argparse
import json
import struct
import sys
from pathlib import Path

ev = Path("emulator/reports/s191-evidence")
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--camera", action="store_true", required=True)
    parser.add_argument("name", help="New directory name under the selected trial's evidence directory")
    parser.add_argument("mode", choices=["check", "pair", "minute", "split", "split-minute",
                                         "w4", "w2", "w2-minute", "field", "field-minute",
                                         "guard", "guard-minute"])
    args = parser.parse_args()
    if not args.name.replace("-", "").isalnum() or not ev.is_dir():
        parser.error("Run from project root and specify a new alphanumeric label")
    mode = args.mode.removesuffix("-minute")
    # Evidence generation, crop height, IMP X/Y and pyramid quarter height.
    presets = {
        "w4": (197, 2652, 8, 4, 666),
        "w2": (197, 2656, 8, 2, 668),
        "field": (198, 2660, 4, 2, 670),
        "guard": (199, 2656, 4, 2, 670),
    }
    wide = mode in presets
    stage, ch, impx, impy, q = presets.get(mode, (195, 2652, 10, 4, 666))
    split = wide or args.mode.startswith("split")
    folder = ev.parent / f"s{stage}-evidence" / args.name
    opts = ["--impy", "4", "--adjacent-stop"]
    takes = [(mode, ["--impy", str(impy), "--wide"], 60 if args.mode.endswith("-minute") else 6)] if wide else {
        "check": [],
        "pair": [("p660", opts, 6), ("p666", opts, 6)],
        "minute": [("p666", opts, 60)],
        "split": [("p666", opts + ["--split-stop"], 6)],
        "split-minute": [("p666", opts + ["--split-stop"], 60)],
    }[args.mode]
    import runpy
    import time

    sys.path.insert(0, "mv10/apps/live")
    import c2
    import livecore as lc
    from s181_storage import storage
    if wide:
        from s190_uhd import LIVE_ROWS, FIELD_LAB, GUARD_LAB
        row = LIVE_ROWS[{"field": FIELD_LAB, "guard": GUARD_LAB}.get(mode, "c2-live-" + mode)]
        x, width, origin = c2.WIDE_PRESETS[ch, impy, q]
        if origin != impx or row != (4000, 2688, x, 8, width, ch, width, ch):
            raise ValueError("trial geometry differs from the guest")

    d = ev.parent / "s195-evidence"

    def handles(cam):
        raw, resp = cam.read(0x1007, (0xFFFFFFFF, 0, 0))
        if resp[0] != 0x2001:
            raise ValueError(resp)
        (cnt,) = struct.unpack_from("<I", raw)
        return set(struct.unpack_from("<%dI" % cnt, raw, 4))

    def camera():
        return lc.WpdCamera(require_vid="vid_04b0&pid_0444")

    def verify(cam):
        info = cam.device_info()
        if info["model"].strip() != "Z 50" or info["version"] != "V2.60":
            raise ValueError("device")
        c = lc.Cam(cam)
        if (
            c.prop(0xD1A6) != 1
            or c.identity() != dict(version=148, movie_gate=1)
            or c.word(0x11387FF0) != 0x11E18609
        ):
            raise ValueError("build")
        return c

    def status(c):
        return dict(
            size=c.prop(0xD0A0),
            app=c.prop(0xD1F0),
            gate=c.prop(0xD1A6),
            req=c.word(0xD0395EC0),
            act=c.word(0xD0395EC4),
            tg=c.word(0x2006123C),
            ready=c.word(0xC18C0658),
            pool1=c.words(c2.RUNTIME + 0x1B * 0x68, 4),
            pool2=c.words(c2.RUNTIME + 0x2D * 0x68, 4),
            ring=c.word(lc.alias(0x100AE42C)),
            pyr=[c.word(lc.alias(a)) for a in c2.PYR_LITS],
        )

    def idle(c):
        if c.word(0xC18C0658) != 3 or c.word(0xC18C0608) & 0xFF00 or c.word(0xC24DFB0C):
            raise RuntimeError("busy")

    sys.path.insert(0, "open+lut/s174-tools")
    from s193_pool import RUNTIME, probe, layout_for

    def dump(c):
        p = probe(c.words)
        p.update(
            active=c.word(RUNTIME + 100),
            base=c.word(0xC261EE44),
            flags=c.words(0xC18DBA88, 4),
            table=c.words(0xC1F210A4, 14),
            slot=c.word(0x10125C50),
            mode=c.word(0xC261EF00) & 255,
        )
        return p

    def save(name, data):
        (folder / (name + ".json")).write_text(json.dumps(data, indent=2), encoding="utf8")

    def toggle(c, n):
        c.set_prop(0xD0A0, 7)
        time.sleep(3)
        c.set_prop(0xD0A0, n)
        time.sleep(3)

    def check(c):
        idle(c)
        if (
            c.prop(0x5001) < 25
            or c.prop(0xD1A2) != 0
            or lc.load_state()["applied"]
            or c2.HOLD.exists()
            or c.word(lc.P) == lc.P_MAGIC
        ):
            raise ValueError("not ready")

    def validate(a, b):
        return all(a[k] == b[k] for k in a if k not in ("pool1", "pool2")) and all(
            a[k][1:] == b[k][1:] for k in ("pool1", "pool2")
        )

    folder.mkdir(parents=True)
    with camera() as cam:
        c = verify(cam)
        check(c)
        before = status(c)
        save("before", before)
        save("idle", dump(c))
        print("before", before)
        if split:
            save("preview", lc.wait_preview(c))
        if (
            before["size"] != 0
            or before["app"] != 0
            or before["tg"] != 3174
            or before["req"] != before["act"]
            or before["pyr"] != [c2.PYR_LO] * 2
            or before["ring"] != 0x213CB929
            or storage(cam)[0]["free"] < 3000000000
        ):
            raise ValueError("initial state")
    real = lc.Cam.write
    undo = {}

    def remember(self, a, data):
        if a not in undo:
            undo[a] = self.read(a, len(data))
            save("layout-undo", {hex(k): v.hex() for k, v in undo.items()})
        real(self, a, data)

    from s195_switch import Trial, check_layout

    trial = None

    def to_size(n):
        c.set_prop(0xD0A0, n)
        time.sleep(3)
        check(c)

    observe = c2.during

    def inspect(c):
        ptrs = [c.word(lc.alias(a)) for a in c2.PYR_LITS]
        if ptrs != [c2.PYR_RAM] * 2:
            raise ValueError("unexpected pyramid")
        q, e = (struct.unpack("<2H", c.read(ptrs[0] + off, 4)) for off in (0x64, 0xDC))
        taken = observe(c)
        if wide:
            taken["rectangles"] = [c.words(a + 0x400, 4) for a in (0x20380000, 0x203C0000)]
        taken.update(
            pool=dump(c),
            imp=[c.words(a + 0x360, 32) for a in [0x20380000, 0x203C0000]],
            pools=[c.words(c2.RUNTIME + j * 0x68, 8) for j in range(81)],
        )
        return dict(taken, pyramid=dict(source=hex(ptrs[0]), q=q, e=e), tg=c.word(0x2006123C))

    c2.during = inspect
    try:
        sys.argv = ["live_layout.py", "--no-take"]
        lc.Cam.write = remember
        try:
            runpy.run_path("mv10/apps/live/live_layout.py", run_name="__main__")
        finally:
            lc.Cam.write = real
        with camera() as cam:
            c = verify(cam)
            check(c)
            cur = status(c)
            if cur["pool1"][3] != 0x146D000 or cur["pool2"][2] != 0x25464000:
                raise ValueError("layout")
            c.write(0xD0395EC0, b"OGT1")
            to_size(7)
            trial = Trial(c, lc.alias, save, to_size, q)
            trial.prepare()
            opened = status(c)
            save("open", opened)
            save("opened", dump(c))
            print("open", opened)
            if opened["tg"] != 3780 or opened["act"] != 0x3154474F or opened["size"] != 1:
                raise ValueError("gate")
        for name, extra, sec in takes:
            with camera() as cam:
                c = verify(cam)
                check(c)
                if not validate(opened, status(c)):
                    raise ValueError("changed state")
                check_layout(c, 3, True, q)
                prev = handles(cam)
            dest = folder / name
            dest.mkdir()
            lc.REPORTS = dest
            sys.argv = [
                "c2.py",
                "b",
                "--ref1",
                "0xF236B000",
                "--d0a0",
                "1",
                "--start",
                "26",
                "--ch",
                str(ch),
                "--pyr",
                ("660" if name == "p660" else str(q)),
                "--seconds",
                str(sec),
            ] + extra
            print("take", name, flush=True)
            c2.main()
            time.sleep(2)
            with camera() as cam:
                c = verify(cam)
                check(c)
                new = handles(cam) - prev
                state = status(c)
                save(name + "-stopped", dump(c))
                save(name, dict(state=state, handles=sorted(new), battery=c.prop(0x5001)))
                print("new", name, new, "ready", state["ready"], flush=True)
                if len(new) != 1 or not validate(opened, state):
                    raise ValueError("check completed take")
                check_layout(c, 3, True, q)
                rep = json.loads(next(dest.glob("*-c2b-*.json")).read_bytes())
                desc = layout_for(q)
                if rep["during"]["pool"]["region"][:5] != [0x1220000, desc[4], desc[1], desc[2], 4]:
                    raise ValueError("region lost during REC")
                if wide:
                    rec = rep["snaps"]["rec_1.5s"]
                    pyr = rep["during"]["pyramid"]
                    if (tuple(int(v,16) for v in rec["isp_row5"]) != row
                            or pyr["q"] != [1000,q] or pyr["e"] != [500,q//2]
                            or rep["during"]["coded"] != [3840,2560]):
                        raise ValueError("unexpected active crop, pyramid or encoder size")
                    for unit in rep["during"]["rectangles"]:
                        if (unit[0],unit[3]) != ((impy<<16)|(row[5]+4), ((row[4]+4)<<16)|impx):
                            raise ValueError("unexpected IMP origin or rectangle")
                if (
                    rep["steps"]["stop"] != "0x2001"
                    or rep["steps"]["start"] != "0x2001"
                    or c.word(lc.P) != 0
                    or (split and not rep["steps"].get("preview_return"))
                ):
                    raise ValueError("stop")
                for j in rep["applied"]["journal"]:
                    if c.word(j["addr"]) != j["old"]:
                        raise ValueError("journal mismatch")
    finally:
        if undo:
            with camera() as cam:
                c = verify(cam)
                if c.word(0xC18C0608) & 0xFF00 or c.word(0xC1816A40):
                    raise RuntimeError("camera busy, preserving journals")
                if lc.load_state()["applied"]:
                    lc.revert(c)
                if c2.HOLD.exists():
                    c2.hold_revert(c)
                if c.word(0xC18C0608) & 0xFF00:
                    raise RuntimeError("camera busy")
                if trial is not None:
                    trial.c = c
                    trial.restore()
                c.write(0xD0395EC0, struct.pack("<I", before["req"]))
                for a, data in reversed(list(undo.items())):
                    if a != 0xD038E000:
                        c.write(a, data)
                        if c.read(a, len(data)) != data:
                            raise ValueError("restore failed")
                for k in range(1, 25):
                    c.words(lc.alias(0x100AE42C) + k * 0x2000, 4)
                toggle(c, before["size"])
                c.set_prop(0xD1F0, before["app"])
                after = status(c)
                save("after", after)
                save("restored", dump(c))
                print("restored", after, flush=True)
                if not validate(before, after):
                    raise ValueError("check state")
                if 0xD038E000 in undo:
                    c.write(0xD038E000, undo[0xD038E000])
                check_layout(c, 3, False)
                clean = all(c.read(a, len(v)) == v for a, v in undo.items())
                save(
                    "recheck",
                    dict(status(c), undo_verified=clean, prm=c.word(lc.P), battery=c.prop(0x5001)),
                )
                if not clean:
                    raise ValueError("restore verification")
