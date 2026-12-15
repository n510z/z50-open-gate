# SPDX-License-Identifier: GPL-2.0-or-later
"""C2.60 service 0x15 queue trace. Same arguments and disposable card as s174_trace.

Use with --device Z50_USB_IDLE_MODEL=1 --device Z50_SDES_TRANSITIONS=1
--device Z50_SPI3_IDLE_MODEL=1. No guest calls or writes. The 16-hit cap on
each breakpoint is shared with s174_trace. Use --free for unbiased snapshots.
"""
from collections import Counter
import struct

import s174_trace as trace

QUEUE = 0xc237f724
POINTS = {
    0x1013b5fe: 'submit', 0x1013ae5a: 'consume', 0x1013ae5c: 'return',
    0x10079224: 'frame_source', 0x10078656: 'message_source',
    0x1007c878: 'wait5_begin', 0x1007c87c: 'wait5_end',
    0x1007910e: 'bit2', 0x10145294: 'processed',
    0x10146e36: 'message_04190002', 0x1014609e: 'consume_04190002',
    0x101423c8: 'post_ready_a', 0x101472ca: 'post_ready_b',
    0x1013c8f4: 'ready_a', 0x101460e4: 'ready_b',
    0x102f3f74: 'applv_lock', 0x102f257c: 'applv_release',
}
base_snapshot = trace.snapshot


def read_queue(r):
    base, stride, capacity, count, rd = struct.unpack('<IB3xIII', r.memory(QUEUE, 0x14))
    q = dict(base=hex(base), stride=stride, capacity=capacity, count=count, rd=rd)
    if not capacity:
        return q
    if (stride != 0x4c or capacity != 60 or count > capacity or rd >= capacity or
            not 0xc0000000 <= base <= 0xffffffff - capacity * stride):
        q['invalid_header'] = True
        return q
    if count:
        buf = r.memory(base, capacity * stride)
        jobs = [struct.unpack_from('<IIIII', buf, ((rd+i) % capacity)*stride) for i in range(count)]
        q['callbacks'] = dict(Counter(hex(item[0]) for item in jobs))
        q['first'] = [hex(v) for v in jobs[0]]
        q['last'] = [hex(v) for v in jobs[-1]]
        q['other'] = [[i, *map(hex, item)] for i, item in enumerate(jobs) if item[0] != 0x10145c5f]
    return q


def snapshot(r):
    item = base_snapshot(r)
    item['ring'] = read_queue(r)
    regs = r.registers()
    pc = int(regs['r15'], 16) & ~1
    if pc == 0x1013ae5a:
        item['dequeued'] = r.memory(int(regs['r0'], 16), 20).hex()
    elif pc == 0x1013b5fe:
        size = int(regs['r2'], 16)
        addr = int(regs['r1'], 16)
        if addr and 0 < size <= 64:
            item['payload'] = r.memory(addr, size).hex()
    return item


if __name__ == '__main__':
    trace.snapshot = snapshot
    trace.POINTS = POINTS
    # s174_trace replaces its event entry with LV_POINTS under --lv-ready.
    trace.POINTS[0x10143628] = 'svc15_event'
    trace.main()
