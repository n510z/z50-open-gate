"""Boot the packaged observer against the Nikon app ABI with synthetic GEVG jobs."""
from pathlib import Path
import struct
import sys

from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_CODE, UC_PROT_READ
from unicorn.arm_const import (UC_ARM_REG_PC, UC_ARM_REG_LR, UC_ARM_REG_SP,
                              UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3)
from gevg_trace import decode, decode_pairs


def exercise(image, rom, scenario):
    cpu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    image_base, api, services, heap = 0xc8000000, 0xc7000000, 0xc7100000, 0xca000000
    timer, pool, display = 0x10036174, 0xcd81e8c0, 0x20144000
    end = services + 0xfe0
    def put(address, value):
        cpu.mem_write(address, struct.pack("<I", value))
    _, header, _, length, _, entry, reloc, count = struct.unpack_from("<IHHIIIII", image)
    code = bytearray(image[header:header+length])
    for i in range(count):
        at, = struct.unpack_from("<I", code, reloc+4*i)
        struct.pack_into("<I", code, at, image_base+struct.unpack_from("<I", code, at)[0])
    for addr, size in [(image_base, 65536), (api,4096), (services,4096),
                       (heap,0xc0000), (0xcf000000,0x4000), (timer & ~4095,4096)]:
        cpu.mem_map(addr,size)
    for addr in [0x10526000,0x101d9000]:
        cpu.mem_map(addr,4096,UC_PROT_READ)
        cpu.mem_write(addr,rom[addr-0x10020000:addr-0x10020000+4096])
    if scenario == "wrong-build": put(0x10526f10,0)
    for addr in [0xc1801000,0xc1806000,0xc1901000,0xc1d36000,0x04280000,
                 0x04281000,0x04301000,pool & ~4095]:
        cpu.mem_map(addr,4096,UC_PROT_READ)
    cpu.mem_map(display,0x4000,UC_PROT_READ)
    cpu.mem_write(image_base,bytes(code))
    put(0xc1806d14,0x04281100)
    put(0xc1806d18,0x04281200)
    put(0xc1d36abc,pool)
    for slot in range(2):
        job = pool+slot*0x74+12
        put(job,1<<8)
        put(job+0x24,pool+0x400)
        put(job+0x28,4)
        put(job+0x2c,0x20180000 if scenario=="no-pair" else pool+0x480)
        put(job+0x30,4)
    put(pool+0x400,0x1a2f006)
    put(pool+0x480,0x1a6f004)
    fields = ("version size malloc free memcpy bzero cache_ci cache_clean cache_inval "
              "create start delay exit exd path open read write close settings buttons "
              "lcd keys keycount log stop touch").split()
    values = dict(version=1,size=len(fields)*4,lcd=display,stop=api+0x200)
    handlers = {}
    for i, name in enumerate(fields):
        address = services+16*i
        put(api+i*4,values.get(name,address))
        handlers[address] = name
        put(address,0xe12fff1e)
    clock, selected, allocated = 0, "", 0
    files = {"GV00.BIN":b"prior run"}
    def service(mu, addr, size, unused):
        nonlocal clock, selected, allocated
        a,b,c,d = [mu.reg_read(r) for r in
                   (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3)]
        result = 0
        if addr == timer:
            put(a+4,clock)
        else:
            name = handlers[addr]
            if name == "malloc":
                result = heap + allocated
                allocated += (a+7) & ~7
                assert 0 < a and allocated <= 0xc0000
            elif name == "bzero": mu.mem_write(a,bytes(b))
            elif name == "delay":
                clock += a
                if clock >= 5000:
                    put(0xc1d36ab4, (clock//500)%2)
                    put(0x04301210,2)
                    put(pool+0x484,clock//500)
                if scenario == "stop" and clock>=1000: put(api+0x200,1)
            elif name == "path":
                selected=bytes(mu.mem_read(b,20)).split(b"\0")[0].decode()[3:]
            elif name == "open":
                if b == 0: result=0x04390080 if selected in files else 0
                else:
                    assert selected not in files
                    result=0x04390080
            elif name == "write":
                short = (scenario=="short-write" and "RUN" in selected or
                         scenario=="short-cmd" and "CMD" in selected)
                n=c-1 if short else c
                files[selected]=bytes(mu.mem_read(b,n))
                put(d,n)
            elif name not in ("close","free","cache_clean"):
                raise AssertionError(name)
        mu.reg_write(UC_ARM_REG_R0,result)
        mu.reg_write(UC_ARM_REG_PC,mu.reg_read(UC_ARM_REG_LR))
    for lo,hi in [(services,services+16*(len(fields)-1)),(timer,timer)]:
        cpu.hook_add(UC_HOOK_CODE,service,begin=lo,end=hi)
    cpu.reg_write(UC_ARM_REG_SP,0xcf003ff0)
    cpu.reg_write(UC_ARM_REG_LR,end)
    cpu.reg_write(UC_ARM_REG_R0,api)
    cpu.emu_start(image_base+entry,end,count=15000000)
    assert cpu.reg_read(UC_ARM_REG_PC)==end
    assert files["GV00.BIN"]==b"prior run"
    rc=cpu.reg_read(UC_ARM_REG_R0)
    if scenario=="wrong-build":
        assert rc==0xfffffffe and len(files)==1
    else:
        assert decode(files["GV01.BIN"])["status"]=="started"
        data=files["GV01RUN.BIN"]
        if scenario=="short-write":
            assert rc==0xfffffffb
            try: decode(data)
            except ValueError: pass
            else: raise AssertionError("accepted truncated capture")
        elif scenario=="short-cmd":
            assert rc==0xfffffffb and decode(data)["status"]=="complete"
            try: decode_pairs(files["GV01CMD.BIN"])
            except ValueError: pass
            else: raise AssertionError("accepted truncated command capture")
        else:
            out=decode(data)
            pairs=decode_pairs(files["GV01CMD.BIN"])
            assert rc==0 and out["status"]==("stopped" if scenario=="stop" else "complete")
            assert out["phases"]["first_5_seconds"]["consecutive_descriptor_changes"]==0
            if scenario=="complete":
                phase=out["phases"]["remaining_time"]
                assert out["version"]==3 and phase["stable_slot_samples"]==phase["samples"]
                assert phase["consecutive_descriptor_changes"]>0
                assert phase["irq_sample_hits_129_130_131"][0]>0
                assert phase["distinct_command_prefixes"][1]>1
                assert pairs["pairs"]==8
                assert all(ch["parsed"] for p in pairs["records"] for ch in p["channels"])
            if scenario=="no-pair": assert pairs["pairs"]==0
    print("PASS",scenario)


if __name__=="__main__":
    image,rom=(Path(p).read_bytes() for p in sys.argv[1:])
    for scenario in ("complete","stop","short-write","short-cmd","no-pair","wrong-build"):
        exercise(image,rom,scenario)
