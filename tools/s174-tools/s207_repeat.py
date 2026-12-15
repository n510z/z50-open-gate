"""Two clips on a single disposable WI boot. No USB, no flash."""

import hashlib
import itertools
import re
import struct
from fractions import Fraction

from s190_uhd import ISP, PRM, ROW5, SHADOW_MODE, UHD_40, WI, write_ram
from s204_shadow import verified_stages
from s205_release import require


def return_selector(env, event, phase, report):
    from z50_input import MODE_DIAL, idle_key_body

    require(phase in ("photo", "movie"), "Bad selector phase")
    target = 2 if phase == "photo" else 25
    if (
        event["mode"] != target
        or event["ready"] != 3
        or event["lock"]
        or event["queue"]
        or event["error_mask"]
        or event["prep"]
        or event["rec_state"]
    ):
        return phase
    if phase == "photo":
        pair = idle_key_body(selector="movie", key_word8=MODE_DIAL["M"]) * 2
        with open(env["Z50_EXMCU_KEY_FILE"], "ab") as f:
            require(f.tell() == 3 * len(pair), "Unexpected MCU history")
            f.write(pair)
    report.setdefault("selector_observed", []).append({"t": event["t"], "mode": target})
    return "movie" if phase == "photo" else None


def stalled(samples):
    """Reject the second REC only if WI has stopped consuming a full queue."""
    if len(samples) < 7:
        return False
    rows = samples[-7:]
    return (
        rows[-1]["t"] - rows[0]["t"] >= 24
        and all(
            x["name"] == "sample"
            and x["mode"] == 16
            and x["queue"] == 60
            and x["svc15"][2:4] == "08"
            and x["stop_count"] == 1
            and not x["error_mask"]
            and x.get("rec_words", [None])[0] == 0
            for x in rows
        )
        and len({(x["allocated"], x["submitted"], x["prep"]) for x in rows}) == 1
    )


def rearm(fixture, remote, event, report):
    """Re-publish the same PRM only after WI returns to idle video LV."""
    info = fixture.info
    require(
        report.get("sd_copy")
        and report.get("repeat_rec")
        and info["source_sha256"] == WI
        and info["profile"] == SHADOW_MODE
        and info.get("split_stop")
        and "disarmed" in info
        and verified_stages(info)
        and "first_layout" not in report
        and len(info.get("release_samples", [])) == 2,
        "Unexpected rearm request",
    )
    require(
        event["mode"] == 25
        and event["ready"] == 3
        and not event["lock"]
        and event["prep"] == event["rec_state"] == event["error_mask"] == 0
        and event["og"] == (0x3154474F,) * 2
        and event["prm_magic"] == 0
        and event["row5"] == ROW5
        and remote.memory(PRM, 4) == bytes(4)
        and remote.memory(0x101247AC, 4) == struct.pack("<I", 6000 * 2268)
        and hashlib.sha256(fixture.page).hexdigest() == info["prm_sha256"],
        "Preview or PRM changed",
    )
    report["first_layout"] = dict(info)
    write_ram(remote, PRM + 4, fixture.page[4:])
    write_ram(remote, ISP, struct.pack("<8I", *fixture.row))
    write_ram(remote, 0x101247AC, struct.pack("<I", info["raw_size"]))
    write_ram(remote, PRM, fixture.page[:4])
    for key in ("before_rec", "allocator", "after_stop", "disarmed", "release_samples"):
        del info[key]
    info["rearmed_at"] = event["t"]


def decode(path, fps, count, *, height=2784):
    import av
    import numpy as np

    from s202_chart import read_marker

    markers = []
    with av.open(str(path)) as f:
        v = f.streams.video[0]
        require(
            (v.width, v.height) == ((3840, 2160) if fps == 40 else (4176, height))
            and v.average_rate == fps
            and v.codec_context.name == "h264"
            and v.duration * v.time_base == Fraction(count, fps),
            "MOV geometry or rate",
        )
        for i, frame in enumerate(f.decode(v)):
            require(
                not frame.is_corrupt and frame.pts * frame.time_base == Fraction(i, fps),
                "Video timestamp",
            )
            p = frame.planes[0]
            y = np.frombuffer(p, dtype=np.uint8, count=p.line_size * frame.height).reshape(
                frame.height, p.line_size
            )
            markers.append(read_marker(y[:, : frame.width], uhd=fps == 40))
    require(len(markers) == count, "MOV frame count")
    samples = 0
    with av.open(str(path)) as f:
        a = f.streams.audio[0]
        require(
            a.rate == 48000 and a.channels == 2 and a.codec_context.name.startswith("pcm_"),
            "Audio format",
        )
        for frame in f.decode(a):
            require(frame.pts * frame.time_base == Fraction(samples, 48000), "Audio timestamp")
            samples += frame.samples
    require(samples * fps == count * 48000, "PCM duration")
    return markers, samples


def boundaries(trace, result, log):
    returns = trace.get("lv_returns", [])
    require(
        trace.get("repeat_rec")
        and trace.get("sd_copy")
        and len(returns) == 2
        and not any(
            trace.get(k)
            for k in ("repeat_refused", "early_stop", "nor_diagnostic", "fat_error", "ready_timed_out")
        ),
        "Two LV returns required",
    )
    require(
        len(result["keys"]) == 4
        and len(result["encoder_stops"]) == 2
        and len(result["movies"]) == len(trace["fat"]["movies"]) == 2
        and len({m["path"] for m in result["movies"]}) == 2,
        "Four keys, two stops and two distinct MOVs required",
    )
    if trace.get("selector_cycle"):
        observed = trace.get("selector_observed", [])
        require(
            [e["mode"] for e in observed] == [2, 25]
            and returns[0]["t"] < observed[0]["t"] < observed[1]["t"] <= result["keys"][2],
            "Photo and movie selector transitions required before the second REC",
        )
    stops = list(re.finditer(r"^Z50_H264_STOP frames=(\d+) .*$", log, re.MULTILINE))
    require(
        len(stops) == 2 and "Z50_IIP_VIDEO_DMA " not in log[stops[-1].end() :], "Invalid STOP boundaries"
    )
    require(
        returns[-1]["event_count"] == len(trace["events"])
        and trace["record_return_s"] == returns[-1]["t"],
        "Unfinished LV return",
    )
    require(0 < returns[0]["event_count"] < len(trace["events"]), "Invalid first LV boundary")
    return returns[0]["event_count"], stops[0].end()


def picture_clock(log, fps, count):
    rows = re.findall(r"^Z50_H264_PICTURE n=(\d+) ns=(\d+) draining=([01])$", log, re.MULTILINE)
    reads = [
        int(t)
        for v, t in re.findall(
            r"^Z50_CAPTURE_OBSERVE R 0x24070c28 size=4 value=(0x[0-9a-f]+) .*? ns=(\d+) rejected=0",
            log,
            re.MULTILINE,
        )
        if int(v, 16) & 4096
    ]
    times = [int(t) for _, t, _ in rows]
    require(
        count >= 2
        and len(rows) == len(reads) == count
        and all(int(n) == i for i, (n, _, _) in enumerate(rows, 1)),
        "Missing callback or read",
    )
    delta = [b - a for a, b in itertools.pairwise(times)]
    delay = [b - a for a, b in zip(times, reads, strict=True)]
    require(
        min(delay) >= 0 and min(delta) > 0 and all(a < b for a, b in zip(reads, times[1:])),
        "Invalid IRQ order",
    )
    return {
        "frames": count,
        "min_ns": min(delta),
        "max_ns": max(delta),
        "max_read_delay_ns": max(delay),
        "outside_1pct": sum(abs(d * fps - 10**9) > 10**7 for d in delta),
        "draining": [int(n) for n, _, v in rows if int(v)],
    }


def direct_jobs(log, events):
    """Cross-check one-shot STARTs, raised status, and WI's own release of channel 0."""
    pending = 0
    done = []
    for line in log.splitlines():
        if line.startswith("Z50_IIP_DIRECT_START "):
            unit = int(line.split("unit=")[1].split()[0])
            require(0 <= unit < 8, "Invalid IIP unit")
            pending |= 1 << unit
        elif line.startswith("Z50_IIP_DIRECT_DONE "):
            mask = int(line.split("mask=")[1].split()[0], 16)
            require(mask and mask == pending, "IIP completion without matching START")
            done.append(mask)
            pending = 0
    require(not pending, "Missing direct IIP completion")
    held = False
    resumed = False
    releases = []
    waits = []
    for e in events:
        regs = e.get("iip_context", {})
        if e["name"] == "0x1011a754" and int(regs["r4"], 16) == 0:
            require(not held and not (e["iip_active_mask"] & 1), "IIP0 already occupied")
            held = True
            resumed = False
        elif e["name"] == "0x1018ffa2" and int(regs["r5"], 16) == 0:
            require(held and len(waits) == len(releases), "IIP0 wait out of sequence")
            waits.append(int(regs["r1"], 16))
        elif e["name"] == "0x1018ffa6" and int(regs["r5"], 16) == 0:
            require(
                held and not resumed and len(waits) == len(releases) + 1 and int(regs["r0"], 16) == 1,
                "Unconfirmed IIP0 event",
            )
            resumed = True
        elif e["name"] == "0x101195f2" and int(regs["r9"], 16) == 0:
            require(
                held
                and resumed
                and e["iip_active_mask"] == int(regs["r2"], 16) + 1
                and e["iip_active_mask"] & 1,
                "Missing IIP0 release",
            )
            releases.append(e["t"])
            held = False
    require(done and releases and not held, "Direct IIP job not released")
    require(waits == [mask << 1 for mask in done], "Direct IIP outputs differ from WI wait flags")
    return {"status_masks": done, "wi_wait_masks": waits, "wi_release_s": releases, "pixel_dma": False}


def check_second_inputs(part, saved):
    """Separate a replaced pre-roll destination from a gap in the MOV input stream.

    The producer's per-window serial increments once for each submitted buffer.
    For consecutive serials, an unread older entry at the *first* use of a Y
    address must precede the first encoded serial. Its original age is unknown.
    Keep this distinct from a clean buffer lifecycle in the strict verdict.
    """
    before = part.split("Z50_H264_TIMING ", 1)[0]
    starts = re.findall(r"^Z50_PPC_FRAME_START seq=(\d+) ", before, re.MULTILINE)
    require(starts, "Missing second capture boundary")
    start = int(starts[-1])
    rows = [
        dict(v.split("=", 1) for v in line.split()[1:] if "=" in v)
        for line in part.splitlines()
        if line.startswith("Z50_IIP_VIDEO_DMA ")
    ]
    require(len(rows) == saved and saved > 1, "Incomplete second DMA stream")
    base = int(rows[0]["order"])
    used = set()
    prior = []
    for i, row in enumerate(rows):
        require(
            int(row["order"]) == base + i
            and row["win"] == "1"
            and int(row["seq"]) > start
            and row["submitted"] == "1"
            and row["repeat"] == "0",
            "Stale, repeated or missing second input",
        )
        if int(row["replaced_unread"]):
            require(row["y"] not in used, "Unread descriptor replaced within second stream")
            prior.append(i + 1)
        used.add(row["y"])
    return {
        "start_seq": start,
        "first_order": base,
        "last_order": base + saved - 1,
        "replaced_before_first_order": prior,
    }


def published_slots(active, fps):
    """Allow a deferred WI destination only on the matching first CH0 scan."""
    slots, pending = [], {}
    scan = None
    for line in active.splitlines():
        kind = line.partition(" ")[0]
        if kind not in {"Z50_IIP_VIDEO_SLOT", "Z50_IIP_DEFER", "Z50_IIP_VIDEO_ROW", "Z50_IIP_RESCAN"}:
            continue
        x = dict(p.split("=", 1) for p in line.split()[1:] if "=" in p)
        row, seq = int(x["row"]), int(x["seq"])
        if kind == "Z50_IIP_VIDEO_SLOT":
            if x["slot"] != "1":
                continue
            require(x["mask"] == "2" and row == len(slots) % 8 and row not in pending, "missing movie slot")
            y = int(x["y"], 16) + 128
            slots.append((seq, y, y + int(x["delta"], 16)))
        elif kind == "Z50_IIP_DEFER":
            require(fps == 25 and 0 <= row <= 3 and len(slots) == row+1 and row not in pending
                    and slots[-1][:2] == (seq, int(x["y"], 16)), "wrong deferred bank")
            pending[row] = len(slots)-1
        elif kind == "Z50_IIP_VIDEO_ROW":
            if x["ch"] == "0" and row in pending:
                require(scan is None and int(x["mask"],16) & 2, "unresolved row")
                scan = (row, seq, int(x["slots"].split("/")[1], 16) + 128)
        else:
            require(row in pending and scan == (row,seq,int(x["y"],16)), "rescan without row")
            index = pending.pop(row)
            sent, y, uv = slots[index]
            require(0 <= seq-sent < 8 and y == scan[2], "stale rescan")
            slots[index] = (seq, y, uv)
            scan = None
    require(not pending and scan is None, "incomplete rescan")
    return slots


def prove_preroll(part, events, fps, count, *, height=2784):
    """Reconstruct the prefix from the final PPC START, before any WI push.

    Never infer a discard from an address alone. Demand the slot sequence,
    original serial, replacement serial and both planes at every DMA.
    """
    from s206_cycle import programmed_inputs
    from s218_schedule import fields, transfers

    info = check_second_inputs(part, count)
    active = part.split("Z50_H264_STOP ", 1)[0].rsplit("Z50_PPC_FRAME_START ", 1)[-1]
    require(active.startswith(f"seq={info['start_seq']} "), "capture changed during REC")
    slots = published_slots(active, fps)
    dma = [
        (int(x["seq"]), int(x["y"], 16), int(x["uv"], 16)) for x in fields(active, "Z50_IIP_VIDEO_DMA")
    ]
    require(len(dma) == count and slots.count(dma[0]) == 1, "ambiguous initial descriptor")
    skip = slots.index(dma[0])
    require(skip <= 8 and slots[skip : skip + count] == dma, "missing slot inside REC")
    writes = programmed_inputs(part)
    geometry = [3840, 2160, 3984] if fps == 40 else [4176, height, 4320]
    wi = transfers(events, writes, geometry)
    require(wi["taken"] == len(writes) >= count, "cached or missing WI input")
    pushes = [tuple(e["wi_push"][2:5:2]) for e in events if "wi_push" in e]
    require(pushes[:count] == [r[1:] for r in dma], "unexpected WI prefix")
    base = info["first_order"]
    old = set()
    frames = []
    for x in fields(active, "Z50_IIP_OVERWRITE"):
        i = int(x["prev"]) - base + skip
        j = int(x["order"]) - base
        require(0 <= i < skip and i not in old and 0 <= j < count, "unread picture in REC")
        seq, y, uv = slots[i]
        require(
            seq == int(x["old"])
            and y == int(x["y"], 16)
            and dma[j] == (int(x["seq"]), y, uv)
            and seq < dma[j][0]
            and (y, uv) not in pushes[:j],
            "stale or reused picture",
        )
        old.add(i)
        frames.append(j + 1)
    require(
        len(old) == skip and sorted(frames) == info["replaced_before_first_order"],
        "unaccounted pre-roll",
    )
    return {"discarded_before_wi": skip, "verified_slots": count, "replacement_frames": sorted(frames)}


def checked_creation(dates, fps):
    """Match a single WI descriptor and its MOV to the full FAT creation field."""
    from datetime import datetime
    from s185_movie import creation_delta_ms
    from s186_date import native_dates_match

    require(native_dates_match(dates), "MOV dates")
    delta = creation_delta_ms(dates["fat_times"], dates["wi_stamps"])
    verified = dates["verified_local"]
    if delta is None:
        require(verified and dates["fat_times"].get("creation_10ms") is None, "invalid FAT time")
        return verified, delta, False
    # FAT fractions truncate to 10 ms. A later directory entry must still
    # fall within the first picture period, even across a date boundary.
    require(-9 <= delta and delta * fps < 1000, "FAT timestamp outside first frame")
    local = datetime(*dates["wi_stamps"][0][:6])
    if not verified:
        from datetime import timedelta
        coarse = local.replace(second=local.second & ~1)
        require(delta > 0 and dates["fat_times"]["created"] == (coarse + timedelta(seconds=2)).isoformat(),
                "unexpected FAT boundary")
    return local.isoformat(), delta, not bool(verified)


def evaluate_pair(folder, trace, result):
    from s185_movie import encoder_timing, input_path
    from s186_date import analyze, event_dates
    from s206_cycle import check_writes, correlate, read_jitter
    from s206_stop import inspect_stop

    log = (folder / "devices.log").read_text(errors="replace")
    failures = []
    clips = []
    out = {"passed": False, "delivery_verified": False, "failures": failures, "clips": clips}
    pre_roll = []
    try:
        split, cut = boundaries(trace, result, log)
        if trace["provenance"]["device_options"].get("Z50_IIP_DIRECT_IRQ") == "1":
            out["direct_iip"] = direct_jobs(log, trace["events"])
        profile = trace["uhd25"]["profile"]
        require(
            profile in (SHADOW_MODE, UHD_40) and trace["uhd25"]["source_sha256"] == WI,
            "Unexpected guest",
        )
        fps = 40 if profile == UHD_40 else 25
        height = trace["uhd25"].get("width_control", 2784)
        if "width_control" in trace["uhd25"]:
            from s224_guest import HASH as WIDTH_HASH
            require(fps == 25 and height in WIDTH_HASH and
                    all(trace[k]["lab_sha256"] == WIDTH_HASH[height] for k in ("uhd25", "first_layout")),
                    "Unexpected short guest")
        for i, (events, part) in enumerate(
            ((trace["events"][:split], log[:cut]), (trace["events"][split:], log[cut:]))
        ):
            m = result["movies"][i]
            fat = trace["fat"]["movies"][i]
            count = result["encoder_stops"][i]
            c = {
                "frames": count,
                "fps": fps,
                "seconds": count / fps,
                "file": fat["file"],
                "path": fat["path"],
                "sha256": fat["sha256"],
            }
            clips.append(c)
            saved = m.get("decoded_frames", 0)
            c["saved_frames"] = saved
            c["seconds"] = saved / fps
            stop_cmd = part.split("Z50_CAPTURE_OBSERVE W 0x24070c00 size=4 value=0x00002000")
            require(len(stop_cmd) == 2, "Missing or duplicated AVC STOP")
            c["before_stop_command"] = stop_cmd[0].count("Z50_IIP_VIDEO_DMA ")
            if trace["provenance"]["device_options"].get("Z50_H264_TRACE_CLOCK") == "1":
                c["clock"] = picture_clock(part, fps, count)
                if c["clock"]["outside_1pct"]:
                    failures.append(f"clip {i + 1}: virtual picture clock")
            if saved != count:
                failures.append(f"clip {i + 1}: MOV {saved} vs DMA {count}")
            keys = [v for v in events if v.get("key_request", {}).get("key") == "rec"]
            require(
                len(keys) == 2
                and keys[0]["prep"] == keys[0]["rec_state"] == 0
                and keys[1]["prep"] == 3
                and keys[1]["rec_state"] == 1
                and keys[1].get("recorder_irqs") == trace["record_irqs"]
                and events[-1]["t"] == trace["lv_returns"][i]["t"] > keys[1]["t"] > keys[0]["t"],
                "REC/STOP sequence",
            )
            c["pending"] = [e["stop_count"] for e in (*keys, events[-1])]
            require(
                0 < saved <= count
                and m.get("audio", {}).get("length_match")
                and (fps == 25 or m.get("sps_rate") == "40"),
                "FFmpeg frame or audio metadata",
            )
            path = folder / fat["file"]
            require(hashlib.sha256(path.read_bytes()).hexdigest() == fat["sha256"], "MOV changed")
            dates = event_dates(fat, events)
            dates.update(analyze(path))
            c["date"], c["fat_delta_ms"], c["fat_rollover"] = checked_creation(dates, fps)
            markers, c["pcm_pairs"] = decode(path, fps, saved, height=height)
            c["markers"] = markers
            c["wi_inputs"] = check_writes(part, count)
            c["guest_reads"] = read_jitter(part, fps, count)
            prefix = [r for r in part.splitlines() if r.startswith("Z50_IIP_VIDEO_DMA ")][:saved]
            c["dma"] = correlate(
                part if saved == count else "\n".join(prefix),
                markers,
                dma_offset=sum(result["encoder_stops"][:i]),
            )
            require(
                encoder_timing(part)["frame_irqs"] == count and input_path(part, events)["wi_order"],
                "WI order or clock",
            )
            require(not c["wi_inputs"]["duplicates"], "Repeated WI input")
            guarded = trace["provenance"]["device_options"].get("Z50_IIP_EPOCH") == "1"
            # A clean flag stream can also mean missing overwrite telemetry.
            # For epoch-aware guests prove every slot even with zero warnings.
            if i and (guarded or c["dma"]["anomalies"]):
                c["second_inputs"] = check_second_inputs(part, saved)
                pre_roll = c["second_inputs"]["replaced_before_first_order"]
                require(
                    pre_roll == [a["frame"] for a in c["dma"]["anomalies"]],
                    "Unexplained second input discrepancy",
                )
                if guarded:
                    c["slot_proof"] = prove_preroll(part, events, fps, saved, height=height)
            else:
                require(not c["dma"]["anomalies"], "Repeated or missing frame")
            if fps == 25:
                info = trace["uhd25"] if i else trace["first_layout"]
                require(
                    verified_stages(info) and info["disarmed"]["t"] == keys[1]["t"],
                    "Shadow layout or STOP split",
                )
                c["stop"] = inspect_stop(
                    {"uhd25": info, "events": events, "record_return_s": events[-1]["t"]},
                    verified_restart=bool(i and c.get("slot_proof")),
                )
                require(
                    c["stop"]["outcome"] == "lv_return" and c["stop"]["drain_gap"] == 0,
                    "Unbalanced STOP",
                )
        require(clips[0]["date"] < clips[1]["date"], "MOV dates not increasing")
        out["delivery_verified"] = not failures
        if pre_roll and not clips[1].get("slot_proof"):
            failures.append("unread_buffers_before_second_stream")
    except (KeyError, IndexError, TypeError, ValueError, OSError, OverflowError) as exc:
        failures.append(str(exc))
    out["passed"] = not failures and len(clips) == 2
    return out
