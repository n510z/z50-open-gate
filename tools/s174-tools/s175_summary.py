# SPDX-License-Identifier: GPL-2.0-or-later
"""Compare observed S174/S175 FE waits, event delivery, lock and queue snapshots."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re


class Spi3Probes:
    """Recognize the ordinary lens probe header across arbitrary FIFO bursts.

    Compare nightglasses/z7ii-qemu baa8aa78 docs/devices/lens/protocol.md.
    The Z50 transmission alone says nothing about a reply or the GPIO mapping.
    Stop at a different packet to avoid interpreting its payload as headers.
    """
    def __init__(self):
        self.buf = bytearray()
        self.first = self.last = self.stop = None
        self.bursts = self.probes = self.gaps = 0

    def feed(self, line):
        self.bursts += 1
        if self.stop:
            return
        data = re.fullmatch(r'Z50_SPI3_TX words=(\d+) data=([0-9a-fA-F,]+)', line.strip())
        if not data or len(data[2].split(',')) != int(data[1]):
            self.stop = 'invalid burst'
            return
        for token in data[2].split(','):
            if len(token) != 4:
                self.stop = 'invalid word'
                return
            self.buf.extend(int(token, 16).to_bytes(2, 'little'))
        while len(self.buf) >= 8:
            h = self.buf[:8]
            if h[0] != 0x55 or h[2:7] != bytes.fromhex('ff1f000100'):
                self.stop = 'other packet'
                return
            if sum(h) & 255:
                self.stop = 'checksum'
                return
            if self.last is None:
                self.first = h[1]
            elif h[1] != (self.last + 1) % 256:
                self.gaps += 1
            self.last = h[1]
            self.probes += 1
            del self.buf[:8]

    def report(self):
        return dict(bursts=self.bursts, valid_probe_headers=self.probes,
                    first_seq=self.first, last_seq=self.last, sequence_gaps=self.gaps,
                    stop=self.stop, buffered_bytes=len(self.buf))


def summarize(folder):
    data = json.loads((folder/'trace.json').read_text(encoding='utf8'))
    events = data['events']
    ident = data['provenance']
    opts = ident['device_options']
    if not events:
        raise ValueError(f'Empty run {folder}')
    counts = Counter()
    logs = {}
    unknown = Counter()
    spi3 = Spi3Probes()
    with (folder/'devices.log').open(encoding='utf8', errors='replace') as stream:
        for line in stream:
            if not line.startswith('Z50_'):
                continue
            key = line.partition(' ')[0]
            if key == 'Z50_SPI3_TX':
                spi3.feed(line)
            if key in ('Z50_SDES_PREARM', 'Z50_PPC_FRAME_SDES', 'Z50_PPC_CHANNELS', 'Z50_ISP_STATS', 'Z50_PPC_FRAME_START',
                       'Z50_TG_PERIODIC_TEST_SOURCE', 'Z50_TRACE_UNMODELED'):
                counts[key] += 1
                entry = logs.setdefault(key, {'first':line.strip()})
                entry['last'] = line.strip()
            if key == 'Z50_TRACE_UNMODELED':
                fault = re.search(r'([RW] [a-f0-9]+).*?pc=([a-f0-9]+)', line)
                if fault:
                    unknown[' '.join(fault.groups())] += 1
    def seen(*names):
        return [x for x in events if x['name'] in names]
    def distribution(rows, reg):
        return Counter(hex(int(x['regs'][reg], 16)) for x in rows)
    post = seen('enqueue_event10', 'message_04190002')
    consume = seen('consume_event10', 'consume_04190002')
    dispatch = seen('transition', 'svc15_transition')
    locks = seen('applv_lock')
    later = [x for x in seen('applv_release') if locks and x['t'] > locks[0]['t']]
    return dict(
        firmware=ident['firmware']['sha256'], qemu=ident['qemu']['sha256'],
        matched_build=ident['binary_matches_build_manifest'] and ident['source_matches_build_manifest'],
        timing=next((s for s in ident['command'] if s.startswith('shift=')), None),
        switches={k:v for k,v in opts.items() if k.startswith(('Z50_PPC_', 'Z50_TG_', 'Z50_ISP_STATS', 'Z50_TIMER_', 'Z50_SPI3_', 'Z50_SDES_'))},
        last={k:events[-1].get(k) for k in ('t','queue','ready','lock','mode','setting','keys','lvsvc','event1')},
        peak_queue=max(x['queue'] for x in events),
        queue60_first_s=next((x['t'] for x in events if x['queue']==60), None),
        spi3_tx=spi3.report(), last_state=int(events[-1]['svc15'][2:4],16) if 'svc15' in events[-1] else None,
        fe_waits=distribution(seen('fe_wait'),'r1'), fe_returns=distribution(seen('fe_result'),'r0'),
        transition_counts=Counter('/'.join(str(int(x['regs'][r],16)) for r in ('r7','r10','r0')) for x in dispatch),
        event10_attempts=len(post), event10_queue_full=sum(x['queue']==60 for x in post),
        event10_consumed=len(consume), first_lock_s=locks[0]['t'] if locks else None,
        observed_release_after_lock_s=later[0]['t'] if later else None,
        hits=Counter(x['name'] for x in events), log_counts=counts, samples=logs, faults=unknown)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('folders', type=Path, nargs='+')
    ap.add_argument('--output', type=Path, required=True)
    args = ap.parse_args()
    result = dict(scope='Observations only. Breakpoint hit limits and MMIO log caps apply. '
                        'No inference of recording or guest frame completion from queue progress.',
                  runs={f.name: summarize(f) for f in args.folders})
    args.output.write_text(json.dumps(result, indent=2), encoding='utf8')


if __name__ == '__main__':
    main()
