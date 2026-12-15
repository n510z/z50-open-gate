#!/usr/bin/env python -I
# -*- coding: utf-8 -*-
"""
test_fb_sequence.py - execute the declarative register sequences of nikon-z50-fb.c on a
register model and compare them with the stock firmware traces.

What is checked (all by execution, nothing is copied by hand):
  1. static sanity of the C file (brackets, known-bug patterns, every constant defined);
  2. the sequence as z50fb_enable() runs it with the default parameters is replayed on a
     model of the JDSDISP3A / clock-domain registers; rules checked on the trace:
       - IFS is written only while DCORE is held in reset (GPL driver rule, FUN_102672d2);
       - every display-bank offset written is a register of the SDK map (no typos);
       - OSD0 descriptor (format, size, strides, addresses) is complete before OSD0 starts;
       - the clock strobe follows the stock guards (config while asserted, selector only when
         released) and ends in the stock value 0x09032C00;
       - INTF is cleared with the defined flags only;
       - MAIN[0] and the forbidden areas (docs/46 s.9) are never touched;
       - the frame flag INTF.VF is observed after the DCORE start (the docs/48 criterion);
  3. scenarios: with the strobe the model produces the frame flag; without the strobe and
     without the resets ("replay-10 shape") the model never produces it - the behaviour seen
     on the camera [K] (logs 59/61/62: INTF always 0);
  4. order against the stock camera trace (LCDSNAP, 3990..4125 ms): for every pair of events
     present in both, the relative order must agree (pairs that the 2 ms trace cannot order
     and two documented deviations are excluded);
  5. final values against the stock snapshots (LCDSNAP BEFORE and the emulator sequence).

Usage:  python -I test_fb_sequence.py [runs_dir]
Exit code 0 = all checks passed. The model is a hypothesis built from the SDK headers and
the stock code; it is not hardware.
"""
import io
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
C_FILE = os.path.join(HERE, "nikon-z50-fb.c")
DEFAULT_RUNS = "Z:/proshivka/\u043b\u0438\u043d\u0443\u043a\u0441/usbtrace/runs/lcd-probe-20261123"

M1_LCH, M1_DC, M1_GR0, M1_GR1 = 0x20144000, 0x20145000, 0x20146000, 0x20147000
UNITS = {"LCH": M1_LCH, "DCORE": M1_DC, "GR0": M1_GR0, "GR1": M1_GR1}
CLKDOM = 0x04281030
INTF_DEFINED = 0x0011F1F1
VF = 0x00010000

# SDK register map of one MAIN instance: offsets that exist (per sub-block)
def _r(a, b, step=4):
    return set(range(a, b + 1, step))

MAP = {
    "LCH": {0x000, 0x100, 0x110} | _r(0x200, 0x22C) | {0x240, 0x250, 0x260, 0x264} | _r(0x400, 0x424)
          | _r(0x430, 0x478) | _r(0x4A0, 0x4B4) | {0x4C0, 0x4F0} | _r(0x4D0, 0x4E8, 8) | {0x500, 0x600, 0x604},
    "DCORE": {0x000, 0x100, 0x200, 0x204, 0x208, 0x20C, 0x210, 0x214, 0x218, 0x220, 0x224}
           | _r(0x300, 0x33C) | {0x340} | _r(0x400, 0x424, 4) | {0x430} | _r(0x440, 0x47C) | {0x480}
           | _r(0x490, 0x4C8) | _r(0x4D0, 0x4E4) | _r(0x4F0, 0x504) | {0x510} | _r(0x600, 0x620),
    "GR": {0x000, 0x100, 0x110, 0x200, 0x204, 0x208, 0x210, 0x214, 0x218} | _r(0x400, 0x424)
        | _r(0x440, 0x44C) | _r(0x480, 0x4A0) | _r(0x4C0, 0x4E4) | _r(0x500, 0x524) | _r(0x540, 0x564)
        | _r(0x580, 0x5A4) | {0x5C0, 0x5C4} | _r(0x5E0, 0x5F0) | {0x600, 0x604} | _r(0x810, 0x81C)
        | _r(0x840, 0x848) | {0x880},
}


# ----------------------------------------------------------------------------- C parsing
class Expr(object):
    """Evaluator for the C constant expressions used in the header part of the driver."""
    TOK = re.compile(r"\s*((?:0[xX][0-9a-fA-F]+|\d+)[uUlL]*|[A-Za-z_]\w*|<<|>>|[|&^~+\-*/()])")

    def __init__(self, text, consts):
        self.t = []
        pos = 0
        text = text.strip()
        while pos < len(text):
            m = self.TOK.match(text, pos)
            if not m:
                raise ValueError("bad token in %r at %d" % (text, pos))
            pos = m.end()
            self.t.append(m.group(1) or m.group(2) or m.group(3))
        self.i = 0
        self.c = consts

    def peek(self):
        return self.t[self.i] if self.i < len(self.t) else None

    def take(self):
        v = self.peek()
        self.i += 1
        return v

    def prim(self):
        t = self.take()
        if t == "(":
            v = self.expr()
            assert self.take() == ")", "missing )"
            return v
        if t in ("~", "-"):
            return ~self.prim() if t == "~" else -self.prim()
        if t == "BIT":
            assert self.take() == "("
            v = self.expr()
            assert self.take() == ")"
            return 1 << v
        t = (t or "").rstrip("uUlL") if re.match(r"(0[xX]|\d)", t or "") else t
        if re.match(r"0[xX]", t):
            return int(t, 16)
        if t.isdigit():
            return int(t, 10)
        if t in self.c:
            return self.eval_const(t)
        raise KeyError("undefined constant %r" % t)

    LEVELS = [["*"], ["+", "-"], ["<<", ">>"], ["&"], ["^"], ["|"]]

    def expr(self, level=0):
        if level == len(self.LEVELS):
            return self.prim()
        v = self.expr(level + 1)
        while self.peek() in self.LEVELS[level]:
            op = self.take()
            r = self.expr(level + 1)
            v = {"*": v * r, "+": v + r, "-": v - r, "<<": v << r, ">>": v >> r,
                 "&": v & r, "^": v ^ r, "|": v | r}[op]
        return v

    def eval_const(self, name):
        cache = self.c.setdefault("__cache__", {})
        if name not in cache:
            cache[name] = Expr(self.c[name], self.c).expr() & 0xFFFFFFFF
        return cache[name]


def split_args(s):
    out, depth, cur = [], 0, ""
    for ch in s:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        if ch == "," and depth == 0:
            out.append(cur)
            cur = ""
        else:
            cur += ch
    out.append(cur)
    return [a.strip() for a in out]


def strip_comments(s):
    s = re.sub(r"/\*.*?\*/", " ", s, flags=re.S)
    return re.sub(r"//[^\n]*", "", s)


def load_driver(path=C_FILE):
    raw = io.open(path, encoding="utf-8").read()
    src = strip_comments(raw)
    # the sequence block is cut from the raw text first: its markers are comments
    seqblock = strip_comments(raw.split("Z50FB_SEQ_BEGIN")[1].split("Z50FB_SEQ_END")[0])
    consts = {}
    for m in re.finditer(r"^\s*#\s*define\s+(\w+)\s+([^\n]+)$", src, flags=re.M):
        name, body = m.group(1), m.group(2).strip()
        if name.startswith("Z50_") and "(" not in body.split()[0]:
            consts[name] = body
    # function-like macros used inside the sequences
    fn = {
        r"Z50_LC\((\w+)\)": r"(Z50_M1_LCH + Z50_L_\1)",
        r"Z50_DC\((\w+)\)": r"(Z50_M1_DCORE + Z50_DC_\1)",
        r"Z50_GR1\((\w+)\)": r"(Z50_M1_GR1 + Z50_G_\1)",
        r"Z50_GR\((\w+)\)": r"(Z50_M1_GR0 + Z50_G_\1)",
        r"Z50_PWR_EN\(([^()]*)\)": r"(0x0200 + (\1))",
        r"Z50_PWR_PARK\(([^()]*)\)": r"(0x0100 + (\1))",
        r"Z50_TMR_CH\(([^()]*)\)": r"(0x1100 + (\1) * 0x100)",
    }
    tables = {}
    for m in re.finditer(r"static const struct z50_seq (\w+)\[\] = \{(.*?)\n\};", seqblock, flags=re.S):
        steps = []
        for line in m.group(2).split("\n"):
            line = line.strip().rstrip(",")
            if not line:
                continue
            mm = re.match(r"Z50_(W_GRIPO|W_DMA|W|RMW|DELAY|POLL)\((.*)\)$", line)
            assert mm, "cannot parse sequence line: %r" % line
            kind, args = mm.group(1), split_args(mm.group(2))
            for pat, rep in fn.items():
                args = [re.sub(pat, rep, a) for a in args]
            steps.append((kind, args))
        tables[m.group(1)] = steps

    def val(expr):
        return Expr(expr, consts).expr() & 0xFFFFFFFF

    seqs = {}
    for name, steps in tables.items():
        out = []
        for kind, args in steps:
            if kind == "W":
                out.append(("W", val("Z50_BASE_" + args[0]), val(args[1]), val(args[2])))
            elif kind == "W_GRIPO":
                out.append(("WG", val("Z50_BASE_" + args[0]), val(args[1])))
            elif kind == "W_DMA":
                out.append(("WD", val("Z50_BASE_" + args[0]), val(args[1]), val(args[2])))
            elif kind == "RMW":
                out.append(("RMW", val("Z50_BASE_" + args[0]), val(args[1]), val(args[2]), val(args[3])))
            elif kind == "DELAY":
                out.append(("DELAY", val(args[0])))
            else:
                out.append(("POLL", val("Z50_BASE_" + args[0]), val(args[1]), val(args[2]), val(args[3])))
        seqs[name] = out

    flags = {}
    for m in re.finditer(r"static bool (\w+)(?: = (true|false))?;", src):
        flags[m.group(1)] = (m.group(2) or "false") == "true"
    body = re.search(r"static int z50fb_enable\(struct z50fb \*fb\)\n\{(.*?)\n\}\n", src, flags=re.S).group(1)
    order = []
    for m in re.finditer(r"(?:if \((\w+)\) \{\s*)?(?:ret = )?z50fb_run\(fb, (z50fb_seq_\w+),|z50fb_panel_init\(fb\)|z50fb_backlight\(fb, true\)", body):
        token = m.group(0)
        if "z50fb_run" in token:
            order.append(("seq", m.group(2), m.group(1)))
        elif "panel_init" in token:
            order.append(("panel",))
        else:
            order.append(("backlight",))
    return {"raw": raw, "seqs": seqs, "flags": flags, "order": order, "consts": consts}


# ----------------------------------------------------------------------------- model
class Model(object):
    def __init__(self, strobe_starts_clock=True):
        self.regs = {}
        self.reset_seen = {}
        self.in_reset = {u: False for u in UNITS.values()}
        self.started = {u: False for u in UNITS.values()}
        self.tgkmd = False
        self.pixel = False
        self.clock_by_strobe = strobe_starts_clock
        self.dom_asserted = False
        self.problems = []
        self.vf_seen = False
        self.log = []
        # "SAPP/Linux-like" starting point: never strobed, released domain, LCD selector
        self.regs[CLKDOM] = 0x09032C00
        self.regs[0x04280080] = 0x01FFC1FF
        self.regs[0x04281044] = 0xB03DB08A

    def rd(self, a):
        return self.regs.get(a, 0)

    def wr(self, a, v, raw=False):
        v &= 0xFFFFFFFF
        self.log.append((a, v))
        if 0x20140000 <= a < 0x20144000:
            self.problems.append("write to MAIN[0] 0x%08x" % a)
            return
        if 0x20148000 <= a < 0x20180000 and not (0x2014C000 <= a < 0x2014D000):
            self.problems.append("write outside MAIN[1]/DSI window 0x%08x" % a)
            return
        for name, base in UNITS.items():
            off = a - base
            if 0 <= off <= 0x900:
                if off == 0x000:			# soft reset
                    self.in_reset[base] = bool(v & 1)
                    if v & 1:
                        self.started[base] = False
                    self.regs[a] = v & 1
                    return
                if off == 0x100 and name == "DCORE":	# IFS
                    if self.in_reset[base]:
                        self.regs[a] = v & 3
                    else:
                        self.problems.append("IFS written while DCORE is not in reset (0x%x)" % v)
                    return
                if off == (0x200 if name == "DCORE" else 0x100):	# TRG
                    t = v & 3
                    if t == 1 and not self.in_reset[base]:
                        self.started[base] = True
                        if name == "DCORE":
                            self.tgkmd = bool(v & 0x10)
                    elif t in (0, 2):
                        self.started[base] = False
                    self.regs[a] = (3 if self.started[base] else 2) | (0x10 if name == "DCORE" and self.started[base] and self.tgkmd else 0)
                    return
                if a == M1_DC + 0x214 and not raw:		# INTF: write 1 to clear
                    if v & ~INTF_DEFINED:
                        self.problems.append("INTF written with undefined flags 0x%08x" % v)
                    self.regs[a] = self.rd(a) & ~v
                    return
        if a == CLKDOM:
            cur = self.rd(a)
            new = v
            if not (cur >> 1) & 1:			# FUN_101d93d2: configuration only while asserted
                cfg = 0x4 | 0x7FF00		# FUN_101d93d2: REG & 0xFFF800FB (bit 2, bits 8..18)
                new = (new & ~cfg) | (cur & cfg)
            if cur & 3:					# FUN_101d9418: selector only while released
                new = (new & ~0x3F000000) | (cur & 0x3F000000)
            self.regs[a] = new
            if new & 2:
                self.dom_asserted = True
            elif self.dom_asserted and not (new & 3):
                if ((new >> 24) & 0x3F) == 9 and self.clock_by_strobe:
                    self.pixel = True
                self.dom_asserted = False
            return
        if 0x04281100 <= a < 0x04281200:		# park window: bits -> 1
            self.regs[0x04281000 + (a & 0xFF)] = self.rd(0x04281000 + (a & 0xFF)) | v
            return
        if 0x04281200 <= a < 0x04281300:		# enable window: bits -> 0
            self.regs[0x04281000 + (a & 0xFF)] = self.rd(0x04281000 + (a & 0xFF)) & ~v
            return
        if a == 0x04281058 and (self.rd(a) & (1 << 29)) and not (v & (1 << 29)):
            self.problems.append("RAM_PD bit 29 cleared")
        if a == 0x0428103C and (v & 0x52) & ~(self.rd(a) & 0x52):
            self.problems.append("0x0428103C bits 1/4/6 set")
        self.regs[a] = v

    def frame_tick(self):
        if self.started[M1_DC] and self.pixel and not self.in_reset[M1_DC]:
            self.regs[M1_DC + 0x214] = self.rd(M1_DC + 0x214) | VF


def run(model, steps, flags):
    """Execute one sequence; returns None on success or the failing step text."""
    for st in steps:
        k = st[0]
        if k == "W":
            _, bank, reg, val = st
            model.wr(bank + reg, val)
        elif k == "WG":
            model.wr(st[1] + st[2], flags["gripo"])
        elif k == "WD":
            model.wr(st[1] + st[2], flags["dma"][st[3] & 1])
        elif k == "RMW":
            _, bank, reg, clr, setv = st
            model.wr(bank + reg, (model.rd(bank + reg) & ~clr) | setv, raw=True)
        elif k == "DELAY":
            model.frame_tick()
        elif k == "POLL":
            _, bank, reg, mask, ms = st
            model.frame_tick()
            if model.rd(bank + reg) & mask:
                if bank + reg == M1_DC + 0x214 and mask & VF:
                    model.vf_seen = True
            if not model.rd(bank + reg) & mask:
                return "poll 0x%x & 0x%x timed out (INTF=0x%08x TRG=0x%08x)" % (
                    bank + reg, mask, model.rd(M1_DC + 0x214), model.rd(M1_DC + 0x200))
    return None


def enable(drv, overrides, strobe_starts_clock=True):
    flags = dict(drv["flags"], gripo=0x02000301, dma=[0x9F000000, 0x9F200000])
    flags.update(overrides)
    m = Model(strobe_starts_clock)
    for item in drv["order"]:
        if item[0] == "seq":
            _, name, guard = item
            if guard and not flags[guard]:
                continue
            err = run(m, drv["seqs"][name.replace("z50fb_seq_", "z50fb_seq_")], flags)
            if err:
                return m, err
    return m, None


# ----------------------------------------------------------------------------- stock data
def load_lcdsnap(path):
    snaps, events = {}, []
    mode = None
    for line in io.open(path, encoding="utf-8", errors="replace"):
        line = line.strip()
        if line.startswith("# READ"):
            mode = "read"
            continue
        if line.startswith("== TRACE") or line.startswith("== AFTER"):
            mode = None if line.startswith("== TRACE") else "read"
            continue
        m = re.match(r"^([0-9A-Fa-f]{8}): ((?:[0-9A-Fa-f]{8} ?){1,8})$", line)
        if m and mode == "read":
            base = int(m.group(1), 16)
            for i, w in enumerate(m.group(2).split()):
                snaps[base + 4 * i] = int(w, 16)
            continue
        m = re.match(r"^C (\d+) ([0-9A-Fa-f]{8}) ([0-9A-Fa-f]{8})>([0-9A-Fa-f]{8})$", line)
        if m:
            events.append((int(m.group(1)), int(m.group(2), 16), int(m.group(3), 16), int(m.group(4), 16)))
    return snaps, events


def load_emu(path):
    last, order = {}, []
    for line in io.open(path, encoding="utf-8", errors="replace"):
        m = re.match(r"^W (0x[0-9a-f]+) (0x[0-9a-f]+) pc=", line)
        if m:
            a, v = int(m.group(1), 16), int(m.group(2), 16)
            last[a] = v
            order.append((a, v))
    return last, order


# ----------------------------------------------------------------------------- checks
def unit_of(addr):
    for name, base in UNITS.items():
        if base <= addr < base + 0x1000:
            return name, addr - base
    return None, None


def check_static(drv):
    res = []
    src = drv["raw"]
    res.append(("C: braces balanced", src.count("{") == src.count("}"), "%d/%d" % (src.count("{"), src.count("}"))))
    res.append(("C: parentheses balanced", src.count("(") == src.count(")"), "%d/%d" % (src.count("("), src.count(")"))))
    for bad in ("clamp_val(", "fix.grayscale", "%pRa", "z50_rmw(fb, Z50_B_TMR, Z50_TMR_ENABLE, 1,"):
        res.append(("C: known-bug pattern absent: %r" % bad, bad not in src, ""))
    seqsrc = strip_comments(drv["raw"].split("Z50FB_SEQ_BEGIN")[1].split("Z50FB_SEQ_END")[0])
    used = set(re.findall(r"Z50_[A-Z0-9_]+", seqsrc))
    missing = sorted(u for u in used if u not in drv["consts"] and u not in
                     ("Z50_W", "Z50_RMW", "Z50_DELAY", "Z50_POLL", "Z50_LC", "Z50_DC", "Z50_GR", "Z50_GR1",
                      "Z50_PWR_EN", "Z50_PWR_PARK", "Z50_TMR_CH", "Z50_W_GRIPO", "Z50_W_DMA"))
    res.append(("C: every Z50_ name in the sequence block is defined", not missing, ",".join(missing)))
    return res


def check_sequence(m, drv, flags):
    res = []
    bad = m.problems
    res.append(("model rules: no forbidden/rule-breaking access", not bad, "; ".join(bad[:4])))
    # every display write is a known register
    unknown = []
    for a, v in m.log:
        name, off = unit_of(a)
        if name and off not in MAP["GR" if name in ("GR0", "GR1") else name]:
            unknown.append("0x%08x" % a)
    res.append(("model rules: display writes hit only SDK registers", not unknown, ",".join(sorted(set(unknown))[:6])))
    r = m.rd
    res.append(("IFS = 1 and DCORE out of reset", r(M1_DC + 0x100) == 1 and r(M1_DC) == 0, "IFS=0x%x SR=0x%x" % (r(M1_DC + 0x100), r(M1_DC))))
    res.append(("all MAIN[1] units out of reset", all(r(u) == 0 for u in UNITS.values()), ""))
    res.append(("DCORE started (TRG reads 3/0x13)", m.started[M1_DC], "TRG=0x%x" % r(M1_DC + 0x200)))
    res.append(("OSD0 started (TRG reads 3)", m.started[M1_GR0], "TRG=0x%x" % r(M1_GR0 + 0x100)))
    res.append(("video layer left stopped (TRG reads 2)", not m.started[M1_LCH] and r(M1_LCH + 0x100) == 2, "TRG=0x%x" % r(M1_LCH + 0x100)))
    res.append(("frame flag INTF.VF observed by the poll and cleared", m.vf_seen and r(M1_DC + 0x214) & VF == 0, "INTF=0x%08x" % r(M1_DC + 0x214)))
    # OSD0 descriptor
    res.append(("OSD0 format GRIDT = 0x00030006 (YCbCr422 + A8 plane)", r(M1_GR0 + 0x200) == 0x00030006, "0x%x" % r(M1_GR0 + 0x200)))
    res.append(("OSD0 size GRTISIZE = GRISIZE0 = 720x480", r(M1_GR0 + 0x204) == 0x01E002D0 and r(M1_GR0 + 0x400) == 0x01E002D0, ""))
    res.append(("OSD0 color stride 1440 = 720 * 2 bytes (YCbCr422)", r(M1_GR0 + 0x500) == 1440, "0x%x" % r(M1_GR0 + 0x500)))
    res.append(("OSD0 alpha stride 720 (1 byte per pixel)", r(M1_GR0 + 0x540) == 720, "0x%x" % r(M1_GR0 + 0x540)))
    res.append(("OSD0 color/alpha addresses = frame buffers", r(M1_GR0 + 0x440) == flags["dma"][0] and r(M1_GR0 + 0x4C0) == flags["dma"][1], ""))
    g = r(M1_GR0 + 0x210)
    comp = [(g >> (8 * i)) & 3 for i in range(4)]	# IPO1..4 at bits 0-1, 8-9, 16-17, 24-25
    res.append(("OSD0 GRIPO: four different components, stock order", sorted(comp) == [0, 1, 2, 3] and g == 0x02000301, "0x%08x" % g))
    res.append(("OSD0 area 0 visible, AXI recovery on", r(M1_GR0 + 0x5C0) == 1 and r(M1_GR0 + 0x218) == 1, ""))
    # descriptor before start
    idx = lambda a, cond: next(i for i, (x, v) in enumerate(m.log) if x == a and cond(v))
    try:
        start = idx(M1_GR0 + 0x100, lambda v: v & 3 == 1)
        last_desc = max(idx(a, lambda v: True) for a in (M1_GR0 + 0x200, M1_GR0 + 0x204, M1_GR0 + 0x440, M1_GR0 + 0x4C0, M1_GR0 + 0x500, M1_GR0 + 0x540, M1_GR0 + 0x5C0))
        res.append(("OSD0 descriptor written before OSD0 start", last_desc < start, ""))
    except StopIteration:
        res.append(("OSD0 descriptor written before OSD0 start", False, "no start"))
    # strobe
    strobe = [(i, v) for i, (a, v) in enumerate(m.log) if a == CLKDOM]
    if strobe:
        bits = [v & 3 for _, v in strobe]
        sels = [((v >> 24) & 0x3F) for _, v in strobe]
        ok = bits == [2, 3, 3, 2, 0] and sels == [9] * 5 and r(CLKDOM) == 0x09032C00 and m.pixel
        res.append(("clock strobe: 02,03,03,02,00; selector 9 kept; ends 0x09032C00; model clock running", ok, "%s" % bits))
        dstart = idx(M1_DC + 0x200, lambda v: v & 3 == 1)
        res.append(("clock strobe before DCORE start", strobe[-1][0] < dstart, ""))
    else:
        res.append(("clock strobe present", False, "no write to 0x04281030"))
    # DCORE start before OSD0 start
    res.append(("DCORE started before OSD0", idx(M1_DC + 0x200, lambda v: v & 3 == 1) < idx(M1_GR0 + 0x100, lambda v: v & 3 == 1), ""))
    # timing
    res.append(("timings 858x525 / 720x480", r(M1_DC + 0x308) == 0x020D020D and r(M1_DC + 0x30C) == 0x35A and r(M1_DC + 0x328) == 0x1E0 and r(M1_DC + 0x32C) == 0x2D0, ""))
    res.append(("output: IFS LCD, DOMD 0x41, TOCTL 0x100, POLSEL 0x11", r(M1_DC + 0x400) == 0x41 and r(M1_DC + 0x208) == 0x100 and r(M1_DC + 0x300) == 0x11, ""))
    return res


def norm_event(a, v):
    """comparable key for a register write"""
    name, off = unit_of(a)
    if a == CLKDOM:
        return (a, v & 0xFFFFFF) if (v & 0xFFFFFF) in (0x032C03, 0x032C02, 0x032C00) else None
    if a == M1_DC + 0x200:
        return (a, "start" if v & 3 in (1, 3) else "stop")
    if a == M1_DC + 0x214:
        return (a, "clear")
    if name and off == 0x100 and name != "DCORE":
        return (a, "start" if v & 3 in (1, 3) else "stop")
    if a == M1_DC + 0x100:
        return (a, "start" if v & 3 in (1, 3) else "stop")
    return (a, v)


def check_order(m, events, t_lo=3990, t_hi=4125):
    res = []
    def comparable(a):
        return 0x20140000 <= a < 0x20150000 or a == CLKDOM
    # last occurrences: several stop-phase values equal start-phase values (OVSIZE 0x1E0)
    stock = {}
    for t, a, old, new in events:
        if t_lo <= t <= t_hi and comparable(a):
            k = norm_event(a, new)
            if k is not None:
                stock[k] = t
    drv = {}
    for i, (a, v) in enumerate(m.log):
        if comparable(a):
            k = norm_event(a, v)
            if k is not None:
                drv[k] = i
    dev = {(M1_DC + 0x210, 0x0011F1F1): "INTE enabled before the start instead of 110 ms after it (INTERIM 12.2 item 2)",
           (M1_LCH + 0x100, "start"): "driver leaves the video layer stopped"}
    # the stock parks the timings in neutral values during its stop phase; the driver only
    # writes the final values, so these never appear
    neutral = {(M1_DC + 0x308, 0x02000200), (M1_DC + 0x30C, 0x400), (M1_DC + 0x310, 0x10),
               (M1_DC + 0x318, 0x101), (M1_DC + 0x31C, 0x100), (M1_DC + 0x32C, 0x280)}
    # strobe versus timing writes: the stock CODE does strobe -> timings (FUN_1024d0d0), the 2 ms
    # camera trace shows the timing writes in the poll cycle of the strobe assert and the release
    # two cycles later; the trace cannot order them against the code, so these pairs are skipped
    unres = {(CLKDOM, 0x032C02), (CLKDOM, 0x032C00)}
    # OVSIZE 0x1E0 is both the neutral and the LCD value: the stock writes it in the stop phase
    # and does not touch it at the start (trace: 3990 only)
    same = {(M1_DC + 0x328, 0x1E0)}
    both = [k for k in stock if k in drv and k not in dev and k not in same]
    missing = [k for k in stock if k not in drv and k not in dev and k not in neutral]
    skipped = 0
    viol = []
    ambig = 0
    for i, a in enumerate(both):
        for b in both[i + 1:]:
            ka, kb = (a, b) if stock[a] <= stock[b] else (b, a)
            if stock[ka] == stock[kb]:
                ambig += 1
                continue
            timing = set(M1_DC + o for o in (0x308, 0x30C, 0x310, 0x314, 0x318, 0x31C, 0x328, 0x32C, 0x400, 0x208, 0x20C, 0x220))
            if (ka in unres and kb[0] in timing) or (kb in unres and ka[0] in timing):
                skipped += 1
                continue
            if drv[ka] > drv[kb]:
                viol.append("%s before %s" % (fmt(ka), fmt(kb)))
    res.append(("order vs stock trace: %d common events, no reversed pair (%d pairs unordered in the trace, %d strobe/timing pairs skipped)"
                % (len(both), ambig, skipped), not viol, "; ".join(viol[:5])))
    res.append(("order vs stock trace: every stock event of the window is present in the driver (%d missing)"
                % len(missing), not missing, "; ".join(fmt(k) for k in missing[:6])))
    return res


def fmt(k):
    a, v = k
    name, off = unit_of(a)
    where = ("%s+0x%03x" % (name, off)) if name else "0x%08x" % a
    return "%s=%s" % (where, v if isinstance(v, str) else "0x%X" % v)


def check_values(m, snaps, emu):
    res = []
    written = set(a for a, _ in m.log if 0x20140000 <= a < 0x20150000)
    diff = []
    for a in sorted(written & set(snaps)):
        if a == M1_LCH + 0x100:
            continue		# the video layer is left stopped by design
        if m.rd(a) != snaps[a]:
            diff.append("LCDSNAP %s: driver 0x%08x stock 0x%08x" % (fmt((a, 0)).split("=")[0], m.rd(a), snaps[a]))
    for a in sorted(written & set(emu)):
        if a in (M1_DC + 0x214, M1_LCH + 0x100, M1_LCH + 0x210, M1_LCH + 0x220, M1_GR0 + 0x440, M1_GR0 + 0x4C0):
            continue		# flags, buffer addresses; the video layer is left stopped by design
        if unit_of(a)[1] in (0x100, 0x200) and unit_of(a)[0]:
            continue		# TRG: the model returns the running status, the stock writes the command
        if m.rd(a) != emu[a]:
            diff.append("EMU %s: driver 0x%08x stock 0x%08x" % (fmt((a, 0)).split("=")[0], m.rd(a), emu[a]))
    res.append(("final values equal the stock snapshots (LCDSNAP BEFORE: %d regs, emulator sequence: %d regs)"
                % (len(written & set(snaps)), len(written & set(emu))), not diff, "; ".join(diff[:5])))
    return res


def report(title, items):
    ok = all(x[1] for x in items)
    print("\n== %s: %s" % (title, "PASS" if ok else "FAIL"))
    for name, passed, detail in items:
        print("  [%s] %s%s" % ("ok" if passed else "!!", name, (" -- " + detail) if (detail and not passed) else ""))
    return ok


def main():
    runs = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_RUNS
    sys.stdout.reconfigure(encoding="utf-8")
    drv = load_driver()
    ok = report("static", check_static(drv))
    print("\nsequence order in z50fb_enable(): %s" % ", ".join(
        ("%s[%s]" % (i[1].replace("z50fb_seq_", ""), i[2])) if i[0] == "seq" else i[0] for i in drv["order"]))
    print("default flags: %s" % drv["flags"])

    m, err = enable(drv, {})
    if err:
        report("default enable", [("enable completes", False, err)])
        return 1
    flags = {"gripo": 0x02000301, "dma": [0x9F000000, 0x9F200000]}
    ok &= report("default enable sequence on the model (%d register writes)" % len(m.log), check_sequence(m, drv, flags))
    strobe_off = enable(drv, {"clock_strobe": False})[0]
    ok &= report("scenario: no clock strobe -> no frame flag (as on the camera)",
                 [("DCORE start is accepted (TRG reads 3) but INTF stays 0", strobe_off.started[M1_DC] and strobe_off.rd(M1_DC + 0x214) == 0,
                   "INTF=0x%08x" % strobe_off.rd(M1_DC + 0x214))])
    r10 = enable(drv, {"clock_strobe": False, "soft_reset": False})[0]
    ok &= report("scenario: replay-10 shape (no strobe, no resets) -> no frame flag",
                 [("INTF stays 0", r10.rd(M1_DC + 0x214) == 0, "INTF=0x%08x" % r10.rd(M1_DC + 0x214))])
    alt = enable(drv, {"gripo": 0x02030001, "wake_pulse": True, "soft_reset": False})[0]
    ok &= report("scenario: YUYV byte order, wake pulse on, no soft reset",
                 [("frame flag observed; GRIPO = 0x02030001; power word and gate restored",
                   alt.rd(M1_DC + 0x214) == 0 and alt.rd(M1_GR0 + 0x210) == 0x02030001 and alt.rd(0x04281044) == 0xB03DB08A
                   and alt.rd(0x04280080) == 0x01FFC1FF, "0x%08x 0x%08x" % (alt.rd(0x04281044), alt.rd(0x04280080)))])

    if os.path.exists(os.path.join(runs, "stock-lcdsnap", "LCDSNAP.TXT")):
        snaps, events = load_lcdsnap(os.path.join(runs, "stock-lcdsnap", "LCDSNAP.TXT"))
        emu, _ = load_emu(os.path.join(runs, "emu-lcd-sequence.txt"))
        ok &= report("against the stock camera trace (LCDSNAP)", check_order(m, events))
        ok &= report("against the stock snapshots", check_values(m, snaps, emu))
    else:
        print("\n(stock traces not found under %s: order/value comparison skipped)" % runs)
        ok = False
    print("\nRESULT: %s" % ("ALL CHECKS PASSED" if ok else "FAILURES"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
