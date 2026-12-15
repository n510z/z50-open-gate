"""Compare compiled decoder operations with the C2.60 ARM code on simulated MMIO."""
import argparse
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_HOOK_CODE, UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_SP

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "emulator/tools"))
from build_nka import Elf, tool

REGS, ROM, CODE, WORK = 0x24070000, 0x10020000, 0x1000000, 0x20000000
GPU = 0x20180000
STOP = WORK + 0xf00


class Machine:
    def __init__(self, stock, elf):
        self.cpu = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
        cpu = self.cpu
        cpu.mem_map(WORK, 0x10000)
        cpu.mem_map(REGS, 0x1000)
        cpu.mem_map(GPU, 0x2000)
        cpu.mem_map(0xc1806000, 4096)  # stock reset settling counter
        cpu.mem_map(0xc1807000, 4096)
        cpu.mem_write(0xc1807e6c, struct.pack("<I", 0x102bed05))
        cpu.mem_map(0xc1801000, 4096)
        cpu.mem_write(0xc18010c5, b"\x03")  # stock GPU power reference is already held
        for page in (0x102ab000, 0x102be000, 0x102bf000, 0x104d5000, 0x104d6000, 0x104ed000, 0x10526000, 0x10527000, 0x1062b000):
            cpu.mem_map(page, 4096)
            cpu.mem_write(page, stock[page-ROM:page-ROM+4096])
        cpu.mem_map(CODE, 4096)
        cpu.mem_write(CODE, elf.bytes(".text"))
        cpu.hook_add(UC_HOOK_MEM_WRITE, self.record, begin=REGS, end=REGS+4095)
        cpu.hook_add(UC_HOOK_MEM_READ, self.read, begin=REGS, end=REGS+4095)
        cpu.hook_add(UC_HOOK_MEM_WRITE, self.record, begin=GPU, end=GPU+0x1fff)
        self.stuck = False
        self.registers = {}

    def stock_start(self, ctx):
        # Model only RTOS context lookup, slot ownership, and event flags.
        # All C2.60 register helpers and their indirect calls execute unchanged.
        def service(cpu, address, size, unused):
            if address == 0x102befe2:
                cpu.mem_write(cpu.reg_read(UC_ARM_REG_R1), b"\x01")
                cpu.reg_write(UC_ARM_REG_R0, 0)
            elif address == 0x102bf608:
                cpu.reg_write(UC_ARM_REG_R0, WORK + 0x800)
            cpu.reg_write(UC_ARM_REG_PC, cpu.reg_read(UC_ARM_REG_LR))

        hooks = [self.cpu.hook_add(UC_HOOK_CODE, service, begin=a, end=a)
                 for a in (0x102befe2, 0x102bf608, 0x102bf62c, 0x102bf628)]
        try:
            return self.call(0x104d5ffc, ctx)
        finally:
            for hook in hooks:
                self.cpu.hook_del(hook)

    def record(self, cpu, kind, addr, size, value, user):
        assert size == 4
        if addr == REGS + 0xc00 and value == 0x800:
            # Exercise restoration against a changed value, including an unrelated high bit.
            cpu.mem_write(REGS + 0x4f0, struct.pack("<I", 0x100))
        self.events.append(("write", addr-(GPU if GPU <= addr < GPU+0x2000 else REGS), value))

    def read(self, cpu, kind, addr, size, value, user):
        off = addr-REGS
        self.events.append(("read", off))
        if off in (0xc20, 0x490, 0x498):
            value, = struct.unpack("<I", cpu.mem_read(addr, 4))
            mask = 16 if off == 0xc20 else 1
            if self.stuck or self.countdown > 0:
                value |= mask
                self.countdown -= 1
            else:
                value &= ~mask
            cpu.mem_write(addr, struct.pack("<I", value))

    def call(self, fn, *args):
        cpu = self.cpu
        cpu.mem_write(REGS, bytes(4096))
        cpu.mem_write(REGS+0xc20, struct.pack("<I", 16))
        cpu.mem_write(REGS+0xc28, struct.pack("<I", 0x4800))
        for offset, value in self.registers.items():
            cpu.mem_write(REGS+offset, struct.pack("<I", value))
        self.events = []
        self.countdown = 2
        for i, arg in enumerate(args):
            cpu.reg_write(UC_ARM_REG_R0+i, arg)
        cpu.reg_write(UC_ARM_REG_LR, STOP|1)
        cpu.reg_write(UC_ARM_REG_SP, WORK+0xf000)
        cpu.emu_start(fn|1, STOP, count=100000)
        assert cpu.reg_read(UC_ARM_REG_PC) == STOP, f"did not return from {fn:#x}"
        return cpu.reg_read(UC_ARM_REG_R0), self.events


def check_clock_gates(vm, sym, stock):
    cpu = vm.cpu
    gate = 0x04280080
    page = 0x10206000
    cpu.mem_map(page, 4096)
    cpu.mem_write(page, stock[page-ROM:page-ROM+4096])
    cpu.mem_map(gate & ~4095, 4096)
    cpu.mem_map(0x10172000, 4096)
    for lock in (0x10172f3e, 0x10172f44):
        cpu.mem_write(lock, bytes.fromhex("7047"))  # only replace RTOS lock/unlock
    events = []
    def record(cpu, kind, addr, size, value, arg):
        assert addr == gate and size == 4
        events.append((kind, value if kind == UC_MEM_WRITE else None))
    from unicorn import UC_MEM_WRITE
    from unicorn.arm_const import UC_ARM_REG_R4
    hook = cpu.hook_add(UC_HOOK_MEM_READ | UC_HOOK_MEM_WRITE, record,
                        begin=gate & ~4095, end=gate | 4095)
    try:
        for run, start, stop in [(1,0x104d644a,0x104d6468), (0,0x104d64ba,0x104d64d8)]:
            for initial in (0x01ffc1ff, 0x01ffc03f, 0x55555555, 0xaaaaaaaa):
                word = struct.pack("<I", initial)
                cpu.mem_write(gate, word)
                cpu.reg_write(UC_ARM_REG_R4, WORK)
                cpu.reg_write(UC_ARM_REG_SP, WORK+0xf000)
                events.clear()
                cpu.emu_start(start|1, stop, count=1000)
                assert cpu.reg_read(UC_ARM_REG_PC) == stop
                expected = events.copy()
                cpu.mem_write(gate, word)
                events.clear()
                vm.call(sym["z50_codec_set_clocks"], gate, run)
                assert len(events) == 6 and events == expected
    finally:
        cpu.hook_del(hook)
    print("PASS: clock enable and disable match C2.60 gate address, order and masks")


def check_resource_lines(vm, sym, stock, states):
    """Use the actual group-2 alias table observed by the Nikon application."""
    from unicorn.arm_const import UC_ARM_REG_R4
    cpu = vm.cpu
    aliases = {tuple(s["group2_aliases"]) for s in states if s["phase"] == "frame"}
    assert aliases == {(0x04281140, 0x04281240)}
    cpu.mem_write(0xc1806d24, struct.pack("<II", *next(iter(aliases))))
    base = 0x04281000
    for page in (0x101d9000, 0x101ab000):
        cpu.mem_map(page, 4096)
        cpu.mem_write(page, stock[page-ROM:page-ROM+4096])
    for lock in (0x101ab99c, 0x101ab9ac):
        cpu.mem_write(lock, bytes.fromhex("7047"))
    cpu.mem_map(base, 4096)
    events = []
    def record(cpu, kind, addr, size, value, _):
        events.append((addr, size, value))
    hook = cpu.hook_add(UC_HOOK_MEM_WRITE, record, begin=base, end=base+4095)
    try:
        for acquire, start, stop in [(1,0x104d642e,0x104d644a), (0,0x104d649e,0x104d64ba)]:
            events.clear()
            cpu.reg_write(UC_ARM_REG_R4, WORK)
            cpu.reg_write(UC_ARM_REG_SP, WORK+0xf000)
            cpu.emu_start(start|1, stop, count=2000)
            assert cpu.reg_read(UC_ARM_REG_PC) == stop
            expected = events.copy()
            events.clear()
            vm.call(sym["z50_codec_set_resource_lines"], base, acquire)
            assert len(events)==3 and events==expected, (events, expected)
    finally:
        cpu.hook_del(hook)
    print("PASS: all six resource acquire/release writes match C2.60 with live group-2 alias table")


def check_uhd_allocations(vm, stock):
    # 0x104f0bf0 passes {0,2} through 0x1050772c; 0x104f0c1e
    # registers the second (count, bytes) pair as the work allocation.
    cpu = vm.cpu
    page = 0x10518000
    cpu.mem_map(page, 4096)
    cpu.mem_write(page, stock[page-ROM:page-ROM+4096])
    cpu.mem_map(0xc1d77000, 4096)
    cpu.mem_write(WORK, bytes([0, 2]))
    cpu.reg_write(UC_ARM_REG_R0, WORK)
    cpu.reg_write(UC_ARM_REG_R1, WORK+0x100)
    cpu.reg_write(UC_ARM_REG_SP, WORK+0xf000)
    cpu.emu_start(0x10518745, 0x105187a6, count=100)
    assert cpu.reg_read(UC_ARM_REG_PC) == 0x105187a6
    assert struct.unpack("<6I", cpu.mem_read(WORK+0x100, 24)) == (
        2, 64 << 20, 2, 12 << 20, 13, 3840*2160*3//2)
    print("PASS: C2.60 UHD allocation query returns two 64 MiB inputs, two 12 MiB work banks and 13 NV12 frames")


def check_pd1(vm, sym, stock):
    from unicorn import UC_MEM_WRITE
    cpu, pm = vm.cpu, 0x04287000
    cpu.mem_map(pm, 4096)
    for page in (0x10117000, 0x10173000):
        cpu.mem_map(page, 4096)
        cpu.mem_write(page, stock[page-ROM:page-ROM+4096])
    # Only T-Kernel event flag clear, wait and signal are replaced.
    for address in (0x10173186, 0x1017318e, 0x10173180):
        cpu.mem_write(address, bytes.fromhex("7047"))
    accesses = []
    def record(cpu, kind, address, size, value, _):
        assert size == 4
        accesses.append((address-pm, value if kind == UC_MEM_WRITE else None))
    hook = cpu.hook_add(UC_HOOK_MEM_READ | UC_HOOK_MEM_WRITE, record, begin=pm, end=pm+4095)
    try:
        for on in (0, 1):
            for initial in (0x3110, 0x1255aa55, 0xffffffff):
                def trace(address, *args):
                    cpu.mem_write(pm, struct.pack("<I", initial))
                    accesses.clear()
                    vm.call(address, *args)
                    return accesses.copy()
                expected = trace(0x10117b02, WORK, 0x10001, on)
                assert expected == trace(sym["z50_codec_pd1_submit"], pm, on)
                assert len(expected) == 10
        assert trace(0x10117aa8) == trace(sym["z50_codec_pd1_ack"], pm) == [(4, 1)]
    finally:
        cpu.hook_del(hook)
    print("PASS: PD1 on/off register transactions and interrupt acknowledgement match C2.60")


def check_picture_request(vm, sym):
    # Execute the native single-picture request. Substitute only the OS slot
    # lookup, context pointer and scheduler services. Record where it blocks.
    def service(cpu, addr, size, user):
        if addr == 0x102bf2d2:
            cpu.mem_write(cpu.reg_read(UC_ARM_REG_R1), b"\x01")
            cpu.reg_write(UC_ARM_REG_R0, 0)
        elif addr == 0x102bf608:
            cpu.reg_write(UC_ARM_REG_R0, WORK + 0x800)
        elif addr == 0x102bf62c:
            vm.events.append(("wait",))
        cpu.reg_write(UC_ARM_REG_PC, cpu.reg_read(UC_ARM_REG_LR))

    hooks = [vm.cpu.hook_add(UC_HOOK_CODE, service, begin=a, end=a)
             for a in (0x102bf2d2, 0x102bf608, 0x102bf62c, 0x102bf628)]
    try:
        status, expected = vm.call(0x104d5f3e, WORK)
    finally:
        for hook in hooks:
            vm.cpu.hook_del(hook)
    assert status == 0
    select = vm.call(sym["z50_codec_select_picture"], REGS)[1]
    submit = vm.call(sym["z50_codec_submit_picture"], REGS)[1]
    assert expected == [("wait",), *select[:2], ("wait",), *select[2:], ("wait",), *submit]
    assert select[-1] == ("write", 0x454, 1) and submit == [("write", 0xc00, 0x4000)]
    print("PASS: first picture select, wait and submit match Nikon C2.60")


def check_reset(vm, sym):
    counter = 0xc1806e44
    for bits in range(16):
        vm.registers = {0x4f0: bits}
        vm.cpu.mem_write(counter, bytes(4))
        expected = vm.call(0x102bf530)[1]
        assert struct.unpack("<I", vm.cpu.mem_read(counter, 4))[0] == 50
        # Reuse one increment as a detectable settle callback in the C test.
        status, actual = vm.call(sym["z50_codec_reset"], REGS, 0x102bee0b)
        assert status == 0 and actual == expected
        assert struct.unpack("<I", vm.cpu.mem_read(counter, 4))[0] == 51
        assert struct.unpack("<I", vm.cpu.mem_read(REGS + 0x4f0, 4))[0] == (0x100 | bits)
    assert vm.call(sym["z50_codec_reset"], REGS, 0)[1] == []
    for bits in range(16):
        for set_flags, entry in ((0, 0x104d5d6c), (1, 0x104d5d4e)):
            vm.registers = {0x4f0: 0x100 | bits}
            expected = vm.call(entry)[1]
            actual = vm.call(sym["z50_codec_set_local_flags"], REGS, set_flags)[1]
            assert len(actual) == 8 and actual == expected, (bits, set_flags, actual, expected)
    print("PASS: both local codec flag transitions match all 32 C2.60 traces")
    vm.registers = {}


def check_session(vm, sym, banks, inputs, height, pitch, chroma, captured=None):
    # Construct the native RTOS context and the driver's independently laid out
    # session from the same DMA allocations. Compare every MMIO transaction.
    ctx, params, scratch, session, bank_array = (WORK + x for x in (0, 0x100, 0x200, 0x300, 0x400))
    work_words = captured["work_words"] if captured else (0x92000000, 0x93000000)
    def words(address, *values):
        vm.cpu.mem_write(address, struct.pack(f"<{len(values)}I", *values))
    words(ctx, params, 0, scratch, 0, len(banks), *banks)
    words(ctx + 0x8c, *inputs)
    words(scratch, *work_words)
    # C2.60's playback requirements query specifies two 12 MiB work banks.
    extents = WORK + 0x700
    words(extents, 0xc00000, work_words[0], 0xc00000, work_words[1])
    bank_bytes = chroma + pitch * (height // 2)
    for i, address in enumerate(banks):
        words(bank_array + i * 12, address, bank_bytes, pitch)
    configurations = [(chroma, flag, enabled, *[(mask >> b) & 1 for b in range(8)], 0x12345)
                      for flag, enabled, mask in [(0, 0, 0), (1, 1, 0xa5), (0, 1, 0x5a)]]
    if captured:
        configurations = [captured["params"]]
    for config in configurations:
        original_chroma, flag, enabled, *option_bits, option = config
        assert original_chroma == chroma
        mask = sum((v << bit) for bit, v in enumerate(option_bits)) if enabled else 0
        if enabled and any(v not in (0, 1) for v in option_bits):
            raise ValueError("unexpected option field in active capture")
        words(params, *config)
        words(session, *work_words, *inputs, chroma, pitch, height, len(banks), bank_array,
              int(bool(flag)), int(bool(enabled)), mask, option)
        expected = vm.call(0x104ed6f2, ctx, 1)[1]
        status, actual = vm.call(sym["z50_codec_configure"], REGS, session)
        assert status == 0 and actual == expected, (actual, expected)
        status, expected = vm.stock_start(ctx)
        assert status == 0 and expected[-1] == ("write", 0x454, 2)
        status, actual = vm.call(sym["z50_codec_start_first"], REGS, session, extents)
        assert status == 0 and actual == expected, (actual, expected)
        vm.stuck = True
        try:
            status, stalled = vm.call(sym["z50_codec_start_first"], REGS, session, extents)
            assert status and not any(e[:2] == ("write", 0x454) for e in stalled)
        finally:
            vm.stuck = False
        for size, address in [(0xbfffff, work_words[0]), (0xc00000, inputs[1]),
                              (work_words[1] - work_words[0] + 1, work_words[0])]:
            words(extents, size, address)
            status, trace = vm.call(sym["z50_codec_start_first"], REGS, session, extents)
            assert status and not trace
        words(extents, 0xc00000, work_words[0])
    for offset, value in [(0, inputs[1]), (4, bank_bytes - 1), (0, 0xfffffff0)]:
        words(bank_array + offset, value)
        status, events = vm.call(sym["z50_codec_configure"], REGS, session)
        assert status != 0 and not events
        assert vm.call(sym["z50_codec_start_first"], REGS, session, extents)[1] == []
        words(bank_array, banks[0], bank_bytes, pitch)
    if len(banks) > 1:
        words(bank_array + 12, banks[0])
        status, events = vm.call(sym["z50_codec_configure"], REGS, session)
        assert status != 0 and not events
        words(bank_array + 12, banks[1])
    words(session + 36, 31)
    status, events = vm.call(sym["z50_codec_configure"], REGS, session)
    assert status != 0 and not events


def check_gevg_resources(vm, sym, stock):
    """Replay C2.60 using the group-0 table and handles observed by GV02."""
    cpu = vm.cpu
    clock, ctl = 0x04280084, 0x04281000
    for page in (0x101bb000, 0x101d9000, 0x101ab000, 0x10172000, 0x10206000):
        cpu.mem_map(page, 4096)
        cpu.mem_write(page, stock[page-ROM:page-ROM+4096])
    for page in (0x04280000, ctl, 0xc1901000, 0xc1d44000):
        cpu.mem_map(page, 4096)
    for lock in (0x10172f44, 0x10172f3e, 0x101ab99c, 0x101ab9ac):
        cpu.mem_write(lock, bytes.fromhex("7047"))
    cpu.mem_write(0xc1806d14, struct.pack("<II", ctl+0x138, ctl+0x238))
    for key, handle in [(0xe8,0xc1806c74), (0x152,0xc1806dc4)]:
        cpu.mem_write(0xc1901a08+4*key, struct.pack("<I",handle))
    events = []
    def record(cpu, kind, address, size, value, unused):
        events.append((address,size,value))
    cpu.hook_add(UC_HOOK_MEM_WRITE,record,begin=clock,end=ctl+0xfff)
    for acquire,func,flags,initial in [(1,0x105270a0,0,0x11ffffc3),
                                      (0,0x1052708a,3,0x01ffffc3)]:
        cpu.mem_write(0xc18010c5,bytes([flags]))
        cpu.mem_write(clock,struct.pack("<I",initial))
        events.clear()
        vm.call(func)
        expected=events.copy()
        assert len(expected)==4 and cpu.mem_read(0xc18010c5,1)==bytes([flags^3])
        cpu.mem_write(clock,struct.pack("<I",initial))
        events.clear()
        vm.call(sym["z50_gevg_set_resources"],clock,ctl,acquire)
        assert events==expected, (events,expected)
    print("PASS: all eight GEVG clock/resource writes match C2.60 with the GV02 aliases")


def verify(stock, capture=None):
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "codec.elf"
        subprocess.run([tool("gcc"), "-mcpu=cortex-a7", "-mthumb", "-mfloat-abi=soft",
                        "-O2", "-Wall", "-Wextra", "-Werror", "-ffreestanding", "-nostdlib",
                        f"-Wl,-Ttext={CODE:#x},-e,z50_codec_patch,--build-id=none",
                        str(HERE/"z50_h264_regs.c"), str(HERE/"z50_gevg_submit.c"),
                        "-o", str(path)], check=True)
        elf = Elf(path)
    vm = Machine(stock, elf)
    sym = elf.symbols
    check_gevg_resources(Machine(stock, elf), sym, stock)
    check_uhd_allocations(Machine(stock, elf), stock)
    check_pd1(Machine(stock, elf), sym, stock)
    check_clock_gates(vm, sym, stock)
    check_reset(vm, sym)
    check_picture_request(vm, sym)
    check_session(vm, sym, [0x30000000, 0x31000000], [0x4000, 0x32000000, 0x4000, 0x33000000],
                  64, 128, 8192)
    print("PASS: reset register sequence for all 16 flag combinations; full single-decoder setup")
    for raw in [0, 0xffffffff, 0x145770] + [1 << i for i in range(32)]:
        actual, _ = vm.call(sym["z50_codec_normalize_irq"], raw)
        expected, _ = vm.call(0x104d5266, raw, 0)
        assert actual == expected & 0x0ffff800, (raw, actual, expected)
    table_dma = 0xa5103440
    vm.cpu.mem_write(WORK, struct.pack("<34HI", *[0x913f+71*i for i in range(34)], table_dma))
    expected = vm.call(0x102bf7d0, WORK)[1]
    # Poison the old stock pointer. Only the explicit DMA argument may reach the device.
    vm.cpu.mem_write(WORK+68, struct.pack("<I", 0xdeadbeef))
    status, actual = vm.call(sym["z50_codec_patch"], REGS, WORK, table_dma)
    assert not status and actual == expected and len(actual) == 39
    assert vm.call(sym["z50_codec_patch"], REGS, 0, 0) == (0, [])
    for invalid in (0, table_dma+1):
        status, events = vm.call(sym["z50_codec_patch"], REGS, WORK, invalid)
        assert status and not events
    if capture is not None:
        import json
        report = json.loads(capture.read_text())
        if "resource_states" in report:
            # These fragments end where check_clock_gates starts executing.
            # Give Unicorn a fresh translation cache for the new stop PCs.
            check_resource_lines(Machine(stock, elf), sym, stock, report["resource_states"])
        assert report["stock_parameter_words"], "no stock parameter block captured"
        for words in report["stock_parameter_words"]:
            vm.cpu.mem_write(WORK,struct.pack("<18I",*words))
            expected = vm.call(0x102bf7d0, WORK)[1]
            status, actual = vm.call(sym["z50_codec_patch"], REGS, WORK, words[-1])
            assert status == 0 and actual == expected and len(actual) == 39
        print("PASS: recorded Nikon parameter blocks match stock register writes")
        for bank_table in report.get("client_bank_table_words", []):
            banks = [address for address in bank_table if address]
            for size, y_addr, c_addr in report["stock_size_y_c"]:
                if y_addr == banks[0] and size == 3840 * 2160 * 3 // 2:
                    for inputs in report["stock_input_words"]:
                        check_session(vm, sym, banks, inputs, 2160, 3840, c_addr - y_addr)
                    if report.get("decoder_setups"):
                        # Only use configurations whose client and bank count agree with the UHD capture.
                        usable = [v for v in report["decoder_setups"]
                                  if v["client"] in report["client_addresses"] and v["bank_count"] == len(banks)
                                  and v["params"] and v["work_words"] and v["params"][0] == c_addr - y_addr]
                        if not usable:
                            raise ValueError("trace has no complete matching 4K setup")
                        # A movie may recreate the client. Only combine unambiguous input and output tables.
                        if len(report["stock_input_words"]) != 1 or len(report["client_bank_table_words"]) != 1:
                            raise ValueError("multiple DMA layouts; correlate per sample before replay")
                        for setup in usable:
                            check_session(vm, sym, banks, report["stock_input_words"][0], 2160, 3840,
                                          c_addr - y_addr, captured=setup)
                        print(f"PASS: {len(usable)} observed decoder configurations match C2.60")
                    print(f"PASS: full decoder setup with {len(banks)} captured 4K frame banks")
                    break
            else:
                raise AssertionError("no corresponding 4K frame in this capture")
        for words in report["stock_input_words"]:
            for slot in range(2):
                length, address = words[2*slot:2*slot+2]
                vm.cpu.mem_write(WORK,struct.pack("<II",length,address))
                expected = vm.call(0x102ab374,0,slot,WORK,0)[1]
                status, actual = vm.call(sym["z50_codec_stream"],REGS,slot,WORK)
                assert not status and actual == expected
                assert actual[0] == ("write",0x490+8*slot,address)
                assert actual[-1] == ("write",0x494+8*slot,length)
            print("PASS: both recorded input buffers match stock address and size writes")
    for slot in range(2):
        vm.cpu.mem_write(WORK, struct.pack("<II", 0x4000, 0xaabb0100))
        expected = vm.call(0x102ab374, 0, slot, WORK, 0)[1]
        status, actual = vm.call(sym["z50_codec_stream"], REGS, slot, WORK)
        assert not status and actual == expected and len(actual) == 5
    status, actual = vm.call(sym["z50_codec_stream"], REGS, 2, WORK)
    assert status and not actual
    for length, addr in [(0,0x80000000),(16,0x80000001),(32,0xfffffff0)]:
        vm.cpu.mem_write(WORK,struct.pack("<II",length,addr))
        status, actual = vm.call(sym["z50_codec_stream"],REGS,0,WORK)
        assert status and not actual
    vm.cpu.mem_write(WORK, struct.pack("<II", 0x4000, 0xaabb0100))
    vm.stuck = True
    status, actual = vm.call(sym["z50_codec_stream"], REGS, 0, WORK)
    assert status and len([x for x in actual if x[0] == "write"]) == 1
    status, actual = vm.call(sym["z50_codec_patch"], REGS, WORK, table_dma)
    assert status and len([x for x in actual if x[0] == "write"]) == 2
    assert vm.call(sym["z50_codec_ack_irq"], REGS) == (
        0x4800, [("read", 0xc28), ("write", 0xc30, 0x4800)])
    out = WORK+256
    for w, h, pitch, chroma in [(64,64,128,16384), (1920,1088,1920,0x200000),
                                 (1920,1088,1920,1920*1088),
                                 (3840,2160,3840,0x7f8000),
                                 (3840,2160,3840,0x7e9000)]:  # HC01, stock DSC_0002.MOV
        vm.registers = {0xfc0: 0xa1, 0xd08: ((w//16-1)<<8) | (h//16-1), 0x4d4: chroma}
        vm.cpu.mem_write(WORK+12, struct.pack("<III", 0x30000000, chroma + pitch*h//2, pitch))
        status, events = vm.call(sym["z50_codec_take_frame"], REGS, WORK, 2, out)
        assert status == 0 and events == [("read", x) for x in (0xfc0, 0xd08, 0x4d4)]
        assert struct.unpack("<6I", vm.cpu.mem_read(out,24)) == (
            1, w, h, w*h*3//2, 0x30000000, 0x30000000+chroma)
    if capture and "clock_and_codec_states" in report:
        # Replay the actual geometry register alongside the observed UV offset.
        # The file also contains smaller geometries during playback transitions.
        uhd = [s["codec_4f0_c20_d08_4d4_f1c"] for s in report["clock_and_codec_states"]
               if s["phase"] == "frame" and s["codec_4f0_c20_d08_4d4_f1c"][2] == 0xef86]
        assert uhd
        for _, _, geometry, chroma, count in uhd:
            assert count == 13
            vm.registers.update({0xfc0: 1, 0xd08: geometry, 0x4d4: chroma})
            status, _ = vm.call(sym["z50_codec_take_frame"], REGS, WORK, 2, out)
            assert status == 0 and struct.unpack("<6I", vm.cpu.mem_read(out,24))[1:4] == (3840,2160,12441600)
        print("PASS: live UHD register snapshots produce a 3840x2160 NV12 frame descriptor")
    for bank, length, offset in [(2, 0xc00000, 0x7f8000), (1, 0xb00000, 0x7f8000),
                                 (1, 0xc00000, 4), (1, 0xffffffff, 0x7f8000)]:
        vm.registers.update({0xfc0:bank, 0x4d4:offset})
        vm.cpu.mem_write(WORK+12, struct.pack("<III", 0x30000000, length, 3840))
        assert vm.call(sym["z50_codec_take_frame"], REGS, WORK, 2, out)[0] != 0
    for a,b in [(8,0), (0,120), (65536,4096)]:
        for mode in [0,1]:
            vm.cpu.mem_write(WORK, struct.pack("<4I", 0x31000000,a//4,0x31020000,b//4))
            expected = vm.call(0x10526c76, WORK, mode)[1]
            vm.cpu.mem_write(WORK, struct.pack("<4I", 0x31000000,a,0x31020000,b))
            status, actual = vm.call(sym["z50_gevg_submit"], GPU, WORK, mode)
            assert status == 0 and len(actual) == 2+3*((a>0)+(b>0)) and actual == expected
    for dma, size in [(7,8),(0x100,7),(0x100,65544),(0xfffffff8,16)]:
        vm.cpu.mem_write(WORK, struct.pack("<4I", 0x12300000,8,dma,size))
        status, actual = vm.call(sym["z50_gevg_submit"], GPU, WORK, 0)
        assert status and not actual
    print("PASS: both GEVG command channels and both modes match C2.60 (6 submissions);"
          " 4 invalid DMA lists rejected before writes")
    print("PASS: 35 IRQ masks, 36 patch writes, both input ports, IRQ ACK, absent patch,"
          " invalid port, two busy timeouts, five frame layouts through 3840x2160,"
          " four invalid bank layouts (ARM, simulated registers)")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("stock_eg", type=Path)
    p.add_argument("--capture", type=Path, help="JSON output of the H.264 stock observer")
    args = p.parse_args()
    verify(args.stock_eg.read_bytes(), args.capture)
