"""Exercise the SRAM handoff with disappearing loader RAM and relocated DDR contents."""
import struct
import unittest

from unicorn import UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_PC
from test_sapp_linux import Machine, synthetic_images, fl


class TestDDRWindows(unittest.TestCase):
    def setup_machine(self):
        images = synthetic_images()
        images['zImage'] = (0x82000000, images['zImage'][1])
        return Machine(images, full_ddr=True)

    def test_decoder_moves_payloads_and_loader_disappears(self):
        m = self.setup_machine()
        writes = []
        pcs = []
        def switch(uc, access, addr, size, value, user):
            writes.append((addr, value))
            pcs.append(uc.reg_read(UC_ARM_REG_PC))
            if addr != fl.WINDOW_WRITES[-1][0]:
                return
            # Move the contents by -512 MiB, including the kernel log service.
            for old, length in ((0xa2000000,0x100000),(0xa8000000,0x200000),(0xa0001000,0x3000)):
                new = old - 0x20000000
                uc.mem_write(new,bytes(uc.mem_read(old,length)))
                uc.mem_write(old,bytes(length))
            uc.mem_write(fl.LOAD,bytes(0x20000))
        m.u.mem_map(0x88001000,0x1ff000)
        m.u.mem_map(0x80001000,0x3000)
        # Intermediate candidates are valid RAM in the new map.
        for base in (0xc2000000,0xe2000000,0xc8000000,0xe8000000):
            if base & 0x3ffffff:
                m.u.mem_map(base,0x100000)
            else:
                m.u.mem_map(base+4096,0x1ff000)
        for base in (0xc0001000,0xe0001000):
            m.u.mem_map(base,0x3000)
        m.u.hook_add(UC_HOOK_MEM_WRITE,switch,begin=0x20016000,end=0x20016fff)
        m.run()
        self.assertEqual(m.end,'kernel')
        self.assertEqual(writes,fl.WINDOW_WRITES)
        self.assertTrue(all(fl.POST <= pc < fl.POST_LIMIT for pc in pcs))
        self.assertEqual(pcs[-1],pcs[-2]+2)
        for name in ('zImage','initramfs'):
            addr, data = m.images[name]
            self.assertEqual(bytes(m.u.mem_read(addr,len(data))),data)

    def test_split_raw_kernel_after_switch(self):
        from pathlib import Path
        import build_sapp_linux as loader
        bundle = Path(__file__).resolve().parents[1] / 'out/release-sapp2-r48'
        images = synthetic_images()
        data = loader.direct_kernel_image((bundle/'zImage').read_bytes())
        entry = 0x80008000
        images['zImage'] = entry, data
        kit = bundle.parent/'linux-r49-ddr2g-direct2'
        images['dtb'] = 0xa8000000,(kit/'Z50.DTB').read_bytes()
        images['initramfs'] = 0xa8100000,(kit/'INITRD.GZ').read_bytes()
        m = Machine(images, full_ddr=True, direct_image=True)
        size = (len(data)+4095) & ~4095
        for bank in (entry, entry+0x40000000, entry+0x60000000):
            m.u.mem_map(bank,size)
        staged = loader.staged_kernel_address(entry)
        m.u.mem_map(0xa0100000, 0x300000)

        def scatter(uc,access,address,width,value,user):
            self.assertEqual(bytes(uc.mem_read(staged,len(data))), data)
            for start in range(0,len(data),65536):
                if start // 65536 % 2 == 0:
                    part = data[start:start+65536]
                    uc.mem_write(entry+start,part)
                    uc.mem_write(staged+start,bytes(len(part)))
        m.u.hook_add(UC_HOOK_MEM_WRITE,scatter,begin=0x20016d40,end=0x20016d40)
        m.u.emu_start(fl.LOAD, 0, count=1500000000)
        self.assertEqual(m.end,'kernel')
        self.assertEqual(bytes(m.u.mem_read(entry,len(data))),data)
        self.assertEqual(m.last()[1],0x224)

    def test_upper_source_boots_full_ram_when_lower_copy_verifies(self):
        self.check_upper_source(False)

    def test_corrupted_lower_copy_falls_back_to_verified_upper(self):
        self.check_upper_source(True, corrupt_shifted=True)

    def test_low_alias_excluded_from_linux_memory(self):
        self.check_upper_source(True)

    def check_upper_source(self, corrupt_lower, corrupt_shifted=False):
        from pathlib import Path
        from unicorn import UC_HOOK_CODE
        from unicorn.arm_const import UC_ARM_REG_PC
        import build_sapp_linux as loader
        kit = Path(__file__).resolve().parents[1]/'out/linux-r49-ddr2g-direct2'
        lower, upper = 0x80008000, 0xc0008000
        kernel = (kit/'ZIMAGE').read_bytes()
        initrd = (kit/'INITRD.GZ').read_bytes()
        dtb = (kit/'Z50.DTB').read_bytes()
        images = {'zImage':(lower,kernel), 'dtb':(0xa8000000,dtb), 'initramfs':(0xa8100000,initrd)}
        m = Machine(images, full_ddr=True, direct_image=True)
        size = (len(kernel)+4095) & ~4095
        m.u.mem_map(lower,size)
        m.u.mem_map(upper,size)
        m.u.mem_map(0xa0100000,0x300000)
        m.u.mem_map(0xc0001000,0x3000)
        m.u.mem_map(0xc8001000,0x1ff000)
        def switch(uc,access,address,width,value,user):
            for addr,length in ((0xa0001000,0x3000),(0xa0008000,len(kernel)),(0xa8000000,len(dtb)),(0xa8100000,len(initrd))):
                uc.mem_write(addr+0x20000000,bytes(uc.mem_read(addr,length)))
                uc.mem_write(addr,bytes(length))
        m.u.hook_add(UC_HOOK_MEM_WRITE,switch,begin=0x20016d40,end=0x20016d40)
        if corrupt_lower:
            shifted = 0x81008000
            m.u.mem_map(shifted,size)
            mapped = list(m.u.mem_regions())
            for addr in range(shifted,upper,0x200000):
                for page in (addr,addr+0x10000):
                    if not any(start<=page<=end for start,end,_ in mapped):
                        m.u.mem_map(page,4096)
            m.u.hook_add(UC_HOOK_CODE,m.entered,begin=shifted,end=shifted)
            def corrupt(uc,access,address,width,value,user):
                uc.mem_write(lower, b'FAIL')
            last = lower + len(kernel) - 4
            m.u.hook_add(UC_HOOK_MEM_WRITE,corrupt,begin=last,end=last+3)
            if corrupt_shifted:
                def damage_shifted(uc,access,address,width,value,user):
                    uc.mem_write(shifted,b'FAIL')
                last=shifted+len(kernel)-4
                m.u.hook_add(UC_HOOK_MEM_WRITE,damage_shifted,begin=last,end=last+3)
        m.u.hook_add(UC_HOOK_CODE,m.entered,begin=upper,end=upper)
        m.u.emu_start(fl.LOAD,0,count=1500000000)
        self.assertEqual(m.end,'kernel')
        if not corrupt_lower:
            self.assertEqual(m.u.reg_read(UC_ARM_REG_PC),lower)
            self.assertEqual(bytes(m.u.mem_read(lower,len(kernel))),kernel)
            self.assertEqual(m.jump['r2'],0xa8000000)
            self.assertIn(struct.pack('>II',0x80000000,0x80000000),bytes(m.u.mem_read(m.jump['r2'],len(dtb))))
            return
        if not corrupt_shifted:
            self.assertEqual(m.u.reg_read(UC_ARM_REG_PC),shifted)
            self.assertEqual(bytes(m.u.mem_read(shifted,len(kernel))),kernel)
            actual=bytes(m.u.mem_read(m.jump['r2'],len(dtb)))
            self.assertIn(b'memory@81000000',actual)
            self.assertIn(struct.pack('>II',0x81000000,0x7f000000),actual)
            return
        self.assertEqual(m.u.reg_read(UC_ARM_REG_PC),upper)
        self.assertEqual(m.jump['r2'],0xc8000000)
        self.assertEqual(bytes(m.u.mem_read(upper,len(kernel))),kernel)
        self.assertEqual(bytes(m.u.mem_read(lower,4)), b'FAIL')
        self.assertEqual(struct.unpack_from('<4I',m.records[-1],416),
                         (0x31464944,0,kernel[0],ord('F')))
        self.assertEqual(bytes(m.u.mem_read(0xc8100000,len(initrd))),initrd)
        actual = bytes(m.u.mem_read(m.jump['r2'],len(dtb)))
        self.assertIn(b'memory@c0000000',actual)
        self.assertIn(struct.pack('>II',0xc0000000,0x40000000),actual)
        for addr in (0xc8100000,0xc8100000+len(initrd)):
            self.assertIn(struct.pack('>I',addr),actual)
        self.assertNotIn(loader.PLACEHOLDER,actual)
        self.assertEqual(m.stages()[-2:],[0x225,0x224])
        self.assertEqual(m.last()[10],upper)

    def test_missing_kernel_chunk_records_both_crcs(self):
        import zlib
        m = self.setup_machine()
        entry, data = m.images['zImage']
        for bank in (entry+0x40000000,entry+0x60000000):
            m.u.mem_map(bank,0x100000)
        def damage(uc,access,address,width,value,user):
            uc.mem_write(entry+0x20000000,bytes(65536))
        m.u.hook_add(UC_HOOK_MEM_WRITE,damage,begin=0x20016d40,end=0x20016d40)
        m.run()
        w = m.last()
        self.assertIsNone(m.jump)
        self.assertEqual(w[1],0x231)
        self.assertEqual(w[10:14],(entry+0x60000000,zlib.crc32(data[:65536]),entry,zlib.crc32(bytes(65536))))

    def test_corrupt_destination_records_source_and_crcs(self):
        import zlib
        m = self.setup_machine()
        entry, data = m.images['zImage']
        def damage(uc,access,address,width,value,user):
            # The last store precedes readback. Corrupt an earlier word.
            uc.mem_write(entry,b'FAIL')
        m.u.hook_add(UC_HOOK_MEM_WRITE,damage,begin=entry+len(data)-1,end=entry+len(data)-1)
        m.run()
        w = m.last()
        self.assertIsNone(m.jump)
        self.assertEqual(w[1],0x230)
        self.assertEqual(w[10:14],(entry+0x20000000,zlib.crc32(data),entry,zlib.crc32(b'FAIL'+data[4:])))

    def test_bad_tag_reports_address_and_restores_original(self):
        m = self.setup_machine()
        addr = 0xfc000100
        original = struct.pack('<I',0x12345678)
        m.u.mem_write(addr,original)
        def corrupt(uc,access,address,size,value,user):
            if bytes(uc.mem_read(address,4)) == struct.pack('<I',addr):
                uc.mem_write(address,bytes(4))
        m.u.hook_add(UC_HOOK_MEM_READ,corrupt,begin=addr,end=addr)
        m.run()
        self.assertEqual(m.last()[1],0x22e)
        self.assertEqual(m.last()[12],addr)
        self.assertEqual(m.u.mem_read(addr,4),original)
        self.assertIsNone(m.jump)
