"""Offline regression on camera traces, without opening the device."""
import json
import struct
import unittest
from unittest.mock import patch

import s230_record as r
from s228_wide import plan, check_args
from s229_planes import slots
from s229_frect import FIELDS

REPORTS = r.ROOT / 'emulator/reports'


def trace(relative):
    folder = REPORTS / relative
    rows = []
    for line in (folder/'record.jsonl').read_text().splitlines():
        t, v = json.loads(line)
        if 'lists' in v:
            v['depth'] = v['lists'][-1]
        rows.append((t,v))
    return rows


class Header:
    def __init__(self, index):
        self.header = [0x35353153,index,510,8,64,2]
        self.writes = []

    def word(self,ptr):
        assert ptr == r.LOG+4
        return self.header[1]

    def words(self,ptr,n):
        assert ptr == r.LOG and n == 6
        return list(self.header)

    def write(self,ptr,data):
        assert ptr == r.LOG+4
        self.header[1], = struct.unpack('<I',data)
        self.writes.append(self.header[1])


class S230(unittest.TestCase):
    def test_previous_completion(self):
        folder = REPORTS/'s230-evidence'
        log = json.loads((folder/'control2304/late-event.json').read_bytes())
        old = json.loads((folder/'rate40/transfer.json').read_bytes())
        raw = bytes.fromhex(log['data'])
        events = r.parse_events(raw)
        self.assertEqual([e['params'][0] for e in events if e['code']=='0x4002'],[old['handle']])
        self.assertTrue(any(e['code']=='0xc108' for e in events))
        for malformed in [raw[:-1],raw[:4],b'',b'\1\0\0\0\5\xc1\6\0']:
            with self.assertRaises(ValueError):
                r.parse_events(malformed)

    def test_start_observer(self):
        with patch.object(r.time,"sleep"):
            for state,expected in [(0,'idle'),(1,'active'),(2,'closing')]:
                with patch.object(r.lc,'preview_state',return_value=dict(rec=state,mode=25,prep=0)):
                    out = {}
                    self.assertEqual(r.resolve(None,out),expected)
                    self.assertIn('abort',out)
            with patch.object(r.lc,'preview_state',side_effect=[dict(rec=0),dict(rec=1)]):
                self.assertEqual(r.resolve(None,{}),'active')

    def test_traces(self):
        for name, first in [('s229-evidence/4096t',None),('s229-evidence/4096t-repeat',11),
                            ('s230-evidence/take1',10),('s230-evidence/nr0',10),
                            ('s230-evidence/rate40',10)]:
            rows = trace(name)
            at = next((i for i in range(len(rows)) if r.verdict(rows[:i+1])),None)
            self.assertEqual(at,first,name)

    def test_zero_and_closing(self):
        t, v = trace('s230-evidence/take1')[1]
        self.assertIsNotNone(r.verdict([(t,dict(v,status=dict(rec=2,error=0)))]))
        self.assertIsNotNone(r.verdict([(t,dict(v,status=dict(rec=1,error=1)))]))
        self.assertIsNotNone(r.verdict([(t,v),(t+1.2,v)]))

    def test_ring(self):
        for sub in ['nr0','take1']:
            f = REPORTS/'s230-evidence'/sub
            data = json.loads((f/'during.json').read_bytes())
            ring = json.loads((f/'expanded.json').read_bytes())['pools']['45'][1:3]
            self.assertGreater(slots(plan('4096t'),ring,data)['slack'],0)
            data['input3'][2] = '0x0'
            with self.assertRaises(ValueError):
                slots(plan('4096t'),ring,data)

    def test_time_order(self):
        rows = trace('s230-evidence/nr0')
        for t,v in rows:
            self.assertEqual(len(v['times']),5)
            self.assertEqual(v['times'],sorted(v['times']))
            self.assertAlmostEqual(t,v['times'][-1],places=5)

    def test_header_restores_on_failure(self):
        self.assertEqual(r.FIRST_SHARED,254)
        c = Header(157)
        with patch.object(r,'check_wt',return_value=c.header.copy()):
            with self.assertRaises(TimeoutError):
                with r.reserve_scratch(c,lambda *a:None):
                    c.header[1] += 7
                    c.header[3] += 7
                    raise TimeoutError
        self.assertEqual(c.writes,[510,157])
        self.assertEqual(c.header[3],15)

    def test_wrong_device_or_overlap(self):
        c = Header(r.FIRST_SHARED)
        image = r.wt_image()
        c.read = lambda a,n:image[a-r.BASE:a-r.BASE+n]
        c.prop = lambda a:int(a in (0xD0A0,0xD1A6))
        with patch.object(r.lc,'wait_preview'):
            with self.assertRaisesRegex(ValueError,'overlaps'):
                r.check_wt(c)
            c.read = lambda a,n:bytes(n)
            with self.assertRaisesRegex(ValueError,'not WT'):
                r.check_wt(c)
        self.assertFalse(c.writes)

    def test_wv_capture_path(self):
        # S231: every WT->WV byte difference is an SD-menu edit site or appended menu code.
        import numpy as np
        wt, wv = r.wt_image(), r.firmware_image('WV')
        sites = []
        for k in ('wt', 'wv'):
            man = json.loads((r.ROOT/f'open+lut/sd-menu-{k}/out/EG1630{k.upper()}.json').read_bytes())
            sites += [(int(e['address'],16), len(bytes.fromhex(e['after']))) for e in man['edits']]
            append = int(str(man['append_address']),0)
        n = min(len(wt), len(wv))
        idx = np.nonzero(np.frombuffer(wt[:n],np.uint8) != np.frombuffer(wv[:n],np.uint8))[0]
        loose = [hex(r.BASE+i) for i in idx.tolist() if r.BASE+i < append
                 and not any(s <= r.BASE+i < s+l for s,l in sites)]
        self.assertEqual(loose, [])
        self.assertGreater(len(idx), 0)
        for a, m in r.capture_ranges():
            self.assertEqual(wv[a-r.BASE:a-r.BASE+m], wt[a-r.BASE:a-r.BASE+m])
        self.assertEqual(wv[0x11387FF0-r.BASE:0x11387FF4-r.BASE], struct.pack('<I',0x11E18E01))

    def test_identify(self):
        class Fake:
            def __init__(self, img):
                self.img = img

            def read(self, a, n):
                return self.img[a-r.BASE:a-r.BASE+n]
        self.assertEqual(r.identify(Fake(r.firmware_image('WV'))), 'WV')
        self.assertEqual(r.identify(Fake(r.wt_image())), 'WT')
        mixed = bytearray(r.wt_image())
        a = 0x100E1CE4 - r.BASE
        mixed[a:a+12] = r.firmware_image('WV')[a:a+12]
        with self.assertRaisesRegex(ValueError, 'not WT or WV at 0x100e1ce4'):
            r.identify(Fake(bytes(mixed)))

    def test_wv_header(self):
        c = Header(157)
        image = r.firmware_image('WV')
        c.read = lambda a,n:image[a-r.BASE:a-r.BASE+n]
        c.prop = lambda a:int(a in (0xD0A0,0xD1A6))
        info = {}
        with patch.object(r.lc,'wait_preview'):
            self.assertEqual(r.check_wt(c, info=info)[1], 157)
        self.assertEqual(info, {'firmware': 'WV'})
        self.assertFalse(c.writes)

    def test_guard_ring(self):
        f = REPORTS/'s229-evidence'/'guard72'
        data = json.loads((f/'during.json').read_bytes())
        ring = json.loads((f/'expanded.json').read_bytes())['pools']['45'][1:3]
        self.assertEqual(data['coded'], [3840, 2560])
        self.assertGreater(slots(plan('guard'),ring,data)['slack'],0)

    def run_monitor(self, step, gap, widths, data):
        clock = [0.0]
        calls = []

        def sleep(s):
            clock[0] += s

        def fake_sample(c, start):
            clock[0] += 0.1
            calls.append(clock[0])
            k = len(calls)
            return [clock[0]-start, dict(status=dict(rec=1,error=0), pending=6, depth=6,
                                         avc=[int(25*clock[0]), max(0,int(25*clock[0])-9)], times=[clock[0]]*5)]
        out = {}
        with patch.object(r.time,'monotonic',lambda: clock[0]), patch.object(r.time,'sleep',sleep), \
                patch.object(r,'sample',fake_sample), patch.object(r,'ring_snapshot',return_value=data) as snap, \
                patch('s229_width.observe',return_value=widths):
            r.monitor(None, plan(step), 10.0, out, None, None, gap=gap)
        return out, snap, calls

    def test_monitor_guard_and_sparse(self):
        stock = [old for _,old,*_ in FIELDS]
        g = json.loads((REPORTS/'s229-evidence/guard72/during.json').read_bytes())
        out, snap, calls = self.run_monitor('guard', 0.38, stock, g)
        self.assertNotIn('abort', out)
        snap.assert_called_once_with(None, 2560, 3840)
        self.assertGreaterEqual(out['samples'], 18)
        out, snap, calls = self.run_monitor('guard', 1.9, stock, g)
        self.assertNotIn('abort', out)
        self.assertEqual(out['gap'], 1.9)
        self.assertEqual(out['samples'], 5)
        self.assertTrue(all(1.9 <= b-a <= 2.1 for a,b in zip(calls,calls[1:])))
        t = json.loads((REPORTS/'s230-evidence/take1/during.json').read_bytes())
        wide = json.loads((REPORTS/'s230-evidence/take1/early.json').read_bytes())['widths']
        out, snap, calls = self.run_monitor('4096t', 1.9, wide, t)
        self.assertNotIn('abort', out)
        snap.assert_called_once_with(None, 2560, 4096)
        with self.assertRaisesRegex(ValueError, 'guard requires stock'):
            self.run_monitor('guard', 0.38, wide, g)

    def test_args(self):
        check_args('guard', 10, lean=True, wt25=True)
        check_args('4096t', 10, lean=True, wt25=True, gap=1.9)
        for kw in [dict(step='guard', hold=10, lean=True, nr_off=True),
                   dict(step='guard', hold=20, lean=True),
                   dict(step='4096t', hold=10, gap=1.9),
                   dict(step='4096t', hold=10, lean=True, gap=3.0),
                   dict(step='4096p', hold=6, lean=True),
                   dict(step='3968p', hold=6, lean=True)]:
            with self.assertRaises((ValueError, RuntimeError), msg=kw):
                check_args(kw.pop('step'), kw.pop('hold'), **kw)

    def test_s239_long_nr(self):
        args=dict(step="4096s",hold=30,lean=True,wt25=True,nr_off=True,gap=2,long=True)
        for duration in (30,60):
            check_args(**{**args,"hold":duration})
        for k,v in (("step","guard"),("step","4096t"),("gap",1.8),("hold",61),("hold",12),
                    ("wt25",False),("lean",False),("long",False),("rate40",True)):
            with self.assertRaises((ValueError,RuntimeError),msg=k):
                check_args(**{**args,k:v})

    def test_rate_pair(self):
        pl = plan('4096t')
        self.assertEqual(r.rate_test(pl)['result'][-2:],(48000000,40000000))
        with self.assertRaises(ValueError):
            r.rate_test(pl)
        self.assertEqual(r.rate_test(plan('4096t'))['result'][:4],(4096,2560,25000,1000))
