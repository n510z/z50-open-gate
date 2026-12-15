import binascii
import json
from pathlib import Path
import struct
import tempfile
import unittest

import s193_pool as pool
from s190_uhd import Fixture, BASE, WI, checked, tall_geometry, I8
from s190_field import pyramid_budget

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT/'mv10/apps/out/usbw/EG1630WI.BIN'


class Pyramid(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as work:
            f = Fixture(ROOT, SOURCE, Path(work), 'c2-i4-p666')
            cls.data = f.path.read_bytes()
            cls.info = f.info

    def test_layout(self):
        def get(addr, fmt='<I'):
            return struct.unpack_from(fmt,self.data,addr-BASE)
        self.assertEqual(binascii.crc_hqx(self.data,0),0)
        self.assertEqual(get(pool.COMMON+4*pool.POOL),(0,))
        ptr = self.info['pool34']['address']
        self.assertEqual(get(ptr,'<6I'), pool.NEW)
        for i,table in enumerate(pool.TABLES):
            self.assertEqual(get(table+4*pool.POOL),(ptr if i == 3 else 0x1136a424,))
        self.assertEqual(get(0x1136a424,'<6I'),pool.OLD)
        self.assertEqual(get(0x11de909c,'<4I'),(1,0,0,0))
        self.assertEqual(pool.SLOT,0x358400)
        self.assertEqual(self.info['isp_row'],I8)
        for i in range(5):
            self.assertEqual(get(0x113694a8+i*4,'<2H'),(10,4))
            self.assertEqual(get(0x113690e8+i*4,'<2H'),(1000,666))
            self.assertEqual(get(0x11369160+i*4,'<2H'),(500,333))

    def test_overlap_rejected(self):
        data = checked(SOURCE,WI)
        tall_geometry(data,I8,imp_y=4,large=True)
        step = 0x10293954-BASE
        saved = data[step:step+4]
        struct.pack_into('<I',data,step,(pool.NEW[4]-0xf5553400)&0xffffffff)
        with self.assertRaisesRegex(ValueError,'Encoder reference'):
            pool.move_pyramid(data)
        data[step:step+4] = saved
        struct.pack_into('<I',data,0x1136a94c-BASE+16,pool.NEW[4])
        with self.assertRaisesRegex(ValueError,'overlaps'):
            pool.move_pyramid(data)

    def test_wide(self):
        with tempfile.TemporaryDirectory() as work:
            f = Fixture(ROOT,SOURCE,Path(work),'c2-wide-p666')
            data = f.path.read_bytes()
            self.assertEqual(f.row,(4000,2688,5,5,3980,2652,3980,2652))
            self.assertEqual(f.info['pyramid_shortfall_rows'],0)
            self.assertEqual(f.info['pool34'],self.info['pool34'])
            self.assertEqual(f.info['pyramid'],(666,333))
            self.assertEqual(struct.unpack_from('<2H',data,0x113694a8-BASE),(8,8))
            self.assertEqual(struct.unpack_from('<2H',data,0x113694bc-BASE),(3980,2652))
            w4 = Fixture(ROOT,SOURCE,Path(work),'c2-w4-p666')
            shifted = w4.path.read_bytes()
            self.assertEqual(w4.info['imp_y'],4)
            self.assertEqual(w4.row,f.row)
            self.assertEqual(shifted[:0x113694a8-BASE],data[:0x113694a8-BASE])
            self.assertEqual(shifted[0x113694bc-BASE:-2],data[0x113694bc-BASE:-2])
            self.assertEqual(struct.unpack_from('<10H',shifted,0x113694a8-BASE),(8,4)*5)
            self.assertEqual(binascii.crc_hqx(shifted,0),0)

    def test_probe(self):
        tag = 0x1220002
        _,size,slot,_,base,_ = pool.NEW
        mem = {0xc261ef5c:(tag,),0xc1f210b0:(0x90000000,),
               pool.RUNTIME:(32,base,size,slot,7,4,0,0xd98),
               0x90000000:(tag,base,size,slot,4,0)}
        snap = pool.probe(lambda addr,n: mem[addr][:n])
        self.assertTrue(pool.verified(snap))
        details = pyramid_budget(dict(self.info,allocator=snap),2652)
        self.assertEqual(details['aligned_free'],0)
        self.assertEqual(details['quarter'],663)
        for key,index in [('runtime',3),('region',3),('region',0),('region',4)]:
            bad = json.loads(json.dumps(snap))
            bad[key][index] -= 1
            self.assertFalse(pool.verified(bad))
            with self.assertRaises(ValueError):
                pyramid_budget(dict(self.info,allocator=bad),2652)
        for ptr in (0,0x90000001,0xd1000000):
            mem[0xc1f210b0]=(ptr,)
            self.assertFalse(pool.verified(pool.probe(lambda addr,n: mem[addr][:n])))
        self.assertFalse(pool.verified({}))

    def test_actual_thumb_arguments(self):
        from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB
        from unicorn.arm_const import UC_ARM_REG_SP, UC_ARM_REG_R4, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_PC
        for desc in (pool.OLD,pool.NEW):
            _,size,slot,_,base,_ = desc
            cpu = Uc(UC_ARCH_ARM,UC_MODE_THUMB)
            for addr in (0x10125000,0xc1f1e000,0xc261e000,0xc3000000):
                cpu.mem_map(addr,4096)
            cpu.mem_write(0x10125000,self.data[0x10125000-BASE:0x10126000-BASE])
            cpu.mem_write(0xc1f1e9c0,struct.pack('<I',slot))
            cpu.mem_write(0xc261ee44,struct.pack('<I',base))
            cpu.reg_write(UC_ARM_REG_SP,0xc3000100)
            cpu.reg_write(UC_ARM_REG_R4,4)
            cpu.emu_start(0x10125bd7,0x10125bf4,count=16)
            self.assertEqual(cpu.reg_read(UC_ARM_REG_PC),0x10125bf4)
            self.assertEqual(struct.unpack('<4I',cpu.mem_read(0xc3000100,16)),(base,size,slot,4))
            self.assertEqual(cpu.reg_read(UC_ARM_REG_R1),0x22)
            self.assertEqual(cpu.reg_read(UC_ARM_REG_R2),0xc261ef5c)
