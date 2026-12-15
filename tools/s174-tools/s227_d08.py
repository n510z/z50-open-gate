"""Run WI's two D08 consumers and the MOV callback in offline Unicorn.

Synthetic register values test WI's interpretation only. No camera or card access.
"""
import json
import re
from collections import Counter

from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_READ
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_R1
from unicorn.arm_const import UC_ARM_REG_R8, UC_ARM_REG_R11, UC_ARM_REG_SP
from s198_refs import Context, RAM, MMIO, REPORTS, ROOT, WI, checked
from z50_native import STACK

IRQ, RESTART = 0x104D5842, 0x104D5AF8
CALLBACK = 0x10293552
GLOBAL, LATCH, QUEUE = 0xC180A7C4, 0xC1D774C4, 0xC1D77508
TABLE = 0xC1807E6C


def require(test, reason):
    if not test:
        raise ValueError(reason)


def probe(image):
    c = Context(bytes(image))
    for addr, size in [(GLOBAL, 0x100), (TABLE, 16), (LATCH, 0xD000), (MMIO, 0x2000)]:
        c.map(addr, size)
    require(c.read_word(0x1029394C) == CALLBACK | 1 and c.read_word(0x102BEE28) == MMIO,
            "unexpected WI literal")
    require(c.read_word(0x104D5C50) == TABLE, "unexpected MMIO dispatch table")
    # Synthetic channel and MMIO dispatcher. Both read and write routines run natively.
    c.word(TABLE, 0x102BF613)
    c.word(TABLE+4, 0x102BF617)
    c.word(MMIO+0x4D4, 0xAA0000)
    c.word(QUEUE, 8)
    c.word(QUEUE+4, 8)
    events, signals, reads, mmio_reads = [], [], [], []
    current = [None]

    def intercept(u, pc, size, _):
        arg = u.reg_read(UC_ARM_REG_R1)
        if pc == CALLBACK:
            current[0] = arg
            events.append([u.mem_read(arg, 1)[0], c.read_word(arg+4)])
            return
        if pc == 0x10172E60:
            signals.append(arg)
            current[0] = None
        elif pc == 0x102BEEEA:
            c.write(arg, b"\x01")
            u.reg_write(UC_ARM_REG_R0, 1)
        elif pc == 0x102BF608:
            u.reg_write(UC_ARM_REG_R0, RAM+0x1000)
        elif pc == 0x1036B60C:
            u.reg_write(UC_ARM_REG_R0, RAM)
        elif pc == 0x104ED70C:
            u.reg_write(UC_ARM_REG_R0, 0x8AF00080)
        u.reg_write(UC_ARM_REG_PC, u.reg_read(UC_ARM_REG_LR))

    def on_read(u, access, addr, size, value, _):
        ptr = current[0]
        if ptr is not None and ptr <= addr < ptr+16:
            reads.append([addr-ptr, size])
        if MMIO <= addr < MMIO+0x2000:
            mmio_reads.append(hex(addr-MMIO))

    for pc in (CALLBACK, 0x10172E60, 0x102BEEEA, 0x102BF608, 0x104ED70C, 0x1036B60C,
               0x102BF62C, 0x102BF310, 0x102AB5C4):
        c.u.hook_add(UC_HOOK_CODE, intercept, begin=pc, end=pc)
    c.u.hook_add(UC_HOOK_MEM_READ, on_read)
    # Resume the native movie constructor immediately after successful parameter setup.
    # It loads the callback from 1029394C and builds the context via 102AAB60.
    c.u.reg_write(UC_ARM_REG_R0, 0)
    c.u.reg_write(UC_ARM_REG_R8, RAM+0x2000)
    c.u.reg_write(UC_ARM_REG_R11, 0)
    c.u.reg_write(UC_ARM_REG_SP, STACK+0xf0000)
    c.u.emu_start(0x102936AB, 0x10293704, count=300)
    require(c.u.reg_read(UC_ARM_REG_PC)==0x10293704 and c.read_word(GLOBAL+0x2c)==RAM
            and c.read_word(GLOBAL+0x28)==CALLBACK|1 and c.read_word(RAM+4)==CALLBACK|1,
            "native callback registration")

    def case(entry, d08, latch=0, skip=False):
        c.word(LATCH, latch)
        c.word(RAM+0x1028, int(skip))
        c.word(MMIO+0xD08, d08)
        c.word(MMIO+0xFC0, 0)
        for series in (events, signals, reads, mmio_reads):
            series.clear()
        current[0] = None
        c.call(entry, (RAM, 0x800))
        expected = 0 if skip else ((d08 & 255)+1)*(((d08>>8)&255)+1)*384
        require(events[0] == [2, expected], "native type 2 size")
        require(("0xd08" in mmio_reads) != skip, "D08 branch")
        require(reads == [[0, 1]] * len(events), "unexpected callback payload read")
        require(signals == ([0x200,0x80] if latch else [0x80]), "unexpected event signal")
        require(c.read_word(QUEUE) == 8 and c.read_word(QUEUE+4) == 8, "type 2 moved output queue")
        return dict(size=expected, events=[r[0] for r in events], callback_reads=reads.copy(),
                    signals=signals.copy(), mmio_reads=mmio_reads.copy())

    rows = []
    for w,h in [(3840,2160),(4096,2176),(4112,2176),(4176,2176),(4176,2784)]:
        d08 = ((w//16-1)&255) | ((h//16-1)<<8)
        rows.append(dict(width=w, height=h, assumed_d08=hex(d08), visible420=w*h*3//2,
                         irq=case(IRQ,d08), restart=case(RESTART,d08)))
    controls = dict(high_bits=case(IRQ,0xFFFFAD04), saturated=case(IRQ,0xADFF),
                    suppressed=case(IRQ,0xAD04,skip=True), busy=case(IRQ,0xAD04,latch=1))
    # Positive control: the same callback reads +4 and advances the output ring on type 4.
    events.clear()
    reads.clear()
    signals.clear()
    c.word(RAM+0x3000,4)
    c.word(RAM+0x3004,RAM+0x4000)
    c.word(RAM+0x4000,0x12345678)
    c.call(CALLBACK,(RAM,RAM+0x3000))
    require([4,4] in reads and c.read_word(QUEUE)==9 and signals==[64]
            and c.read_word(QUEUE+8+196*9)==0x12345678, "type 4 control")
    controls["type4"] = dict(reads=reads,signals=signals,queue_after=9)
    return dict(rows=rows, controls=controls, native_callback=hex(c.read_word(RAM+4)))


def archived():
    out = {}
    for directory in ("s225-evidence/fixed2176", "s221-evidence/minute25", "s221-evidence/minute40"):
        data = (REPORTS/directory/"devices.log").read_bytes().lower()
        writes = re.findall(rb"z50_capture_observe w 0x24070([0-9a-f]{3}) size=4 value=0x([0-9a-f]+)",data)
        out[directory] = dict(logged_d08_mentions=data.count(b"24070d08"),
                              observed_writes={reg.decode():dict(Counter(val.decode() for r,val in writes if r==reg))
                                               for reg in (b"e00",b"e04",b"c80")})
    return out


def report():
    result = probe(checked(ROOT/"mv10/apps/out/usbw/EG1630WI.BIN", WI))
    result.update(wi=WI, physical=False, hardware_width_limit_known=False, archived_qemu=archived(),
                  scope="Synthetic MMIO, channel, allocation, private data, reference lookup, RTOS and release stubs. "
                        "MOV constructor 102936AA..10293704, IRQ selector 0x800, restart and callback run natively. "
                        "D08 packing is a hypothesis. Absence in filtered QEMU logs does not exclude real accesses.")
    return result


if __name__ == "__main__":
    folder = REPORTS/"s227-evidence"
    folder.mkdir(exist_ok=True)
    result = report()
    (folder/"d08.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf8")
    print(result["rows"][-1],result["controls"]["type4"])
