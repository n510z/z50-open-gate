"""Measure local VLC 3 software H.264 playback through the desktop X11 output."""
import ctypes as c
import json
import os
from pathlib import Path
import sys
import time


class MediaStats(c.Structure):
    # VLC 3 libvlc_media_stats_t, including unused fields to preserve its ABI.
    _fields_ = [(name, c.c_float if "bitrate" in name else c.c_int) for name in
                ("read_bytes", "input_bitrate", "demux_bytes", "demux_bitrate",
                 "corrupted", "discontinuities", "decoded_video", "decoded_audio",
                 "displayed", "lost", "played_audio", "lost_audio", "sent_packets",
                 "sent_bytes", "send_bitrate")]


def measure_decode(path):
    # Count buffers at the decoder output using an unpaced sink. This is a
    # separate test from VLC's own counters, which need not count unique frames.
    gst = c.CDLL("libgstreamer-1.0.so.0")
    app = c.CDLL("libgstapp-1.0.so.0")
    obj = c.CDLL("libgobject-2.0.so.0")
    ptr = c.c_void_p
    def bind(lib, name, result, *args):
        fn = getattr(lib, name)
        fn.argtypes, fn.restype = args, result
        return fn
    bind(gst, "gst_init", None, ptr, ptr)(None, None)
    parse = bind(gst, "gst_parse_launch", ptr, c.c_char_p, ptr)
    element = bind(gst, "gst_bin_get_by_name", ptr, ptr, c.c_char_p)
    set_state = bind(gst, "gst_element_set_state", c.c_int, ptr, c.c_int)
    get_bus = bind(gst, "gst_element_get_bus", ptr, ptr)
    wait_msg = bind(gst, "gst_bus_timed_pop_filtered", ptr, ptr, c.c_uint64, c.c_uint)
    pull = bind(app, "gst_app_sink_try_pull_sample", ptr, ptr, c.c_uint64)
    unref = bind(gst, "gst_object_unref", None, ptr)
    sample_unref = bind(gst, "gst_sample_unref", None, ptr)
    description = (b"filesrc name=source ! qtdemux ! h264parse ! avdec_h264 max-threads=2 "
                   b"! appsink name=output max-buffers=4 sync=false drop=false")
    error = ptr()
    pipeline = parse(description, c.byref(error))
    if error.value or not pipeline:
        if pipeline:
            unref(pipeline)
        if error.value:
            c.CDLL("libglib-2.0.so.0").g_error_free(error)
        raise RuntimeError("GStreamer could not construct the H.264 pipeline")
    source, sink, bus = element(pipeline, b"source"), element(pipeline, b"output"), get_bus(pipeline)
    try:
        if not all((source, sink, bus)):
            raise RuntimeError("Missing GStreamer source, sink or bus")
        setter = bind(obj, "g_object_set", None, ptr, c.c_char_p)
        setter(source, b"location", c.c_char_p(os.fsencode(path.resolve(strict=True))), ptr())
        start, cpu = time.monotonic(), time.process_time()
        if set_state(pipeline, 4) == 0:  # GST_STATE_PLAYING
            raise RuntimeError("Decoder did not start")
        count = 0
        while time.monotonic() - start < 90:
            sample = pull(sink, 20_000_000_000)
            if not sample:
                break
            count += 1
            sample_unref(sample)
        eos = wait_msg(bus, 2_000_000_000, 1)  # GST_MESSAGE_EOS
        if not eos:
            raise RuntimeError(f"Decoder did not reach end of stream after {count} buffers")
        bind(gst, "gst_message_unref", None, ptr)(eos)
        if not count:
            raise RuntimeError("Decoder produced no frames")
        return dict(output_buffers=count, wall_s=round(time.monotonic()-start, 3),
                    process_cpu_s=round(time.process_time()-cpu, 3))
    finally:
        set_state(pipeline, 1)  # GST_STATE_NULL
        for ref in (source, sink, bus, pipeline):
            if ref:
                unref(ref)


def measure(path):
    path = path.resolve(strict=True)
    lib = c.CDLL("libvlc.so.5")
    ptr = c.c_void_p
    def bind(name, result, *args):
        fn = getattr(lib, "libvlc_" + name)
        fn.restype, fn.argtypes = result, args
        return fn

    new = bind("new", ptr, c.c_int, c.POINTER(c.c_char_p))
    media_new = bind("media_new_path", ptr, ptr, c.c_char_p)
    player_new = bind("media_player_new_from_media", ptr, ptr)
    play = bind("media_player_play", c.c_int, ptr)
    state = bind("media_player_get_state", c.c_int, ptr)
    stats = bind("media_get_stats", c.c_int, ptr, c.POINTER(MediaStats))
    args = (b"--no-audio", b"--no-video-title-show", b"--avcodec-hw=none", b"--vout=xcb_x11", b"--stats")
    start, cpu = time.monotonic(), time.process_time()
    vlc = new(len(args), (c.c_char_p * len(args))(*args))
    if not vlc:
        raise RuntimeError("VLC initialization failed")
    media = player = None
    try:
        media = media_new(vlc, os.fsencode(path))
        player = player_new(media) if media else None
        if not player or play(player) != 0:
            raise RuntimeError("VLC could not start the clip")
        peak = dict(decoded_video=0, displayed=0, lost=0)
        first = None
        while time.monotonic() - start < 90:
            sample = MediaStats()
            if stats(media, c.byref(sample)):
                for field in peak:
                    peak[field] = max(peak[field], getattr(sample, field))
                if first is None and peak["displayed"]:
                    first = round(time.monotonic() - start, 3)
            status = state(player)
            if status == 6 and peak["displayed"]:
                return dict(**peak, first_observed_s=first, wall_s=round(time.monotonic()-start, 3),
                            process_cpu_s=round(time.process_time()-cpu, 3))
            if status in (5, 6, 7):
                raise RuntimeError(f"VLC ended in state {status}, counters {peak}")
            time.sleep(.10)
        raise RuntimeError("VLC timed out")
    finally:
        if player:
            bind("media_player_stop", None, ptr)(player)
            bind("media_player_release", None, ptr)(player)
        if media:
            bind("media_release", None, ptr)(media)
        bind("release", None, ptr)(vlc)


if __name__ == "__main__":
    clip = Path(sys.argv[1] if len(sys.argv) > 1 else "/media/Card/DCIM/TEST.MP4")
    print("Z50-VIDEO-TIMING", json.dumps(measure(clip)), flush=True)
    print("Z50-DECODE-TIMING", json.dumps(measure_decode(clip)), flush=True)
