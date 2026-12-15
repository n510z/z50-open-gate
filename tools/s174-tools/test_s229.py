"""Offline checks. Never open WPD or change the host-side live journal."""
import json
import tempfile
import unittest
from pathlib import Path

from s190_uhd import BASE, GUARD_4224, Fixture
from s208_wi import ROOT, lc
from s212_mov import dimensions
from s228_iipunits import movie_units
from s228_wide import capture, plan, verdict
from s229_mesh import OUT, assess, extent, native_extent


class S229(unittest.TestCase):
    def test_guard_and_control(self):
        for step in ['guard','3968c']:
            result=assess(plan(step))
            self.assertEqual(result['sl'],[3984,2564])
            self.assertEqual(result['projected'],[32,21])

    def test_wi_math(self):
        for shape,expected in [([32,21],[3984,2564]),([35,23],[4368,2820])]:
            mesh=dict(shape=shape,mode=1,corners=[[0]*8+[v,0] for v in (0x707,0x704,0x707,0x704)])
            self.assertEqual(native_extent(mesh),expected)
            self.assertEqual(extent(shape,0x707,0x704,1,0x707),expected)
            mesh['corners'][1][8]=0x707
            self.assertEqual(native_extent(mesh)[0],expected[0]+112)
            if shape[0]==35:
                with self.assertRaises(ValueError):
                    assess(plan('4224g'),mesh)

    def test_missing_outsize_not_zero(self):
        def read(addr,n):
            if addr == 0x20100900:
                return [3,0,0,0,0xc18b2d50,0,0,0]
            if addr == 0xc18b2d50:
                return [0x30050]
            if addr == 0xc18b2d54:
                return [0x150020,0xd444b400]
            return [0]*n
        unit=movie_units(read,(8,))['units'][8]
        self.assertEqual(unit['cells'],[32,21])
        self.assertIsNone(unit['outsize'])

    def test_guest_and_ram(self):
        with tempfile.TemporaryDirectory() as tmp:
            f=Fixture(ROOT,ROOT/'mv10/apps/out/usbw/EG1630WI.BIN',Path(tmp),GUARD_4224)
            pl=plan('4224g')
            data=f.path.read_bytes()
            self.assertEqual(lc.prm_page(pl['profile'])[0][4:],f.page[4:])
            for addr,old,new in pl['code']:
                self.assertEqual(data[addr-BASE:addr-BASE+len(old)],new)
            self.assertEqual(data[0x10645a04-BASE:0x10645a08-BASE],bytes.fromhex('000f7008'))
            self.assertEqual(assess(pl)['margins']['ref0_estimate'],107904)
            self.assertEqual(pl['ring'],33)
            self.assertEqual(pl['frame']['slot'],18582528)

    def test_bounds(self):
        pl=plan('4224g')
        with self.assertRaises(ValueError):
            assess(dict(pl,ring=34))
        with self.assertRaises(ValueError):
            assess(dict(pl,offset=0))
        with self.assertRaises(ValueError):
            assess(dict(pl,frame=dict(pl['frame'],uv=4368*2816)))

    def test_planes(self):
        from copy import deepcopy
        from s229_planes import slots
        for step in ('guard', '4224g'):
            pl = plan(step)
            size = pl['ring']*pl['frame']['slot']
            pool = (0x8af00000, size)
            layout = slots(pl,pool)
            self.assertEqual(layout['slack'],0)
            self.assertEqual(layout['projected_slots'][-1]['end'],sum(pool))
            with self.assertRaisesRegex(ValueError, 'overrun at slot ' + str(pl['ring']-1)):
                slots(pl, (pool[0],size-1))
        pl = plan('guard')
        sample = json.loads((OUT/'guard72/during.json').read_bytes())
        slots(pl,(0x8af00000,0x25464000),sample)
        bad = deepcopy(sample)
        bad['input3'][9] = hex(int(sample['input3'][9],16)+16)
        with self.assertRaisesRegex(ValueError, 'invalid entry'):
            slots(pl,(0x8af00000,0x25464000),bad)

    def test_live_shape_read(self):
        from s229_width import producer
        class Reader:
            def __init__(self,s):
                self.values=iter(s)
            def word(self,a):
                return next(self.values)
            def words(self,a,n):
                assert a==0xc2b612cc+0x144 and n==2
                return [35,23]
        p=0xc2b612cc
        self.assertFalse(producer(Reader([0]))['coherent'])
        self.assertFalse(producer(Reader([p+1]))['coherent'])
        self.assertIsNone(producer(Reader([p,p+4]))['shape'])
        self.assertEqual(producer(Reader([p,p]))['shape'],[35,23])

    def test_width_fields(self):
        from s229_width import prepared, stock, validate_runtime, MovieWidths
        from s229_frect import FIELDS
        from unittest.mock import patch
        import struct
        orig = [x[1] for x in FIELDS]
        values = prepared(orig)
        self.assertEqual(values,[0x110023]*2+[0x8870000]*2+[0x8880002]*2)
        self.assertTrue(stock(orig,cold=True))
        self.assertFalse(stock(values))
        with self.assertRaises(ValueError):
            prepared(values)
        with self.assertRaises(ValueError):
            validate_runtime(values)
        validate_runtime([0x170023]*2+values[2:])
        state = {row[0]:row[1] for row in FIELDS}

        class Device:
            def word(self,a):
                return state[a]
            def write(self,a,data):
                state[a], = struct.unpack('<I',data)

        events = {}
        tx = MovieWidths(Device(),events.__setitem__)
        ok = dict(mode=25,ready=3,service=9,rec=0,prep=0,error=0,lock=0)
        with patch.object(lc,'preview_state',return_value=ok):
            tx.apply()
            self.assertEqual(list(state.values()),values)
            state[0xc18b3000] ^= 0x100
            state[0xc18b2da4] = 0x170023
            ok['rec'] = 1
            with self.assertRaises(ValueError):
                tx.restore()
            ok['rec'] = 0
            tx.restore()
        self.assertEqual(state[0xc18b3000],0x07c80102)
        self.assertEqual(state[0xc18b2da4],0x170020)
        self.assertTrue(stock(events['restored-width']))

    def test_256mb_profile(self):
        from s190_uhd import GUARD_4096M
        from s229_width import SHA_256MB, prepared, validate_runtime
        from s229_frect import fields, template
        from s229_planes import slots
        pl=plan('4096m')
        self.assertEqual(assess(pl)['projected'],[34,22])
        self.assertEqual(pl['w']//16,256)
        self.assertEqual(pl['frame']['slot'],17223680)
        self.assertEqual(len(slots(pl,(0x8af00000,0x25464000))['projected_slots']),36)
        rows=fields(pl['pitch'])
        out=prepared([v for _,v,*_ in rows],pl['pitch'])
        validate_runtime([0x160022]*2+out[2:],pl['pitch'])
        with self.assertRaises(ValueError):
            validate_runtime([0x160022]*2+out[2:],4368)
        with tempfile.TemporaryDirectory() as tmp:
            f=Fixture(ROOT,ROOT/'mv10/apps/out/usbw/EG1630WI.BIN',Path(tmp),GUARD_4096M)
            data=f.path.read_bytes()
            self.assertEqual(lc.prm_page(pl['profile'])[0][4:],f.page[4:])
            self.assertEqual(f.info['lab_sha256'],SHA_256MB)
            for addr,old,new in pl['code']:
                self.assertEqual(data[addr-BASE:addr-BASE+len(old)],new)
            for a,old,mask,value in rows:
                off=template(a)-BASE
                self.assertEqual(int.from_bytes(data[off:off+4],'little'),(old & ~mask)|value)

    def test_wait_child(self):
        from s201_capacity import wait_child
        from unittest.mock import patch
        x=json.loads((OUT/'4224m/before.json').read_bytes())['child']
        ok=dict(x,layout=2)
        busy=dict(ok,region=[0]*6)
        seq=iter([busy,ok])
        with patch('s201_capacity.time.sleep'):
            self.assertEqual(wait_child(lambda:next(seq),2),ok)
            with self.assertRaises(ValueError):
                wait_child(lambda:busy,2,2)

    def test_avc_rows(self):
        import s229_avc as a
        _,p,cfg=a.sample(OUT/'4224m/camera.mov')
        self.assertEqual(a.width_in_memory(cfg,264),cfg)
        self.assertEqual(a.strict(cfg,p[:1])['good'],0)
        self.assertEqual(a.strict(a.width_in_memory(cfg,256),p[:1])['good'],1)

    def test_case9_builder(self):
        from s229_builder import run
        result = run()
        self.assertEqual(result['original']['counts'],[[32,23]]*2)
        self.assertEqual(result['corrected']['counts'],[[35,23]]*2)
        self.assertEqual(result['corrected']['half_sl'],[[2184,1410]]*2)
        self.assertEqual(result['corrected']['sl'],result['original']['sl'])

    def test_guest_width_table(self):
        from s190_uhd import GUARD_4224M
        from s229_width import FIXED_SHA
        from s229_frect import FIELDS,template
        with tempfile.TemporaryDirectory() as tmp:
            f=Fixture(ROOT,ROOT/'mv10/apps/out/usbw/EG1630WI.BIN',Path(tmp),GUARD_4224M)
            pl=plan('4224m')
            data=f.path.read_bytes()
            self.assertEqual(lc.prm_page(pl['profile'])[0][4:],f.page[4:])
            self.assertEqual(f.info['lab_sha256'],FIXED_SHA)
            for a,old,mask,value in FIELDS:
                off=template(a)-BASE
                self.assertEqual(int.from_bytes(data[off:off+4],'little'),(old & ~mask)|value)

    def test_retired(self):
        for name in ('4096m','4224m','4224g','3968c','4096p','3984p','3968p','4176','s4320'):
            with self.assertRaisesRegex(RuntimeError,'retired'):
                capture(None,name,2)

    def test_original_mov(self):
        for name in ('guard72','guard72-repeat'):
            info=dimensions(OUT/name/'camera.mov')
            self.assertTrue(info['geometry_equal'])
            self.assertEqual(info['avc_decoded'],[3840,2560])
        old=dimensions(OUT.parent/'s228-evidence/qemu-4096p/run4/run-1/fat-001.mov')
        self.assertFalse(old['geometry_equal'])
        self.assertEqual(old['avc1'],[3216,2160])

    def test_telemetry(self):
        for name in ('guard72-repeat','3968c'):
            rows=[json.loads(s) for s in (OUT/name/'record.jsonl').read_text().splitlines()]
            self.assertEqual(bool(verdict(rows)), name=='3968c')


if __name__=='__main__':
    unittest.main()
