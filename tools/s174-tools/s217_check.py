"""Reconcile virtual wait, WI slot, AVC bank, bitstream and both MOV tracks."""

import hashlib
import json
import sys
from pathlib import Path

import av
from s205_check import check
from s206_cycle import check_writes, correlate, programmed_inputs
from s215_trace import limits, require
from s216_analyze import analyze


def waits(log, fps):
    pending = None
    rows = []
    for line_no, line in enumerate(log.splitlines(), 1):
        if not line.startswith(
            (
                "Z50_AVC_IIP_",
                "Z50_IIP_VIDEO_SLOT ",
                "Z50_IIP_VIDEO_DMA ",
                "Z50_H264_PICTURE ",
                "Z50_IIP_VIDEO_MISS ",
                "Z50_H264_ERROR ",
            )
        ):
            continue
        name, *args = line.split()
        d = dict(s.split("=", 1) for s in args if "=" in s)
        if name in ("Z50_AVC_IIP_TIMEOUT", "Z50_H264_ERROR", "Z50_IIP_VIDEO_MISS"):
            raise ValueError(line)
        if name == "Z50_AVC_IIP_WAIT":
            require(pending is None, "nested wait")
            pending = {
                "frame": int(d["frame"]),
                "y": int(d["y"], 16),
                "uv": int(d["uv"], 16),
                "start": int(d["ns"]),
                "wait_line": line_no,
            }
        elif pending is not None:
            if name == "Z50_IIP_VIDEO_SLOT" and d["slot"] == "1":
                y = int(d["y"], 16) + 128
                if y == pending["y"] and y + int(d["delta"], 16) == pending["uv"]:
                    require(
                        "ready_line" not in pending and int(d["mask"], 16) & 2,
                        "late or disabled",
                    )
                    pending.update(seq=int(d["seq"]), slot_line=line_no)
            elif name == "Z50_AVC_IIP_READY":
                elapsed = int(d["ns"]) - pending["start"]
                require(
                    0 < elapsed * fps <= 2_000_000_000
                    and "slot_line" in pending
                    and int(d["frame"]) == pending["frame"],
                    "unmatched READY",
                )
                pending.update(ready_line=line_no, elapsed_ns=elapsed)
            elif name in ("Z50_H264_PICTURE", "Z50_IIP_VIDEO_DMA"):
                require(
                    "ready_line" in pending and int(d["n"]) == pending["frame"] + 1,
                    "early advance",
                )
                if name == "Z50_H264_PICTURE":
                    require("picture_line" not in pending, "duplicate callback")
                    pending["picture_line"] = line_no
                else:
                    require(
                        "picture_line" in pending
                        and int(d["seq"]) == pending["seq"]
                        and int(d["y"], 16) == pending["y"]
                        and int(d["uv"], 16) == pending["uv"]
                        and d["repeat"] == "0",
                        "wrong DMA after wait",
                    )
                    pending.update(dma_line=line_no, marker=int(d["input"]))
                    rows.append(pending)
                    pending = None
    require(pending is None, "unresolved wait")
    return rows


def inspect(folder):
    d = check(folder)
    tr = json.loads((folder / "trace.json").read_bytes())
    report = json.loads((folder / "movie.json").read_bytes())
    log = (folder / "devices.log").read_text(errors="replace")
    proof = tr["provenance"]
    require(proof["device_options"]["Z50_AVC_WAIT_IIP"] == "1", "option missing")
    n = d["frames"]
    dma = correlate(log, d["markers"])
    bank = check_writes(log, n)
    sidecar = folder / "handoff.log"
    source = sidecar.read_text() if sidecar.exists() else log
    if sidecar.exists():
        for kind in ("Z50_H264_PICTURE ", "Z50_IIP_VIDEO_DMA ", "Z50_H264_STOP "):
            require(
                [s for s in source.splitlines() if s.startswith(kind)]
                == [s for s in log.splitlines() if s.startswith(kind)],
                "different live trace",
            )
    rows = waits(source, d["fps"])
    choices = [e for e in tr["events"] if "wi_source" in e]
    writes = programmed_inputs(log)
    require(len(choices) == len(writes) >= n, "incomplete WI choices")
    cached = []
    for i, (event, pair) in enumerate(zip(choices[:n], writes[:n], strict=True)):
        if event["wi_source"] == "cached":
            require(
                event["name"] == "0x1029317e"
                and event["wi_repeat_byte"] == 1
                and event["wi_cached"][1:] == [int(pair[k], 16) for k in ("y", "uv")],
                "cached pair differs from AVC write",
            )
            cached.append(i + 1)
    repeats = [i + 1 for i in range(1, n) if d["markers"][i - 1] == d["markers"][i]]
    require(cached == d["repeated"] == repeats, "WI, DMA and decoded repeats differ")
    require(
        all(d["markers"][r["frame"]] == r["marker"] for r in rows), "decoded mismatch"
    )
    digest = hashlib.sha256()
    with av.open(str(folder / "fat-001.mov")) as movie:
        video = movie.streams.video[0]
        for packet in movie.demux(video):
            digest.update(bytes(packet))
        level = video.codec_context.extradata[3]
    out = {
        "qemu": proof["qemu"]["sha256"],
        "avc_packet_payload_sha256": digest.hexdigest(),
        "avc_level_idc": level,
        "guest": d["guest"],
        "sha256": d["sha256"],
        "fps": d["fps"],
        "frames": n,
        "markers": d["markers"],
        "waits": rows if rows or sidecar.exists() else None,
        "cached_pairs_verified": cached,
        "first_cached_depth": choices[cached[0] - 1]["wi_iip_queues"][2]
        if cached
        else None,
        "peak_depth_at_choice": max(e["wi_iip_queues"][2] for e in choices[:n]),
        "bank_matches": bank["matched"],
        "repeated_writes": len(bank["duplicates"]),
        "dma_anomalies": len(dma["anomalies"]),
        "repeated_reads": d["repeated"],
        "unique_markers": len(set(d["markers"])),
        "pcm_pairs": d["pcm_pairs"],
        "irq": d["irq"],
        "failures": d["failures"],
        "verified": d["movie_and_input_verified"],
        "stop": report["encoder_stops"],
        "idle_advance": report["cycle"]["idle_frame_advance"],
        "photo_exit": report.get("photo_exit", {}).get("confirmed"),
        "injection": limits(log),
    }
    if tr.get("grid_jobs"):
        out["grid"] = analyze(tr["events"])["counts"]
    (folder / "sync.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf8")
    return out


if __name__ == "__main__":
    for name in sys.argv[1:]:
        print(name, inspect(Path(name)))
