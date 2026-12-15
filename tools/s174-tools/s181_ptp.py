# SPDX-License-Identifier: GPL-3.0-or-later
"""Probe WI 94FD/FEE2 in disposable QEMU after recording autonomous LV."""
import json
import struct
import sys
from pathlib import Path

from s180_buffers import ROOT, live

sys.path.insert(0, str(ROOT/'emulator/tools/z50_usb'))
from s179_display import sample, FIELDS

WI = '11e4ec2479de6061ac94127063c8c6be94179c89a8d85e17549bec7c0fddd180'
# First check outstanding buffers and both IIP balances, then the remaining fields.
BLOCKS = tuple(dict.fromkeys([0xc18c0650, 0xc18908c0, 0xc18908d0, 0xc1890980] +
                             [a & ~15 for a, _ in FIELDS.values()]))


class RspWords:
    """Use the same field layout and block boundaries as the USB reader."""
    def __init__(self, remote):
        self.remote = remote

    def words(self, address):
        return self.remote.memory(address, 16)


def verify(params, raw):
    return bool(params and len(params) == 5 and int(params[0], 16) == 0x2001
                and tuple(int(v, 16) for v in params[1:]) == struct.unpack('<4I', raw))


def probe(session, firmware, events, output):
    import ptp_virtual_session as ptp
    import record_probe
    result = dict(usb_transport_modeled=False, passed=False, requests=[],
                  method='WI 94FD dispatch, guest SEND_RESP stub in disposable QEMU, no USB device',
                  scope='Only pre_call is autonomous. Success requires every FEE2 block to match at SEND_RESP.')
    try:
        metadata = json.loads(firmware.with_suffix('.json').read_text(encoding='utf8'))
        if session.provenance['firmware']['sha256'] != WI or metadata['sha256'] != WI:
            raise ValueError('Expected the verified WI build')
        address = int(metadata['operation_records']['0x94FD begin'], 16)
        entry = int.from_bytes(session.remote.memory(address, 4), 'little')
        if address != 0x11387ff0 or entry != (int(metadata['layout']['fd_begin2'], 16) | 1):
            raise ValueError('Unexpected guest operation table')
        result['entry'] = hex(entry)
        result['pre_call'] = sample(RspWords(session.remote))
        result['last_queues'] = [e['queue'] for e in events[-3:]]
        if (len(events) < 3 or not all(live(e) and not e['queue'] for e in events[-3:])
                or not live(result['pre_call'])):
            result['status'] = 'no_stable_live_view'
            return
        result['stub'] = ptp.install_virtual_sender(session)
        for base in BLOCKS:
            request = ptp.container(0xfee2, [base, 0, 0, 0])
            row = dict(address=hex(base), matches=False, responses=[])
            result['requests'].append(row)

            def capture(remote, regs):
                response = ptp.capture_response(remote, regs)
                expected = remote.memory(base, 16)
                response['rsp'] = expected.hex()
                response['matches'] = verify(response['params'], expected)
                row['responses'].append(response)
                return response

            record_probe.call_on(session, '02', entry & ~1, [0, ('scratch', 0)],
                                 payload=request, observe=(ptp.SEND_RESP,), capture=capture, seconds=15)
            if len(row['responses']) != 1 or not row['responses'][0]['matches']:
                result['status'] = 'missing_or_mismatched_response'
                return
            row['matches'] = True
        result.update(status='all_blocks_matched', passed=True)
    except Exception as exc:
        # Never re-enter a timed out task. Caller closes the disposable guest.
        result.update(status='probe_error', error=repr(exc)[:400])
        raise
    finally:
        output.write_text(json.dumps(result, indent=2), encoding='utf8')
        print('PTP', result.get('status'), len(result['requests']), flush=True)
