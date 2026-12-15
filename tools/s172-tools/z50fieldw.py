"""Find stores to fields of a RAM object: base literal loaded into a register
(ldr rX,=lit, optionally followed by adds/subs rX,#k) then str/strb/strh [rX,#off].
usage: z50fieldw.py BASE OFF[,OFF...] [window]"""
import capstone, sys, struct, re
B = 0x10020000
d = open(r'Z:\proshivka\emulator\firmware\extracted\z50-eg-stock.bin', 'rb').read()
base = int(sys.argv[1], 16)
offs = {int(x, 16) for x in sys.argv[2].split(',')}
win = int(sys.argv[3], 16) if len(sys.argv) > 3 else 0x200
md = capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_THUMB); md.skipdata = True
regs = {}
end = 0x10560000 - B
for i in md.disasm(d[:end], B):
    m, s = i.mnemonic, i.op_str
    if m.startswith('ldr') and '[pc' in s:
        mm = re.match(r'(\w+), \[pc, #(0x[0-9a-f]+|\d+)\]', s)
        if mm:
            a = ((i.address + 4) & ~3) + int(mm.group(2), 0)
            if B <= a < B + len(d) - 4:
                v = struct.unpack_from('<I', d, a - B)[0]
                if base - win <= v <= base + win:
                    regs[mm.group(1)] = (v, i.address)
                    continue
    mm = re.match(r'(\w+), (\w+), #(0x[0-9a-f]+|\d+)$', s) if m in ('adds', 'subs', 'add.w', 'sub.w', 'add', 'sub') else None
    if mm and mm.group(2) in regs:
        v = regs[mm.group(2)][0] + (int(mm.group(3), 0) * (-1 if m.startswith('sub') else 1))
        regs[mm.group(1)] = (v, i.address); continue
    mm = re.match(r'(\w+), #(0x[0-9a-f]+|\d+)$', s) if m in ('adds', 'subs') else None
    if mm and mm.group(1) in regs:
        v = regs[mm.group(1)][0] + (int(mm.group(2), 0) * (-1 if m == 'subs' else 1))
        regs[mm.group(1)] = (v, i.address); continue
    if m.startswith('str'):
        mm = re.match(r'(\w+), \[(\w+)(?:, #(-?0x[0-9a-f]+|-?\d+))?\]', s)
        if mm and mm.group(2) in regs:
            v = regs[mm.group(2)][0] + (int(mm.group(3), 0) if mm.group(3) else 0)
            if v - base in offs:
                print(hex(i.address), m, s, f'-> +{v-base:#x}')
    if m in ('bl', 'blx', 'bx', 'pop', 'b', 'b.w') or m.startswith('pop'):
        if m not in ('b', 'b.w') or True:
            regs = {} if m in ('bx', 'pop', 'pop.w', 'b', 'b.w') else {k: v for k, v in regs.items() if k in ('r4','r5','r6','r7','r8','sb','sl','fp')}
    else:
        dst = s.split(',')[0] if s else ''
        if dst in regs and not m.startswith(('str', 'cmp', 'tst', 'cbz', 'cbnz', 'push')):
            regs.pop(dst, None)
