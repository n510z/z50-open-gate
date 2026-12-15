"""Unicorn run of SAPP linux-r3: bootstrap + LNXSTG.BIN with mocked ROM card/FAT calls and SDHCI PIO.

Not a hardware test. ROM services are stubs at their entry points; the SD card is a dict of sectors
behind a minimal SDHCI model (same model as mv10/apps/fwpatch/test_sapp_filelog.py). LED loops shortened.
Checks: files land at their addresses, the journal records each step, the jump state is the ARM Linux
boot protocol, and every failure stops before the jump with its LED code.
"""
import struct
import sys
import unittest
import zlib
from pathlib import Path

from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_CODE, UC_HOOK_MEM_WRITE, UC_HOOK_MEM_READ
from unicorn.arm_const import *

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_sapp_linux as L  # noqa: E402
import z50_service as svc  # noqa: E402

fl = L.fl
REGS = [UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3, UC_ARM_REG_R4, UC_ARM_REG_R5,
        UC_ARM_REG_R6, UC_ARM_REG_R7, UC_ARM_REG_R8, UC_ARM_REG_R9, UC_ARM_REG_R10, UC_ARM_REG_R11,
        UC_ARM_REG_R12, UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_CPSR]
TIMING = dict(half=0x11, pause=3, code_half=0x22, slow=0x33)
ROM_STUBS = [0x588, 0x600, 0x6cc, 0x15bc, 0x15f4, 0x82c, 0x9bd8, 0x9c04, 0xe798]
LBA = 2448
KLOG_LBA = 50000
READ, WRITE = 0x113a0010, 0x183a0000


def synthetic_images():
    z = bytearray(300000 + 37)
    z[36:40] = bytes.fromhex('18286f01')
    for i in range(0, len(z), 97):
        z[i] ^= (i * 7) & 0xff
    z[36:40] = bytes.fromhex('18286f01')
    dtb = bytearray(1500)
    dtb[:4] = bytes.fromhex('d00dfeed')
    dtb[4:8] = struct.pack('>I', len(dtb))
    dtb[100] = 0x55
    dtb[200:200 + len(L.PLACEHOLDER)] = L.PLACEHOLDER
    initrd = bytes((i * 31 + 5) & 0xff for i in range(70001))
    return {'zImage': (0xA2000000, bytes(z)), 'dtb': (0xA8000000, bytes(dtb)),
            'initramfs': (0xA8100000, initrd)}


class Machine:
    def __init__(self, images=None, card_files=None, dead_ddr=False, sd_error=False, rom_read_fail=None,
                 sdsc=False, klog_lba=lambda i: KLOG_LBA + i, full_ddr=False, direct_image=False):
        self.images = images or synthetic_images()
        self.stage = L.build_stage2(self.images, TIMING, full_ddr=full_ddr, direct_image=direct_image)
        self.stub = L.build_bootstrap(self.stage, TIMING)
        names = ['magic', 'locate', 'led_pulses', 'fail_code', 'report', 'captured']
        self.symbols = dict(zip(names, struct.unpack('<6I', self.stage[-24:])))
        assert self.symbols['magic'] == 0x534d5953
        u = self.u = Uc(UC_ARCH_ARM, UC_MODE_ARM)
        u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A7)
        for start, size in [(0, 0x20000), (0x7f000000, 0x10000), (fl.LOAD, 0x20000), (0x7f800000, 0x1000),
                            (0x04282000, 0x1000), (0x2a100000, 0x1000), (0x28000000, 0x1000),
                            (0x20024000, 0x1000), (0x20044000, 0x1000),
                            (0xA0000000, 0x100000), (0xA2000000, 0x400000), (0xA8000000, 0x200000),
                            (0xDFF00000, 0x100000)]:
            u.mem_map(start, size)
        if full_ddr:
            u.mem_map(fl.POST, 4096)
            u.mem_map(0x20016000, 4096)
            u.mem_map(0x82000000, 0x400000)
            for i in range(32):
                page = 0x80000000 + (i << 26)
                if page not in (0xa0000000, 0xa8000000):
                    u.mem_map(page, 4096)
        u.mem_write(fl.LOAD, self.stub[:-16])
        u.mem_write(0x7f003850, struct.pack('<I', 0x7f003900))
        u.mem_write(0x7f003900, struct.pack('<I', 2048))
        u.mem_write(0x7f000000, struct.pack('<I', 0x7f000010))
        u.mem_write(0x7f000010, struct.pack('<i', -1))
        u.reg_write(UC_ARM_REG_CPSR, 0x1d3)
        self.files = {L.STAGE_NAME: self.stage, 'A:\\BOOTLOG.BIN': L.SEED, L.KLOG_NAME: L.kernlog_seed()}
        self.sector_lba = {'A:\\BOOTLOG.BIN': lambda i: LBA + i, L.KLOG_NAME: klog_lba}
        self.sdsc = sdsc
        self.klog_last = klog_lba(L.KLOG_SECTORS - 1)
        self.sector_data = b''
        for (key, path) in L.FILES:
            self.files[path] = self.images[key][1]
        if card_files:
            self.files.update(card_files)
            self.files = {k: v for k, v in self.files.items() if v is not None}
        self.card = {LBA: L.SEED}
        self.handles = {}
        self.reads = []
        self.pending = None
        self.callback = 0
        self.fifo = bytearray()
        self.records = []
        self.commands = []
        self.status = 0
        self.readbuf = b''
        self.readback = 0
        self.target = None
        self.rom = []
        self.led = []
        self.end = None
        self.steps = []
        self.led_writes = []
        self.jump = None
        self.sd_error = sd_error
        self.rom_read_fail = rom_read_fail
        if dead_ddr:
            u.hook_add(UC_HOOK_MEM_READ, lambda uc, a, addr, size, v, d: uc.mem_write(addr, bytes(4)),
                       begin=0xDFFFFF00, end=0xDFFFFF03)
        pulses = [fl.LOAD + fl.led_pulses_offset(self.stub), self.symbols['led_pulses']]
        u.hook_add(UC_HOOK_CODE, self.code, begin=0, end=0x1ffff)
        for p in pulses:
            u.hook_add(UC_HOOK_CODE, self.pulses, begin=p, end=p)
        zimage = self.images['zImage'][0]
        u.hook_add(UC_HOOK_CODE, self.entered, begin=zimage, end=zimage)
        u.hook_add(UC_HOOK_MEM_WRITE, lambda uc, a, addr, size, value, d: self.led_writes.append(value),
                   begin=0x04282020, end=0x04282023)
        u.hook_add(UC_HOOK_MEM_READ, self.mmio_read, begin=0x2a100000, end=0x2a100fff)
        u.hook_add(UC_HOOK_MEM_WRITE, self.mmio_write, begin=0x2a100000, end=0x2a100fff)

    def r(self, i):
        return self.u.reg_read(REGS[i])

    def ret(self, value=0):
        self.u.reg_write(UC_ARM_REG_R0, value & 0xffffffff)
        self.u.reg_write(UC_ARM_REG_PC, self.u.reg_read(UC_ARM_REG_LR))

    def cstr(self, p):
        return bytes(self.u.mem_read(p, 80)).split(b'\0')[0].decode('ascii')

    def finish_read(self):
        fd, dst, n, br = self.r(0), self.r(1), self.r(2), self.r(3)
        name, pos = self.handles[fd]
        if self.rom_read_fail and name == self.rom_read_fail[0] and pos >= self.rom_read_fail[1]:
            self.ret(1)
            return
        data = self.files[name][pos:pos + n]
        self.u.mem_write(dst, data)
        self.u.mem_write(br, struct.pack('<I', len(data)))
        self.handles[fd] = (name, pos + len(data))
        self.reads.append((name, n))
        self.ret()

    def pulses(self, uc, pc, size, data):
        count, half = self.r(0), self.r(1)
        if half == TIMING['half']:
            self.led.append(count)
            return
        self.end = ('fail', count) if half == TIMING['code_half'] else 'finish'
        uc.emu_stop()

    def entered(self, uc, pc, size, data):
        sctlr = uc.cpr_read(15, 0, 1, 0, 0, 0, False)
        self.jump = dict(r0=self.r(0), r1=self.r(1), r2=self.r(2), cpsr=self.r(15), sctlr=sctlr)
        self.end = 'kernel'
        uc.emu_stop()

    def code(self, uc, pc, size, data):
        if pc == 0xa17c:
            raise AssertionError('full loader deinit powers the card off')
        if pc in (0xa838, 0x10020394, 0x12a5c):
            raise AssertionError(f'{pc:#x} must not run on the Linux path')
        if pc == 0x854:
            uc.mem_write(0x28000000, bytes(4))
        if pc in (0x854, 0x6ec, 0x5bc, 0x6b4):
            self.steps.append({0x854: 'undo_82c', 0x6ec: 'counter_stop', 0x5bc: 'gic_off',
                               0x6b4: 'counter_start'}[pc])
            self.ret()
            return
        if pc in ROM_STUBS:
            self.rom.append((pc, self.r(0), self.r(1)))
            if pc == 0x82c:
                uc.mem_write(0x28000000, struct.pack('<I', 7))
            if pc == 0x15f4 and self.r(1) == 0:
                raise AssertionError('card power must stay on for Linux')
            self.ret(0x7f0022a0 if pc == 0x15bc else 0)
            return
        if pc == 0xe6e6:
            self.callback = struct.unpack('<I', uc.mem_read(self.r(2) + 4, 4))[0]
            self.ret()
            return
        if pc == 0xd2f4:
            name = self.cstr(self.r(0))
            if name not in self.files:
                self.ret(-1)
                return
            assert self.r(1) == 0, 'ROM write-open'
            fd = len(self.handles) + 1
            self.handles[fd] = (name, 0)
            self.ret(fd)
            return
        if pc == 0xd38e:
            name, pos = self.handles[self.r(0)]
            assert self.r(2) <= 128, 'only small (non-direct) reads'
            if name in self.sector_lba and pos % 512 == 0 and pos < len(self.files[name]):
                self.sector_data = self.files[name][pos:pos + 512]
                self.pending = [uc.reg_read(x) for x in REGS]
                uc.reg_write(UC_ARM_REG_R0, 0x7f003900)
                uc.reg_write(UC_ARM_REG_R1, self.sector_lba[name](pos // 512) - 2048)
                uc.reg_write(UC_ARM_REG_R2, 1)
                uc.reg_write(UC_ARM_REG_R3, 0x7f800000)
                uc.reg_write(UC_ARM_REG_LR, 0x18001)
                uc.reg_write(UC_ARM_REG_PC, self.callback)
            else:
                self.finish_read()
            return
        if pc == 0x9b58:
            uc.mem_write(self.r(3), self.sector_data)
            self.ret()
            return
        if pc == 0x18000:
            for reg, value in zip(REGS, self.pending):
                uc.reg_write(reg, value)
            self.pending = None
            self.finish_read()
            return
        if pc == 0xd4e0:
            self.ret()
            return
        if pc == 0xd3de:
            raise AssertionError('ROM write stub must never be called')

    def mmio_read(self, uc, access, addr, size, value, data):
        gate = struct.unpack('<I', uc.mem_read(0x28000000, 4))[0]
        assert gate == 7, f'SD host read at {addr:#x} with the gate closed (hangs the camera bus, run 2)'
        if addr == 0x2a100030:
            uc.mem_write(addr, struct.pack('<I', self.status))
        if addr == 0x2a10002c:
            word = struct.unpack('<I', uc.mem_read(addr, 4))[0]
            uc.mem_write(addr, struct.pack('<I', word & ~0x07000000))
        if addr == 0x2a100020:
            uc.mem_write(addr, self.readbuf[self.readback:self.readback + 4])
            self.readback += 4
            if self.readback == 512:
                self.status = 2

    def mmio_write(self, uc, access, addr, size, value, data):
        if addr == 0x2a100030:
            self.status &= ~value
        if addr == 0x2a10000c:
            arg = struct.unpack('<I', uc.mem_read(0x2a100008, 4))[0]
            assert value in (READ, WRITE), hex(value)
            self.commands.append((value, arg))
            gate = struct.unpack('<I', uc.mem_read(0x28000000, 4))[0]
            if self.sdsc:
                arg = None if arg % 512 else arg // 512
            if arg is None or gate != 7 or (value == WRITE and self.sd_error):
                self.status = 0x8001
                return
            if value == WRITE:
                assert arg in (LBA, self.klog_last), f'write outside BOOTLOG.BIN / the KERNLOG record: {arg}'
                self.target = arg
                self.fifo = bytearray()
                self.status = 0x11
            else:
                self.readbuf = self.card.get(arg, bytes(512))
                self.readback = 0
                self.status = 0x21
        if addr == 0x2a100020:
            self.fifo += struct.pack('<I', value)
            if len(self.fifo) == 512:
                self.card[self.target] = bytes(self.fifo)
                if self.target == LBA:
                    self.records.append(bytes(self.fifo))
                self.status = 2

    def run(self):
        self.u.emu_start(fl.LOAD, 0, count=200000000)
        return self

    def stages(self):
        return [struct.unpack_from('<I', d, 4)[0] for d in self.records]

    def last(self):
        return struct.unpack('<16I', self.records[-1][:64])


class LinuxStageTest(unittest.TestCase):
    def test_boot_protocol_and_payloads(self):
        m = Machine().run()
        self.assertEqual(m.end, 'kernel')
        self.assertEqual((m.jump['r0'], m.jump['r1'], m.jump['r2']), (0, 0xffffffff, 0xA8000000))
        cpsr = m.jump['cpsr']
        self.assertEqual(cpsr & 0x1f, 0x13, 'SVC')
        self.assertEqual(cpsr & 0x1c0, 0x1c0, 'A/I/F masked')
        self.assertFalse(cpsr & 0x20, 'ARM state')
        self.assertEqual(m.jump['sctlr'] & 5, 0, 'MMU and D-cache off')
        for key, (addr, data) in m.images.items():
            if key == 'dtb':
                data = data.replace(L.PLACEHOLDER, b'z50log=%08x,001,200' % KLOG_LBA)
            self.assertEqual(bytes(m.u.mem_read(addr, len(data))), data, key)
        self.assertEqual(m.stages(), [0x20, 0x21, 0x80, 0x81, 0x82, 0x84, 0x85, 0x86, 0x88, 0x89, 0x8a,
                                      0x8c, 0x90, 0x91, 0x92, 0x93])
        self.check_service(m, KLOG_LBA + L.KLOG_SECTORS - 1, 1)
        klog = struct.unpack('<16I', m.records[11][:64])
        self.assertEqual(klog[10:14], (KLOG_LBA, L.KLOG_SECTORS, 0, KLOG_LBA))
        self.assertEqual(m.steps, ['counter_stop', 'gic_off', 'undo_82c', 'counter_start'])
        self.assertTrue(all(sum(struct.unpack('<16I', d[:64])) & 0xffffffff == 0 for d in m.records))
        self.assertTrue(all(d[-16:] == L.SEED[-16:] for d in m.records))
        self.assertEqual(m.led, [1, 2, 3, 4, 5])
        self.assertEqual(m.led_writes[-1], 0x02000200, 'LED left on for the kernel marks')
        self.assertLess(len(m.stub), 512)
        crc_record = m.records[10]
        self.assertEqual(struct.unpack_from('<I', crc_record, 48)[0], zlib.crc32(m.images['initramfs'][1]))
        self.assertEqual(struct.unpack_from('<I', crc_record, 44)[0], len(m.images['initramfs'][1]))

    def test_ddr2g_payload_handoff(self):
        images = synthetic_images()
        images['zImage'] = (0x82000000, images['zImage'][1])
        machine = Machine(images, full_ddr=True).run()
        self.assertEqual(machine.end, 'kernel')
        self.assertEqual(machine.jump['r2'], images['dtb'][0])
        self.assertEqual(machine.u.mem_read(0x82000000, len(images['zImage'][1])), images['zImage'][1])
        self.assertEqual(machine.stages()[-5:], list(range(0x220,0x225)))
        self.assertEqual(machine.u.mem_read(images['initramfs'][0], len(images['initramfs'][1])),
                         images['initramfs'][1])

    def check_service(self, m, record_lba, step):
        """linux-r2: service in DDR, mailbox filled, VBAR on it, first record (0x0F) on the card."""
        self.assertEqual(bytes(m.u.mem_read(svc.SERVICE, len(svc.build_service()))), svc.build_service())
        mb = struct.unpack('<11I', m.u.mem_read(svc.MAILBOX, 44))
        self.assertEqual(mb[0], svc.MAGIC)
        arg0 = KLOG_LBA * (1 if step == 1 else 512)
        self.assertEqual(mb[1:6], (arg0 + (L.KLOG_SECTORS - 1) * step, arg0, step, L.KLOG_SECTORS, svc.ASM_ENTRY))
        self.assertEqual(mb[6], 1, 'one record so far')
        self.assertEqual(m.u.cpr_read(15, 0, 12, 0, 0, 0, False), svc.SERVICE, 'VBAR')
        self.assertFalse(m.jump['sctlr'] & 0x2000, 'low vectors, so VBAR is used')
        rec = m.card[record_lba]
        lines, entries = svc.decode_record(rec)
        self.assertIsNotNone(lines)
        self.assertEqual([(e[0], e[1], e[3]) for e in entries], [(1, 0x0F, 0xA2000000)])
        self.assertEqual(struct.unpack_from('<2I', rec, 480), (L.KLOG_MAGIC, L.KLOG_SECTORS - 1),
                         'record keeps the KERNLOG trailer, so the next boot still accepts the file')
        self.assertEqual(rec[496:], struct.pack('<4I', *L.KLOG_NONCE))

    def dtb_args(self, m):
        addr, data = m.images['dtb']
        at = L.placeholder_offset(data)
        return bytes(m.u.mem_read(addr + at, len(L.PLACEHOLDER)))

    def test_kernel_log_sdsc_byte_addresses(self):
        m = Machine(sdsc=True).run()
        self.assertEqual(m.end, 'kernel')
        self.assertEqual(self.dtb_args(m), b'z50log=%08x,200,200' % (KLOG_LBA * 512))
        self.check_service(m, KLOG_LBA + L.KLOG_SECTORS - 1, 0x200)

    def test_fragmented_kernel_log_is_not_used(self):
        m = Machine(klog_lba=lambda i: KLOG_LBA + i + (1000 if i >= 300 else 0)).run()
        self.assertEqual(m.end, 'kernel')
        self.assertEqual(self.dtb_args(m), L.PLACEHOLDER)
        self.assertIn(0x8d, m.stages())
        klog = struct.unpack('<16I', m.records[m.stages().index(0x8d)][:64])
        self.assertEqual((klog[11], klog[12]), (300, 1))

    def test_missing_kernel_log_still_boots(self):
        m = Machine(card_files={L.KLOG_NAME: None}).run()
        self.assertEqual(m.end, 'kernel')
        self.assertEqual(self.dtb_args(m), L.PLACEHOLDER)
        self.assertIn(0x8d, m.stages())
        self.assertNotIn(0x93, m.stages(), 'no card log, no service')
        self.assertNotEqual(struct.unpack('<I', m.u.mem_read(svc.MAILBOX, 4))[0], svc.MAGIC)

    def test_short_kernel_log_is_not_used(self):
        m = Machine(card_files={L.KLOG_NAME: L.kernlog_seed()[:512 * 100]}).run()
        self.assertEqual(m.end, 'kernel')
        self.assertEqual(self.dtb_args(m), L.PLACEHOLDER)

    def test_loader_activity_led_toggles(self):
        m = Machine().run()
        toggles = [v for v in m.led_writes if v in (0x02000000, 0x02000200)]
        self.assertGreater(len(toggles), 4)

    def test_missing_file(self):
        m = Machine(card_files={'A:\\Z50.DTB': None}).run()
        self.assertEqual(m.end, ('fail', L.ERR_OPEN))
        self.assertEqual(m.stages()[-1], 0xee)
        self.assertEqual(m.last()[10], 0x84)
        self.assertIsNone(m.jump)

    def test_short_file(self):
        z = m0 = synthetic_images()['zImage'][1]
        m = Machine(card_files={'A:\\ZIMAGE': z[:-5]}).run()
        self.assertEqual(m.end, ('fail', L.ERR_READ))
        self.assertEqual(m.last()[11], len(m0) - 5 - (len(m0) - 5) % 128 if (len(m0) - 5) % 128 else len(m0) - 5)

    def test_long_file(self):
        m = Machine(card_files={'A:\\INITRD.GZ': synthetic_images()['initramfs'][1] + b'x'}).run()
        self.assertEqual(m.end, ('fail', L.ERR_LONG))

    def test_corrupt_file(self):
        z = bytearray(synthetic_images()['zImage'][1])
        z[200000] ^= 1
        m = Machine(card_files={'A:\\ZIMAGE': bytes(z)}).run()
        self.assertEqual(m.end, ('fail', L.ERR_CRC))
        self.assertEqual(m.last()[12], zlib.crc32(bytes(z)))

    def test_rom_read_error(self):
        m = Machine(rom_read_fail=('A:\\INITRD.GZ', 4096)).run()
        self.assertEqual(m.end, ('fail', L.ERR_READ))
        self.assertEqual(m.last()[11], 4096)

    def test_dead_ddr_window_end(self):
        m = Machine(dead_ddr=True).run()
        self.assertEqual(m.end, ('fail', L.ERR_DDR))
        self.assertEqual(m.stages(), [0x20, 0xee])

    def test_log_write_failure_stops(self):
        m = Machine(sd_error=True).run()
        self.assertEqual(m.end, ('fail', 7))
        self.assertIsNone(m.jump)

    def test_real_kit_end_to_end(self):
        """The built kit files (out/linux-r26) through the loader up to the kernel entry."""
        kit = Path(__file__).resolve().parents[1] / 'out' / 'linux-r26'
        if not (kit / 'ZIMAGE').exists():
            self.skipTest('kit not built')
        images = {'zImage': (0xA2000000, (kit / 'ZIMAGE').read_bytes()),
                  'dtb': (0xA8000000, (kit / 'Z50.DTB').read_bytes()),
                  'initramfs': (0xA8100000, (kit / 'INITRD.GZ').read_bytes())}
        m = Machine(images=images).run()
        self.assertEqual(m.end, 'kernel')
        self.assertEqual((m.jump['r0'], m.jump['r1'], m.jump['r2']), (0, 0xffffffff, 0xA8000000))
        self.assertEqual(bytes(m.u.mem_read(0xA2000000, len(images['zImage'][1]))), images['zImage'][1])
        self.assertEqual(bytes(m.u.mem_read(0xA8100000, len(images['initramfs'][1]))), images['initramfs'][1])
        self.assertEqual(self.dtb_args(m), b'z50log=%08x,001,200' % KLOG_LBA)
        card_stage = L.build_stage2(images)          # card timing; the run above used short LED loops
        self.assertEqual((kit / 'LNXSTG.BIN').read_bytes(), card_stage)
        self.assertEqual((kit / 'SAPP.BIN').read_bytes(), L.build_bootstrap(card_stage))

    def test_layout_guards(self):
        imgs = synthetic_images()
        bad = dict(imgs, dtb=(0xE0000000, imgs['dtb'][1]))
        with self.assertRaisesRegex(ValueError, 'window'):
            L.build_stage2(bad)
        bad = dict(imgs, initramfs=(0xA2000100, imgs['initramfs'][1]))
        with self.assertRaisesRegex(ValueError, 'overlaps'):
            L.build_stage2(bad)


if __name__ == '__main__':
    unittest.main()
