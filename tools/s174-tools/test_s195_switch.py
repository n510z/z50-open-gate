import struct
import unittest
from pathlib import Path

from s190_uhd import BASE, WI, checked
from s195_switch import FLAG, NEW, OLD, POOL, PTR, RECORD, RETURN_TABLE, SITES, TABLE
from s193_pool import layout_for, verified, LAB_QE
from s195_switch import Trial, check_layout, check_guest_4200
from unicorn import UC_ARCH_ARM, UC_HOOK_CODE, UC_MODE_THUMB, Uc
from unicorn.arm_const import (
    UC_ARM_REG_LR,
    UC_ARM_REG_PC,
    UC_ARM_REG_R0,
    UC_ARM_REG_R1,
    UC_ARM_REG_R4,
    UC_ARM_REG_R5,
    UC_ARM_REG_R6,
    UC_ARM_REG_R9,
)


class SwitchTest(unittest.TestCase):
    def test_guest_only(self):
        desc = layout_for(704)
        self.assertEqual(desc, (0xD98, 0xED9000, 0x3B6400, 0, 0xB3100000, 0x700))
        self.assertEqual(0xB9811000 - (desc[4] + desc[1]), 0x5838000)
        for q in (702, 703, 705, 706):
            with self.assertRaises(ValueError):
                layout_for(q)
        with self.assertRaisesRegex(ValueError, "QEMU only"):
            check_layout(None, 3, True, q=704)
        with self.assertRaisesRegex(ValueError, "QEMU only"):
            Trial(None, None, None, None, q=704)
        snap = dict(
            runtime=[17, desc[4], desc[1], desc[2], 7, 4, 0, 0xD98],
            tag=0x1220000,
            region=[0x1220000, desc[4], desc[1], desc[2], 4, 0],
        )
        self.assertTrue(verified(snap, 704))
        self.assertFalse(verified(snap, 670))
        snap["region"][1] = NEW[4]
        self.assertFalse(verified(snap, 704))

    def test_guest_bounds(self):
        table = {27: 0x1136A0E8, 45: 0x1136A94C, 46: 0x1136A964}
        mem = {
            table[27]: [104, 0x2D9C000, 0x16CE000, 0, 0xB0364000, 0x700],
            table[45]: [104, 0x25464000, 0x18D9800, 24, 0x8AF00000, 0x701],
            table[46]: [104, 0x2010000, 0x1008000, 0, 0xB9811000, 0x700],
            0x113690E8: [704 << 16 | 1050] * 5,
            0x11369160: [352 << 16 | 525] * 5,
        }

        def verify():
            check_guest_4200(lambda a, n: mem[a][:n], table, layout_for(704))

        verify()
        for addr, index in (
            (table[27], 1),
            (table[45], 1),
            (table[46], 4),
            (0x113690E8, 4),
            (0x11369160, 0),
        ):
            mem[addr][index] += 1
            with self.assertRaises(ValueError):
                verify()
            mem[addr][index] -= 1

    def test_native_4200_pitches(self):
        from s198_ring import Context, RAM, PRM

        root = Path(__file__).resolve().parents[2]
        image = checked(root / "mv10/apps/out/usbw/EG1630WI.BIN", WI)
        for addr, (w, h, _) in zip((0x113690E8, 0x11369160), LAB_QE):
            struct.pack_into("<10H", image, addr - BASE, *((w, h) * 5))
        ctx = Context(bytes(image))
        ctx.map(PRM, 0x20000)
        ctx.word(0xD0395EC4, 0x3154474F)
        state, desc = RAM + 0x4000, RAM + 0x8000
        ctx.write(state, bytes([1]) + bytes(0x490) + bytes([2, 2]))
        ctx.call(0x10125AA4, (desc + 0x100, state))
        ctx.word(desc + 0x204, desc + 0x300)
        ctx.word(desc + 0x300, 0x88000000)
        ctx.call(0x10125DDA, (desc + 0x200, state))
        actual = tuple(
            struct.unpack("<3H", ctx.u.mem_read(desc + offset, 6)) for offset in (0x102, 0x232)
        )
        self.assertEqual(actual, LAB_QE)

    def test_release_and_select(self):
        for expanded in (NEW, layout_for(704)):
            with self.subTest(base=hex(expanded[4])):
                self.exercise_select(expanded)

    def exercise_select(self, expanded):
        # Execute the WI layout loop, stubbing only RTOS allocation/release.
        root = Path(__file__).resolve().parents[2]
        image = checked(root / "mv10/apps/out/usbw/EG1630WI.BIN", WI)
        cpu = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
        for addr, size in (
            (0x10121000, 4096),
            (0x100E4000, 4096),
            (0xC18DB000, 4096),
            (0xC261E000, 4096),
            (0xD038E000, 4096),
            (0x1136A000, 4096),
        ):
            cpu.mem_map(addr, size)
        for addr in (0x10121000, 0x1136A000):
            cpu.mem_write(addr, bytes(image[addr - BASE : addr - BASE + 4096]))

        def put(a, *words):
            cpu.mem_write(a, struct.pack("<%dI" % len(words), *words))

        def word(a):
            return struct.unpack("<I", cpu.mem_read(a, 4))[0]

        # Zero unrelated entries to isolate this pool.
        put(TABLE + POOL * 4, RECORD)
        put(RETURN_TABLE + POOL * 4, PTR)
        put(RECORD, *expanded)
        put(SITES[1], TABLE)
        put(SITES[1] - 4, RETURN_TABLE)
        put(FLAG, 1)
        put(0xC261EE44, OLD[4])
        events = []

        def call(uc, addr, size, data):
            if addr not in (0x100E4EE2, 0x100E4D3A, 0x100E4C88):
                return
            r0, r1 = uc.reg_read(UC_ARM_REG_R0), uc.reg_read(UC_ARM_REG_R1)
            events.append((addr, r0, r1))
            uc.reg_write(UC_ARM_REG_R0, 1)
            uc.reg_write(UC_ARM_REG_PC, uc.reg_read(UC_ARM_REG_LR))

        cpu.hook_add(UC_HOOK_CODE, call)
        for layout, ptr, desc in ((3, RECORD, expanded), (2, PTR, OLD)):
            events.clear()
            put(0xD038EF00, layout)
            cpu.reg_write(UC_ARM_REG_R4, 0xC18DB868)
            cpu.reg_write(UC_ARM_REG_R5, 0)
            cpu.reg_write(UC_ARM_REG_R6, 0xD038EF00)
            cpu.reg_write(UC_ARM_REG_R9, 0xC18DB65C)
            cpu.emu_start(0x10121E0D, 0x10121EA8, count=4000)
            self.assertEqual(cpu.reg_read(UC_ARM_REG_PC), 0x10121EA8)
            self.assertEqual(
                [(pc, arg) for pc, arg, _ in events],
                [(0x100E4EE2, POOL), (0x100E4D3A, POOL), (0x100E4C88, ptr)],
            )
            self.assertEqual(events[-1][-1], POOL)
            self.assertEqual(word(0xC261EE44), desc[4])
            self.assertEqual(word(FLAG + 8) | word(FLAG + 12), 0)

    def test_external_region(self):
        from s195_switch import BASE_LITERAL, LITERAL, SHADOW
        from unicorn.arm_const import UC_ARM_REG_R2, UC_ARM_REG_SP

        image = checked(Path(__file__).resolve().parents[2] / "mv10/apps/out/usbw/EG1630WI.BIN", WI)
        cpu = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
        for a in (
            0x10125000,
            0x10190000,
            0x10172000,
            0xC261E000,
            0xD038E000,
            0xC1F21000,
            0xC1F1F000,
            0xC1F20000,
            0xC3000000,
        ):
            cpu.mem_map(a, 4096)
            if a < 0x20000000:
                cpu.mem_write(a, bytes(image[a - BASE : a - BASE + 4096]))

        def put(a, *xs):
            cpu.mem_write(a, struct.pack("<%dI" % len(xs), *xs))

        def get(a, n):
            return struct.unpack("<%dI" % n, cpu.mem_read(a, n * 4))

        put(BASE_LITERAL, SHADOW)
        put(SHADOW + 4 * POOL, NEW[4])
        put(LITERAL, NEW[2])
        cpu.reg_write(UC_ARM_REG_SP, 0xC3000F00)
        cpu.reg_write(UC_ARM_REG_R4, 4)
        cpu.emu_start(0x10125BD7, 0x10125BF4, count=16)
        self.assertEqual(get(0xC3000F00, 4), (NEW[4], NEW[1], NEW[2], 4))
        self.assertEqual(cpu.reg_read(UC_ARM_REG_R1), POOL)
        self.assertEqual(cpu.reg_read(UC_ARM_REG_R2), 0xC261EF5C)
        # Real suballocator with the original, smaller parent. Only malloc is stubbed.
        put(0xC1F210A4 + 0x30, OLD[4], OLD[1])

        def malloc(uc, addr, size, data):
            uc.reg_write(UC_ARM_REG_R0, 0xC3000100)
            uc.reg_write(UC_ARM_REG_PC, uc.reg_read(UC_ARM_REG_LR))

        cpu.hook_add(UC_HOOK_CODE, malloc, begin=0x10172348, end=0x10172348)
        cpu.reg_write(UC_ARM_REG_LR, 0x10125BF5)
        cpu.emu_start(0x1019083F, 0x10125BF4, count=400)
        self.assertEqual(cpu.reg_read(UC_ARM_REG_R0), 1)
        self.assertEqual(get(0xC261EF5C, 1), (0x1220000,))
        self.assertEqual(get(0xC1F210A8, 1), (0xC3000100,))
        self.assertEqual(get(0xC3000100, 6), (0x1220000, NEW[4], NEW[1], NEW[2], 4, 0))
        self.assertEqual(get(0xC1F210A4 + 0x30, 2), (OLD[4], OLD[1]))
