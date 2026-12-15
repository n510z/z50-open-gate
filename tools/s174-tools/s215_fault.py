"""WI LVIIP descriptor at 1012ee80 in QEMU only."""


def observe(words, regs):
    def read(a, n=1):
        if not 0x80000000 <= a <= 0xE0000000 - 4 * n or a % 4:
            return []
        return words(a, n)

    ctx, head, data = (int(regs[k], 16) for k in ("r4", "r12", "r0"))
    ref = read(ctx + 0x924)
    slot = read(ref[0]) if ref else []
    info = read(head, 5)
    return {
        "context": ctx,
        "reference": ref,
        "slot": slot,
        "head": head,
        "info": info,
        "data": data,
        "payload": read(data, 4),
        "coherent": slot == [head] and len(info) > 1 and info[1] == data,
        "range": [int(regs[k], 16) for k in ("r1", "r2")],
    }
