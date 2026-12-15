# -*- coding: utf-8 -*-
"""WO-A1 = exact WO + early label for the 'Apps: SNAKE.NKA' row (text slot 0x3f).

Why: the page draws its rows BEFORE its init runs (hardware, S12 2026-10-30: 'labels blank on the first
page open after boot'); S13 fixed that by filling the slots early from the record-reader hook. S138 writes
the Apps label only in the page init, so the row is blank until its first redraw. This build routes the
existing early hook (S136 ensure stub at 0x11e16d78 -> labels for slots 0x3d/0x3e) to a three-slot copy
that also fills 0x3f while it is empty. Same mechanism S135 used on the camera for six slots 0x3a..0x3f.

Body edit: exactly one BL (4 bytes) at 0x11e16d7c. Appended: the labels routine (no data: the three
strings already exist in the image). Module CRC-16 recomputed. Nothing else changes.

Usage: python -I -B -X utf8 build_apps_early_label.py <EG1630WO.BIN> <out dir>
"""
import hashlib
import json
import struct
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')
TOOLS = Path(r'Z:\proshivka\emulator\tools')
sys.path[:0] = [str(TOOLS), r'Z:\proshivka\emulator\upstream\wonder-lantern-z30\src']
from video_profiles_lab import assemble, constant as C  # noqa: E402  (project modules, read-only import)
from z30_extensions.patch import Edit, apply_patch  # noqa: E402

BASE = 0x10020000
WO_SHA = '39cbfe04bd0a0e62532451f4b7f46474e18b74784a306b267575ce4f44d511ac'
TEXT_SLOT_TABLE, SET_TEXT = 0xc201d9c8, 0x10413658
ENSURE, OLD_BL, OLD_BL_TARGET = 0x11e16d78, 0x11e16d7c, 0x11e16d14
LABELS = ((0x3d, '3216x2160 30p OG', 0x11e16cec), (0x3e, '3216x2160 25p OG', 0x11e16d00),
          (0x3f, 'Apps: SNAKE.NKA', 0x11e17d40))


def labels3(at):
    """labels(r0 = force): fill slots 0x3d/0x3e/0x3f; without force only while a slot is empty (S136 form)."""
    body = ''
    for i, (slot, _, text) in enumerate(LABELS):
        body += (f"{C('r5', TEXT_SLOT_TABLE + slot * 12 + 4)}ldr r5,[r5];cmp r5,#0;beq s{i};"
                 f"cmp r4,#0;bne f{i};ldrb r1,[r5];cmp r1,#0;bne s{i};"
                 f"f{i}:{C('r0', text)}movs r1,#{slot};movs r2,#0;{C('r12', SET_TEXT | 1)}blx r12;s{i}:")
    return assemble(f'push {{r4,r5,r6,lr}};mov r4,r0;{body}pop {{r4,r5,r6,pc}};', at)


def bl(from_, to):
    """Encode BL from_->to and check it with the project assembler."""
    code = assemble(f'bl {to:#x}', from_)
    if len(code) != 4:
        raise ValueError('BL must be 4 bytes')
    return code


def build(source_path, out_dir):
    source = Path(source_path).read_bytes()
    if hashlib.sha256(source).hexdigest() != WO_SHA:
        raise ValueError('Requires exact WO (EG1630WO.BIN, sha256 39cbfe04…)')
    off = lambda a: a - BASE  # noqa: E731
    expected_head = bytes.fromhex('1fb50020')
    if source[off(ENSURE):off(ENSURE) + 4] != expected_head:
        raise ValueError('S136 ensure stub head changed')
    if source[off(OLD_BL):off(OLD_BL) + 4] != bl(OLD_BL, OLD_BL_TARGET):
        raise ValueError('S136 labels BL changed')
    for slot, text, at in LABELS:
        if source[off(at):off(at) + len(text) + 1] != text.encode('ascii') + b'\0':
            raise ValueError(f'label string for slot {slot:#x} moved')
    end = BASE + len(source) - 2
    at = (end + 3) & ~3
    code = labels3(at)
    edit = Edit(off(OLD_BL), source[off(OLD_BL):off(OLD_BL) + 4], bl(OLD_BL, at), 'early labels: three slots')
    image, report = apply_patch(source, [edit], bytes(at - end) + code, expected_sha256=WO_SHA, base=BASE,
                                capacity=len(source) - 2 + (at - end) + len(code))
    body = image[:-2]
    changed = {i for i in range(len(source) - 2) if source[i] != body[i]}
    if changed != set(range(off(OLD_BL), off(OLD_BL) + 4)):
        raise ValueError('Unexpected body change')
    if image[:off(OLD_BL)] != source[:off(OLD_BL)] or image[off(OLD_BL) + 4:len(source) - 2] != source[off(OLD_BL) + 4:len(source) - 2]:
        raise ValueError('Body differs outside the edit')
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    target = out / 'EG1630WO-A1.BIN'
    if target.exists():
        raise SystemExit('Refusing overwrite: %s' % target)
    with target.open('xb') as f:
        f.write(image)
    info = dict(step='WO-A1', base='exact WO EG1630WO.BIN', source_sha256=WO_SHA,
                sha256=hashlib.sha256(image).hexdigest(), bytes=len(image), appended=len(image) - len(source),
                labels3=hex(at), labels3_bytes=len(code), edit=dict(address=hex(OLD_BL), bytes=4,
                old_target=hex(OLD_BL_TARGET), new_target=hex(at)),
                camera_verified=False, qemu_verified=False,
                purpose='early label for text slot 0x3f (Apps row): the page draws before its init runs')
    with (out / 'EG1630WO-A1.json').open('x', encoding='utf-8') as f:
        json.dump(dict(info, patch=report), f, ensure_ascii=False, indent=2)
    print(json.dumps(info, ensure_ascii=False, indent=1))
    return image, info


if __name__ == '__main__':
    build(sys.argv[1], sys.argv[2])
