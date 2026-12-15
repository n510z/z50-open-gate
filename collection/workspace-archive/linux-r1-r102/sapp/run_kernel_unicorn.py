"""Run the real Z50 zImage + DTB + initramfs in Unicorn exactly as SAPP linux-r2 leaves the CPU.

Not a hardware test: Unicorn has no interrupt delivery and no devices except the ones modelled here
(card LED register, the boot ROM's SDHCI host in PIO mode with its gate, a register-file GIC).
It shows how far the image gets on its own: decompression at 0xA0008000, the DT memory window,
kernel LED marks (z50led=) and the kernel's own card log (z50log=) written by PIO into the
KERNLOG.BIN sectors. The kernel is expected to stop where it first needs a timer interrupt.

linux-r2: the boot-mark service, its mailbox and VBAR are set up as the loader does
(z50_service.py), and the record sector (last KERNLOG sector) is decoded at the end. Unicorn's
Cortex-A7 reads CBAR as 0, so every "mrc p15, 4, Rt, c15, c0, 0" is replaced by
"mov Rt, #0x04300000" (the camera's value): in the zImage before the run and in the decompressed
kernel when the decompressor jumps to it.

python run_kernel_unicorn.py KIT_DIR [max_instructions]
"""
import struct
import sys
import time
from pathlib import Path

from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UcError, UC_HOOK_CODE
from unicorn.arm_const import *

sys.path.insert(0, str(Path(__file__).resolve().parent))
import klog_v2  # noqa: E402
import z50_service as svc  # noqa: E402

KLOG_LBA = 50000
READ, WRITE = 0x113a0010, 0x183a0000
KERNEL = 0xA0008000


def patch_cbar(blob):
    """mrc p15,4,Rt,c15,c0,0 -> mov Rt,#0x04300000 (ARM encodings, word aligned)."""
    out = bytearray(blob)
    n = 0
    for at in range(0, len(out) - 3, 4):
        w = struct.unpack_from('<I', out, at)[0]
        if w & 0xffff0fff == 0xee9f0f10:
            struct.pack_into('<I', out, at, 0xe3a00643 | (w & 0xf000))
            n += 1
    return bytes(out), n


class Board:
    def __init__(self, kit):
        kit = Path(kit)
        self.z, self.cbar_patches = patch_cbar((kit / 'ZIMAGE').read_bytes())
        dtb = bytearray((kit / 'Z50.DTB').read_bytes())
        hole = dtb.find(b'z50log=00000000,000,000')
        assert hole > 0
        dtb[hole:hole + 23] = b'z50log=%08x,001,200' % KLOG_LBA   # what the loader writes on SDHC
        self.dtb = bytes(dtb)
        self.initrd = (kit / 'INITRD.GZ').read_bytes()
        u = self.u = Uc(UC_ARCH_ARM, UC_MODE_ARM)
        u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A7)
        u.mem_map(0xA0000000, 0x40000000)
        u.mem_map(0x0, 0x20000)                      # boot ROM area (vectors at 0 before VBAR set)
        u.mem_map(0xffff0000, 0x10000)
        u.mem_write(0xA2000000, self.z)
        u.mem_write(0xA8000000, self.dtb)
        u.mem_write(0xA8100000, self.initrd)
        # what service_install in the loader leaves (build_sapp_linux.py)
        boot = 0x12345671
        u.mem_write(svc.SERVICE, svc.build_service())
        mb = struct.pack('<9I', svc.MAGIC, KLOG_LBA + 511, KLOG_LBA, 1, 512, svc.ASM_ENTRY, 0, 0, boot)
        u.mem_write(svc.MAILBOX, mb)
        u.mem_write(svc.RECORD, svc.record_template(boot))
        u.cpr_write(15, 0, 12, 0, 0, 0, False, svc.SERVICE)
        u.hook_add(UC_HOOK_CODE, self.kernel_entry, begin=KERNEL, end=KERNEL)
        self.entered_kernel = 0
        self.led = []
        self.regs = {}
        self.sectors = {}
        self.sd_status = 0
        self.fifo = bytearray()
        self.target = None
        self.gate = 0
        self.gate_violation = None
        self.t0 = time.time()
        u.mmio_map(0x04282000, 0x1000, self.rd, None, self.wr_led, None)
        u.mmio_map(0x2a100000, 0x1000, self.rd_sd, None, self.wr_sd, None)
        u.mmio_map(0x28000000, 0x1000, self.rd_gate, None, self.wr_gate, None)
        u.mmio_map(0x04300000, 0x4000, self.rd_gic, None, self.wr_gic, None)
        u.mmio_map(0x04008000, 0x1000, self.rd_park, None, self.wr_park, None)   # ROM park mailbox (core 1)
        self.park = {}
        # linux-r6 USB bring-up (DWC3 0x2AA00000 + glue 0x2AA20000 + PHY 0x2AA31000, reset 0x2B100000):
        # every access is logged; GSNPSID reads 0 here, so the kernel must stop before creating dwc3
        self.usb = []
        u.mmio_map(0x2aa00000, 0x40000, self.rd_usb, 0x2aa00000, self.wr_usb, 0x2aa00000)
        u.mmio_map(0x2b100000, 0x1000, self.rd_usb, 0x2b100000, self.wr_usb, 0x2b100000)
        u.mmio_map(0x2b000000, 0x1000, self.rd_usb, 0x2b000000, self.wr_usb, 0x2b000000)
        u.mmio_map(0x4281000, 0x1000, self.rd_usb, 0x4281000, self.wr_usb, 0x4281000)
        u.reg_write(UC_ARM_REG_R0, 0)
        u.reg_write(UC_ARM_REG_R1, 0xffffffff)
        u.reg_write(UC_ARM_REG_R2, 0xA8000000)
        u.reg_write(UC_ARM_REG_CPSR, 0x1d3)

    def kernel_entry(self, uc, pc, size, d):
        if self.entered_kernel:
            return
        image = bytes(uc.mem_read(KERNEL, 0x800000))
        patched, n = patch_cbar(image)
        uc.mem_write(KERNEL, patched)
        uc.ctl_remove_cache(KERNEL, KERNEL + 0x800000)
        self.entered_kernel = n

    def rd_usb(self, uc, off, size, base):
        self.usb.append(('r', base + off))
        return 0

    def wr_usb(self, uc, off, size, value, base):
        self.usb.append(('w', base + off, value))

    def rd_park(self, uc, off, size, d):
        return self.park.get(off, 0)

    def wr_park(self, uc, off, size, value, d):
        self.park[off] = value

    def rd(self, uc, off, size, d):
        return self.regs.get(off, 0)

    def wr_led(self, uc, off, size, value, d):
        if off == 0x20:
            state = 'on' if value & 0x200 else 'off'
            if not self.led or self.led[-1][1] != state:
                self.led.append((round(time.time() - self.t0, 2), state))

    def rd_gate(self, uc, off, size, d):
        return 0                      # camera run 8: [0x28000000] reads back 0 (write-only)

    def wr_gate(self, uc, off, size, value, d):
        if off == 0:
            self.gate = value

    def rd_gic(self, uc, off, size, d):
        if off == 0x1004:
            return 0x0000fc27          # GICD_TYPER measured on the camera (doc 16)
        if off == 0x200c:
            return 1023                # GICC_IAR: spurious
        return self.regs.get(('gic', off), 0)

    def wr_gic(self, uc, off, size, value, d):
        self.regs[('gic', off)] = value

    def rd_sd(self, uc, off, size, d):
        if self.gate & 7 != 7:   # bits 0-2: SD host (stock firmware keeps 0xF, bit 3 = USB)
            # on the camera this read never completes (run 2, 2026-11-21)
            self.gate_violation = self.gate_violation or (off, uc.reg_read(UC_ARM_REG_PC))
            uc.emu_stop()
        if off == 0x30:
            return self.sd_status
        if off == 0x24:
            return 0
        if off == 0x2c:
            return self.regs.get(('sd', off), 0) & ~0x07000000
        return self.regs.get(('sd', off), 0)

    def wr_sd(self, uc, off, size, value, d):
        self.regs[('sd', off)] = value
        if off == 0x30:
            self.sd_status &= ~value
        if off == 0x0c:
            arg = self.regs.get(('sd', 0x08), 0)
            if self.gate & 7 != 7 or value != WRITE:
                self.sd_status = 0x8001
                return
            self.target = arg
            self.fifo = bytearray()
            self.sd_status = 0x11
        if off == 0x20:
            self.fifo += struct.pack('<I', value)
            if len(self.fifo) == 512:
                self.sectors[self.target] = bytes(self.fifo)
                self.sd_status = 2

    def klog_text(self):
        sectors = [self.sectors.get(KLOG_LBA + i, bytes(512)) for i in range(512)]
        head, fields, text, boot = klog_v2.decode(sectors)
        return head, text


def main(kit, limit):
    b = Board(kit)
    err = None
    start = 0xA2000000
    b.nsacr_skips = []
    while True:
        try:
            b.u.emu_start(start, 0, count=limit)
        except UcError as e:
            pc = b.u.reg_read(UC_ARM_REG_PC)
            pa = pc - 0x20000000 if pc >= 0xc0000000 else pc   # kernel linear map: PAGE_OFFSET 0xC0000000 = DDR 0xA0000000
            insn = struct.unpack('<I', bytes(b.u.mem_read(pa, 4)))[0]
            # NSACR write (linux-r6 VFP unlock): on the camera an UNDEF goes to the kernel's undef hook,
            # which skips it; Unicorn stops instead, so skip it the same way and go on
            if (insn & 0xffff0fff) == 0xee010f51 and len(b.nsacr_skips) < 8:
                b.nsacr_skips.append(hex(pc))
                start = pc + 4
                continue
            err = e
        break
    pc = b.u.reg_read(UC_ARM_REG_PC)
    head, text = b.klog_text()
    print(f'stopped at pc={pc:#x} ({err or "instruction limit"}) after {time.time() - b.t0:.0f}s')
    print('LED:', b.led[:60])
    print('ROM park mailbox writes (core 1 release):', {hex(k): hex(v) for k, v in b.park.items()})
    print('SD read with the gate closed (camera bus hang):', b.gate_violation)
    print('NSACR writes skipped (undef on Unicorn):', b.nsacr_skips)
    print('USB accesses:', [tuple(hex(x) if isinstance(x, int) else x for x in a) for a in b.usb])
    print('CBAR reads patched: zImage', b.cbar_patches, 'kernel', b.entered_kernel)
    print('card sectors written:', len(b.sectors), 'KERNLOG header:', head)
    lines, _ = svc.decode_record(b.sectors.get(KLOG_LBA + 511, bytes(512)))
    print('\n'.join(lines or ['no early-mark record']))
    print('--- kernel log from the card sectors ---')
    print(text[-6000:])


if __name__ == '__main__':
    main(sys.argv[1], int(float(sys.argv[2])) if len(sys.argv) > 2 else 3_000_000_000)
