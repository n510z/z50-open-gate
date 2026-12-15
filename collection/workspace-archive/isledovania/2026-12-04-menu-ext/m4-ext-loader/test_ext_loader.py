# SPDX-License-Identifier: GPL-3.0-or-later
"""Unicorn bench of the ext-loader prototype (ext_scan / ext_spawn / ext_send / mailbox).

Modeled on emulator/test_open_gate_s138.py: the loader blob and the stub applications are
real ARM code (cross gcc, build_ext.py); every firmware service they touch is replaced by a
recording fixture, including the directory listing 0x102e38ba, which is driven as a state
machine that calls the loader's callback back (the callback runs in the file service task
on the camera; here it re-enters through a magic return address). No stock firmware image
is mapped: these tests cover our code only, not the kernel/FAT/heap (native path: QEMU, not
assigned to this agent). Everything here is [U] evidence at best; nothing is camera-proven.
"""
import binascii
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, 'Z:/proshivka/emulator/tools')
sys.path.insert(0, str(HERE))
import build_nka as nka  # noqa: E402
import build_ext as be  # noqa: E402
import z50_native  # noqa: E402
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_PROT_READ, UC_PROT_EXEC, UC_HOOK_CODE  # noqa: E402
from unicorn.arm_const import *  # noqa: E402
from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB  # noqa: E402

HEAP, SCRATCH, MAGIC = 0xc3000000, 0xc4000000, 0x00080000
STATE_ADDR = be.EXT_STATE
FILE_OK, FILE_ERR, LIST_END = 0x04390080, 0x0439008c, 0x04390084
NONE = 0xffffffff
APPS = 'A:\\APPS\\'

SERVICES = {
    0x10173018: 'bzero', 0x10172348: 'malloc', 0x1017235a: 'free', 0x10172fb4: 'memcpy',
    0x101db080: 'cache', 0x101db010: 'clean',
    0x10035fdc: 'cre', 0x10036444: 'sta', 0x10036048: 'del', 0x10036094: 'dly', 0x1005223c: 'exd',
    0x102e3642: 'path', 0x102e3646: 'open', 0x102e37b8: 'read', 0x102e36d2: 'close',
    0x102924fa: 'write', 0x102e38ba: 'list',
}


def dir_entry(name, attrs=0x20, size=0x1000):
    """One 0x220-byte directory entry: +0 name, +0x20e attributes, +0x218 size (z50.h)."""
    b = bytearray(0x220)
    b[:len(name)] = name.encode('ascii')
    b[0x20e] = attrs
    struct.pack_into('<I', b, 0x218, size)
    return bytes(b)


def fake_app(disp='X', flags=0, defarg='', hdr_size=128, magic=nka.MAGIC, ext_magic=be.EXT_MAGIC, image=b'\0\0\0\0'):
    """A syntactically valid NKA file assembled byte by byte (scan checks the header only)."""
    hdr = bytearray(struct.pack(nka.HEADER, magic, hdr_size, 1, len(image), 0, 1, 0, 0, 0x4000, 0x26, 0,
                                b'FAKE'))
    ext = struct.pack('<IHHII28s32s', ext_magic, hdr_size - 52, 1, flags, 1,
                      disp.encode().ljust(28, b'\0'), defarg.encode().ljust(32, b'\0'))
    if hdr_size == 128:
        return bytes(hdr) + ext + image
    if hdr_size == 96:
        return bytes(hdr) + ext[:44] + image
    return bytes(hdr[:hdr_size]) + image if hdr_size >= 52 else bytes(hdr)


class Machine(z50_native.Context):
    """z50_native.Context without the stock image: only our blob is executable here."""

    def __init__(self, code, base):
        u = self.u = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
        u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A15)
        size = (len(code) + 4095) & ~4095
        u.mem_map(base, size)
        u.mem_write(base, bytes(code))
        u.mem_protect(base, size, UC_PROT_READ | UC_PROT_EXEC)
        u.mem_map(HEAP, 0x100000)
        u.mem_map(STATE_ADDR & ~0xfff, 0x2000)
        u.mem_map(SCRATCH, 0x1000)
        u.mem_map(MAGIC, 0x1000)
        u.mem_map(z50_native.STACK, 0x100000)
        u.mem_map(0x10030000, 0x2c0000)     # firmware pages must be fetchable for the hooks to fire


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.code, cls.symbols = be.build_loader_ext()
        cls.sym = {k: v & ~1 for k, v in cls.symbols.items()}
        cls.hello_legacy, _ = nka.build_app('hello')          # classic 52-byte header, task name HELLO
        cls.hello, _ = be.build_app_ext(be.APPS_EXT['helloext'])
        cls.aa, _ = be.build_app_ext(be.APPS_EXT['appa'])
        cls.bb, _ = be.build_app_ext(be.APPS_EXT['appb'])

    def loader(self, files=None, folders=None, cre=5, sta=0, on_dly=None):
        c = Machine(self.code, be.LOADER_BASE)
        u = c.u
        log, st = [], dict(top=HEAP, live={}, files=dict(files or {}), folders=dict(folders or {}),
                           position={}, written={}, list_log=[], dly=0, list_state=None)

        def cstr(addr, cap=120):
            return bytes(u.mem_read(addr, cap)).split(b'\0')[0].decode('latin1')

        def code(u, address, size, _):
            if address == MAGIC:                              # return from the directory callback
                i, entries, cb, lr = st['list_state']
                st['list_state'][0] = i + 1
                if i + 1 < len(entries):
                    u.mem_write(SCRATCH, entries[i + 1])
                    u.reg_write(UC_ARM_REG_R0, SCRATCH)
                    u.reg_write(UC_ARM_REG_LR, MAGIC | 1)     # every call needs its own return address
                    u.reg_write(UC_ARM_REG_PC, cb)
                else:
                    u.reg_write(UC_ARM_REG_R0, LIST_END)
                    u.reg_write(UC_ARM_REG_PC, lr)
                return
            name = SERVICES.get(address)
            if not name:
                return
            r = [u.reg_read(UC_ARM_REG_R0 + i) for i in range(4)]
            result = 0
            if name == 'bzero':
                u.mem_write(r[0], bytes(r[1]))
            elif name == 'malloc':
                result = st['top']
                st['top'] += (r[0] + 0x1f) & ~0x1f
                u.mem_write(result, b'\xa5' * r[0])           # heap memory is not zero
                st['live'][result] = r[0]
                log.append(('malloc', r[0]))
            elif name == 'free':
                log.append(('free', st['live'].pop(r[0])))    # KeyError on double free
            elif name == 'memcpy':
                u.mem_write(r[0], bytes(u.mem_read(r[1], r[2])))
            elif name in ('cache', 'clean'):
                log.append(('cache', r[0], r[1]))
            elif name == 'cre':
                log.append(('cre', bytes(u.mem_read(r[0], 0x38))))
                result = cre
            elif name == 'sta':
                log.append(('sta', r[0], r[1]))
                result = sta
            elif name in ('del', 'dly', 'exd'):
                log.append((name, r[0]))
                if name == 'dly':
                    st['dly'] += 1
                    if on_dly:
                        on_dly(c, st, st['dly'])
            elif name == 'path':
                u.mem_write(r[0], struct.pack('<I', r[1]))
            elif name == 'open':
                path = cstr(struct.unpack('<I', bytes(u.mem_read(r[0], 4)))[0])
                log.append(('open', path, r[1]))
                if r[1] == 0 and path not in st['files']:
                    result = FILE_ERR
                else:
                    st['position'][r[0]] = [path, 0]
                    u.mem_write(r[0] + 8, struct.pack('<I', r[0]))
                    result = FILE_OK
            elif name == 'read':
                path, at = st['position'][r[0]]
                data = st['files'][path][at:at + r[2]]
                u.mem_write(r[1], bytes(data))
                u.mem_write(r[3], struct.pack('<I', len(data)))
                st['position'][r[0]][1] = at + len(data)
                result = FILE_OK
            elif name == 'write':
                path, _ = st['position'][r[0]]
                st['written'][path] = st['written'].get(path, b'') + bytes(u.mem_read(r[1], r[2]))
                u.mem_write(r[3], struct.pack('<I', r[2]))
                result = FILE_OK
            elif name == 'close':
                st['position'].pop(r[0], None)
                result = FILE_OK
            elif name == 'list':
                entries = st['folders'].get(cstr(r[0]), [])
                log.append(('list', cstr(r[0]), r[1], len(entries)))
                if entries:
                    st['list_state'] = [0, entries, r[2], u.reg_read(UC_ARM_REG_LR)]
                    u.mem_write(SCRATCH, entries[0])
                    u.reg_write(UC_ARM_REG_R0, SCRATCH)
                    u.reg_write(UC_ARM_REG_LR, MAGIC | 1)
                    u.reg_write(UC_ARM_REG_PC, r[2])
                    return
                result = LIST_END                            # missing folder behaves as empty [Q S142]
            u.reg_write(UC_ARM_REG_R0, result)
            u.reg_write(UC_ARM_REG_PC, u.reg_read(UC_ARM_REG_LR))
        u.hook_add(UC_HOOK_CODE, code)
        return c, log, st

    # ---- helpers -----

    STR = HEAP + 0xf0000

    def signed(self, value):
        return value - (1 << 32) if value >> 31 else value

    def scan(self, c, folder):
        c.write(self.STR, folder.encode('latin1') + b'\0')
        return self.signed(c.call(self.sym['ext_scan'], (self.STR,), limit=2000000))

    def spawn(self, c, index, args):
        if args is None:
            return self.signed(c.call(self.sym['ext_spawn'], (index, 0), limit=2000000))
        c.write(self.STR + 0x100, args.encode('latin1') + b'\0')
        return self.signed(c.call(self.sym['ext_spawn'], (index, self.STR + 0x100), limit=2000000))

    def send(self, c, index, args):
        if args is None:
            return self.signed(c.call(self.sym['ext_send'], (index, 0), limit=2000000))
        c.write(self.STR + 0x200, args.encode('latin1') + b'\0')
        return self.signed(c.call(self.sym['ext_send'], (index, self.STR + 0x200), limit=2000000))

    def run_idx(self, c, index):
        return self.signed(c.call(self.sym['ext_run'], (0, index), limit=2000000))

    def word(self, c, i):
        return c.read_word(STATE_ADDR + 4 * i)

    def mailbox(self, c):
        at = self.word(c, be.EXT_W_MAILBOX)
        return bytes(c.u.mem_read(at, 64)).split(b'\0')[0].decode('latin1') if at else ''

    def live_sizes(self, st):
        return sorted(st['live'].values())

    def assert_clean(self, c, st, keep=(64, 32 * struct.calcsize('<16sI28sII32s'))):
        """No heap blocks left beyond the persistent state, no files left open."""
        self.assertEqual(sorted(st['position'].keys()), [], 'file left open')
        self.assertEqual(self.live_sizes(st), sorted(keep))


class Scan(Base):
    FOLDERS = {APPS: [dir_entry('BB.NKA', size=2), dir_entry('AA.NKA'), dir_entry('NOTES.TXT'),
                      dir_entry('SUBDIR', attrs=0x10)]}

    def setUp(self):
        self.c, self.log, self.st = self.loader(files={'A:\\APPS\\AA.NKA': self.aa, 'A:\\APPS\\BB.NKA': self.bb},
                                                folders=self.FOLDERS)

    def test_scan_sorts_and_reads_metadata(self):
        result = self.scan(self.c, 'A:\\APPS')
        self.assertEqual(result, 2)
        self.assertEqual([('list', APPS, 0x27, 4)], [x for x in self.log if x[0] == 'list'])  # normalized path
        self.assertEqual(self.word(self.c, be.EXT_W_COUNT), 2)
        self.assertEqual(self.word(self.c, be.EXT_W_SKIP), 0)
        p = self.word(self.c, be.EXT_W_LIST)
        for i, (name, size, disp, flags) in enumerate((('AA.NKA', 0x1000, 'A demo stub', 0),
                                                       ('BB.NKA', 2, 'B lut engine', 0x21))):
            r = struct.unpack_from('<16sI28sII32s', bytes(self.c.u.mem_read(p + 88 * i, 88)))
            self.assertEqual(r[0].rstrip(b'\0'), name.encode())
            self.assertEqual(r[1], size)
            self.assertEqual(r[2].rstrip(b'\0').decode(), disp)
            self.assertEqual(r[3], flags)
            self.assertEqual(r[4], 1)                                     # app version
            self.assertEqual(r[5].rstrip(b'\0').decode(), {'AA.NKA': 'ONE', 'BB.NKA': 'TWO'}[name])
        self.assertEqual(self.c.call(self.sym['ext_count'], ()), 2)
        for i, want in ((0, 'A demo stub'), (1, 'B lut engine')):
            ptr = self.c.call(self.sym['ext_name'], (i,))
            self.assertEqual(bytes(self.c.u.mem_read(ptr, 28)).split(b'\0')[0].decode(), want)
        self.assertEqual(self.c.call(self.sym['ext_flags'], (1,)), 0x21)  # resident | video
        self.assert_clean(self.c, self.st)

    def test_rescan_frees_the_old_list(self):
        self.scan(self.c, 'A:\\APPS')
        self.scan(self.c, 'A:\\APPS')
        self.assertEqual(self.word(self.c, be.EXT_W_COUNT), 2)
        self.assertEqual(len(self.st['live']), 2)                          # folder + fresh list only
        self.assert_clean(self.c, self.st)


class ScanBad(Base):
    def test_bad_files_never_get_in(self):
        bm = bytearray(fake_app())
        bm[0] ^= 1                                                          # magic corrupted
        hb = bytearray(fake_app(disp='HB'))
        struct.pack_into('<I', hb, 52, 0x58545845)                          # ext magic 'XXT1'
        files = {'A:\\APPS\\AA.NKA': self.aa,
                 'A:\\APPS\\SH.NKA': b'1234567890',
                 'A:\\APPS\\BM.NKA': bytes(bm),
                 'A:\\APPS\\HB.NKA': bytes(hb)}
        folders = {APPS: [dir_entry('AA.NKA'), dir_entry('SH.NKA'), dir_entry('BM.NKA'), dir_entry('HB.NKA')]}
        c, log, st = self.loader(files=files, folders=folders)
        self.assertEqual(self.scan(c, 'A:\\APPS'), 1)
        self.assertEqual(self.word(c, be.EXT_W_COUNT), 1)
        self.assertEqual(self.word(c, be.EXT_W_SKIP), 3)
        ptr = c.call(self.sym['ext_name'], (0,))
        self.assertEqual(bytes(c.u.mem_read(ptr, 28)).split(b'\0')[0].decode(), 'A demo stub')
        self.assert_clean(c, st)

    def test_hdr96_hidden_and_bad_hdr_size(self):
        h96 = fake_app(disp='Short 96', hdr_size=96, defarg='IGNORED')
        hh = fake_app(disp='Hidden app', flags=be.MODE_VIDEO | 0x04)
        h64 = bytearray(fake_app())
        struct.pack_into('<H', h64, 4, 64)                                  # hdr_size not in {52,96,128}
        files = {'A:\\APPS\\H96.NKA': h96, 'A:\\APPS\\HH.NKA': bytes(hh), 'A:\\APPS\\H64.NKA': bytes(h64)}
        folders = {APPS: [dir_entry('H96.NKA'), dir_entry('HH.NKA'), dir_entry('H64.NKA')]}
        c, log, st = self.loader(files=files, folders=folders)
        self.assertEqual(self.scan(c, 'A:\\APPS'), 1)
        self.assertEqual(self.word(c, be.EXT_W_SKIP), 2)                    # hidden + hdr_size 64
        p = self.word(c, be.EXT_W_LIST)
        r = struct.unpack_from('<16sI28sII32s', bytes(c.u.mem_read(p, 88)))
        self.assertEqual(r[2].rstrip(b'\0').decode(), 'Short 96')
        self.assertEqual(r[5].rstrip(b'\0'), b'')                           # no defarg in the 96-byte form
        self.assertEqual(r[3], 0)                                           # the hidden file is not here
        self.assert_clean(c, st)

    def test_more_than_32_files(self):
        many = {f'A:\\APPS\\F{i:02d}.NKA': fake_app() for i in range(40)}
        folders = {APPS: [dir_entry(f'F{i:02d}.NKA') for i in range(39, -1, -1)]}  # reversed order
        c, log, st = self.loader(files=many, folders=folders)
        self.assertEqual(self.scan(c, 'A:\\APPS'), 32)
        self.assertEqual(self.word(c, be.EXT_W_SKIP), 8)                    # 8 staged past the cap
        p = self.word(c, be.EXT_W_LIST)
        first = struct.unpack_from('<16s', bytes(c.u.mem_read(p, 16)))[0].rstrip(b'\0')
        last = struct.unpack_from('<16s', bytes(c.u.mem_read(p + 88 * 31, 16)))[0].rstrip(b'\0')
        # the cap keeps the first 32 in scan order (the feed is F39..F00), then sorts
        self.assertEqual((first, last), (b'F08.NKA', b'F39.NKA'))
        self.assert_clean(c, st)

    def test_bad_crc_is_listed_but_refused_at_spawn(self):
        cr = bytearray(fake_app(disp='CRC bad'))
        struct.pack_into('<H', cr, 34, 0xbeef)                              # crc16 no longer matches
        files = {'A:\\APPS\\AA.NKA': self.aa, 'A:\\APPS\\CR.NKA': bytes(cr)}
        folders = {APPS: [dir_entry('AA.NKA'), dir_entry('CR.NKA')]}
        c, log, st = self.loader(files=files, folders=folders)
        self.assertEqual(self.scan(c, 'A:\\APPS'), 2)                       # scan does not read images
        idx = 1
        self.assertEqual(self.spawn(c, idx, None), 0)                       # spawn itself only reads the header
        result = self.run_idx(c, idx)                                       # the run fails the CRC
        self.assertEqual(result, -14)
        self.assertEqual(self.word(c, be.EXT_W_RESULT), result & 0xffffffff)
        self.assertEqual(self.word(c, be.EXT_W_RUN), 0)
        self.assertEqual(self.word(c, be.EXT_W_INDEX), NONE)
        self.assert_clean(c, st)

    def test_empty_and_missing_folder(self):
        c, log, st = self.loader(folders={APPS: [], 'A:\\ROOT\\': [dir_entry('X.TXT')]})
        self.assertEqual(self.scan(c, 'A:\\APPS'), 0)
        self.assertEqual(self.scan(c, 'A:\\NOSUCH'), 0)                     # 0x102e38ba says LIST_END for both
        self.assertEqual(self.scan(c, 'A:\\ROOT'), 0)                       # only X.TXT, not *.NKA
        self.assertEqual(self.word(c, be.EXT_W_COUNT), 0)
        self.assertEqual(c.call(self.sym['ext_name'], (0,)), 0)
        self.assertEqual(c.call(self.sym['ext_flags'], (0,)), 0)
        self.assertEqual(self.spawn(c, 0, 'x'), -1)
        self.assertEqual(self.live_sizes(st), [64, 2816])                   # folder copy + empty list stay
        self.assertEqual(self.scan(c, 'A:\\'), 0)
        self.assert_clean(c, st)

    def test_root_folder_scan(self):
        """Addition B: the same mechanism over the root A:\\ (nested-folder listing is
        modeled by the fixture; the real FAT call for a nested path is [S] via 0x102b18fe,
        not re-proven on hardware)."""
        c, log, st = self.loader(files={'A:\\HELLO.NKA': self.hello},
                                 folders={'A:\\': [dir_entry('HELLO.NKA', size=len(self.hello))]})
        self.assertEqual(self.scan(c, 'A:\\'), 1)
        ptr = c.call(self.sym['ext_name'], (0,))
        self.assertEqual(bytes(c.u.mem_read(ptr, 28)).split(b'\0')[0].decode(), 'Hello demo')
        self.assert_clean(c, st)

    def test_legacy_hello_file(self):
        """A classic 52-byte-header file (old build_nka.build_app): listed from name[16]."""
        c, log, st = self.loader(files={'A:\\HELLO.NKA': self.hello_legacy},
                                 folders={'A:\\': [dir_entry('HELLO.NKA', size=len(self.hello_legacy))]})
        self.assertEqual(self.scan(c, 'A:\\'), 1)
        p = self.word(c, be.EXT_W_LIST)
        r = struct.unpack_from('<16sI28sII32s', bytes(c.u.mem_read(p, 88)))
        self.assertEqual(r[2].rstrip(b'\0').decode(), 'HELLO')              # task name as display name
        self.assertEqual((r[3], r[4]), (0, 0))                              # no flags, no version
        self.assertEqual(r[5].rstrip(b'\0'), b'')                           # no default argument
        self.assertEqual(self.spawn(c, 0, 'x'), 0)
        self.assertEqual(self.run_idx(c, 0), 0x600d)                        # loads and runs as before
        self.assertIn('A:\\WDHELLO.BIN', st['written'])                     # hello's own self-test artifact
        self.assert_clean(c, st)


class Spawn(Base):
    def scan_apps(self, folders=None):
        folders = folders or {APPS: [dir_entry('AA.NKA'), dir_entry('BB.NKA')]}
        c, log, st = self.loader(files={'A:\\APPS\\AA.NKA': self.aa, 'A:\\APPS\\BB.NKA': self.bb},
                                 folders=folders)
        self.assertEqual(self.scan(c, 'A:\\APPS'), 2)
        return c, log, st

    def test_spawn_passes_the_argument(self):
        c, log, st = self.scan_apps()
        self.assertEqual(self.spawn(c, 0, 'ONE'), 0)
        cre = [x for x in log if x[0] == 'cre']
        self.assertEqual(len(cre), 1)
        ctsk = struct.unpack('<14I', cre[0][1])
        self.assertEqual(ctsk[0], 0)                                        # exinf = the index
        self.assertEqual((ctsk[1], ctsk[2] & 1, ctsk[3], ctsk[4]), (0x41, 1, 0x26, 0x4000))
        self.assertEqual(ctsk[2] & ~1, self.sym['ext_run'])
        self.assertEqual(ctsk[12].to_bytes(4, 'little') + ctsk[13].to_bytes(4, 'little'), b'EXTAPP\0\0')
        self.assertEqual(self.mailbox(c), 'ONE')
        self.assertEqual(self.word(c, be.EXT_W_RUN), be.EXT_MAGIC)
        self.assertEqual(self.word(c, be.EXT_W_INDEX), 0)
        self.assertEqual(self.word(c, be.EXT_W_MAILGEN), 0)
        self.assertEqual(self.run_idx(c, 0), 0x6001)
        self.assertEqual(st['written']['A:\\AA_LOG.TXT'], b'A argc=1 arg=ONE')
        self.assertEqual(self.word(c, be.EXT_W_RESULT), 0x6001)
        self.assertEqual(self.word(c, be.EXT_W_RUN), 0)
        self.assertEqual(self.word(c, be.EXT_W_INDEX), NONE)
        self.assert_clean(c, st)

    def test_default_argument_from_metadata(self):
        c, log, st = self.scan_apps()
        self.assertEqual(self.spawn(c, 0, None), 0)                         # args == 0 -> defarg
        self.assertEqual(self.mailbox(c), 'ONE')
        self.assertEqual(self.run_idx(c, 0), 0x6001)
        self.assertEqual(st['written']['A:\\AA_LOG.TXT'], b'A argc=1 arg=ONE')
        self.assert_clean(c, st)

    def test_second_choice_of_a_running_non_resident_asks_to_stop(self):
        c, log, st = self.scan_apps()
        self.assertEqual(self.spawn(c, 0, '!loop'), 0)
        self.assertEqual(len([x for x in log if x[0] == 'cre']), 1)
        self.assertEqual(self.spawn(c, 0, 'again'), 1)                      # stop request only
        self.assertEqual(len([x for x in log if x[0] == 'cre']), 1)
        self.assertEqual(self.word(c, be.EXT_W_STOP), 1)
        self.assertEqual(self.mailbox(c), '!loop')                          # mailbox untouched
        self.assertEqual(self.spawn(c, 1, 'x'), 1)                          # another app: also stop only
        self.assertEqual(len([x for x in log if x[0] == 'cre']), 1)
        result = self.run_idx(c, 0)
        self.assertEqual(result, -5)                                        # app_a exits its "!loop"
        self.assertEqual(st['written']['A:\\AA_LOG.TXT'],
                         b'A argc=1 arg=!loop loop' + b'A loop stopped by stop_request')
        self.assert_clean(c, st)

    def test_task_start_refusals_clear_the_run_flag(self):
        for cre_result, sta_result, expect_del in ((0xffbb0000, 0, False), (5, 0xfffffff0, True)):
            c, log, st = self.loader(files={'A:\\APPS\\AA.NKA': self.aa},
                                     folders={APPS: [dir_entry('AA.NKA')]}, cre=cre_result, sta=sta_result)
            self.assertEqual(self.scan(c, 'A:\\APPS'), 1)
            r = self.spawn(c, 0, 'x')
            expected = cre_result if cre_result >> 31 else sta_result       # kernel refuses: signed code
            self.assertEqual(r, expected - (1 << 32) if expected >> 31 else expected)
            self.assertEqual(self.word(c, be.EXT_W_RUN), 0)
            self.assertEqual(self.word(c, be.EXT_W_INDEX), NONE)
            dels = [x for x in log if x[0] == 'del']
            self.assertEqual(len(dels), 1 if expect_del else 0)
            self.assertEqual(self.live_sizes(st), [64, 2816])               # mailbox freed

    def test_bounds(self):
        c, log, st = self.loader(files={'A:\\APPS\\AA.NKA': self.aa, 'A:\\APPS\\BB.NKA': self.bb},
                                 folders={APPS: [dir_entry('AA.NKA'), dir_entry('BB.NKA')]})
        self.assertEqual(c.call(self.sym['ext_scan'], (0,)), 0xffffffff)    # null folder before any scan
        self.assertEqual(self.scan(c, 'A:\\APPS'), 2)
        self.assertEqual(c.call(self.sym['ext_name'], (99,)), 0)
        self.assertEqual(c.call(self.sym['ext_flags'], (99,)), 0)
        self.assertEqual(self.spawn(c, 99, 'x'), -1)
        self.assertEqual(self.send(c, 0, 'x'), -1)                          # nothing is running
        self.assertEqual(self.signed(c.call(self.sym['ext_stop'], (0,))), -1)
        self.assert_clean(c, st)


class Mailbox(Base):
    def scan_apps(self):
        c, log, st = self.loader(files={'A:\\APPS\\AA.NKA': self.aa, 'A:\\APPS\\BB.NKA': self.bb},
                                 folders={APPS: [dir_entry('AA.NKA'), dir_entry('BB.NKA')]})
        self.assertEqual(self.scan(c, 'A:\\APPS'), 2)
        return c, log, st

    def test_send_semantics(self):
        c, log, st = self.scan_apps()
        self.assertEqual(self.spawn(c, 1, 'FIRST'), 0)
        self.assertEqual(self.send(c, 1, 'TWO'), 0)
        self.assertEqual(self.word(c, be.EXT_W_MAILFLAG), 1)
        self.assertEqual(self.word(c, be.EXT_W_MAILGEN), 1)
        self.assertEqual(self.mailbox(c), 'TWO')
        self.assertEqual(self.send(c, 1, 'THREE'), 0)                       # overwrite an unread message
        self.assertEqual(self.word(c, be.EXT_W_MAILGEN), 2)
        self.assertEqual(self.mailbox(c), 'THREE')                          # the last selection wins
        self.assertEqual(self.send(c, 0, 'x'), -1)                          # another index
        self.assertEqual(self.send(c, 1, None), -2)
        self.assertEqual(self.send(c, 1, ''), -3)
        self.assertEqual(self.send(c, 1, 'x' * 64), -3)                     # must leave room for NUL
        self.assertEqual(self.send(c, 1, 'x' * 63), 0)
        self.assertEqual(c.call(self.sym['ext_stop'], (1,)), 0)             # graceful stop instead
        self.assertEqual(self.word(c, be.EXT_W_STOP), 1)
        self.assertEqual(self.run_idx(c, 1), 0x6002)                        # app_b records STOP and exits
        self.assertIn(b'STOP', st['written']['A:\\BB_LOG.TXT'])
        self.assert_clean(c, st)

    def test_resident_second_spawn_is_a_send(self):
        c, log, st = self.scan_apps()
        self.assertEqual(self.spawn(c, 1, 'ONE'), 0)
        self.assertEqual(self.spawn(c, 1, 'TWO'), 0)                        # resident: mailbox, not stop
        self.assertEqual(len([x for x in log if x[0] == 'cre']), 1)
        self.assertEqual(self.word(c, be.EXT_W_STOP), 0)
        self.assertEqual(self.mailbox(c), 'TWO')
        self.assertEqual(self.word(c, be.EXT_W_MAILGEN), 1)
        self.assertEqual(self.spawn(c, 1, None), 0)                         # no args: nothing to deliver
        self.assertEqual(self.word(c, be.EXT_W_MAILGEN), 1)
        self.assertEqual(self.spawn(c, 0, 'x'), 1)                          # a different index still stops

    def test_full_mailbox_flow(self):
        """Resident app started with ONE, gets TWO then !quit through the mailbox, writes the
        journal and exits: the 'change LUT without restarting' scenario from the task."""
        def on_dly(c, st, n):
            if n == 2:
                mb = c.read_word(STATE_ADDR + 4 * be.EXT_W_MAILBOX)
                c.write(mb, b'TWO\0')                                       # what ext_send does [U fixture]
                c.word(STATE_ADDR + 4 * be.EXT_W_MAILGEN, c.read_word(STATE_ADDR + 4 * be.EXT_W_MAILGEN) + 1)
                c.word(STATE_ADDR + 4 * be.EXT_W_MAILFLAG, 1)
            elif n == 4:
                mb = c.read_word(STATE_ADDR + 4 * be.EXT_W_MAILBOX)
                c.write(mb, b'!quit\0')
                c.word(STATE_ADDR + 4 * be.EXT_W_MAILGEN, c.read_word(STATE_ADDR + 4 * be.EXT_W_MAILGEN) + 1)
                c.word(STATE_ADDR + 4 * be.EXT_W_MAILFLAG, 1)
        c, log, st = self.loader(files={'A:\\APPS\\BB.NKA': self.bb},
                                 folders={APPS: [dir_entry('BB.NKA')]}, on_dly=on_dly)
        self.assertEqual(self.scan(c, 'A:\\APPS'), 1)
        self.assertEqual(self.spawn(c, 0, 'ONE'), 0)
        self.assertEqual(self.run_idx(c, 0), 0x6002)
        self.assertEqual(st['written']['A:\\BB_LOG.TXT'],
                         b'B argc=1 arg=ONE|MAIL TWO|MAIL !quit|QUIT')
        self.assertEqual(self.word(c, be.EXT_W_RESULT), 0x6002)
        self.assertEqual(self.word(c, be.EXT_W_RUN), 0)
        self.assertEqual(self.word(c, be.EXT_W_INDEX), NONE)
        self.assert_clean(c, st)


class Form(unittest.TestCase):
    def test_no_ldrex_strex(self):
        code, _ = be.build_loader_ext()
        cs = Cs(CS_ARCH_ARM, CS_MODE_THUMB)
        bad = [i.mnemonic for i in cs.disasm(bytes(code), be.LOADER_BASE)
               if i.mnemonic.startswith(('ldrex', 'strex'))]
        self.assertEqual(bad, [])

    def test_header_layout(self):
        """The 128-byte header of a built application, byte for byte."""
        blob, info = be.build_app_ext(be.APPS_EXT['appa'])
        h = struct.unpack(nka.HEADER, blob[:52])
        x = struct.unpack('<IHHII28s32s', blob[52:128])
        self.assertEqual(h[0], nka.MAGIC)
        self.assertEqual(h[1], 128)
        self.assertEqual(h[2], 1)                                            # api version
        self.assertEqual(128 + h[3], len(blob))                              # image follows the ext block
        self.assertEqual(h[7] * 4 + h[6], h[3])                              # reloc table at the image end
        self.assertEqual(h[8], 0x4000)                                       # stack (informative, ignored)
        self.assertEqual(h[9], 0x26)                                         # priority (informative, ignored)
        self.assertEqual(h[11].rstrip(b'\0'), b'EXTAPPA')
        self.assertEqual((x[0], x[1], x[2]), (be.EXT_MAGIC, 76, 1))
        self.assertEqual((x[3], x[4]), (0, 1))
        self.assertEqual(x[5].rstrip(b'\0'), b'A demo stub')
        self.assertEqual(x[6].rstrip(b'\0'), b'ONE')
        self.assertEqual(binascii.crc_hqx(blob[128:128 + h[3]], 0), h[10])   # crc16 covers the image only


class ManifestHost(unittest.TestCase):
    def test_native_gcc(self):
        """The same ext_manifest.c compiled by the host gcc against a mock app_api_t."""
        gcc = shutil.which('gcc') or r'C:\msys64\mingw64\bin\gcc.exe'
        env = dict(os.environ)
        env['PATH'] = r'C:\msys64\mingw64\bin;' + env.get('PATH', '')
        with tempfile.TemporaryDirectory() as folder:
            exe = Path(folder)/'host_test.exe'
            build = subprocess.run(
                [gcc, '-std=c11', '-Wall', '-Wextra', '-Werror', '-I', str(HERE),
                 '-IZ:/proshivka/firewere/firmware/include',
                 str(HERE/'ext_manifest.c'), str(HERE/'test_ext_manifest_host.c'), '-o', str(exe)],
                capture_output=True, text=True, env=env)
            self.assertEqual(build.returncode, 0, build.stdout + build.stderr)
            run = subprocess.run([str(exe)], capture_output=True, text=True, env=env)
            self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
            self.assertIn('all checks passed', run.stdout)


if __name__ == '__main__':
    unittest.main()
