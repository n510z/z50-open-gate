# -*- coding: utf-8 -*-
"""Static scan of Nikon firmware for VFP/NEON and cp15 usage.
Usage:
  python scan_fpu.py func <bin> <base_hex> <INDEX.csv>      # scan functions from INDEX (ARM mode)
  python scan_fpu.py linear <bin> <base_hex> <end_hex> <mode>  # linear scan range, mode arm|thumb
Uses capstone SKIPDATA so one pass covers the whole buffer; garbage data decodes as .byte/.word
pseudo-instructions and is never classified as VFP/NEON/cp15.
"""
import csv, re, sys
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM, CS_MODE_THUMB

CP15_INTEREST = {
    (15, 0, 'c1', 'c0', 0): 'SCTLR',
    (15, 0, 'c1', 'c0', 1): 'ACTLR',
    (15, 0, 'c1', 'c0', 2): 'CPACR',
    (15, 0, 'c1', 'c1', 0): 'SCR',
    (15, 0, 'c1', 'c1', 2): 'NSACR',
    (15, 0, 'c0', 'c2', 5): 'ID_ISAR5',
    (15, 0, 'c0', 'c2', 6): 'ID_MMFR4',
    (15, 0, 'c0', 'c2', 7): 'ID_ISAR6-or-MMFR5',
    (15, 0, 'c0', 'c3', 0): 'MVFR0_cp15alias',
    (15, 0, 'c0', 'c3', 1): 'MVFR1_cp15alias',
    (15, 0, 'c0', 'c3', 2): 'MVFR2_cp15alias',
    (15, 4, 'c1', 'c1', 2): 'HCPTR',
    (15, 1, 'c0', 'c0', 7): 'AIDR',
    (15, 0, 'c0', 'c0', 6): 'REVIDR',
    (15, 0, 'c0', 'c0', 0): 'MIDR',
    (15, 0, 'c0', 'c0', 1): 'CTR',
    (15, 0, 'c0', 'c0', 5): 'MPIDR',
    (15, 4, 'c15', 'c0', 0): 'CBAR',
}
# VFP-system-register encodings: mrc p10,7,Rt,CRm,c0,0 with CRm as key
CP10_INTEREST = {
    'c0': 'FPSID-family',
    'c1': 'FPSCR',
    'c6': 'MVFR1_vfp',
    'c7': 'MVFR0-family',
    'c8': 'FPEXC',
}

def classify(insn):
    m = insn.mnemonic
    ops = insn.op_str
    if m.startswith('v'):
        return ('vfp', None)
    if m in ('smc', 'hvc'):
        return ('smc', m + ' ' + ops)
    mm = re.match(r'(mcr2?|mrc2?|mcrr2?|mrrc2?)\s+p(\d+)\b', m + ' ' + ops)
    if mm:
        coproc = int(mm.group(2))
        if m.startswith('mcr') or m.startswith('mrc'):
            parts = ops.split(',')
            if len(parts) >= 6:
                try:
                    opc1 = int(parts[1].strip().lstrip('#'), 0)
                    crn = parts[3].strip().lower()
                    crm = parts[4].strip().lower()
                    opc2 = int(parts[5].strip().lstrip('#'), 0)
                    return ('cpacc', (coproc, (coproc, opc1, crn, crm, opc2)))
                except ValueError:
                    pass
        return ('cpacc', (coproc, None))
    if m.startswith(('ldc', 'stc', 'cdp')) and not m.startswith('ldrd') and not m.startswith('strd'):
        mm2 = re.search(r'\bp(\d+)\b', ops)
        if mm2:
            return ('cpacc', (int(mm2.group(1)), None))
    return (None, None)

def scan(md, code, base, emit, stats):
    n_dec = 0
    for insn in md.disasm(code, base):
        n_dec += 1
        kind, key = classify(insn)
        if kind == 'vfp':
            stats['vfp'] = stats.get('vfp', 0) + 1
            emit(insn, 'VFP/NEON', insn.mnemonic + ' ' + insn.op_str)
        elif kind == 'smc':
            stats['smc'] = stats.get('smc', 0) + 1
            emit(insn, 'SMC/HVC', insn.mnemonic + ' ' + insn.op_str)
        elif kind == 'cpacc':
            coproc, regkey = key
            if coproc == 15 and regkey and regkey in CP15_INTEREST:
                k = 'cp15_' + CP15_INTEREST[regkey]
                stats[k] = stats.get(k, 0) + 1
                emit(insn, CP15_INTEREST[regkey], insn.mnemonic + ' ' + insn.op_str)
            elif coproc in (10, 11):
                stats['cp10_11_total'] = stats.get('cp10_11_total', 0) + 1
                label = 'CP10/11-other'
                mp = re.search(r'\bc(\d+)\b, \bc(\d+)\b', insn.op_str)
                o1 = re.search(r'p1[01], (\d+)', insn.op_str)
                if mp and o1:
                    crm = 'c' + mp.group(2)
                    if coproc == 10 and int(o1.group(1)) == 7 and crm in CP10_INTEREST:
                        label = CP10_INTEREST[crm]
                k = 'cp10_11_' + label
                stats[k] = stats.get(k, 0) + 1
                emit(insn, label, insn.mnemonic + ' ' + insn.op_str)
            elif coproc not in (14, 15):
                stats['other_coproc'] = stats.get('other_coproc', 0) + 1
        elif kind is None and (insn.mnemonic in ('.byte', '.word', '.inst', '.short', '.hword')):
            stats['data'] = stats.get('data', 0) + 1
    return n_dec

def main():
    mode_name = sys.argv[1]
    path = sys.argv[2]
    base = int(sys.argv[3], 16)
    with open(path, 'rb') as f:
        data = f.read()

    lines_out = []
    def emit(insn, label, text):
        lines_out.append('%08X\t%s\t%s' % (insn.address, label, text))

    stats = {}
    if mode_name == 'func':
        idx_path = sys.argv[4]
        entries = []
        with open(idx_path, newline='', encoding='utf-8') as f:
            for row in csv.DictReader(f):
                try:
                    a = int(row['addr'], 16)
                    s = row['size']
                    sz = int(s, 16) if s.startswith('0x') else int(s)
                except (ValueError, KeyError):
                    continue
                if 0 < sz < (1 << 22):
                    entries.append((a, sz, row['file']))
        entries.sort()
        print('# functions: %d' % len(entries))
        md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
        md.skipdata = True
        covered = 0
        for a, sz, fname in entries:
            off = a - base
            if off < 0 or off + sz > len(data):
                continue
            code = data[off:off + sz]
            covered += sz
            before = len(lines_out)
            scan(md, code, a, emit, stats)
            for i in range(before, len(lines_out)):
                lines_out[i] += '\t' + fname
        print('# bytes covered by functions: %d' % covered)
    else:
        end = int(sys.argv[4], 16)
        md = Cs(CS_ARCH_ARM, CS_MODE_ARM if sys.argv[5] == 'arm' else CS_MODE_THUMB)
        md.skipdata = True
        code = data[:end - base]
        print('# linear %s scan %08X-%08X, %d bytes' % (sys.argv[5], base, end, len(code)))
        n = scan(md, code, base, emit, stats)
        print('# decoded_instructions=%d' % n)
    for k in sorted(stats):
        print('# stat %s = %d' % (k, stats[k]))
    for l in lines_out:
        print(l)

if __name__ == '__main__':
    main()
