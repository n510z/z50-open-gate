# -*- coding: utf-8 -*-
"""Quality pass: per function, decode in ARM and Thumb, pick better mode by
pseudo-instruction ratio, count STRICT real VFP/NEON instructions.
Usage: python scan_fpu2.py <bin> <base_hex> <INDEX.csv>
"""
import csv, re, sys
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM, CS_MODE_THUMB

COND = r'(eq|ne|cs|hs|cc|lo|mi|pl|vs|vc|hi|ls|ge|lt|le|al)?'
VFP_OPS = ('vadd','vsub','vmul','vdiv','vabs','vneg','vsqrt','vcmp','vcmpe',
           'vmla','vmls','vnmla','vnmls','vnmul','vfma','vfms','vcvt','vjb','vpush','vpop')
VFP_RE = re.compile(r'^v(add|sub|mul|div|abs|neg|sqrt|cmp|cmpe|mla|mls|nmla|nmls|nmul|fma|fms|cvt|push|pop|ldr|str|ldm|stm|mov)%s\.(f32|f64|s32|u32|s16|u16)$' % COND)
VMRS_RE = re.compile(r'^v(mrs|msr)%s\b' % COND)
NEON_RE = re.compile(r'^v(ld[1-4]|st[1-4]|add|sub|mul|mla|mls|max|min|pmax|pmin|hadd|rhadd|hsub|qadd|qsub|qdmulh|qrdmulh|qshl|shl|shr|shrn|shll|rshrn|sra|sri|sli|ext|tbl|tbx|zip|uzp|trn|padd|dup|mov|mvn|and|orr|eor|bic|bsl|bit|cls|clz|cnt|swp|aba|abal|abd|abal|addl|addw|subl|addhn|subhn|movl|movn|recpe|rsqrte|recps|rsqrts|ceq|cgt|clt|cle|cge|cvt|tst)%s\.(i8|i16|i32|i64|f32|f16|s8|s16|s32|s64|u8|u16|u32|u64|p8|p16|p64|8|16|32|64)$')
IMPOSS = re.compile(r'(d31|q31|f16)')

SREG = re.compile(r'\bs(3[01]|[12]?\d)\b')
DREG = re.compile(r'\bd(3[01]|[12]?\d)\b')
QREG = re.compile(r'\bq(1[0-5]|\d)\b')

def regs_consistent(m, op):
    """VFP .f32 -> s regs; .f64 -> d regs; NEON types -> d/q regs."""
    if VMRS_RE.match(m):
        return True
    if NEON_RE.match(m):
        return bool(DREG.search(op) or QREG.search(op)) and not (SREG.search(op) and '.f' not in m)
    if VFP_RE.match(m):
        if m.endswith('.f32'):
            return bool(SREG.search(op)) and not DREG.search(op)
        if m.endswith('.f64'):
            return bool(DREG.search(op)) and not SREG.search(op)
        # integer vcvt etc: allow s/d
        return bool(SREG.search(op) or DREG.search(op))
    return True

def strict_hit(m, op):
    """Return label if this mnemonic/op_str is a plausible REAL VFP/NEON insn."""
    if VMRS_RE.match(m):
        return 'VMRS/VMSR'
    if NEON_RE.match(m):
        if re.search(r'q31|d31,', op):
            return None
        if not regs_consistent(m, op):
            return None
        return 'NEON'
    if VFP_RE.match(m):
        if '.f16' in m and not m.startswith('vcvt'):
            return None
        if not regs_consistent(m, op):
            return None
        return 'VFP'
    return None

def probe(md, code, base):
    real = 0
    pseudo = 0
    hits = []
    for insn in md.disasm(code, base):
        m = insn.mnemonic
        if m.startswith('.'):
            pseudo += 1
            continue
        real += 1
        lbl = strict_hit(m, insn.op_str)
        if lbl:
            hits.append((insn.address, lbl, m + ' ' + insn.op_str))
    return real, pseudo, hits

def main():
    path, base = sys.argv[1], int(sys.argv[2], 16)
    idx = sys.argv[3]
    data = open(path, 'rb').read()
    entries = []
    with open(idx, newline='', encoding='utf-8') as f:
        for row in csv.DictReader(f):
            try:
                a = int(row['addr'], 16)
                s = row['size']
                sz = int(s, 16) if s.startswith('0x') else int(s)
            except (ValueError, KeyError):
                continue
            if 0 < sz < (1 << 22):
                entries.append((a, sz, row['file']))
    mdA = Cs(CS_ARCH_ARM, CS_MODE_ARM); mdA.skipdata = True
    mdT = Cs(CS_ARCH_ARM, CS_MODE_THUMB); mdT.skipdata = True
    n_real_funcs = 0
    tot_hits = {'VFP': 0, 'NEON': 0, 'VMRS/VMSR': 0}
    mode_hist = {'ARM': 0, 'THUMB': 0, 'none': 0}
    out = []
    for a, sz, fname in entries:
        off = a - base
        if off < 0 or off + sz > len(data):
            continue
        code = data[off:off + sz]
        rA, pA, hA = probe(mdA, code, a)
        rT, pT, hT = probe(mdT, code, a & ~1)
        # mode score: fraction of real instructions
        sA = rA / (rA + pA) if (rA + pA) else 0
        sT = rT / (rT + pT) if (rT + pT) else 0
        if sA >= sT:
            mode, hits, q = 'ARM', hA, sA
        else:
            mode, hits, q = 'THUMB', hT, sT
        if not hits:
            mode_hist[mode if q > 0 else 'none'] += 1
            continue
        n_real_funcs += 1
        mode_hist[mode] += 1
        for addr, lbl, text in hits:
            tot_hits[lbl] += 1
            out.append('%08X\t%s\t%s\t%s' % (addr, lbl, text, fname))
    print('# functions with strict VFP/NEON hits: %d' % n_real_funcs)
    print('# mode histogram: %s' % mode_hist)
    for k in tot_hits:
        print('# total %s = %d' % (k, tot_hits[k]))
    for l in out:
        print(l)

if __name__ == '__main__':
    main()
