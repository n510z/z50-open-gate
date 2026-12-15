"""Offline checks of archived S226 timing hypotheses. Private Unicorn RAM only."""
from hashlib import sha256
import json
from pathlib import Path
import struct
from s226_alt_profiles import shadow_table_32

from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_HOOK_CODE
from unicorn.arm_const import (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2,
    UC_ARM_REG_R3, UC_ARM_REG_R4, UC_ARM_REG_R5, UC_ARM_REG_R6, UC_ARM_REG_PC,
    UC_ARM_REG_SP, UC_ARM_REG_LR)

ROOT = Path(__file__).resolve().parents[2]
REPORTS = ROOT / "emulator/reports"
BASE, TABLE, SHADOW = 0x10020000, 0x11382F54, 0xD038EA00
TMP, SENTINEL = 0x80000000, 0x8000F000
WI = "11e4ec2479de6061ac94127063c8c6be94179c89a8d85e17549bec7c0fddd180"


def check(condition, message):
    if not condition:
        raise ValueError(message)


def run():
    image = (ROOT/"mv10/apps/out/usbw/EG1630WI.BIN").read_bytes()
    check(sha256(image).hexdigest() == WI, "WI revision")
    old = json.loads((REPORTS/"s226-evidence/alt_profiles.json").read_bytes())
    rows = old["minimal_32p_patch_verification"]
    patch = {int(r["address"],16):bytes.fromhex(r["patch_32p_hex"]) for r in rows}
    check(len(rows) == len(patch) == 17, "unexpected S226 revision")
    for row in rows:
        k = int(row["address"],16)-BASE
        check(bytes.fromhex(row["stock_hex"]) == image[k:k+row["size"]], "stock")
    history = json.loads((REPORTS/"s208-evidence/40a/undo-ram.json").read_bytes())
    hist = {int(x["address"],16):bytes.fromhex(x["new"]) for x in history}
    original = image[TABLE-BASE:TABLE-BASE+56]
    check(hist[SHADOW] == original[:16]+struct.pack("<II",40000,1000)+original[24:],
          "40a table")
    check(0x10120838 in hist and len(hist[SHADOW]) == 56, "40a journal")
    check(SHADOW not in patch and TABLE+16 in patch, "expected S226 uninitialized shadow")
    u = Uc(UC_ARCH_ARM,UC_MODE_THUMB)
    u.mem_map(BASE,(len(image)+4095)&~4095)
    u.mem_write(BASE,image)
    for a,n in ((TMP,0x10000),(0xC1816000,4096),(0xC288F000,4096),
                (0xC1F77000,4096),(0xC1F6A000,4096),(SHADOW&~4095,4096)):
        u.mem_map(a,n)
    reg,put = u.reg_read,u.reg_write
    def word(a):
        return struct.unpack("<I",u.mem_read(a,4))[0]
    def store(a,v):
        u.mem_write(a,struct.pack("<I",v))
    def execute(entry,stop,*args):
        put(UC_ARM_REG_SP,TMP+0xE000)
        put(UC_ARM_REG_LR,SENTINEL|1)
        for r,v in enumerate(args):
            put(UC_ARM_REG_R0+r,v)
        u.emu_start(entry|1,stop,count=500)
        check(reg(UC_ARM_REG_PC)==stop,"unexpected PC")
    def table_read(key):
        u.mem_write(0xC288FE6D,bytes([key]))
        store(TMP+0x28,32000)
        execute(0x102559D2,0x102559E4,TMP)
        return [reg(UC_ARM_REG_R2),reg(UC_ARM_REG_R1)]
    def duration():
        execute(0x10463A6A,0x10463AC0,32,2,TMP)
        n = reg(UC_ARM_REG_R0)+(reg(UC_ARM_REG_R1)<<32)
        d = reg(UC_ARM_REG_R2)+(reg(UC_ARM_REG_R3)<<32)
        return [n,d,n/d]
    def fps_code():
        put(UC_ARM_REG_R6,2)
        execute(0x10293620,0x1029364A)
        return reg(UC_ARM_REG_R0)
    def pcm32():
        # Synthetic context for the 32p 16-frame group. Exercise the
        # machine code up to the 64-bit division and the chunk helper.
        state = word(0x1027785C)
        store(state-0x40+4,32000)
        store(state-0x40+8,1000)
        store(state-0x40+0x12,16)
        store(word(0x104F5488)+0x10,1000)
        execute(0x104F50EE,SENTINEL)
        chunk = reg(UC_ARM_REG_R0)
        pairs=[]
        for count in (1,15,16,17,32,1920):
            store(state+0xA0,count)
            execute(0x102776A2,0x102776E6,TMP)
            n=reg(UC_ARM_REG_R0)+(reg(UC_ARM_REG_R1)<<32)
            d=reg(UC_ARM_REG_R2)+(reg(UC_ARM_REG_R3)<<32)
            check(n==1500*count*d and d==32000 and chunk==96000,"PCM arithmetic")
            pairs.append([count,n//d])
        return dict(group_bytes=chunk,picture_count_and_pairs=pairs)
    def timer(flag,override):
        u.mem_write(0xC18168A8,bytes(32))
        u.mem_write(TMP+0x64,bytes([flag,override,0,2]))
        put(UC_ARM_REG_R4,TMP)
        if flag and not override:
            execute(0x10276D34,0x10276DC0)
            return None
        # Skip the two external timer-reset / memset helpers. Observe timer arguments.
        execute(0x10276D34,0x100DE914)
        check(reg(UC_ARM_REG_R2)==0x1048CD8B and word(0xC18168AC)==0x10276B33,
              "callback addresses")
        ticks = word(reg(UC_ARM_REG_R1)+12)
        execute(0x1048CD8A,0x10172E60)
        check(reg(UC_ARM_REG_R1)==0x10,"unexpected event mask")
        return ticks
    def skip(u,pc,size,data):
        u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
    for addr in (0x100DE6A0,0x10173018):
        u.hook_add(UC_HOOK_CODE,skip,begin=addr,end=addr)
    def sample():
        return dict(rate=table_read(2),duration_operands_32_frames=duration(),
                    fps_code=fps_code(),timer_ticks=[timer(*v) for v in ((0,0),(1,0),(1,1))])
    stock = sample()
    u.mem_write(SHADOW,b"\x55"*56)
    for addr,data in patch.items():
        u.mem_write(addr,data)
        u.ctl_remove_cache(addr,addr+len(data))
    literal = sample()
    # Reconstruct a complete shadow in private memory. Restore the original ROM table.
    u.mem_write(TABLE,original)
    shadow = shadow_table_32(image)
    check(shadow == original[:16]+patch[TABLE+16]+original[24:], "shadow table differs")
    u.mem_write(SHADOW,shadow)
    corrected = sample()
    pcm=pcm32()
    dispatch=[]
    for mask,state in ((0x10,0),(0x10,1),(0x10,2),(0,1)):
        put(UC_ARM_REG_R4,TMP)
        put(UC_ARM_REG_R5,mask)
        store(TMP,state)
        expected = mask==0x10 and state in (1,2)
        execute(0x10276F0C,0x10276902 if expected else 0x10276F70)
        dispatch.append(dict(mask=mask,state=state,reached_10276902=expected))
    all_rates = [table_read(i) for i in range(7)]
    check(all_rates == [list(pair) for pair in struct.iter_unpack("<II",shadow)],"table indexing")
    check(stock["rate"]==[30000,1001] and stock["timer_ticks"]==[1668333,None,1668333]
          and stock["fps_code"]==29, "stock timing")
    check(literal["rate"]==[0x55555555]*2 and corrected["rate"]==[32000,1000]
          and corrected["timer_ticks"]==[1562500,None,1562500]
          and corrected["duration_operands_32_frames"]==[32000000,32000,1000]
          and corrected["fps_code"]==32, "candidate timing")
    gate = []
    for flag in [0,1,2]:
        u.mem_write(TMP,bytes(0x5000))
        store(TMP+12,TMP+0x100)
        store(TMP+0x130,1)
        store(TMP+0x238,TMP+0x1000)
        u.mem_write(TMP+0x34F9,bytes([flag]))
        stop = SENTINEL if flag==1 else 0x10275D68
        execute(0x100B2354,stop,TMP)
        gate.append(dict(context_24f9=flag,reached_10275d68=stop!=SENTINEL))
    return dict(wi=WI,stock_verified=len(rows),stock=stock,pcm_synthetic=pcm,
                literal_S226_with_55_sentinel=literal,private_shadow_56=corrected,
                table=all_rates,shadow_40a_bytes=len(hist[SHADOW]),
                touched_10120838_in_40a=hex(int.from_bytes(hist[0x10120838],"little")),
                not_in_40a=[hex(a) for a in patch if a not in hist and a!=TABLE+16],
                timer_flags_64_65=[[0,0],[1,0],[1,1]],callback_mask="0x10",gate=gate,
                synthetic_event_dispatch=dispatch,
                limits="Isolated WI branches only. RTOS event delivery, timer clock, real flags, "
                "MMIO, DDR bursts, PCM delivery, exposure rate and recording not verified. "
                "0x55 is synthetic initialized memory. No device access.")


if __name__ == "__main__":
    result=run()
    out=REPORTS/"s227-evidence/timing.json"
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(result,indent=2)+"\n",encoding="utf8")
    print(result)
