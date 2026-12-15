"""Unicorn bench for HWPROBE 5 (FPU/NEON final probe, work/f-fpu-neon/hwprobe5.c).
Modeled on apps/test_hwprobe.py (not modified).

Real: the probe's code, a Cortex-A7 model (Unicorn's QEMU cortex-a7: WITH the FPU/NEON and a real
Undefined-Instruction exception through VBAR), the stock EG translation table (0x10030000).
Two scenarios:
  default    - the model answers CPACR like a core whose cp10/cp11 are implemented: the probe's
               canonical write holds, VMRS reads execute natively (QEMU cortex-a7: FPSID 0x41023075,
               MVFR0 0x10110222, MVFR1 0x11111111). Expected verdict FPU_PRESENT=1.
  --no-fpu   - hooks emulate the camera-like behaviour where the CPACR cp10/cp11 fields are RAZ/WI
               (reads 0, writes ignored): the probe must report CP10CP11=RAZ/WI, skip VMRS, log
               FPU_PRESENT=0 and still finish cleanly. This is the branch the Z50 is expected to take.
Not covered: the real registers of the camera; per-core loop of core 1 (the model reports 1 core).
Usage: python -I -B test_hwprobe5.py <z50-eg-stock.bin> <SNAKE.NKA> <out.txt> <out.json> [--no-fpu]
"""
import ctypes, json, struct, sys
from unicorn import (Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_CODE, UC_HOOK_INTR, UC_HOOK_MEM_UNMAPPED, UcError,
                     UC_PROT_ALL)
from unicorn.arm_const import *
from unicorn.arm_const import UC_CPU_ARM_CORTEX_A7

EG_BASE = 0x10020000
APP, API, STUBS, HEAP = 0xC8000010, 0xC7000000, 0xC7100000, 0xCA000000
COLOR, ALPHA, LCD, KEYS, STOP = 0xC9000000, 0xC9200000, 0x20144000, 0xC25565E8, 0xC7000800
EXIT, STACK, GET_OTM = 0xC7100F80, 0xC7400000, 0x10036174
FIELDS = ['version', 'size', 'malloc', 'free', 'memcpy', 'bzero', 'cache_clean_inval', 'cache_clean', 'cache_inval',
          'tk_cre_tsk', 'tk_sta_tsk', 'tk_dly_tsk', 'tk_ext_tsk', 'tk_exd_tsk', 'file_path', 'file_open', 'file_read',
          'file_write', 'file_close', 'settings_get', 'buttons', 'disp_lcd', 'keymap', 'keymap_count', 'log',
          'stop_request', 'touch']
REGS = [UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3, UC_ARM_REG_R4, UC_ARM_REG_R5, UC_ARM_REG_R6,
        UC_ARM_REG_R7, UC_ARM_REG_R8, UC_ARM_REG_R9, UC_ARM_REG_R10, UC_ARM_REG_R11, UC_ARM_REG_R12, UC_ARM_REG_SP,
        UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_CPSR]
# the guarded instruction words hwprobe5.c executes (Thumb-32, from the build log)
GUARDED_WORDS = [0xEE100FB2, 0xEE100FD2, 0xEE100FF2, 0xEE100F13, 0xEE100F33, 0xEE100F53, 0xEE100F73,
                 0xEE100FB3, 0xEE100FD3, 0xEE300FF0,
                 0xEEF00A10, 0xEEF10A10, 0xEEF60A10, 0xEEF70A10, 0xEEF71A10, 0xEEF80A10]


def cp(mu, crn, crm, op1, op2, value=None):
    reg = (15, 0, 0, crn, crm, op1, op2)
    if value is None:
        return mu.reg_read(UC_ARM_REG_CP_REG, reg)
    mu.reg_write(UC_ARM_REG_CP_REG, reg + (value,))


def main():
    args = sys.argv[1:]
    no_fpu = '--no-fpu' in args
    if no_fpu:
        k = args.index('--no-fpu'); del args[k:k + 1]
    eg = bytearray(open(args[0], 'rb').read())
    nka = open(args[1], 'rb').read()
    magic, hdr, ver, image_size, bss, entry, reloc_off, reloc_count = struct.unpack_from('<IHHIIIII', nka, 0)
    assert magic == 0x31414B4E and hdr in (44, 52)
    image = bytearray(nka[hdr:hdr + image_size])
    for i in range(reloc_count):
        site, = struct.unpack_from('<I', image, reloc_off + 4 * i)
        struct.pack_into('<I', image, site, struct.unpack_from('<I', image, site)[0] + APP)

    def find_sites(word):
        """Thumb sites of a guarded instruction word inside the loaded image (4-byte aligned not required)."""
        h1, h2 = word >> 16, word & 0xFFFF
        return [APP + at for at in range(0, image_size - 3, 2)
                if struct.unpack_from('<HH', image, at) == (h1, h2)]

    guarded_sites = {}
    for w in GUARDED_WORDS:
        for s in find_sites(w):
            guarded_sites[s] = w
    assert len(guarded_sites) >= 16, f'guarded instruction sites not found: {len(guarded_sites)}'
    # CPACR access sites mcr/mrc p15,0,Rt,c1,c0,2 = 0xEE11_1F5x | Rt<<12 (x = opc2 2, L = bit20)
    cpacr_sites = [APP + at for at in range(0, image_size - 3, 2)
                   if struct.unpack_from('<HH', image, at) == (0xEE11, 0x1F50)
                   or struct.unpack_from('<HH', image, at) == (0xEE11, 0x1F52)]

    mu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    mu.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A7)
    struct.pack_into('<I', eg, GET_OTM - EG_BASE, 0xE12FFF1E)        # bx lr; the hook fills the answer
    mu.mem_map(EG_BASE & ~0xFFFFF, (len(eg) + (EG_BASE & 0xFFFFF) + 0xFFFFF) & ~0xFFFFF)
    mu.mem_write(EG_BASE, bytes(eg))
    ram = ctypes.create_string_buffer(1 << 20)
    for base in range(0x80000000, 0x100000000, 1 << 20):           # the same megabyte everywhere, as on the camera
        mu.mem_map_ptr(base, 1 << 20, UC_PROT_ALL, ram)
    mu.mem_write(APP, bytes(image))
    mu.mem_map(0x20100000, 0x00200000)                             # LCD registers window (disp_lcd)
    for at, v in ((0x2110, 1), (0x2200, 0x30006), (0x2204, 480 << 16 | 720), (0x2440, COLOR), (0x24C0, ALPHA),
                  (0x2500, 1440), (0x2540, 720)):
        mu.mem_write(LCD + at, struct.pack('<I', v))
    stub, table = {}, b''
    for k, name in enumerate(FIELDS):
        value = {'version': 1, 'size': 4 * len(FIELDS), 'buttons': KEYS, 'disp_lcd': LCD, 'keymap': 0,
                 'keymap_count': 0, 'stop_request': STOP, 'touch': 0}.get(name)
        if value is None:
            value = STUBS + 0x10 * k
            stub[value] = name
            mu.mem_write(value, struct.pack('<I', 0xE12FFF1E))
        table += struct.pack('<I', value)
    mu.mem_write(API, table)

    # processor state as the stock start code leaves it: MMU on, the image's table, every domain "client"
    cp(mu, 2, 0, 0, 0, 0x10030000)
    cp(mu, 2, 0, 0, 2, 0)
    cp(mu, 3, 0, 0, 0, 0x55555555)
    cp(mu, 1, 0, 0, 0, cp(mu, 1, 0, 0, 0) | 1)
    cpacr_stock = cp(mu, 1, 0, 0, 2)
    vbar0 = cp(mu, 12, 0, 0, 0)

    st = dict(heap=HEAP, dly=0, files={}, log=[], result=None, blocks={})

    def ret(value=0):
        mu.reg_write(UC_ARM_REG_R0, value & 0xFFFFFFFF)

    def cstr(p):
        out = b''
        while True:
            c = bytes(mu.mem_read(p, 1))
            if c == b'\0':
                return out.decode()
            out += c; p += 1

    def on_code(mu_, addr, size_, ud):
        tr = st.get('ring', [])
        tr.append(addr)
        if len(tr) > 60:
            del tr[0]
        st['ring'] = tr
        if addr in stub:
            pass
        if addr in stub:
            nm = stub[addr]
            aa = [R(UC_ARM_REG_R0 + i) for i in range(4)]
            if nm in ('malloc', 'free', 'memcpy', 'bzero', 'cache_clean', 'tk_dly_tsk', 'file_write', 'file_open', 'file_path'):
                st.setdefault('calls', []).append(f'{nm} ' + ' '.join('%08X' % x for x in aa[:3]))
        if addr == EXIT:
            st['result'] = mu.reg_read(UC_ARM_REG_R0); mu_.emu_stop(); return
        name = stub.get(addr)
        if name is None:
            return
        a = [mu.reg_read(UC_ARM_REG_R0 + i) for i in range(4)]
        if name == 'malloc':
            if a[0] > (1 << 22):
                return ret(0)
            p = st['heap'] + 0x40; st['heap'] = (p + a[0] + 0x1F) & ~0x1F; st['blocks'][p] = a[0]
            return ret(p)
        if name == 'free':
            st['blocks'].pop(a[0], None); return ret(0)
        if name == 'memcpy':
            try:
                data = bytes(mu.mem_read(a[1], a[2]))
            except UcError:
                tr = st.get('ring', [])[-40:]
                st['log'].append(f'memcpy bad src {a[1]:#x} n {a[2]:#x} lr {R(UC_ARM_REG_LR):#x}')
                raise
            mu.mem_write(a[0], data); return ret(a[0])
        if name == 'bzero':
            mu.mem_write(a[0], bytes(a[1])); return ret(0)
        if name in ('cache_clean_inval', 'cache_clean', 'cache_inval', 'log'):
            return ret(0)
        if name == 'tk_dly_tsk':
            st['dly'] += 1
            if st['dly'] > 100000:
                st['log'].append('too many delays'); mu_.emu_stop()
            return ret(0)
        if name == 'file_path':
            mu.mem_write(a[0], struct.pack('<I', a[1])); return ret(0)
        if name == 'file_open':
            path = cstr(struct.unpack('<I', bytes(mu.mem_read(a[0], 4)))[0])
            st['open'] = path; st['files'][path] = b''
            mu.mem_write(a[0] + 8, struct.pack('<I', 5)); return ret(0x04390080)
        if name == 'file_write':
            st['files'][st['open']] += bytes(mu.mem_read(a[1], a[2]))
            mu.mem_write(a[3], struct.pack('<I', a[2])); return ret(0)
        if name == 'file_close':
            return ret(0)
        return ret(0)

    def on_guarded(mu_, addr, size_, ud):
        """Camera-like trap service for one guarded instruction (only in --no-fpu)."""
        mu_.reg_write(UC_ARM_REG_R12, 1)
        cpsr = mu_.reg_read(UC_ARM_REG_CPSR)
        mu_.reg_write(UC_ARM_REG_PC, (addr + 4) | (cpsr >> 5) & 1)

    def on_cpacr(mu_, addr, size_, ud):
        """RAZ/WI emulation of the CPACR cp10/cp11 fields (only in --no-fpu)."""
        # mcr: skip; mrc: r = stock word with cp10/cp11 forced 0 (fields unimplemented)
        cpsr = mu_.reg_read(UC_ARM_REG_CPSR)
        word = struct.unpack('<HH', bytes(image[addr - APP:addr - APP + 4]))
        word = word[0] << 16 | word[1]
        if (word >> 20) & 1:                                   # L=1: mrc
            rt = (word >> 12) & 15
            val = (cpacr_stock | 0x00F00000) & ~0x00F00000
            mu_.reg_write(UC_ARM_REG_R0 + rt, val & 0x0FFFFFFF)
        mu_.reg_write(UC_ARM_REG_PC, (addr + 4) | (cpsr >> 5) & 1)

    def on_unmapped(mu_, access, addr, size_, value, ud):
        st['log'].append(f'unmapped access {addr:#x} pc={mu_.reg_read(UC_ARM_REG_PC):#x}')
        return False

    def on_ring(mu_, addr, size_, ud):
        tr = st['ring']
        tr.append(addr)
        if len(tr) > 60:
            del tr[0]

    st['ring'] = []
    mu.hook_add(UC_HOOK_CODE, on_ring)                     # global: the probe is tiny, tracing is cheap
    for stub_at in list(stub) + [EXIT, GET_OTM]:
        mu.hook_add(UC_HOOK_CODE, on_code, begin=stub_at, end=stub_at)
    def on_intr(mu_, intno, ud):
        """Unicorn raises CPU exceptions to the bench; emulate the real vectoring: the probe's own
        VBAR is active at that moment, so the undefined-instruction entry must run exactly like on
        hardware: ARM state, SPSR = old CPSR, LR = instruction + 4 (QEMU's UDEF convention; the
        probe's 2-byte NOP makes the handler correct for the insn+2 convention as well)."""
        pc = R(UC_ARM_REG_PC)
        cpsr = R(UC_ARM_REG_CPSR)
        vbar = cp(mu, 12, 0, 0, 0)
        st['excp'] = st.get('excp', 0) + 1
        mu_.reg_write(UC_ARM_REG_SPSR, cpsr)
        mu_.reg_write(UC_ARM_REG_LR, (pc + 4) & 0xFFFFFFFE)
        mu_.reg_write(UC_ARM_REG_CPSR, 0x1D3)                      # undef mode, IRQ/FIQ masked, ARM state
        mu_.reg_write(UC_ARM_REG_PC, vbar + 4)

    mu.hook_add(UC_HOOK_INTR, on_intr)
    mu.hook_add(UC_HOOK_MEM_UNMAPPED, on_unmapped)
    if no_fpu:
        for s in cpacr_sites:
            mu.hook_add(UC_HOOK_CODE, on_cpacr, begin=s, end=s)

    R = lambda r: mu.reg_read(r)
    mu.reg_write(UC_ARM_REG_SP, STACK)
    mu.reg_write(UC_ARM_REG_LR, EXIT)
    mu.reg_write(UC_ARM_REG_R0, API)
    mu.reg_write(UC_ARM_REG_CPSR, 0x13 | 0x20)
    try:
        mu.emu_start(APP + (entry & ~1) | 1, 0xFFFFFFF0)
    except UcError as e:
        st['log'].append(f'UcError {e} pc={R(UC_ARM_REG_PC):#x}')

    text = st['files'].get('A:\\HWPROBE5.TXT', b'').decode('ascii', 'replace')
    open(args[2], 'w', newline='').write(text)
    kv = dict(l.split('=', 1) for l in text.splitlines() if '=' in l and ' ' not in l.split('=', 1)[0])
    # every guarded line: a zero value must carry the UNDEF flag and vice versa
    guard_lines = [l for l in text.splitlines() if ' UNDEF=' in l]
    flags_ok = all((int(l.split('=')[1].split()[0], 16) == 0) == (l.endswith(' UNDEF=1')) for l in guard_lines)
    cpacr_back = cp(mu, 1, 0, 0, 2)
    # the undefined-instruction entry of the probe's own vector table, run by hand
    handler = None
    if 'PROBE_VECTORS' in kv:
        vec = int(kv['PROBE_VECTORS'], 16)
        try:
            mu.reg_write(UC_ARM_REG_CPSR, 0x1B | 0xC0)                 # undefined mode, ARM state
            mu.reg_write(UC_ARM_REG_SPSR, 0x13 | 0x20 | 0xC0)          # came from Thumb, supervisor
            mu.reg_write(UC_ARM_REG_LR, APP + 0x102)
            mu.reg_write(UC_ARM_REG_R12, 0)
            mu.emu_start(vec + 4, 0xFFFFFFF0, count=4)
            handler = (R(UC_ARM_REG_PC), R(UC_ARM_REG_R12), R(UC_ARM_REG_CPSR) & 0x3F)
        except UcError as e:
            handler = str(e)
    checks = {
        'returned 0x600d': st['result'] == 0x600D,
        'no unicorn errors': not st['log'],
        'undef exceptions serviced through the probe vector table': st.get('excp', 0) > 0,
        'log complete': text.rstrip().endswith('== END'),
        'no unmapped access': 'unmapped access' not in text,
        'guarded lines present': len(guard_lines) >= 10,
        'guarded values and UNDEF flags consistent': flags_ok,
        'CPACR put back': cpacr_back == cpacr_stock,
        'VBAR put back': cp(mu, 12, 0, 0, 0) == vbar0,
        'verdict logged': 'FPU_PRESENT=' in text and 'VERDICT:' in text,
        'vector table 32-byte aligned': 'PROBE_VECTORS' in kv and int(kv['PROBE_VECTORS'], 16) % 32 == 0,
        'undef entry returns past the Thumb instruction with r12 = 1': handler == (APP + 0x104, 1, 0x33),
    }
    if no_fpu:
        checks['cp10/cp11 stay off'] = 'CP10CP11=RAZ/WI' in text
        checks['verdict FPU_PRESENT=0'] = kv.get('FPU_PRESENT') == '0'
        checks['no FPSID read (VMRS skipped)'] = 'FPSID=' not in text
    else:
        checks['cp10/cp11 hold'] = 'CP10CP11=HOLD' in text
        checks['verdict FPU_PRESENT=1'] = kv.get('FPU_PRESENT') == '1'
        checks['FPSID read through VMRS (QEMU cortex-a7 value)'] = kv.get('FPSID') == '%08X' % 0x41023075
        checks['MVFR0 read through VMRS (QEMU cortex-a7 value)'] = kv.get('MVFR0') == '%08X' % 0x10110222
        checks['MVFR1 read through VMRS (QEMU cortex-a7 value)'] = kv.get('MVFR1') == '%08X' % 0x11111111
    bad = [k for k, v in checks.items() if not v]
    for k, v in checks.items():
        print(('PASS ' if v else 'FAIL ') + k)
    print('scenario:', 'RAZ/WI cp10/cp11 (--no-fpu)' if no_fpu else 'FPU present (Unicorn cortex-a7)')
    print('CPACR stock/back:', '%08X' % cpacr_stock, '%08X' % cpacr_back)
    if bad:
        print('\n'.join(text.splitlines()[:60]))
        print('CALLS:', st.get('calls', [])[:40])
        print('RING:', ' '.join(hex(x) for x in st.get('ring', [])[-60:]))
    print(json.dumps(dict(result=hex(st['result']) if st['result'] is not None else None, log=st['log'], handler=handler)))
    sys.exit(1 if bad else 0)


main()
