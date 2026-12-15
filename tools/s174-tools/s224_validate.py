"""Reconcile both short 4176 QEMU recordings, including WI's reference bases and STOP."""
import hashlib
import json
import sys
from pathlib import Path

import av
import numpy as np

from s202_chart import read_marker
from s202_ring import require, secondary
from s185_movie import creation_delta_ms
from s186_date import analyze, event_dates, native_dates_match
from s204_shadow import verified_stages
from s206_cycle import correlate, programmed_inputs
from s206_stop import inspect_stop
from s207_repeat import boundaries, checked_creation, decode, picture_clock, prove_preroll
from s218_schedule import transfers
from s220_grid import lifetime
from s212_mov import dimensions
from s215_planes import W, compare, geometry
from s221_check import compare_levels
from s224_guest import HASH


def borders(path, height, count):
    # The counter has flat dark margins at the top and bottom, before both markers.
    values = []
    # BT.709 limited-range reference samples for the six bars in s202_chart.
    reference = np.array([[120, 190, 196, 148, 132, 133],
                          [118, 77, 120, 154, 156, 146],
                          [182, 157, 85, 82, 128, 166]])
    marker_error = colour_error = 0
    markers = []
    with av.open(str(path)) as mov:
        for f in mov.decode(video=0):
            require((f.width, f.height, f.format.name) == (W, height, "yuv420p")
                    and not f.is_corrupt, "bad decoded frame")
            cur = []
            bars = []
            for plane, lines in zip(f.planes, [16, 8, 8], strict=True):
                a = np.frombuffer(plane, dtype=np.uint8, count=plane.line_size*plane.height)
                a = a.reshape(plane.height, plane.line_size)[:, :plane.width]
                bars.append([int(a[round(plane.height * 730 / 932), round(plane.width * x / 1400)])
                             for x in range(200, 1400, 200)])
                if lines == 16:
                    marker = read_marker(a)
                    markers.append(marker)
                    # Also check the independently moving yellow disk, without using its counter bits.
                    scan = a[round(height * 560 / 932):round(height * 650 / 932)]
                    pos = np.flatnonzero((scan > 166).sum(axis=0) > 8)
                    require(len(pos) > 150 and pos[-1] - pos[0] < 215, "broken disk")
                    x = (int(pos[0]) + int(pos[-1])) / 2
                    marker_error = max(marker_error, abs(x - (120 + 20 * marker) * W / 1400))
                cur.append([[int(b.min()), int(b.max())] for b in (a[:lines], a[-lines:])])
            values.append(cur)
            colour_error = max(colour_error, int(np.abs(reference - bars).max()))
    require(len(values) == count, "missing frame at tail")
    x = np.array(values)
    require(int(np.ptp(x.astype(int), axis=(0, 2, 3)).max()) < 24, "nonuniform border")
    require(marker_error < 10 and colour_error < 10, "counter motion or colour mismatch")
    require(all((b-a) % 59 == 1 for a,b in zip(markers, markers[1:])), "skipped counter")
    edges = {k: {"top": [int(v[:, 0].min()), int(v[:, 0].max())],
                "bottom": [int(v[:, 1].min()), int(v[:, 1].max())]}
            for k, v in zip(["Y", "Cb", "Cr"], x.transpose(1, 0, 2, 3), strict=True)}


    return dict(edges=edges, markers=markers, max_centre_error_px=round(marker_error, 2),
                max_bar_sample_error=colour_error)


def audit(folder):
    trace, movie = [json.loads((folder/f"{k}.json").read_bytes()) for k in ("trace", "movie")]
    info = trace["uhd25"]
    h = info["width_control"]
    require(info["lab_sha256"] == HASH[h] and movie["photo_exit"]["confirmed"]
            and info["restored_inputs"] and not movie.get("trace_exit"), "incomplete run")
    setups = info["avc_setups"]
    require(len(setups) == 2 and all(v["initial"] == [W, h, 25, 12, 12, 41 if h == 1984 else 51]
                                    and v["level"] == 51 and v["changed"] == (h == 1984)
                                    for v in setups), "unexpected AVC level selection")
    # Keep the original strict verdict. Audit the files independently even
    # when the session checker stopped early on a queue or calendar mismatch.
    out = dict(qemu_only=True, fps=25, original_failures=movie["cycle"]["failures"],
               original_passed=movie["cycle"]["passed"],
               clips=[dict(frames=n) for n in movie["encoder_stops"]])
    out["levels"] = compare_levels(folder, out)
    require(all(v["wi_level"] == v["sps_level"] == 51 and v["wi_size_rate_fit"]
                and v["stream_size_rate_fit"] for v in out["levels"]), "AVC size/rate")
    log = (folder/"devices.log").read_text(errors="replace")
    split, cut = boundaries(trace, movie, log)
    geo = geometry(W, h)
    require(info["output_experiment"]["slot"] == geo["slot"]
            and info["output_experiment"]["chroma_delta"] == geo["delta"], "plane layout")
    out.update(geometry=geo, avc_setups=setups, photo_exit=True)
    offset = 0
    for i, (part, events) in enumerate(((log[:cut], trace["events"][:split]),
                                        (log[cut:], trace["events"][split:]))):
        clip = out["clips"][i]
        clip["planes"] = compare(part, events, geo, 34, dma_offset=offset)
        require(clip["planes"]["dma"] == clip["frames"], "missing DMA")
        clip["preview"] = secondary(events, {"secondary": info["full_uv_reserve"]})
        require(clip["preview"] and all(p["output"] == [3840, 2160] and p["margin422"] >= 0
                                        for p in clip["preview"]), "STOP preview")
        path = folder / trace["fat"]["movies"][i]["file"]
        fat = trace["fat"]["movies"][i]
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        require(digest == fat["sha256"], "FAT digest mismatch")
        markers, pcm = decode(path, 25, clip["frames"], height=h)
        dma = correlate(part,markers,dma_offset=offset)
        proof = prove_preroll(part,events,25,clip["frames"],height=h) if i else {}
        require([v["frame"] for v in dma["anomalies"]] == proof.get("replacement_frames", []),
                "unexplained DMA anomaly")
        layout = info if i else trace["first_layout"]
        require(verified_stages(layout) and layout["lab_sha256"] == HASH[h], "pools")
        # Keep strict queue failures visible even when the MOV is independently sound.
        point = {"uhd25":layout, "events":events, "record_return_s":events[-1]["t"]}
        try:
            strict_stop = inspect_stop(point, verified_restart=bool(proof))
            strict_error = None
        except ValueError as exc:
            strict_stop, strict_error = None, str(exc)
        (entry,) = [j for j,e in enumerate(events) if e["name"]=="0x10209718" and e["prep"]==6]
        drain = events[entry]
        require(drain["wi_iip_queues"][:2] == [0, 0] and drain["wi_stop_mask"] == 0
                and drain["wi_stop_units"] == 0, "incomplete drain")
        after = events[entry+1:]
        clear = next(e for e in after if e.get("stop_count")==0 and e["prep"]==6)
        lv = events[-1]
        require(lv["mode"] == 25 and lv["ready"] == 3
                and lv["lock"] == lv["prep"] == lv["error_mask"] == 0, "not idle")
        progress = [dict(pc=e["name"], frame=e.get("iip_frame"), pending=e["stop_count"],
                         queues=e["wi_iip_queues"], counters=e["wi_attempt_done"])
                    for e in events if e["prep"]==3 and e["name"] in ("0x102bed12","0x1012ee80")
                    and "wi_attempt_done" in e and "wi_iip_queues" in e]
        first = next(j for j,e in enumerate(progress) if e["pc"]=="0x102bed12")
        stop = dict(strict=strict_stop, strict_error=strict_error, startup=progress[first:first+5],
                    drain_gap=drain["stop_count"]-drain["wi_iip_queues"][2],
                    zero_observed_before_preview=True, idle_lv=True,
                    observed_zero_after_host_ms=round((clear["t"]-drain["t"])*1000,3))
        fifo = transfers(events,programmed_inputs(part),[W,h,4320])
        require(fifo["taken"]==len(fifo["rows"]), "cached input")
        grid = lifetime(events,20,shape=(35,18 if h==2176 else 17))
        del grid["rows"]
        dates = event_dates(fat, events)
        dates.update(analyze(path))
        require(native_dates_match(dates), "MOV dates")
        try:
            checked_time, _, rollover = checked_creation(dates, 25)
        except ValueError:
            checked_time, rollover = None, None
        clock = picture_clock(part,25,clip["frames"])
        require(not clock["outside_1pct"], "clock error")
        clip.update(sha256=digest, pcm_pairs=pcm, dma=dma, proof=proof, stop=stop, grid=grid,
                    clock=clock, native_dates=True, wi_stamp=dates["wi_stamps"][0],
                    fat_times=fat["fat_times"], verified_local=dates["verified_local"],
                    checked_time=checked_time, fat_rollover=rollover,
                    fat_delta_ms=creation_delta_ms(fat["fat_times"],dates["wi_stamps"]))
        meta = clip["mov"] = dimensions(path)
        require(meta["geometry_equal"] and meta["avc_decoded"] == [W, h]
                and meta["previews"]["NCVW"] == [3840, 2160], "MOV dimensions")
        clip["chart"] = borders(path, h, clip["frames"])
        offset += clip["frames"]
    out["all_files_verified"] = True
    out["session_verified"] = out["original_passed"] and all(
        c["stop"]["strict_error"] is None and c["stop"]["drain_gap"] == 0
        and c["checked_time"] for c in out["clips"])
    return out


if __name__ == "__main__":
    for item in sys.argv[1:]:
        folder = Path(item)
        result = audit(folder)
        (folder/"audit224.json").write_text(json.dumps(result, indent=2)+"\n", "utf8")
        print(item, [c["frames"] for c in result["clips"]], result["levels"])
