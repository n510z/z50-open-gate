"""Replay S210 STOP selectors, isolated from the camera. No deployable image is written."""

import json
import struct
import sys
from pathlib import Path

from s202_preview import (
    BASE,
    LAB,
    REPORTS,
    ROOT,
    SECONDARY,
    SHA,
    WI,
    checked,
    experiment,
    require,
)
from s210_policy import probe

OUT = REPORTS / "s211-evidence"
UHD, FHD = (3840, 2160), (1920, 1080)
MID, GUARD = (3936, 2624), (3840, 2560)


def replay(path, profile, dims):
    folder = REPORTS / "s210-evidence" / profile
    base, total, slot = json.loads((folder / "expanded.json").read_bytes())["pools"][
        "46"
    ][1:4]
    require((base, total, slot) == (0xB8821000, 48 << 20, 24 << 20), "unexpected pool")
    image = checked(path, WI)
    struct.pack_into("<6I", image, SECONDARY - BASE, 104, total, slot, 0, base, 0x700)
    for rec in json.loads((folder / "undo-ram.json").read_bytes()):
        offset = int(rec["address"], 16) - BASE
        if 0 <= offset < len(image):
            old, new = (bytes.fromhex(rec[k]) for k in ("old", "new"))
            require(
                len(old) == len(new) and image[offset : offset + len(old)] == old,
                "WI journal mismatch",
            )
            image[offset : offset + len(old)] = new
    # Model the two compare sites independently. Only the copied descriptor
    # goes into the second site. The physical caller at STOP wasn't captured.
    cases = [
        ("active", dims, True, 2, dims, 2 if dims == MID else 1),
        ("split", dims, False, 2, UHD, 1 if dims == MID else 2),
        (
            "split-UHD-input",
            UHD,
            False,
            1 if dims == MID else 2,
            FHD if dims == MID else UHD,
            1 if dims == MID else 2,
        ),
    ]
    for label, caller, prm, index, output, second in cases:
        for k in range(2):
            row = experiment(
                bytes(image), label, caller, index, prm, output, k, table_size=dims
            )
            require(row["downstream_class_if_unmodified"] == second, label)
            require(row["margin_if_422"] >= 0, "slot overflow")
            yield row
    if dims == MID:
        # Hypothesis only. Restore both comparisons of the COPY while keeping
        # the first (source width) selector. No camera or code-patching API.
        original = checked(path, WI)
        for addr in (0x100B2E44, 0x100B2E5C):
            offset = addr - BASE
            image[offset : offset + 4] = original[offset : offset + 4]
        for k in range(2):
            row = experiment(
                bytes(image),
                "split-copy-stock",
                dims,
                2,
                False,
                UHD,
                k,
                table_size=dims,
            )
            require(row["downstream_class_if_unmodified"] == 2, "wrong copy class")
            yield row


def wide_replay(path):
    """S200 guest only. Keep its 4176 input selector and compare two copy selectors."""
    guest = checked(LAB / "uhd25.lab", SHA)
    original = checked(path, WI)
    wide = (4176, 2784)
    for variant in ("lab", "copy-stock"):
        if variant == "copy-stock":
            for addr, length in ((0x100B2E42, 16), (0x100B2E5C, 4)):
                offset = addr - BASE
                guest[offset : offset + length] = original[offset : offset + length]
        for k in range(2):
            for caller, index, output in ((wide, 2, UHD), (UHD, 1, FHD)):
                row = experiment(bytes(guest), variant, caller, index, False, output, k)
                expected = 2 if variant == "copy-stock" and caller == wide else 1
                require(
                    row["downstream_class_if_unmodified"] == expected, "wide copy class"
                )
                yield row


def main(path):
    OUT.mkdir(exist_ok=True)
    rows = {
        key: list(replay(path, key, dims))
        for key, dims in (("guard72", GUARD), ("mid", MID))
    }
    rows["lab4176"] = list(wide_replay(path))
    for key, cases in rows.items():
        for r in cases:
            if r["slot_index"]:
                continue
            print(
                key,
                r["case"],
                r["visible"],
                r["index"],
                r["downstream_class_if_unmodified"],
                flush=True,
            )
    (OUT / "stop.json").write_text(
        json.dumps({"wi": WI, "lab": SHA, "models": rows}, indent=2), "utf8"
    )
    rates = []
    for menu in range(3):
        for offset in range(2):
            results = probe(menu, offset, firmware=path)
            if not menu and not offset:
                legacy = json.loads(
                    (REPORTS / "s210-evidence/policy.json").read_bytes()
                )
                require(json.loads(json.dumps(results)) == legacy, "S210 changed")
            for r in results:
                low = (72, 60)
                expected = [(144, 120), low if offset else (180, 150), low][menu]
                if r["requested"] and r["input_width"] == 3840:
                    expected = low
                require(
                    r["result"][-2:] == tuple(v * 1000000 for v in expected),
                    "menu mapping",
                )
                rates.append(dict(menu=menu, offset=offset, **r))
    (OUT / "menu.json").write_text(json.dumps(rates, indent=2), "utf8")
    print("menu cases", len(rates))


if __name__ == "__main__":
    main(
        Path(sys.argv[1])
        if len(sys.argv) == 2
        else ROOT / "mv10/apps/out/usbw/EG1630WI.BIN"
    )
