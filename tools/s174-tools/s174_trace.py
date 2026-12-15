# SPDX-License-Identifier: GPL-2.0-or-later
"""Observe WI boot and recording. Only opt-in experiments may modify guest RAM."""
import argparse
from datetime import datetime
import json
import re
import os
import shutil
import socket
import struct
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'emulator/emulator'))
import boot_health
import session_z50
import z50_input

POINTS = {
    0x10035708: 'checkpoint', 0x100d99e2: 'mode_write', 0x100d9bd6: 'bit_write',
    0x1010f10a: 'request_stop', 0x1010f11e: 'wait_return', 0x1010f13a: 'request_start',
    0x1013f360: 'svc15', 0x102f3f74: 'applv_lock', 0x102f257c: 'applv_release',
    0x10109302: 'cb92', 0x100d928a: 'irq92', 0x10116b3e: 'irq94',
    0x10143628: 'svc15_event', 0x10142fe8: 'svc15_start', 0x101431b8: 'svc15_submit',
    0x100bf69a: 'sdes_state', 0x100be724: 'sdes_select', 0x100d9d52: 'sdes_enable',
    0x103697d2: 'usb_read', 0x1005f354: 'lv_publish',
}


# C2.60. At 0x10143640 the dispatcher has already looked up the next state.
LV_POINTS = {
    0x100c7550: 'fe_wait', 0x100c7554: 'fe_result', 0x100c988e: 'fe_done',
    0x10143640: 'svc15_transition', 0x1013c8f4: 'ready_a', 0x101460e4: 'ready_b',
    0x10143caa: 'msg_c', 0x10142840: 'msg_check', 0x1007910e: 'bit2',
    0x1007c87c: 'wait5_result', 0x1007cbb6: 'wait4_result',
    0x100c78a4: 'edge2_direct', 0x100c78ce: 'edge2_counted',
    0x10146e36: 'enqueue_event10', 0x1014609e: 'consume_event10',
    0x101423c8: 'enqueue_ready_a', 0x101472ca: 'enqueue_ready_b',
    0x101439f4: 'state16', 0x10145dc8: 'frame_result',
}


def snapshot(r):
    def word(addr, size=4):
        return int.from_bytes(r.memory(addr, size), 'little')
    return dict(error_mask=word(0xc24dfb0c), error_1814=word(0xc24dfb50),
                wait_mask=word(0xc18db294), fe_flags=word(0xc261dd54), fe_drain=word(0xc261dd58), fe_pending=word(0xc18db5c8),
                fe_context=r.memory(0xc18db5c0,20).hex(),
                svc15=r.memory(0xc18c05f8, 0x28).hex(), cap_sm=word(0xc18db25c, 1),
                allocated=word(0xc18c0648), submitted=word(0xc18c064c),
                stop_count=word(0xc18c0650), stop_acks=word(0xc18c0654),
                retained_count=word(0xc18c06f4),
                output_balance=word(0xc18908d4), input_balance=word(0xc18908c8),
                output_live=word(0xc1890932, 1),
                ready=word(0xc18c0658), lvsub=r.memory(0xc23879b0, 2).hex(),
                lock=word(0xc182c8dc), mode=word(0xc18c05fb, 1),
                prep=word(0xc18c0609, 1), movie_buffer=word(0xc18c06c8), setting=word(0xc24df5f4),
                remaining_ms=word(0xc288fd2c), card_allowed=word(0xc18e70c0, 1), card_state=word(0xc18e70c4),
                volume_event=word(0xc18e70ec, 1), media_state=word(0xc288fca8, 1),
                media_second=word(0xc288fcc8, 1), media_index=word(0xc288fce8, 1),
                output_request=word(0xc23649b4), output_mode=word(0xc18bea74, 1),
                display_block=word(0xc181d820, 1), display_mask=word(0xc182338c), display_config=r.memory(0xc2364968, 0x1c).hex(),
                frame_control=r.memory(0xc1890930, 0x64).hex(),
                lens_service=r.memory(0xc18dd8f8, 2).hex(),
                lens_mount=r.memory(0xc18dd5c2, 4).hex(),
                op=word(0xc18dd8f9, 1), callback=hex(word(0xc18dd934)),
                event1=word(0xc20115b0), lvsvc=r.memory(0xc23879a4, 8).hex(),
                obj=[word(0xc2387c80+i, 1) for i in (0, 5, 0x44)],
                capture=r.memory(0xc18c0140, 4).hex(), queue=word(0xc237f730),
                callbacks=r.memory(0xc18dd930,8).hex(),
                keys=r.memory(0xc1f94b84+32, 8).hex())


# WI C2.60. Read QEMU's passive IIP shadow registers only when requested.
# Sampling them for every breakpoint would evict the device's startup log.
def iip_job_sample(r, pc, regs):
    def words(addr, n):
        data = r.memory(addr, n*4)
        return [int.from_bytes(data[i:i+4], 'little') for i in range(0, n*4, 4)]
    frame, = words(0x20100044, 1)
    result = dict(iip_frame=frame)
    if pc == 0x10292dfe:
        ptr = int(regs['r0'], 16)
        if ptr & 3 or not 0x80000000 <= ptr <= 0xdfffffec:
            raise ValueError('invalid WI input descriptor')
        result['wi_push'] = list(struct.unpack('<HHIIII', r.memory(ptr, 20)))
        result['wi_attempt_done'] = words(0xc180a808, 2)
        result['wi_iip_queues'] = wi_queue_depths(words)
    if pc == 0x10127de6:
        # Width/height are computed by WI from the actual mesh, not from
        # the video dimensions. Keep the cells to allow independent replay.
        base, nx, ny, mode = (int(regs['r'+str(i)],16) for i in range(4))
        # WI preview uses 30 x 136 tiles. Bound reads by a mesh slot.
        if (0 < nx <= 511 and 0 < ny <= 255 and 40*nx*ny <= 0x80000
                and not base % 4 and 0x80000000 <= base <= 0xe0000000-40*nx*ny):
            result['frect'] = dict(addr=hex(base), shape=[nx,ny], mode=mode, lr=regs['r14'],
                corners=[words(base+40*i,10) for i in (0,nx-1,(ny-1)*nx,nx*ny-1)],
                lists={str(i): words(a+0x50,4) for i,a in ((8,0xc18b2d50),(22,0xc18b2dd8))},
                half=[words(a,4) for a in (0xc18b2e8c,0xc18b2f2c,0xc18b2fc8,0xc18b3000)],
                sl=[words(a+0x2c,4) for a in (0xc18b33d0,0xc18b3470)])
    if pc == 0x10127de2:
        # LR and SP are restored before the cache-clean tail call. WI
        # overwrites the saved r2/r3 slots, so use only stack arguments.
        sp, dst = (int(regs[k], 16) for k in ('r13', 'r0'))
        args = words(sp, 8)
        if args[7] != dst or dst & 3 or not 0x80000000 <= dst <= 0xdfffffe0:
            raise ValueError('Unexpected WI AFN call frame')
        result['afn'] = dict(caller=hex(int(regs['r14'], 16) & ~1),
                             stack=args, table=words(dst, 8))
    # WI movie-start barrier. Record the request and its two independent
    # callbacks only when the corresponding diagnostic points are armed.
    if pc in (0x1006b510, 0x1006b520, 0x1006b440, 0x1006b458):
        result['start_profile'] = r.memory(0xc2896595, 1)[0]
        result['start_flags'] = words(0xc2896504, 1)[0]
        if pc == 0x1006b520:
            result['start_events'] = words(int(regs['r13'], 16), 1)[0]
    if pc in (0x102772ee, 0x10277354, 0x10277360, 0x10277376, 0x104d6062, 0x104d60aa,
              0x104d57c8, 0x1026cf94, 0x1026cf9e, 0x1026cfb6):
        result['encoder_state'] = r.memory(0xc1816a30, 0x70).hex()
        result['encoder_ready'] = r.memory(0xc180a7c4, 1)[0]
    if pc == 0x1012742c:
        # S202: WI has populated the 2E descriptor at this return site.
        desc = int(regs['r4'], 16)
        if not 0x80000000 <= desc <= 0xdfffff98 or desc & 3:
            raise ValueError('Invalid WI secondary descriptor')
        result['secondary_2e'] = dict(address=hex(desc), descriptor=r.memory(desc, 0x68).hex(),
                                     prm=words(0xd038c000, 4), size=words(0xd038c400, 2))
    if pc == 0x100b2ed2:
        desc = int(regs['r5'], 16)
        result['preview_class'] = dict(kind=int(regs['r6'], 16), address=hex(desc))
        if 0x80000000 <= desc <= 0xdfffffe4:
            result['preview_class']['descriptor'] = r.memory(desc, 28).hex()
    if pc == 0x100b2f6e:
        desc = int(regs['r8'],16)
        result['preview_source'] = dict(kind=r.memory(int(regs['r0'],16),1)[0],
                                        width=int.from_bytes(r.memory(desc+10,2),'little'))
    if pc == 0x102772ee:
        result['wi_avc_buffers'] = words(0xc1d7722c, 12)
        result['wi_scaler'] = words(0xc18b6630, 8)
        result['wi_grid'] = words(0xc18b20e8, 34)
        cols, rows = struct.unpack('<HH', struct.pack('<I', result['wi_grid'][21]))
        ptr = result['wi_grid'][22]
        if (0 < cols <= 256 and 0 < rows <= 512 and
                0x80000000 <= ptr <= 0xe0000000 - rows*cols*40 and not ptr % 4):
            result['wi_grid_samples'] = [
                words(ptr+40*i, 10) for i in (0, cols-1, cols*(rows//2)+cols//2,
                                              cols*(rows-1), cols*rows-1)]
        result['wi_b60'] = words(0xc18b2428, 30)
        request = int(regs['r0'], 16)
        if 0x80000000 <= request <= 0xdffffff4:
            desc, count, repeats = words(request, 3)
            result['encoder_request'] = [hex(desc), count, repeats]
            if 0x80000000 <= desc <= 0xdfffffe4:
                result['encoder_input'] = r.memory(desc, 0x1c).hex()
    if pc in (0x102bed12, 0x1020c966, 0x1020951e, 0x10209522, 0x100ac14e,
              0x100ac19c, 0x100ac1a0, 0x10209718, 0x10209558):
        result['wi_stop_units'], _, result['wi_stop_mask'] = words(0xc1890864, 3)
        result['wi_iip_queues'] = wi_queue_depths(words)
    if pc == 0x1012ee80:
        # S215 WI thumb: ldr r0,[r0] after ctx->slot->head->data.
        # A null address must be observed, never dereferenced by the probe.
        from s215_fault import observe
        result['lviip'] = observe(words, regs)
        result['wi_iip_queues'] = wi_queue_depths(words)
        result['wi_attempt_done'] = words(0xc180a808, 2)
    if pc in (0x1029317e, 0x102931ce):
        result['wi_source'] = 'cached' if pc == 0x1029317e else 'new'
        result['wi_iip_queues'] = wi_queue_depths(words)
        result['wi_repeat_byte'] = r.memory(0xc1d77228, 1)[0]
        result['wi_cached'] = words(0xc1d77258,3)
    if pc in (0x102bed12, 0x1029317e, 0x102931ce):
        result['wi_banks'] = words(0xc1d774bc, 7)
        result['wi_output'] = words(0xc1d77508, 2)
        result['wi_attempt_done'] = words(0xc180a808, 2)
        result['wi_partial'] = words(0xc1d82cd0, 1)[0]
        result['wi_iip_jobs'] = words(0xc189097c, 1)[0]
    if pc == 0x1026cf3e:
        request = int(regs['r0'], 16)
        if 0x80000000 <= request <= 0xdfffff90:
            result['movie_request'] = r.memory(request, 0x70).hex()
    if pc in (0x101f3930, 0x101f397a, 0x1013b3da, 0x101bada4, 0x10255c44, 0x101f3aec,
              0x1013bc82, 0x1013bfde, 0x10368c36):
        result['clock_state'] = words(0xc180e980, 12)
    if pc == 0x101f3aec:
        result['rtc_input'] = list(struct.unpack('<H6BH', r.memory(int(regs['r0'], 16), 10)))
    if pc in (0x101f397a, 0x101bada4, 0x1013bc82):
        base = int(regs[{0x101f397a: 'r5', 0x101bada4: 'r1', 0x1013bc82: 'r0'}[pc]], 16)
        source = base + (0x16e4 if pc == 0x1013bc82 else 0)
        if 0x80000000 <= source <= 0xdffffff6:
            result['clock_timestamp'] = list(struct.unpack('<H6BH', r.memory(source, 10)))
    if pc == 0x10368c36:
        stamp = int(regs['r1'], 16)
        if 0x80000000 <= stamp <= 0xdffffff6:
            result['fat_timestamp'] = list(struct.unpack('<H6BH', r.memory(stamp, 10)))
    if pc == 0x10255c44:
        source = int(regs['r1'], 16)
        if 0x80000000 <= source <= 0xdffffff6:
            result['descriptor_timestamp'] = list(struct.unpack('<H6BH', r.memory(source, 10)))
    if pc in (0x10411c42, 0x10411f6a, 0x1008f5aa, 0x101da02a):
        result['gui_context'] = [hex(x) for x in words(0xc1823368, 24)]
    if pc in (0x1041178a, 0x104117a8, 0x104117ac, 0x104117ce, 0x104117f2):
        result['gui_descriptors'] = [hex(x) for x in words(0xc182343c, 27)]
    if pc in (0x10203aa6, 0x102012cc, 0x1012179e, 0x1041178a, 0x104117ac):
        result['gui_pool'] = hex(words(0xc261eea4, 1)[0])
    if pc in (0x1008f5aa, 0x1008f544):
        result['idmac_request'] = [hex(x) for x in words(int(regs['r4'], 16), 9)]
    if pc in (0x101d9efc, 0x101da2b4):
        request = int(regs['r5' if pc == 0x101d9efc else 'r10'], 16)
        if 0x80000000 <= request <= 0xdfffff00:
            result['transfer_message'] = [hex(x) for x in words(request, 7)]
    if pc in (0x1013f1a4, 0x100b1fa8, 0x100b1046):
        result['movie_properties'] = words(0xc2377024, 6)
        result['imp_enable_status'] = words(0x20380020, 2)
        result['imp_run'] = words(0x20380084, 1)[0]
        result['return_cadence'] = words(0xc18fc0e4, 8)
    if pc in (0x100ad52e, 0x100ad5c0, 0x100ad5ea, 0x10209b4a, 0x100b226a):
        result['ring_masks'] = [
            sum(1 << i for i, addr in enumerate(words(0x20102200 + row*64, 9)) if addr)
            for row in range(8)]
    if pc in (0x100b21ea, 0x100b1f4c, 0x10209b46):
        job = int(regs['r0'], 16)
        if 0xc0000000 <= job <= 0xdfffff88:
            seq, failed, _, desc = words(job, 4)
            result.update(job_seq=seq, job_failed=failed, job_desc=hex(desc),
                          job_flag=r.memory(job + 0x74, 1)[0])
    if pc in (0x100e57d4, 0x100e57d6, 0x100e5780, 0x100e5818):
        stage = int(regs['r4'], 16)
        if 0xc0000000 <= stage <= 0xdfffffd0:
            task = words(stage, 12)
            result['pipeline_stage'] = task[9]
            if 0xc0000000 <= task[0] <= 0xdfffff88:
                result['pipeline_job'] = words(task[0], 4)
            if 0xc0000000 <= task[1] <= 0xdfffff10 and task[9] < 20:
                result['pipeline_call'] = words(task[1] + task[9]*12, 3)
    if pc in (0x100aec00, 0x100aec1a, 0x100aebe0, 0x100aebee):
        job = int(regs['r4' if pc == 0x100aebe0 else 'r0'], 16)
        if 0xc0000000 <= job <= 0xdfffff88:
            result['job_header'] = words(job, 30)
            result['job_table'] = words(int(regs['r7'], 16), 16) if (
                0xc0000000 <= int(regs['r7'], 16) <= 0xdfffffc0) else []
            if 0xc0000000 <= int(regs['r4'],16) <= 0xdfffffd0:
                stage = words(int(regs['r4'],16), 12)
                result['job_stage'] = stage
                if 0xc0000000 <= stage[1] <= 0xdfffff10:
                    result['job_functions'] = words(stage[1], 60)
    return result


def stalled_start(samples):
    """WI startup only. Detect a growing backlog on both sides over 3 samples."""
    if len(samples) < 3:
        return False
    a, b, c = samples[-3:]
    if c['t'] - a['t'] < 7 or c.get('input_balance', 0) < 96:
        return False
    return (all(e['mode'] in (24, 25) and e['ready'] != 3 and not e['prep']
                and not e.get('rec_state') and not e['error_mask'] for e in (a, b, c))
            and all(0 < a[k] < b[k] < c[k] for k in ('input_balance', 'output_balance'))
            and c['queue'] > a['queue'])


def saturated_boot(samples):
    """WI stuck before Live View with a full capture queue and no frames."""
    if len(samples) < 6:
        return False
    from s180_buffers import sequence
    first, last = samples[0], samples[-1]
    if 'virtual_ms' in first and 'virtual_ms' in last:
        elapsed = (last['virtual_ms'] - first['virtual_ms']) / 1000
    else:
        elapsed = last['t'] - first['t']
    return elapsed >= 20 and all(
        e['mode'] == 2 and e['queue'] == 60 and e['svc15'][2:4] == '02'
        and e['cap_sm'] == 1 and not e['ready'] and not e['prep']
        and not e.get('rec_state') and not e['error_mask']
        and e['allocated'] == 1 and sequence(e) == 0 for e in samples)


def wi_queue_depths(words):
    # WI 0x1020cc66 removes jobs from these three lists. The unlink
    # routine at 0x1017217e decrements the word after head and tail.
    return [words(base+8, 1)[0] for base in (0xc233f2a0, 0xc233f2c0, 0xc233f2e0)]


def observe(s, duration, points, report, fixture=None):
    r = s.remote
    def bp(cmd, pc):
        if r.command(f'{cmd}0,{pc:x},2') != 'OK':
            raise RuntimeError(f'breakpoint {cmd} {pc:x}')
    key_queue = list(report.get('ready_keys', []))
    recording_since = None
    recorder_irqs = 0
    rec_high_water = 0
    idle_frame = None
    startup_samples = []
    repeat_samples = []
    selector_phase = None
    full_queue = []
    next_key = 0
    pending = report.get('late_points', [])
    imp_watch = False
    watching = report.get('watch_err', False)
    if watching:
        result = r.command('Z3,10ce90fe,2')
        if result != 'OK':
            raise RuntimeError(f'Read watchpoint not supported: {result}')
    for addr in points:
        bp('Z', addr)
    start = time.monotonic()
    end = start + duration
    counts = {}
    live_samples = 0
    service_seen = False
    while time.monotonic() < end:
        virtual = report.get('record_sample_ms')
        if virtual:
            # The board stops itself on guest time. Don't inject a competing
            # Ctrl+C every four host seconds while waiting for that stop.
            kind = s._wait_stop(max(.05, min(90, end-time.monotonic())))
            if kind == 'interrupt':
                continue
            pkt = s.packet
        else:
            r.send('c')
            r.sock.settimeout(max(.05, min(4, end-time.monotonic())))
            try:
                pkt = r.receive()
            except socket.timeout:
                r.sock.sendall(b'\x03')
                # A WI capture can still be completing a long device operation.
                # Wait for the same interrupt reply without sending Ctrl+C twice.
                r.sock.settimeout(45 if report.get('record_seconds') else 10)
                pkt = r.receive()
        r.sock.settimeout(10)
        if 'thread:' in pkt:
            r.command('Hg' + pkt.split('thread:')[1].split(';')[0])
        regs = r.registers()
        pc = int(regs['r15'], 16) & ~1
        imp_hit = imp_watch and pkt.startswith('T05') and ('watch:' in pkt or pc not in points)
        if imp_hit:
            if r.command('z2,c1d88cf0,4') != 'OK':
                raise RuntimeError('Failed to clear IMPTRAN0 watchpoint')
            imp_watch = False
        watched = watching and pkt.startswith('T05') and ('watch:' in pkt or pc not in points)
        if watched:
            if r.command('z3,10ce90fe,2') != 'OK':
                raise RuntimeError('Failed to clear Err watchpoint')
            watching = False
        hit = pkt.startswith('T05') and pc in points and not watched and not imp_hit
        if not hit and not watched and not imp_hit and not pkt.startswith('T02'):
            raise RuntimeError((pkt, regs))
        name = points[pc] if hit else 'sample'
        item = dict(t=round(time.monotonic()-start, 3), name=name, pc=hex(pc), **snapshot(r))
        if 'photo_exit' in report:
            from s205_release import sample_pools
            if hit:
                bp('z',pc)
                del points[pc]
            if not hit or name.startswith('exit_'):
                state = sample_pools(r,item['t'])
                state.update(name=name,mode=item['mode'],ready=item['ready'],lock=item['lock'],
                             error_mask=item['error_mask'],queue=item['queue'],r0=regs.get('r0'))
                report['photo_exit'].append(state)
                if (pc == 0x10121e0c and hit and fixture.info.get('restored_inputs')
                        and os.environ.get('Z50_TEST_PHOTO_EXIT') == '1'):
                    import s206_pool
                    try:
                        s206_pool.retire(r,state,regs)
                    except ValueError as err:
                        state['imp_refused'] = str(err)
                if len(report['photo_exit']) >= 48 or (state['layout'] in (0,2) and not hit and not state['lock']
                        and state['ready']==3 and len(report['photo_exit'])>=10):
                    return
            continue
        if fixture:
            fixture.observe(r, item)
            if hit and fixture.info.get('og_stop'):
                from s214_stop import align as align_og, sample as sample_og
                if pc == 0x102aac10:
                    entry = align_og(r,int(regs['r0'],16),fixture.info.get('shadow30',False),fixture.info.get('width_control'))
                    fixture.info.setdefault('avc_setups',[]).append(entry)
                if pc in report.get('stop_points', []):
                    item['evf'] = sample_og(lambda a,n: struct.unpack(f'<{n}I',r.memory(a,4*n)))
            if hit and pc == 0x102aac10 and fixture.info.get('avc40'):
                from s213_guest import align
                item['avc40'] = align(r, int(regs['r0'], 16))
                fixture.info.setdefault('avc_setups', []).append(item['avc40'])
        if virtual and not hit:
            item['virtual_ms'] = s.vclock_ms
        if report.get('rtc') and (not hit or key_queue or item['mode'] in (6, 16, 17)):
            # WI recorder workers. Take one coherent snapshot of the audio,
            # encoder, controller and mux states, including their stop flags.
            workers = r.memory(0xc1816a18, 0x40)
            item['rec_state'], item['rec_result'] = struct.unpack_from('<II', workers, 0x28)
            item['rec_workers'] = [workers[i] for i in (0, 1, 0x18, 0x19, 0x34, 0x35)]
            if fixture and fixture.info.get('profile') == 'lab-shadow-4176':
                from s205_release import capture
                capture(r, item, fixture.info)
            if item['prep'] >= 4:
                item['preview_result'] = int.from_bytes(r.memory(0xc2380dd8, 4), 'little')
                item['rec_checkpoint'] = int.from_bytes(r.memory(0xd038c504, 4), 'little')
            # These are raw fields, not a count of encoded frames or committed bytes.
            item['rec_words'] = list(struct.unpack('<III', r.memory(0xc1f77890, 12)))
        if report.get('watch_imp') and (imp_hit or pc in (0x101ee99c, 0x101ee9b6, 0x100ad52e) or not hit):
            item['imp_task'] = r.memory(0xc1d88cc4, 48).hex()
            item['imp_handler'] = hex(int.from_bytes(r.memory(0xc1d88cf0, 4), 'little'))
            if imp_hit:
                item.update(name='imp_write', regs=regs, stop=pkt,
                            stack=r.memory(int(regs['r13'], 16), 96).hex())
            if not imp_watch and not imp_hit and item['imp_handler'] != '0x0':
                if r.command('Z2,c1d88cf0,4') != 'OK':
                    raise RuntimeError('Cannot watch IMPTRAN0 callback')
                imp_watch = True
                item['armed_imp'] = True
        if (report.get('iip_jobs') and not hit and not watched and report['events'] and
                report['events'][-1]['name'] == 'sample' and
                report['events'][-1]['frame_control'] == item['frame_control'] and
                'nor_diagnostic' not in report):
            # WI writes its failure report to the disposable virtual NOR.
            raw = b''.join(r.memory(0x12960000 + i, 128) for i in range(0, 4096, 128))
            if raw.startswith(b'\x1b[') and b' stack[' in raw:
                report['nor_diagnostic'] = raw.rstrip(b'\xff\0').decode('ascii', errors='replace')
                item['nor_header'] = report['nor_diagnostic'][:1024]
                item['regs'] = regs
        if report.get('record_seconds') and next_key and key_queue:
            if rec_high_water and item['prep'] in (4, 5, 6, 7):
                # WI stopped autonomously. A late REC would start a second
                # movie. Preserve the failure and observe the return to LV.
                report['early_stop'] = dict(t=item['t'], irqs=rec_high_water)
                key_queue.clear()
            if item['prep'] != 3 or item['rec_state'] != 1:
                recording_since = None
                recorder_irqs = 0
            elif recording_since is None:
                recording_since = item['t']
                item['record_start_observed'] = True
            if recording_since is not None and hit and pc == 0x102bed12 and int(regs['r0'], 16) == 110:
                recorder_irqs += 1
                rec_high_water = max(rec_high_water, recorder_irqs)
                item['recorder_irqs'] = recorder_irqs
                if recorder_irqs == 80 and report.get('record_queue_probe'):
                    for addr in (0x100b1f4c, 0x100b21ea, 0x10209bfa, 0x100b1fb8,
                                 0x100b227a, 0x10209b46, 0x1029316c):
                        if addr not in points:
                            points[addr] = hex(addr)
                            bp('Z', addr)
                if recorder_irqs == 85 and report.get('record_queue_probe'):
                    for addr in (0x100e57d4, 0x100e57d6, 0x100e5780, 0x100e5818):
                        if addr not in points:
                            points[addr] = hex(addr)
                            bp('Z', addr)
        if report.get('repeat_rec') and (name == 'sample' or pc in (
                0x101195f2, 0x10119ecc, 0x1011a4d6, 0x1011a52e, 0x1011a754, 0x101f025e,
                0x1018ffa2, 0x1018ffa6)):
            item['iip_active_mask'] = int.from_bytes(r.memory(0xc1d87900, 2), 'little')
            if name != 'sample':
                item['iip_context'] = regs
        if selector_phase and name == 'sample':
            from s207_repeat import return_selector
            selector_phase = return_selector(s.device_options, item, selector_phase, report)
        if (report.get('stop_on_repeat') and hit and pc == 0x1029317e and next_key and key_queue
                and item['prep'] == 3 and item['rec_state'] == 1 and recording_since is not None):
            report.setdefault('cached_stop', dict(t=item['t'], irqs=recorder_irqs, pending=item['stop_count']))
        if (key_queue and not selector_phase and item['t'] >= next_key and not item['error_mask'] and
                (next_key or not fixture or fixture.info.get('profile') != 'lab-shadow-4176'
                 or item['stop_count'] <= 8) and
                (not virtual or next_key or name == 'sample') and
                (not next_key or not report.get('record_seconds') or
                 (recording_since is not None and item['t'] - recording_since >= report['record_seconds']
                  and (recorder_irqs >= report.get('record_irqs', 0) or 'cached_stop' in report))) and
                (next_key or not report.get('ready_sequence') or
                 int.from_bytes(bytes.fromhex(item['frame_control'])[0x50:0x54], 'little') >= report['ready_sequence']) and
                (next_key or not report.get('require_card') or
                 (item['card_allowed'] == 1 and item['card_state'] == 0)) and
                (next_key or not report.get('require_lens') or item['lens_mount'] == '01010201') and
                (next_key or (item['ready'] == 3 and not item['lock'] and item['cap_sm'] == 2 and
                              item['svc15'][2:4] == '09' and item['queue'] <= report.get('ready_queue_limit', 0)))):
            if not next_key and report.get('ready_points'):
                for addr in report['ready_points']:
                    points[addr] = hex(addr)
                    bp('Z', addr)
                item['armed_for_keys'] = report['ready_points']
                if report.get('repeat_rec'):
                    # Observe the same state machine on both sides of STOP.
                    for addr in (0x10143640, 0x10145dc8, 0x1014608e, 0x101431bc, 0x10145e62,
                                 0x10146e36, 0x1014901c, 0x10149648, 0x10209b46, 0x100b21ea,
                                 0x101195f2, 0x10119ecc, 0x1011a4d6, 0x1011a52e, 0x1011a754, 0x101f025e,
                                 0x1018ffa2, 0x1018ffa6):
                        if addr in points:
                            r.command(f'z0,{addr:x},2')
                        points[addr] = 'svc15_transition' if addr==0x10143640 else hex(addr)
                        counts[addr] = 0
                        bp('Z', addr)
            if next_key and report.get('stop_points') and 0x1020c966 not in points:
                points[0x1020c966] = '0x1020c966'
                bp('Z', 0x1020c966)
            if next_key and fixture and fixture.info.get('split_stop'):
                fixture.disarm(r, item)
            item['key_request'] = z50_input.queue_mcu_key(s.device_options, key_queue.pop(0))
            next_key = item['t'] + report.get('key_gap', 18)
        if watched:
            item.update(name='err_read', regs=regs, stop=pkt,
                        stack=r.memory(int(regs['r13'], 16), 256).hex())
        if report.get('iip_jobs') and hit and name.startswith('0x'):
            item.update(iip_job_sample(r, pc, regs))
            if report.get('grid_jobs') and pc == 0x102bed12:
                from s216_jobs import diagnostic
                item['iip_diagnostic'] = diagnostic(r.memory)
            if report.get('grid_jobs') and pc in (0x100b0100,0x100b0116,0x1012ee80,0x1020cc66):
                from s216_jobs import snapshot as job_snapshot
                item['grid_job']=job_snapshot(lambda a,n: list(struct.unpack(f'<{n}I',r.memory(a,4*n))),pc,regs)
            if report.get('trace_returns') and pc in (0x1014901c,0x10149648,0x1014904e,0x10149754,
                                                       0x1020cc66,0x100b0116,0x10142bbc,0x1014956a):
                def fetch(a,n):
                    return list(struct.unpack(f'<{n}I', r.memory(a,4*n)))
                item['wi_iip_queues'] = wi_queue_depths(fetch)
                item['return_pending_other'] = fetch(0xc18c06b8,1)[0]
                if pc in (0x1014901c,0x10149648,0x1014956a):
                    item['saved_lr'] = hex(fetch(int(regs['r13'],16)+4,1)[0])
                if pc == 0x10142bbc:
                    item['return_remaining'] = fetch(int(regs['r13'],16),1)[0]
            # Frame callbacks share the STOP entry. Limit the extra trap
            # to the handshake so that normal Live View can be sampled.
            if pc == 0x1020c966 and report.get('stop_points'):
                for addr in report['stop_points']:
                    if addr not in points:
                        points[addr] = hex(addr)
                        bp('Z', addr)
                        if addr == 0x100ac14e:
                            report['stop_callback_armed'] = True
            if pc == 0x10209718 and report.pop('stop_callback_armed', False):
                bp('z', 0x100ac14e)
                del points[0x100ac14e]
        if hit and pc == 0x100784e8:
            item['frame_token'] = r.memory(int(regs['r7'],16) + 0x48, 4).hex()
        if name in ('svc15_event', 'svc15_transition') and 'transitions' not in report:
            report['transitions'] = r.memory(0xc18c09b0, 0x168).hex()
        if hit:
            item.update(regs={k:regs[k] for k in ('r0','r1','r2','r3','r4','r5','r6','r7','r8','r9','r10','r11','r12','r14')})
            if pc in (0x1048fee0, 0x1048fb7e, 0x102a2016, 0x10079c5a, 0x10078502,
                      0x1020619c, 0x103425bc):
                item['stack'] = r.memory(int(regs['r13'], 16), 256).hex()
            if pc in (0x101454c2, 0x10149754, 0x1014903a, 0x1014904e):
                ptr = int(regs[{0x101454c2: 'r4', 0x1014904e: 'r5'}.get(pc, 'r0')], 16)
                if 0xc0000000 <= ptr < 0xdffffe00:
                    item['descriptor_addr'] = hex(ptr)
                    item['descriptor_mask'] = r.memory(ptr+12, 1)[0]
                    item['capture_mask'] = int.from_bytes(r.memory(ptr+0x140,4),'little')
                    item['descriptor_seq'] = int.from_bytes(r.memory(ptr, 4), 'little')
            if pc in (0x10142bbc, 0x10142bbe, 0x10142bdc, 0x10142bf6, 0x10142be0):
                ptr = int(regs['r7'], 16)
                if 0xc0000000 <= ptr < 0xdffffe00:
                    item['return_header'] = r.memory(ptr, 0x20).hex()
                    obj = int.from_bytes(r.memory(ptr+0x138,4), 'little')
                    if 0xc0000000 <= obj < 0xdfffd000:
                        item['source_header'] = r.memory(obj, 0x20).hex()
                        item['source_refs'] = int.from_bytes(r.memory(obj+0x2c88,4), 'little')
            if pc in (0x10077886, 0x10078048, 0x100779e6, 0x1007e5b0):
                ptr = int(regs['r4'], 16)
                if 0xc0000000 <= ptr < 0xdffffe00:
                    item['capture_descriptor'] = hex(ptr)
                    item['capture_mask'] = int.from_bytes(r.memory(ptr+0x140, 4),'little')
            if pc == 0x102ffc28:
                # C2.60 dispatch entry, after the first lock check. Retain
                # word widths so a nonzero upper byte is not missed.
                item['rec_path'] = {
                    key: int.from_bytes(r.memory(addr, size), 'little')
                    for key, addr, size in (
                        ('rec_mode', 0xc20210ec, 1), ('rec_control', 0xc2021247, 1),
                        ('rec_assignment', 0xc24e0e2c, 4), ('rec_assignment_next', 0xc24e0e30, 4),
                        ('app_guard', 0xc2387c30, 4), ('app_guard5', 0xc2387c35, 1),
                        ('obj0', 0xc2387c80, 4), ('obj5', 0xc2387c85, 1), ('obj44', 0xc2387cc4, 4))
                }
            if pc == 0x10090f0a:
                item['app_submode'] = r.memory(0xc182c574,1)[0]
                item['app_filter'] = r.memory(0xc1823307,1)[0]
                # 1015c87a -> 10208d10 branches through the current application's +4c.
                app, msg = (int(regs[k], 16) for k in ('r0', 'r1'))
                if 0xc0000000 <= app < 0xdfffffb0:
                    item['app_key_handler'] = hex(int.from_bytes(r.memory(app+0x4c, 4), 'little'))
                if 0xc0000000 <= msg < 0xdfffffc0:
                    item['app_key_message'] = r.memory(msg, 0x40).hex()
            if name == 'key_decoded':
                item['key_report'] = r.memory(z50_input.KEY_STATE, 48).hex()
                if (s.graphics/'gui-latest.ppm').exists():
                    frame = s.frame(f'key-{counts.get(pc, 0):02d}')
                    if frame.parent != Path(report['key_output']):
                        shutil.copyfile(frame, Path(report['key_output']) / frame.name)
            if pc in (0x10169e16, 0x10169f96, 0x1016a48c, 0x10168a72):
                item['output_events'] = r.memory(0xc2362164, 0x30).hex()
                item['output_profile'] = r.memory(0xc2364968, 0x60).hex()
                item['output_context'] = r.memory(0xc18bea9c, 0x20).hex()
            if pc in (0x10079040, 0x10079044, 0x10079090, 0x100792ce, 0x100792d4):
                params = r.memory(int(regs['r4'],16), 0x6c)
                item['fe_params'] = params.hex()
                stats = int.from_bytes(params[0x68:0x6c], 'little')
                if 0x80000000 <= stats <= 0xffffff80:
                    item['fe_stats'] = r.memory(stats, 0x80).hex()
            if pc in (0x100af0f0, 0x100af11a, 0x100da9ca, 0x10078322, 0x10078e8e, 0x100cb646):
                item['frame_buffers'] = r.memory(0xc261efcc, 0x100).hex()
            if pc in (0x100af0f0, 0x100af11a):
                item['input_flags'] = r.memory(int(regs['r4'], 16), 16).hex()
            if pc in (0x1016be32, 0x1016c0ec, 0x1016c14a, 0x1016c1bc, 0x1016c1f0,
                      0x10145ae6, 0x10144fc4, 0x1020982c, 0x100b0216):
                item['template'] = r.memory(0xc23649b4, 0x30).hex()
                item['output_state'] = r.memory(0xc18bea74, 0x10).hex()
                if 0x1016c0ec <= pc <= 0x1016c1f0:
                    cfg = int(regs['r4'], 16)
                    item['config_head'] = r.memory(cfg, 0xb0).hex()
            if pc in (0x1020982c, 0x1007ab88, 0x100792ce, 0x10144f58):
                params = int(regs['r4'], 16)
                if 0x80000000 <= params <= 0xfffffd00:
                    frame = r.memory(params, 0x144)
                    cfg = int.from_bytes(frame[0x138:0x13c], 'little')
                    item['param_block'] = frame.hex()
                    if 0x80000000 <= cfg <= 0xffffd000:
                        item['config_address'] = hex(cfg)
                        item['output_route'] = int.from_bytes(r.memory(cfg+0x428, 4), 'little')
                        item['output_config'] = r.memory(cfg, 0x90).hex()
                        item['output_mask'] = int.from_bytes(bytes.fromhex(item['output_config'])[0x7c:0x80], 'little')
            if pc == 0x100b0216:
                desc = r.memory(int(regs['r0'], 16), 0x78)
                item['frame_input'] = desc.hex()
                ref = int.from_bytes(desc[12:16], 'little')
                if 0xc0000000 <= ref <= 0xffffff9f:
                    item['frame_ref'] = r.memory(ref, 0x60).hex()
                item['frame_dispatch'] = r.memory(0xc1890850, 0x30).hex()
            if pc in (0x100b1f4c, 0x100b21ea):
                item['output_descriptor'] = r.memory(int(regs['r0'], 16), 0x78).hex()
            if pc in (0x1020d098, 0x1020cf9a):
                item['descriptor'] = r.memory(int(regs['r4'], 16), 0x78).hex()
                item['frame_controller'] = regs['r8']
            if pc == 0x1020619c:
                item['error_info'] = r.memory(0xc24dfb00, 128).hex()
            if pc in (0x100784e8, 0x10079c4c, 0x10079c5a, 0x1020982c, 0x102098b8):
                item['frame_sequence'] = r.memory(0xc1890980, 8).hex()
            if name.startswith('lens_'):
                item['lens_connected'] = r.memory(0xc18dd5c2, 4).hex()
                item['lens_state'] = r.memory(0xc18fafc0, 8).hex()
                item['lens_cmd'] = r.memory(0xc296f874, 2).hex()
                if name == 'lens_validate':
                    item['rx_valid'] = int(regs['r0'], 16) == 1
                    desc = r.memory(0xc296f870, 24)
                    n = int.from_bytes(desc[10:12], 'little')
                    addr = int.from_bytes(desc[20:24], 'little')
                    if 4 <= n <= 7426 and 0xc0000000 <= addr <= 0xffffffff - n:
                        item['lens_rx_prefix'] = r.memory(addr, min(n, 16)).hex()
            if name == 'fe_wait':
                item['requested'] = int(regs['r1'], 16)
            if name == 'fe_result':
                item['wait_ok'] = int(regs['r0'], 16) == 1
            if name == 'svc15_transition':
                item['transition'] = [int(regs[k], 16) for k in ('r7', 'r10', 'r0')]
                if pending and item['transition'][2] == report['late_state']:
                    for addr in pending:
                        points[addr] = hex(addr)
                        bp('Z', addr)
                    item['armed'] = pending
                    pending = []
            if name == 'bit_write':
                item['caller'] = hex(int.from_bytes(r.memory(int(regs['r13'],16)+0x40,4),'little'))
            if name == 'mode_write':
                item['caller'] = hex(int.from_bytes(r.memory(int(regs['r13'],16)+4,4),'little'))
        print(json.dumps(item), flush=True)
        report['events'].append(item)
        if report.get('lv_returns') and key_queue and next_key and name=='sample':
            from s207_repeat import stalled
            repeat_samples=repeat_samples[-6:]+[item]
            if stalled(repeat_samples):
                report['second_start_stall_s']=item['t']
                from task_stacks import tasks
                report['stalled_tasks'] = tasks(r, 0x600)
                return
        if (report.get('record_seconds') and report.get('sd_copy') and not next_key
                and key_queue and name == 'sample' and 'nor_diagnostic' not in report):
            startup_samples = startup_samples[-2:] + [item]
            if stalled_start(startup_samples):
                report['startup_backlog_s'] = item['t']
                return
            from s206_boot import stalled_fe, undrained_start
            if report.get('repeat_rec') and stalled_fe(startup_samples):
                report['startup_backlog_s'] = item['t']
                report['startup_fe_pending'] = item['fe_pending']
                return
            if undrained_start(startup_samples):
                report['startup_backlog_s'] = item['t']
                report['startup_undrained'] = item['stop_count']
                return
            # Keep this separate from the three-point balance trend.
            full_queue = full_queue[-80:] + [item] if item['mode'] == 2 and item['queue'] == 60 else []
            if saturated_boot(full_queue):
                report['startup_queue_full_s'] = item['t']
                return
        if report.get('record_seconds') and not key_queue and name == 'sample':
            # After the second REC, let WI close the file and restart Live View.
            idle = (item['prep'] == item['rec_state'] == 0 and item['mode'] in (24, 25) and
                    item['ready'] == 3 and not item['lock'] and not item['queue'] and
                    item['card_allowed'] == 1 and not item['card_state'] and not item['error_mask'])
            from s180_buffers import sequence
            current = sequence(item) if idle and item['cap_sm'] == 2 and item['svc15'][2:4] == '09' else None
            if (current is not None and idle_frame is not None and
                    0 < (current - idle_frame) % 2**32 < 2**31):
                if report.get('repeat_rec'):
                    returns = report.setdefault('lv_returns', [])
                    returns.append(dict(t=item['t'], sequence=current, pending=item['stop_count'],
                                        event_count=len(report['events'])))
                    if len(returns) == 1:
                        if (report.get('early_stop') or report.get('nor_diagnostic')
                                or rec_high_water < report['record_irqs']):
                            report['repeat_refused'] = True
                            return
                        # Keep WI, the same SD and virtual clocks running. Re-arm
                        # only the observer after two advancing idle LV samples.
                        if fixture.info.get('split_stop'):
                            from s207_repeat import rearm
                            rearm(fixture, r, item, report)
                        if report.get('selector_cycle'):
                            from s205_release import queue_photo
                            queue_photo(s.device_options)
                            selector_phase = 'photo'
                        for addr in set(report['ready_points'] + report.get('stop_points', [])):
                            if addr in points:
                                r.command(f'z0,{addr:x},2')
                                points.pop(addr)
                            counts.pop(addr, None)
                        key_queue = list(report['ready_keys'])
                        next_key = recorder_irqs = rec_high_water = 0
                        recording_since = idle_frame = None
                        startup_samples, full_queue = [], []
                        report['ready_timeout'] += item['t']
                        continue
                report['record_return_s'] = item['t']
                if (fixture and fixture.info.get('profile') == 'lab-shadow-4176'
                        and os.environ.get('Z50_TEST_PHOTO_EXIT') == '1'):
                    from s205_release import missing_exit_sample, queue_photo, restore_constructor
                    if os.environ.get('Z50_RESTORE_PHOTO_INPUTS') == '1':
                        reason = missing_exit_sample(fixture.info)
                        if reason:
                            report['photo_exit_refused'] = reason
                            return
                        restore_constructor(r, fixture.info)
                    queue_photo(s.device_options, completed=2 if report.get('repeat_rec') else 1)
                    report['photo_exit'] = []
                    # Finish the MOV trace first. Disarm its remaining probes
                    # and use one-shot observations during the selector change.
                    for addr in points:
                        # Some reached their hit limit and are already disarmed.
                        r.command(f'z0,{addr:x},2')
                    points.clear()
                    for addr in (0x1019091e,0x10121e0c,0x10121ea8,0x1019083e):
                        if addr not in points:
                            points[addr] = f'exit_{addr:x}'
                            bp('Z', addr)
                    end = time.monotonic()+120
                    continue
                return
            idle_frame = current
        if not next_key and report.get('ready_timeout') and item['t'] >= report['ready_timeout']:
            report['ready_timed_out'] = True
            return
        if 'nor_header' in item and item['nor_header'].startswith('\x1b['):
            return
        service_seen |= item['svc15'][2:4] != '00'
        if not service_seen and report.get('boot_timeout') and item['t'] >= report['boot_timeout']:
            report['boot_timed_out'] = True
            return
        if report.get('after_output_seconds') and name == '0x100b226a' and 'first_output_s' not in report:
            report['first_output_s'] = item['t']
            end = min(end, start + item['t'] + report['after_output_seconds'])
        if report.get('wi_ptp_after'):
            from s180_buffers import live
            live_samples = live_samples + 1 if live(item) and not item['queue'] else 0
            if live_samples >= 3:
                return
        if hit:
            counts[pc] = counts.get(pc, 0) + 1
            bp('z', pc)
            # Self-transitions during SD initialization can exhaust the
            # ordinary limit long before the requested state is reached.
            limit = 16
            if report.get('trace_returns') and pc in (0x1014901c,0x10149648,0x1014904e,0x10149754,
                                                       0x10142bbc,0x1014956a):
                limit = 0 if not key_queue and item['prep'] in (0, 7) else report['record_irqs']*8 + 256
            elif pc in (0x100b0100,0x100b0116,0x1020cc66) and report.get('grid_jobs'):
                # S217: after STOP these sites fire on every preview frame,
                # starving the idle sampler (4 s without a breakpoint).
                # Keep all movie observations, retire each probe on preview.
                limit = 0 if not key_queue and item['prep'] in (0, 7) else report['record_irqs']*3 + 128
            elif pc in (0x1012ee80, 0x1029317e, 0x102931ce, 0x10292dfe) and report.get('record_irqs'):
                limit = report['record_irqs'] + 64
            elif pc == 0x102bed12 and report.get('record_irqs'):
                limit = report['record_irqs'] + 16
            elif pc == 0x102772ee and report.get('trace_input_ring'):
                limit = report['record_irqs'] + 64
            elif pc == 0x100ac14e and report.get('stop_points'):
                limit = 96
            elif pc in (0x10127de2,0x10127de6):
                limit = 96  # Include REC after the preview calls.
            elif pc in (0x100e57d4, 0x100e57d6) and report.get('record_queue_probe'):
                limit = 64
            elif pc in (0x100aec00, 0x100aec1a) and report.get('record_queue_probe'):
                limit = 128
            elif name == 'svc15_transition':
                limit = 1024 if pending else 96
            elif name in ('irq94','irq92','cb92','usb_read','checkpoint','frame_result','wait5_result','wait4_result'):
                limit = 2
            if counts[pc] < limit:
                r.send('s')
                r.sock.settimeout(10)
                step = r.receive()
                if not step.startswith('T05'):
                    raise RuntimeError(('step', step))
                bp('Z', pc)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('image', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--seconds', type=int, default=75)
    parser.add_argument('--repeat-rec', action='store_true', help='Two REC/STOP cycles in one WI boot')
    parser.add_argument('--selector-cycle', action='store_true', help='Cycle photo/movie between UHD40 takes')
    parser.add_argument('--rtc', type=datetime.fromisoformat, metavar='YYYY-MM-DDTHH:MM:SS',
                        help='Start the virtual EXMCU calendar at this local time')
    parser.add_argument('--rtc-ms', type=int, help='Virtual delay after version exchange before RTC')
    parser.add_argument('--require-lens', action='store_true',
                        help='Wait for the mounted FTZ before sending the first key')
    parser.add_argument('--wi-ptp-after', action='store_true',
                        help='After autonomous trace, probe WI firmware PTP in disposable QEMU only')
    dial = parser.add_mutually_exclusive_group()
    dial.add_argument('--mode-dial', type=str.upper, choices=('P','S','A','M','AUTO'),
                      help='Exposure mode on the physical dial (default M)')
    dial.add_argument('--key-word8', type=int, choices=(0,1,2,3,10), help='Raw exposure dial code')
    parser.add_argument('--icount-shift', type=int, choices=range(7), default=6,
                        help='QEMU virtual ns per instruction = 2 ** shift; 6 preserves boot timing')
    parser.add_argument('--ready-key', action='append', default=[], choices=z50_input.MCU_KEYS,
                        help='Queue one hardware key at a time after Live View unlocks')
    parser.add_argument('--key-gap', type=int, default=18,
                        help='Minimum host seconds between queued keys')
    parser.add_argument('--record-seconds', type=int,
                        help='Require this many host seconds in WI prep 3 and recorder stage 1 before stop')
    parser.add_argument('--ready-timeout', type=int,
                        help='Limit the wait for the first key to this many host seconds')
    parser.add_argument('--record-irqs', type=int,
                        help='Also wait for this many WI encoder interrupts while recording')
    parser.add_argument('--record-sample-ms', type=int, choices=(250, 500, 1000),
                        help='WI recording only: sample on guest time and omit boot diagnostics')
    parser.add_argument('--mcu-key', action='append', default=[], metavar='DELAY_MS:KEY',
                        help='Send family-2 key reports after boot or prior release (virtual ms)')
    parser.add_argument('--switch-ms', type=int, help='boot in photo, then send a movie key frame')
    parser.add_argument('--initial-key-ms', type=int, help='First selector report after the EXMCU version reply (default 3000 ms)')
    parser.add_argument('--lv-diagnostics', action='store_true',
                        help='Use S175 Live View interrupts and fixed ISP statistics replay')
    parser.add_argument('--lv-ready', action='store_true',
                        help='trace capture transitions, readiness and wait results')
    target = parser.add_mutually_exclusive_group()
    target.add_argument('--video', type=Path, help='Virtual sensor input movie or image directory')
    parser.add_argument('--full-scene', action='store_true', help='Use up to four 5600x3728 chart frames')
    target.add_argument('--og-chart', action='store_true',
                        help='Use the static OG1 field-of-view target in place of moving colour bars')
    parser.add_argument('--compact', action='store_true',
                        help='Use a QEMU SD snapshot and retain only reports, LCD and selected device logs')
    parser.add_argument('--ready-queue-limit', type=int, choices=(0, 1), default=0,
                        help='Diagnostic key timing only. A queue of 1 still fails the Live View check.')
    parser.add_argument('--ready-sequence', type=int,
                        help='Wait for this C2.60 frame number before the first ready key')
    parser.add_argument('--require-card', action='store_true',
                        help='Before first --ready-key require firmware card permission and state 0')
    parser.add_argument('--sd-copy', action='store_true',
                        help='Use a disposable writable FAT32 copy even in compact mode')
    parser.add_argument('--free', action='store_true')
    parser.add_argument('--boot-timeout', type=int,
                        help='Stop and save diagnostics if service 15 stays at zero this many wall seconds')
    parser.add_argument('--after-output-seconds', type=int,
                        help='End this many wall seconds after first 0x100b226a, within --seconds')
    parser.add_argument('--iip-jobs', action='store_true',
                        help='Record IIP frame number, selected command rows and job fields at custom points')
    image_group = parser.add_mutually_exclusive_group()
    image_group.add_argument('--stock', action='store_true')
    image_group.add_argument('--wi', action='store_true',
                             help='Use the S148 USBW build identified on the reference camera')
    parser.add_argument('--watch-imp', action='store_true',
                        help='Observe the WI IMPTRAN0 callback slot for writes after initialization')
    parser.add_argument('--watch-err', action='store_true',
                        help='Observe the first guest read of the C2.60 English Err string')
    parser.add_argument('--virtual-lens', action='store_true',
                        help='Attach the experimental SPI3 lens and observe native phase processing')
    parser.add_argument('--sd-trace', action='store_true', help='Include SD command and block I/O traces')
    parser.add_argument('--wi-stop-probe', action='store_true',
                        help='Trace WI stop requests, unit callbacks and controller release after second REC')
    parser.add_argument('--record-queue-probe', action='store_true',
                        help='Trace WI job handoff and skips from IRQ80 with --record-irqs')
    parser.add_argument('--attach-ms', type=int, help='Virtual lens attachment time after EXMCU version response')
    parser.add_argument('--device', action='append', default=[])
    parser.add_argument('--stop-on-repeat', action='store_true')
    parser.add_argument('--grid-jobs', action='store_true')
    parser.add_argument('--grid20', action='store_true')
    parser.add_argument('--uhd-grid', type=int, choices=(16, 20))
    parser.add_argument('--point', action='append', default=[])
    parser.add_argument('--late-point', action='append', default=[], type=lambda x: int(x, 0),
                        help='Arm this breakpoint only at the requested svc15 transition')
    parser.add_argument('--ready-point', action='append', default=[], type=lambda x: int(x, 0),
                        help='Arm only before the first --ready-key, after Live View unlocks')
    parser.add_argument('--late-state', type=int, default=6)
    from s190_uhd import LIVE_ROWS, PROFILES
    parser.add_argument('--split-stop', action='store_true',
                        help='S196: restore the ISP row and disarm PRM just before the STOP key')
    parser.add_argument('--uhd25', choices=PROFILES,
                        help='Temporary QEMU-only WI 4K25 control or C2 s26/p660 experiment')
    parser.add_argument('--keep-tail', action='store_true', help='QEMU only, keep the complete partial group')
    parser.add_argument('--avc40', action='store_true', help='Match WI AVC setup to the 40p guest')
    parser.add_argument('--mov-4176', action='store_true', help='Enable WI dimension selection for 4176 in QEMU')
    parser.add_argument('--shadow30', action='store_true', help='QEMU 4176 at 30000/1001')
    parser.add_argument('--width-control', type=int, choices=(1984,2176),
                        help='QEMU-only 4176 width test with a shorter output plane')
    parser.add_argument('--trace-returns', action='store_true', help='Follow WI owner masks and pending counts through STOP')
    args = parser.parse_args(argv)
    if args.width_control and not (args.grid20 and args.mov_4176 and args.keep_tail and not args.shadow30):
        parser.error('--width-control requires disposable 4176 25p, --grid20 and --keep-tail')
    if args.shadow30 and not (args.mov_4176 and args.keep_tail):
        parser.error('--shadow30 requires --mov-4176 --keep-tail')
    if args.keep_tail and not args.avc40:
        if not (args.mov_4176 and args.record_irqs and args.wi_stop_probe):
            parser.error('--keep-tail requires --avc40 or --mov-4176 with STOP probe and IRQ')
        args.ready_point = list(args.ready_point or []) + [0x102aac10]
    if args.avc40:
        if args.uhd25 != 'lab-uhd-40' or not args.record_irqs:
            parser.error('--avc40 requires lab-uhd-40 and --record-irqs')
        args.ready_point = list(args.ready_point or []) + [0x102aac10]
    if args.mov_4176 and (args.uhd25 != 'lab-shadow-4176' or not args.split_stop):
        parser.error('--mov-4176 requires lab-shadow-4176 and --split-stop')
    if args.split_stop and args.uhd25 not in LIVE_ROWS:
        parser.error('--split-stop requires a live UHD25 profile')
    if args.uhd25 and not (args.wi and args.compact and args.sd_copy and args.record_seconds):
        parser.error('--uhd25 requires --wi --compact --sd-copy --record-seconds')
    if args.watch_imp and (args.watch_err or args.free or not args.wi or not args.iip_jobs):
        parser.error('--watch-imp requires --wi --iip-jobs without --free or --watch-err')
    if args.ready_sequence is not None and (not args.ready_key or not 1 <= args.ready_sequence <= 0xffffffff):
        parser.error('--ready-sequence needs --ready-key and a positive uint32')
    if args.ready_timeout is not None and (not args.ready_key or args.ready_timeout < 1):
        parser.error('--ready-timeout needs a positive delay and --ready-key')
    if args.require_card and not args.ready_key:
        parser.error('--require-card needs --ready-key')
    if args.key_gap < 1:
        parser.error('--key-gap must be positive')
    if args.record_seconds is not None and (args.record_seconds < 1 or not args.wi or not args.rtc
                                            or args.ready_key != ['rec', 'rec']):
        parser.error('--record-seconds needs a positive delay, --wi, --rtc and exactly two REC keys')
    if args.record_irqs is not None and (not args.record_seconds or not 1 <= args.record_irqs <= 2400
                                         or 0x102bed12 not in args.ready_point):
        parser.error('--record-irqs needs 1..2400, --record-seconds and --ready-point 0x102bed12')
    if args.require_lens and not (args.ready_key and args.virtual_lens):
        parser.error('--require-lens needs --ready-key and --virtual-lens')
    if args.rtc_ms is not None and not args.rtc:
        parser.error('--rtc-ms needs --rtc')
    if args.wi_ptp_after and not (args.wi and args.free and args.compact and
                                  not args.watch_err and not args.mcu_key and not args.ready_key):
        parser.error('--wi-ptp-after requires --wi --compact --free and no watchpoint or keys')
    if args.attach_ms is not None and (not args.virtual_lens or args.attach_ms <= 3500):
        parser.error('--attach-ms requires --virtual-lens and a time above 3500')
    if args.late_point and (args.free or not args.lv_ready):
        parser.error('--late-point requires --lv-ready without --free')
    if not args.image.is_file() or args.image.suffix.lower() != '.img' or args.image.stat().st_size != 2**32:
        parser.error('expected a 4 GiB regular .img')
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=False)
    env = z50_input.shooting_env(full_battery=True, tft_normal=True, key_word8=args.key_word8, mode_dial=args.mode_dial,
                                 initial_key_ms=args.initial_key_ms,
                                 selector='movie' if args.switch_ms is None else 'photo',
                                 selector_edges=() if args.switch_ms is None else ((args.switch_ms,'movie'),))
    env.update(boot_health.calibration_nor()[0])
    env.update(Z50_IMP_MODEL='1', Z50_SDES_MODEL='1', Z50_EXMCU_SERIAL_IDLE_TEST='1',
               Z50_EXMCU_CAPTURE_SYNC_TEST='1', Z50_EXMCU_IMAGE_CONTROL_TEST='1',
               Z50_EXMCU_LV_START_ACK='1', Z50_EXMCU_LV_VR_POLL='1',
               Z50_TIMER_CLOCK0_HZ='50000000', Z50_PPC_FRAME_MODEL='1',
               Z50_PPC_FRAME_BANK7='1', Z50_PPC_FRAME_SDES='1')
    if args.lv_diagnostics:
        env.update(z50_input.lv_diagnostic_env())
    if args.virtual_lens:
        z50_input.attach_virtual_lens(env, stock=args.stock, attach_ms=args.attach_ms)
    if args.rtc:
        try:
            z50_input.attach_rtc(env, args.rtc, 6100 if args.rtc_ms is None else args.rtc_ms)
        except ValueError as exc:
            parser.error(str(exc))
    if args.mcu_key:
        try:
            z50_input.schedule_keys(env, [(int(delay), name) for delay, name in
                                          (item.split(':', 1) for item in args.mcu_key)])
        except ValueError as exc:
            parser.error(str(exc))
    env.update(dict(pair.split('=',1) for pair in args.device))
    if args.record_sample_ms:
        if not args.record_irqs or not args.sd_copy or args.watch_imp or args.watch_err or args.late_point:
            parser.error('--record-sample-ms requires --record-irqs, --sd-copy and no watches/late points')
        env['Z50_VPAUSE_MS'] = str(args.record_sample_ms)
    fw = None if args.stock else ROOT/'mv10/apps/out/usbw/EG1630WO.BIN'
    if args.wi:
        fw = ROOT/'mv10/apps/out/usbw/EG1630WI.BIN'
    report = dict(events=[], free=args.free, wall_seconds=args.seconds, watch_err=args.watch_err)
    if args.trace_returns:
        if not (args.repeat_rec and args.grid_jobs and args.mov_4176 and args.sd_copy):
            parser.error('--trace-returns requires paired QEMU WI 4176 with a disposable card')
        report['trace_returns'] = True
        args.ready_point = list(args.ready_point or []) + [0x1014904e,0x10149754,0x10142bbc,0x1014956a]
    if args.selector_cycle:
        if not args.repeat_rec or args.uhd25!='lab-uhd-40':
            parser.error('--selector-cycle requires --repeat-rec and lab-uhd-40')
        report['selector_cycle']=True
    if args.repeat_rec:
        if not (args.wi_stop_probe and args.sd_copy and args.record_irqs and args.ready_timeout
                and args.ready_point and args.rtc and 0x102bed12 in args.ready_point and
                (args.uhd25 == 'lab-uhd-40' or (args.uhd25 == 'lab-shadow-4176' and args.split_stop))):
            parser.error('--repeat-rec requires the disposable WI 40p or split 4176 recording harness')
        report['repeat_rec'] = True
    if args.grid20 and not (args.grid_jobs and args.keep_tail and not args.shadow30):
        parser.error('--grid20 requires WI 25p grid probes')
    if args.uhd_grid is not None and not (args.grid_jobs and args.avc40 and args.keep_tail
            and not args.grid20 and args.uhd25 == 'lab-uhd-40' and not args.shadow30):
        parser.error('--uhd-grid requires disposable UHD40 grid probes')
    if args.grid_jobs:
        wide = args.mov_4176 and args.uhd25=='lab-shadow-4176'
        uhd = args.avc40 and args.uhd25=='lab-uhd-40' and not args.grid20 and 0x10292dfe in (args.ready_point or [])
        if not (args.wi_stop_probe and (wide or uhd) and args.sd_copy and args.record_irqs):
            parser.error('--grid-jobs requires WI 4176 or S218 UHD40 with disposable SD')
        report['grid_jobs']=True
        args.ready_point=list(args.ready_point or [])+[0x100b0100,0x100b0116,0x1020cc66]
    if args.stop_on_repeat:
        if not (args.wi_stop_probe and args.split_stop and args.record_irqs and args.mov_4176
                and args.uhd25 == 'lab-shadow-4176' and not args.repeat_rec
                and 0x1029317e in (args.ready_point or [])
                and any(re.fullmatch('Z50_IIP_REC_HOLD=[2-8]',v) for v in args.device)):
            parser.error('stop-on-repeat requires a disposable WI S215 experiment')
        report['stop_on_repeat'] = True
    if args.wi_stop_probe:
        if not args.wi or not args.iip_jobs or args.ready_key != ['rec', 'rec']:
            parser.error('--wi-stop-probe requires --wi --iip-jobs --ready-key rec --ready-key rec')
        report['stop_points'] = [0x1020c966, 0x1020951e, 0x10209522, 0x100ac14e,
                                 0x100ac19c, 0x100ac1a0, 0x10209718, 0x10209558]
        if args.uhd25 in ('lab-exact-4176','lab-reserve-4176','lab-shadow-4176') and args.record_irqs:
            report['trace_input_ring'] = True
            report['stop_points'].append(0x1012742c)
            report['stop_points'].append(0x100b2ed2)
            if args.keep_tail:
                report['stop_points'].append(0x100b2f6e)
    if args.record_queue_probe:
        if not args.record_irqs or not args.iip_jobs or args.record_irqs < 80:
            parser.error('--record-queue-probe needs --iip-jobs and --record-irqs >= 80')
        report['record_queue_probe'] = True
    if args.rtc:
        report['rtc'] = args.rtc.isoformat(timespec='seconds')
        report['rtc_ms'] = 6100 if args.rtc_ms is None else args.rtc_ms
    if args.iip_jobs:
        if args.free or env.get('Z50_IIP_FE_SYNC') != '1':
            parser.error('--iip-jobs requires --device Z50_IIP_FE_SYNC=1 and breakpoints')
        report['iip_jobs'] = True
    points = dict(POINTS)
    if args.uhd25 in LIVE_ROWS:
        points[0x10121e0c] = 'pool_switch'
    if args.mcu_key or args.ready_key:
        if args.free:
            parser.error('Key observations require breakpoints')
        report['ready_queue_limit'] = args.ready_queue_limit
        if args.ready_sequence:
            report['ready_sequence'] = args.ready_sequence
        report['require_card'] = args.require_card
        report['require_lens'] = args.require_lens
        report['ready_keys'] = args.ready_key
        report['ready_timeout'] = args.ready_timeout
        report['key_gap'] = args.key_gap
        if args.record_seconds:
            report['record_seconds'] = args.record_seconds
            report['record_irqs'] = args.record_irqs or 0
        report['mcu_keys'] = args.mcu_key
        report['key_output'] = str(out)
        points[0x102464da] = 'key_decoded'
    if args.lv_ready:
        del points[0x10143628]
        points.update(LV_POINTS)
        points.update({0x1010f148: 'sdes_result', 0x10109f76: 'start_again',
                       0x100c988a: 'fe_begin'})
    if args.iip_jobs:
        # Keep the S179 readiness chain observable for IIP traces too.
        points.setdefault(0x101460e4, 'ready_b')
        points.setdefault(0x1010d63c, '0x1010d63c')
        points.setdefault(0x100be838, '0x100be838')
    if args.virtual_lens:
        points.update({0x101338f2: 'lens_init', 0x10133912: 'lens_wake_result',
                       0x1013393c: 'lens_probe', 0x10066cda: 'lens_notice', 0x1008e34c: 'lens_gpio', 0x1008e3fa: 'lens_payload_start',
                       0x1008def4: 'lens_validate', 0x1008d9c6: 'lens_timeout'})
    for val in args.point:
        addr = int(val, 0)
        points[addr] = hex(addr)
    if args.record_sample_ms:
        report['record_sample_ms'] = args.record_sample_ms
        points = {int(val, 0): hex(int(val, 0)) for val in args.point}
    if args.watch_imp:
        report['watch_imp'] = True
        points.update({pc: hex(pc) for pc in (0x101ee99c, 0x101ee9b6, 0x100ad52e)})
    if args.boot_timeout is not None:
        if args.boot_timeout < 1 or args.wi_ptp_after:
            parser.error('--boot-timeout must be positive and cannot be used with --wi-ptp-after')
        report['boot_timeout'] = args.boot_timeout
    if args.after_output_seconds is not None:
        if args.free or args.after_output_seconds < 1 or not (0x100b226a in points or 0x100b226a in args.late_point):
            parser.error('--after-output-seconds requires a positive duration and point 0x100b226a')
        report['after_output_seconds'] = args.after_output_seconds
    if args.late_point:
        if set(args.late_point).intersection(points):
            parser.error('late breakpoints must be distinct from boot breakpoints')
        report.update(late_points=list(dict.fromkeys(args.late_point)), late_state=args.late_state)
    if args.ready_point:
        if not args.ready_key or set(args.ready_point).intersection(set(points).union(args.late_point)):
            parser.error('--ready-point needs --ready-key and fresh addresses')
        report['ready_points'] = list(dict.fromkeys(args.ready_point))
    with tempfile.TemporaryDirectory(dir=out) as work:
        fixture = None
        if args.uhd25:
            from s190_uhd import Fixture
            fixture = Fixture(ROOT, fw, Path(work), args.uhd25, keep_tail=args.keep_tail, shadow30=args.shadow30, grid20=args.grid20, uhd_grid=args.uhd_grid, width_control=args.width_control)
            if args.avc40:
                fixture.info['avc40'] = True
            if args.mov_4176:
                fixture.info['mov_4176'] = True
            fw = fixture.path
            if args.split_stop:
                fixture.info['split_stop'] = True
            report['uhd25'] = fixture.info
        session_z50.SD_COPIES = Path(work)
        scratch = Path(work) if args.compact else out
        if args.ready_key:
            env['Z50_EXMCU_KEY_FILE'] = str(Path(work)/'key-pairs.bin')
        video = args.video.resolve() if args.video else 'synthetic'
        if args.og_chart:
            from og_coverage import chart
            video = Path(work)/'target'
            video.mkdir()
            chart().save(video/'OG1.png')
            report['target'] = dict(chart='OG1', seed=0, lcd_live_bridge=env.get('Z50_JDSDISP_MODEL') != '1')
        # In compact mode the temporary directory also owns any writable copy.
        writable_copy = not args.compact or args.sd_copy
        card = session_z50.sd_copy(args.image, 'trace') if writable_copy else args.image
        report['sd_copy'] = writable_copy
        if args.sd_copy:
            import fat_list
            from s178_ui import inspect_card
            before = fat_list.entries(args.image)
        report['compact'] = args.compact
        s = None
        try:
            s = session_z50.Session('s174', firmware=fw, sd_image=card, sd_writable=writable_copy, sd_trace=args.sd_trace,
                                    frame_video=video, full_scene=args.full_scene, h264_model=True, lcd_live_bridge=env.get('Z50_JDSDISP_MODEL') != '1',
                                    copy_fill_model=True, device_env=env, output=scratch, icount_shift=args.icount_shift)
            report['provenance'] = s.provenance
            if args.wi_ptp_after:
                report['wi_ptp_after'] = True
            observe(s, args.seconds, {} if args.free else points, report, fixture)
            if args.wi_ptp_after:
                from s181_ptp import probe
                # Keep the pre-call record independent from the virtual transport.
                (out/'autonomous.json').write_text(json.dumps(report, indent=2), encoding='utf8')
                probe(s, fw, report['events'], out/'ptp.json')
        finally:
            if s:
                s.close()
            if args.compact:
                for name in ('session.json', 'last-observed.png'):
                    if (scratch/name).is_file():
                        shutil.copyfile(scratch/name, out/name)
                if (scratch/'devices.log').is_file():
                    with (scratch/'devices.log').open(encoding='utf-8', errors='replace') as src, \
                            (out/'devices.log').open('w', encoding='utf-8') as dst:
                        for line in src:
                            if line.startswith(('sdcard_', 'sdhci_send_command', 'sdhci_error', 'Z50_SD_WRITE_', 'Z50_IMP_', 'Z50_IDMAC_', 'Z50_NOR_ERASE', 'Z50_IIP_', 'Z50_FRAME_BLOCKED', 'Z50_CAPTURE_DRAINED', 'Z50_ISP_STOP', 'Z50_MVD_', 'Z50_LENS_', 'Z50_PPC_', 'Z50_SDES_', 'Z50_TRACE_UNMODELED',
                                                'Z50_EXMCU_', 'Z50_ISP_STATS_MODEL', 'Z50_JDSDISP_', 'Z50_M3_',
                                                'Z50_SFLT_', 'Z50_DAFI_',
                                                'Z50_LAB_UNMODELED', 'Z50_FRAME_DMA', 'Z50_H264_', 'Z50_AVC_IIP_', 'Z50_JPEG_',
                                                'Z50_FINISH_CHAIN', 'Z50_AUDIO_', 'Z50_CAPTURE_OBSERVER',
                                                'Z50_CAPTURE_OBSERVE W 0x24070', 'Z50_CAPTURE_OBSERVE R 0x24070')):
                                dst.write(line)
            if args.sd_copy and s:
                try:
                    report['fat'] = inspect_card(args.image, before, card, out,
                                                 og_chart=args.og_chart or bool(args.record_seconds),
                                                 ffmpeg=os.environ.get('TEST_FFMPEG') or shutil.which('ffmpeg'))
                except (OSError, ValueError, struct.error) as exc:
                    report['fat_error'] = str(exc)
            if not args.compact:
                session_z50.discard_sd_copy(card)
            log = out/'devices.log'
            if log.exists():
                with log.open(encoding='utf-8', errors='replace') as stream:
                    report['log'] = [line.strip() for line in stream if any(x in line for x in
                        ('Z50_PPC_CHANNELS', 'Z50_ISP_STATS_MODEL', 'Z50_SDES_CONFIG', 'Z50_JDSDISP_', 'Z50_SDES_MODE_', 'Z50_LAB_UNMODELED', 'Z50_TRACE_UNMODELED', 'Z50_PPC_FRAME_START', 'Z50_SDES_ARMED'))][:100]
            (out/'trace.json').write_text(json.dumps(report, indent=2), encoding='utf-8')


if __name__ == '__main__':
    main()
