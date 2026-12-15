# -*- coding: utf-8 -*-
"""Linear strict scan with clustering: report only clusters of >=N real VFP/NEON
instructions within a window, single accidental matches are counted but suppressed.
Usage: python scan_fpu3.py <bin> <base_hex> <mode> <min_cluster>
"""
import re, sys
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM, CS_MODE_THUMB
sys.path.insert(0, r'C:/tmp/z50-r3/work/f-fpu-neon')
from scan_fpu2 import strict_hit

def main():
    path, base = sys.argv[1], int(sys.argv[2], 16)
    mode = sys.argv[3]
    min_cluster = int(sys.argv[4])
    data = open(path, 'rb').read()
    md = Cs(CS_ARCH_ARM, CS_MODE_ARM if mode == 'arm' else CS_MODE_THUMB)
    md.skipdata = True
    hits = []
    real = 0
    pseudo = 0
    for insn in md.disasm(data, base):
        m = insn.mnemonic
        if m.startswith('.'):
            pseudo += 1
            continue
        real += 1
        lbl = strict_hit(m, insn.op_str)
        if lbl:
            hits.append((insn.address, lbl, m + ' ' + insn.op_str))
    # cluster: group hits within 512 bytes of each other
    clusters = []
    cur = []
    for h in hits:
        if cur and h[0] - cur[-1][0] > 512:
            clusters.append(cur)
            cur = []
        cur.append(h)
    if cur:
        clusters.append(cur)
    big = [c for c in clusters if len(c) >= min_cluster]
    print('# mode=%s bytes=%d real=%d pseudo=%d hits=%d clusters=%d big(>=%d)=%d' % (
        mode, len(data), real, pseudo, len(hits), len(clusters), min_cluster, len(big)))
    for c in big[:20]:
        print('# cluster at %08X size=%d' % (c[0][0], len(c)))
        for a, lbl, text in c[:12]:
            print('%08X\t%s\t%s' % (a, lbl, text))

if __name__ == '__main__':
    main()
