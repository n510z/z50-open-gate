# SPDX-License-Identifier: GPL-2.0-or-later
"""Compare autonomous C2.60 Live View to the five S177 camera status fields."""
import argparse
import json
from pathlib import Path

from s178_check import check as sdes_check


ROOT = Path(__file__).resolve().parents[2]
CAMERA = ROOT/'emulator/hardware-evidence/camera/s177-usb/rec-061525/before.json'


def reference():
    ram = json.loads(CAMERA.read_text(encoding='utf8'))['ram']
    return {key: int.from_bytes(bytes.fromhex(ram[address]), 'little') for key, address in
            [('cap_sm', '0xc18db25c'), ('ready', '0xc18c0658'), ('queue', '0xc237f730'),
             ('lock', '0xc182c8dc')]} | {'service': int(ram['0xc18c05f8'][2:4], 16)}


def check(report):
    target = reference()
    seq = sdes_check(report)
    events = report['events']
    hits = {}
    for item in events:
        hits.setdefault(item['name'], []).append(item)
    frames = [(item['t'], int.from_bytes(bytes.fromhex(item['frame_sequence'])[:4], 'little'))
              for item in hits.get('0x102098b8', []) if len(item.get('frame_sequence', '')) >= 8]
    numbers = [n for _, n in frames]
    matches = [item for item in events if item.get('error_mask') == 0 and
               int(item['svc15'][2:4], 16) == target['service'] and
               all(item.get(k) == target[k] for k in ('cap_sm', 'ready', 'queue', 'lock'))]
    callbacks = [e for e in hits.get('0x1020a3bc', []) if int(e['regs']['r0'], 16) == 0x041a0040]
    # Require the sequence to advance before the callback, then observe
    # readiness and unlock in order. A later shutdown cannot establish LV.
    advanced = next((t for (_, prev), (t, cur) in zip(frames, frames[1:])
                     if cur == (prev + 1) % (1 << 32)), None)
    def following(rows, start):
        if start is not None:
            return next((e['t'] for e in rows if e['t'] >= start), None)
    callback = following(callbacks, advanced)
    ready = following(hits.get('ready_b', []), callback)
    release = following(hits.get('applv_release', []), ready)
    first_match = following(matches, release)
    passed = bool(seq['sequence_pass'] and not seq['masks'] and first_match is not None)
    card_matches = [e['t'] for e in matches if passed and e['t'] >= first_match and
                    e.get('card_allowed') == 1 and e.get('card_state') == 0]
    pending = None
    if events and events[-1]['svc15'][2:4] == '0b' and 'stop_acks' in events[-1]:
        last = events[-1]
        since = last['t']
        for e in reversed(events):
            if e['svc15'][2:4] != '0b':
                break
            since = e['t']
        pending = dict(received=hex(last['stop_acks']), missing=hex(0x1f & ~last['stop_acks']),
                       count=last['stop_count'], since_s=since)
    return dict(live_view_observed=passed, pending_stop=pending, target=target, sdes=seq,
                first_verified_s=first_match if passed else None, card_allowed_times_s=card_matches,
                times_s=[e['t'] for e in matches], output_numbers=numbers,
                first_callback=callbacks[0]['t'] if callbacks else None,
                release_times=[e['t'] for e in hits.get('applv_release', [])],
                coverage_verified=False, recording_verified=False,
                scope='Five sampled service fields plus output callback. No pixel or file validation.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('trace', type=Path)
    result = check(json.loads(parser.parse_args().trace.read_text(encoding='utf8')))
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result['live_view_observed'] else 1)
