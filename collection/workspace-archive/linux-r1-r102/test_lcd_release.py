"""Offline guards for the display handover; not a panel hardware test."""
import hashlib
import json
from pathlib import Path
import struct
import unittest

from make_lcd_sequence import ROOT, generate


class DisplayReleaseTests(unittest.TestCase):
    def test_proven_sequence_and_reserved_scanout(self):
        text = generate()
        self.assertEqual(text, (ROOT/'lcd_sequence.txt').read_text())
        writes = [tuple(int(x,0) for x in line.split()[1:])
                  for line in text.splitlines() if line.startswith('poke ')]
        last = dict(writes)
        self.assertEqual(last[0x20146440],0xdfc00000)
        self.assertEqual(last[0x20144210],0xdfe00000)
        self.assertEqual(last[0x20144220],0xdfe80000)
        self.assertEqual(last[0x201464c0],0xdfd80000)
        self.assertEqual(last[0x20146200],0x30001)
        self.assertEqual(last[0x20146880],255)
        self.assertEqual(last[0x20146210],0x02000301)
        self.assertEqual(last[0x20146500],720*2)
        self.assertEqual(last[0x20146540],720)
        self.assertEqual(sum(a==0x2c0a0900 for a,v in writes),169)
        power = writes.index((0x04287000,0x3110))
        tg = writes.index((0x20060000,0))
        self.assertLess(power,tg)
        self.assertEqual(writes[power:power+4],[(0x04287000,0x3110),(0x04287008,1),(0x04287010,0xa1),(0x04287004,1)])
        for a,v in writes:
            self.assertNotIn(a,(0x04281058,0x0428103c))
            self.assertFalse(0x20160000<=a<0x20180000)
            self.assertFalse(0xa0000000<=v<0xdfc00000, f'non-reserved DMA pointer: {a:x}={v:x}')

    def test_ddr_service_section_on_cortex_a7(self):
        from build_lcd_release import map_ddr_boot_service
        from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM
        from unicorn.arm_const import (UC_CPU_ARM_CORTEX_A7, UC_ARM_REG_R4, UC_ARM_REG_R6,
                                      UC_ARM_REG_R12, UC_ARM_REG_LR, UC_ARM_REG_PC)

        def make_table(image):
            u = Uc(UC_ARCH_ARM, UC_MODE_ARM)
            u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A7)
            u.mem_map(0x82000000, 0x1000)
            u.mem_map(0x80004000, 0x4000)
            u.mem_write(0x82000000, image[:4096])
            u.reg_write(UC_ARM_REG_R4, 0x80008000)
            u.reg_write(UC_ARM_REG_R6, 0x0e)
            u.reg_write(UC_ARM_REG_R12, 0x12345678)
            u.reg_write(UC_ARM_REG_LR, 0x82000ff0)
            u.emu_start(0x820004dc, 0x82000ff0, count=100000)
            self.assertEqual(u.reg_read(UC_ARM_REG_PC), 0x82000ff0)
            self.assertEqual(u.reg_read(UC_ARM_REG_R12), 0x12345678)
            return struct.unpack('<4096I', u.mem_read(0x80004000, 16384))

        image = (ROOT/'out/release-sapp2-r48/zImage').read_bytes()
        before, after = make_table(image), make_table(map_ddr_boot_service(image))
        self.assertEqual([i for i,(a,b) in enumerate(zip(before,after)) if a != b], [0xa00])
        self.assertTrue(before[0xa00] & 0x10)
        self.assertEqual(after[0xa00], 0xa0000c0e)

    def test_direct_kernel_entry(self):
        import build_lcd_release  # sets the SAPP module search path
        import build_sapp_linux as loader
        bundle = ROOT/'out/release-sapp2-r48'
        images, _ = loader.load_bundle(bundle)
        raw = loader.direct_kernel_image(images['zImage'][1])
        images['zImage'] = (0x80008000, raw)
        loader.file_table(images, loader.FULL_DDR, direct_image=True)
        images['zImage'] = (0x82000000, raw)
        with self.assertRaises(ValueError):
            loader.file_table(images, loader.FULL_DDR, direct_image=True)
        images['zImage'] = (0x80008000, raw[:-1])
        with self.assertRaises(ValueError):
            loader.file_table(images, loader.FULL_DDR, direct_image=True)

    def test_built_kit(self):
        kit = ROOT/'out/linux-r49-yuv'
        if not kit.exists(): self.skipTest('build kit first')
        m = json.loads((kit/'manifest.json').read_text())
        for name,meta in m['card_root'].items():
            b = (kit/name).read_bytes()
            self.assertEqual(len(b),meta['bytes'],name)
            self.assertEqual(hashlib.sha256(b).hexdigest(),meta['sha256'],name)
        self.assertEqual((kit/'ZIMAGE').read_bytes(),(ROOT/'out/linux-r48b/ZIMAGE').read_bytes())
        dt = (kit/'Z50.DTB').read_bytes()
        self.assertEqual(struct.unpack_from('>II',dt), (0xd00dfeed,len(dt)))
        self.assertIn(b'z50_stages.lcd_mode=0',dt)
        self.assertNotIn(b'simple-framebuffer',dt)
        self.assertIn(struct.pack('>I',0xa8100000+(kit/'INITRD.GZ').stat().st_size),dt)


if __name__=='__main__': unittest.main()
