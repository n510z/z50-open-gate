"""WI QEMU-only read probes for the LVIIP grid owner. No guest writes."""

SUBMIT = 0x100B0116
RELEASE = 0x100B0100
USE = 0x1012EE80
FINISH = 0x1020CC66
OFFSET = 0x3D04
IIP_DIAGNOSTIC = 0xC295C574 - 0x68


def diagnostic(memory):
    """WI 100D33EC..100D3614 prints these fields. It may only be a dump scratch area."""
    from struct import unpack

    names = (
        "YCbCrFormat",
        "DataFormat",
        "LineBytesY",
        "LineBytesC",
        "GlobalSizeH",
        "GlobalSizeV",
        "SizeH",
        "SizeV",
        "OffsetH",
        "OffsetV",
        "AddressY",
        "AddressC",
    )
    return dict(
        zip(names, unpack("<BB8H2xII", memory(IIP_DIAGNOSTIC, 28)), strict=True)
    )


def snapshot(words, pc, regs):
    def read(ptr, n=1):
        if ptr % 4 or not 0x80000000 <= ptr <= 0xE0000000 - 4 * n:
            return []
        return words(ptr, n)

    if pc == RELEASE:
        addr = int(regs["r0"], 16)
        header = read(addr, 4)
        return {
            "stage": "release",
            "slot": [addr],
            "header": header,
            "pool": int(regs["r1"], 16),
            "fifo": read(0xC23341F4, 3),
            "buffer": read(header[1], 6) if header else [],
        }
    if pc == SUBMIT:
        job = int(regs["r6"], 16)
    elif pc == FINISH:
        job = (read(int(regs["r1"], 16)) or [0])[0]
    elif pc == USE:
        ref = read(int(regs["r4"], 16) + 0x924)
        job = ref[0] - OFFSET if ref else 0
    else:
        raise ValueError("bad observation point")
    r = {"job": job, "stage": {SUBMIT: "submit", USE: "use", FINISH: "finish"}[pc]}
    if pc == SUBMIT:
        r["fifo"] = read(0xC23341F4, 3)
        r["entry"] = int(regs["r1"], 16)
    info = read(job, 4)
    if not info:
        return r
    r.update(
        tag=info[0],
        owner=info[3],
        flags=read(job + 0x6C),
        slot=read(job + OFFSET),
        shape=read(job + OFFSET + 0x144, 2),
    )
    if r["slot"]:
        header = read(r["slot"][0], 4)
        r["header"] = header
        if header:
            buf = read(header[1], 6)
            r["buffer"] = buf
            if buf:
                r["grid"] = read(buf[0], 10)
    return r


# Verified after all disposable WI/S214 changes, before writing uhd25.lab.
GRID20_HASH = "574cb8397513aa96eb25746b3f4375b6edd4b4236c9cae1ebc4ca80420f5d3d6"


UHD_GRID_HASH = {
    10: "0d3e5cb82be4e89effcb647ace79d835d0315acda15a9dac3fdf2a9d7dd1462b",
    16: "af4793aaad2c40ee1a23373d3d3ec3525e9d445bd159579e16946b8fd65ccb8c",
    20: "1d890ec666e247002cd377916b31f9a2d1368c9655c826d3b19a69624badc4fb",
}


def extend_fifo(data, *, uhd_limit=None):
    from binascii import crc_hqx
    from hashlib import sha256
    from struct import unpack_from

    from s214_stop import HASH

    if uhd_limit is not None and uhd_limit not in (16, 20):
        raise ValueError("Unsupported UHD grid limit")
    limit = 20 if uhd_limit is None else uhd_limit
    source, expected = ((HASH[False], GRID20_HASH) if uhd_limit is None else
                        (UHD_GRID_HASH[10], UHD_GRID_HASH[limit]))
    if sha256(data).hexdigest() != source:
        raise ValueError("Wrong disposable grid guest")
    base = 0x10020000
    offset = 0x100B00EC - base
    desc = unpack_from("<6I", data, 0x1136A58C - base)
    if data[offset : offset + 2] != bytes.fromhex("0a27") or desc != (
        0x124,
        0xC00000,
        0x80000,
        24,
        0xD3CCB400,
        0x701,
    ):
        raise ValueError("wrong geometry or FIFO")
    data[offset] = limit
    data[-2:] = crc_hqx(data[:-2], 0).to_bytes(2, "big")
    if sha256(data).hexdigest() != expected:
        raise ValueError("unexpected grid hash")
    return {"limit": limit, "original": 10, "descriptor": desc}
