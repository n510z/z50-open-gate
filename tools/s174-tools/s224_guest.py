"""Width controls on a disposable S216 QEMU guest. Never open a USB device."""
import binascii
import struct
from hashlib import sha256

from s190_uhd import replace
from s216_jobs import GRID20_HASH

ROWS = {2176: "40f69002", 1984: "40f2d072"}
HASH = {
    2176: "73d3362e5022ff72f9fcee7dc0d639cc58c661a42568a597d7e1649b380e073a",
    1984: "3cd689dff9fd576478fa3695ca3af0fc4eba4ae0b4de9c01d22de9916312ada6",
}


def resize(data, page, info, height):
    if (sha256(data).hexdigest() != GRID20_HASH or height not in ROWS
            or info.get("profile") != "lab-shadow-4176" or not info.get("og_stop")
            or info.get("shadow30") or info["grid20"]["limit"] != 20):
        raise ValueError("expected disposable S216 4176x2784 25p guest")
    # Keep the full IMP rectangle, both references and preview capacity.
    # Shorten only the scaled output, descriptor and spacing of the 34 slots.
    pitch = 4320
    plane = pitch * (height + 20)
    delta = (plane + 255) & ~255
    slot = (delta + plane // 2 + 1023) & ~1023
    if not (128 + 4176 <= pitch and 34 * slot <= 0x25464000
            and 128 + (height - 1)*pitch + 4176 <= delta
            and delta + 128 + (height//2 - 1)*pitch + 4176 <= slot):
        raise ValueError("out of bounds")
    replace(data, 0x10127222, "4s", (bytes.fromhex("40f6f022"),), (bytes.fromhex(ROWS[height]),))
    replace(data, 0x10127690, "<I", (0x1154400,), (slot,))
    replace(data, 0x113694ec, "<4H", (pitch, 2800)*2, (pitch, height+16)*2)
    for offset, fmt in ((0x400, "<HH"), (0x404, "<HH"), (0xbe0, "<II")):
        if struct.unpack_from(fmt, page, offset) != (4176, 2784):
            raise ValueError("unexpected PRM")
        struct.pack_into(fmt, page, offset, 4176, height)
    data[-2:] = binascii.crc_hqx(data[:-2], 0).to_bytes(2, "big")
    digest = sha256(data).hexdigest()
    if digest != HASH.get(height):
        raise ValueError(f"unexpected S224 guest hash {height} {digest}")
    info.update(width_control=height, prm_sha256=sha256(page).hexdigest())
    info["output_experiment"].update(slot=slot, chroma_delta=delta)
    info["full_uv_reserve"]["margin"] = info["full_uv_reserve"]["slot"]-4176*height*2
