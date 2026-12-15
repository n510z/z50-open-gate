"""Run the actual NKA on an emulated C2.60 ABI and interrupt its SD writer."""
import struct
import hashlib
import sys
import tempfile
from pathlib import Path
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_CODE
from unicorn.arm_const import (UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0,
                              UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3, UC_ARM_REG_SP)
from h264_trace import HEADER, read_run


def run(image_file, fail_at, playback_ends=False, table_address=0xc1806e60,
        ram_capture=False, cancel=False, never_play=False, long_clip=False):
    image = image_file.read_bytes()
    _, header, _, size, _, entry, reloc, count = struct.unpack_from("<IHHIIIII", image)
    base, api, stubs = 0xc8000000, 0xc7000000, 0xc7100000
    ram, key_table, ring = 0xc1000000, 0xc1d44788, 0xc1d44808
    client = 0xfb233f70
    inputs=(0x4000000,0xaea8a800,0x4000000,0xb2a8a800)
    y = 0xa3c98000
    c = y+8294400
    heap, timer, display = 0xca000000, 0x10036174, 0x20144000
    code = bytearray(image[header:header+size])
    for i in range(count):
        at, = struct.unpack_from("<I", code, reloc+4*i)
        addr, = struct.unpack_from("<I", code, at)
        struct.pack_into("<I", code, at, addr+base)
    cpu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    for addr, length in [(base,0x10000),(api,0x1000),(stubs,0x1000),(ram,0x1000),
                         (0xc1d44000,0x1000),(client&~4095,0x2000),(heap,0x10000),(0xcf000000,0x4000),
                         (0x102be000,4096),(0x1062b000,4096),(timer&~4095,4096),(display,0x4000)]:
        cpu.mem_map(addr,length)
    expected_pixels = bytearray()
    for plane,scale in ((y,1),(c,2)):
        for x,line in [(256,256),(960,640),(1920,1080),(3072,1600)]:
            address=plane+x+3840*(line//scale)
            cpu.mem_map(address&~4095,4096)
            chunk=bytes(range(len(expected_pixels),len(expected_pixels)+16))
            cpu.mem_write(address,chunk)
            expected_pixels.extend(chunk)
    cpu.mem_write(base,bytes(code))
    for bank in range(2):
        addr=inputs[bank*2+1]
        cpu.mem_map(addr&~4095,8192)
        cpu.mem_write(addr,bytes([0x65+bank])*128)
        cpu.mem_write(addr+4096,bytes([0xeb-bank])*32)
    cpu.mem_map(0x04280000,4096)
    cpu.mem_map(0x0426a000,4096)
    cpu.mem_write(0x0426a000,struct.pack("<I",0x1f))
    clock_window = list(range(100,121))
    cpu.mem_write(0x04280024,struct.pack("<21I",*clock_window))
    cpu.mem_map(0xc1806000,4096)
    cpu.mem_map(0xc1807000,4096)
    table = bytes(range(256)) * 16
    cpu.mem_write(0xc1806e60,table)
    cpu.mem_write(0xc1806d24,struct.pack("<2I",0x04281140,0x04281240))
    cpu.mem_map(0x04287000,4096)
    cpu.mem_write(0x0428700c,struct.pack("<I",0x3e))
    cpu.mem_map(0x04281000,4096)
    cpu.mem_write(0x04281038,struct.pack("<6I",1,2,3,4,5,6))
    cpu.mem_map(0x24070000,4096)
    cpu.mem_write(0x04280078,struct.pack("<5I",1,2,3,4,238))
    controls = (1, 0x50000000, 0xa4, 0x09032c00)
    for address, value in zip((0x04280024,0x04280034,0x04280074,0x04281030), controls):
        cpu.mem_write(address,struct.pack("<I",value))
    for offset,value in zip((0x4f0,0xc20,0xd08,0x4d4,0xf1c),(2,0,0xef86,8294400,13)):
        cpu.mem_write(0x24070000+offset,struct.pack("<I",value))

    def word(addr,value):
        cpu.mem_write(addr,struct.pack("<I",value))

    for addr, value in [(0x102bedb8,0x46024b16),(0x102bee14,ring),(0x1062b234,0x119e1d60),
                        (0x1062b280,0x119e1e20),(key_table,0x119e1d60),(key_table+4,ram),
                        (key_table+8,0x119e1e20),(key_table+12,ram+0x600),(ram+0x644,table_address),
                        (ram+8,1),(ram+12,client),(ram+0x8c,0xdead),
                        *[(client+0x8c+4*i,value) for i,value in enumerate(inputs)],
                        (client,ram+0x400),(client+8,ram+0x500),(client+0x10,1),
                        (ram+0x400,8294400),(ram+0x500,0x93000000),(ram+0x504,0x94000000),
                        (client+0x14,y),(ram+0x64,12441600),(ram+0x68,y),(ram+0x6c,c)]:
        word(addr,value)
    fields = ("version size malloc free memcpy bzero cache_clean_inval cache_clean cache_inval "
              "tk_cre_tsk tk_sta_tsk tk_dly_tsk tk_ext_tsk tk_exd_tsk file_path file_open "
              "file_read file_write file_close settings_get buttons disp_lcd keymap keymap_count "
              "log stop_request touch").split()
    values = dict(version=1,size=len(fields)*4,stop_request=api+0x200,disp_lcd=display)
    names = {}
    for i,name in enumerate(fields):
        address = stubs+16*i
        word(api+4*i,values.get(name,address))
        word(address,0xe12fff1e)
        names[address] = name
    clock_ms = 0
    selected = ""
    files = {"HC00.BIN":HEADER.pack(0x31444348,1,152,0,0)}
    closed = []
    end_ms = 25000 if long_clip else 4500
    def playback_state():
        client_live = not never_play and clock_ms >= 2000 and (not playback_ends or clock_ms < end_ms)
        # The client disappears before PD1 and the gates return to idle.
        powered = client_live or (not never_play and playback_ends and end_ms <= clock_ms < end_ms+1000)
        word(ram+8, int(client_live))
        word(0x0428700c, 0x3e if powered else 0x3c)
        word(0x04280080, 3 if powered else 0x1c3)
    if ram_capture:
        playback_state()

    def service(mu,addr,size,unused):
        nonlocal clock_ms,selected
        a,b,c,d = [mu.reg_read(r) for r in (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3)]
        if addr == timer:
            word(a+4,clock_ms)
            mu.reg_write(UC_ARM_REG_PC,mu.reg_read(UC_ARM_REG_LR))
            return
        name = names[addr]
        if ram_capture and name.startswith("file_"):
            assert playback_ends and not never_play and not cancel and clock_ms >= end_ms+3750, (name,clock_ms)
        result = 0
        if name == "malloc":
            result = heap+0x6000 if a==4116 else heap
        elif name == "bzero":
            mu.mem_write(a,bytes(b))
        elif name == "tk_dly_tsk":
            clock_ms += a
            if ram_capture:
                playback_state()
                if cancel and clock_ms>=3000:
                    word(api+0x200,1)
            elif playback_ends and clock_ms>=600:
                word(ram+8,0)
            slot = (clock_ms//100)%32
            word(ring+128,slot)
            word(ring+4*slot,0x800)
        elif name == "file_path":
            selected = bytes(mu.mem_read(b,20)).split(bytes(1))[0].decode("ascii")[3:]
        elif name == "file_open":
            result = 0x04390080 if (selected in files if b==0 else selected not in files) else 0
        elif name == "file_write":
            length = c//2 if selected == fail_at else c
            files[selected] = bytes(mu.mem_read(b,length))
            word(d,length)
        elif name == "file_close":
            closed.append(selected)
        mu.reg_write(UC_ARM_REG_R0,result)

    cpu.hook_add(UC_HOOK_CODE,service,begin=stubs,end=stubs+len(fields)*16-1)
    cpu.hook_add(UC_HOOK_CODE,service,begin=timer,end=timer)
    cpu.reg_write(UC_ARM_REG_SP,0xcf003ff0)
    cpu.reg_write(UC_ARM_REG_LR,stubs+0xfe0)
    cpu.reg_write(UC_ARM_REG_R0,api)
    cpu.emu_start(base+entry,stubs+0xfe0,count=20000000)
    assert cpu.reg_read(UC_ARM_REG_PC)==stubs+0xfe0
    assert cpu.reg_read(UC_ARM_REG_R0)==(0xfffffffb if fail_at else 0)
    assert files["HC00.BIN"]==HEADER.pack(0x31444348,1,152,0,0)
    if ram_capture:
        if not playback_ends or cancel or never_play:
            assert set(files)=={"HC00.BIN"} and not closed
            print("PASS: no SD calls while active, cancelled or awaiting playback")
            return
        assert set(files)=={"HC00.BIN","HC01.BIN"} and closed.count("HC01.BIN")==1
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"HC01.BIN"
            path.write_bytes(files["HC01.BIN"])
            if fail_at:
                try:
                    read_run(path)
                except ValueError:
                    print("PASS: truncated final write rejected")
                    return
                raise AssertionError("short write accepted")
            result=read_run(path)
        assert result["completion"]=="finished" and 3<=result["samples"]<=48
        if long_clip:
            assert result["samples"]==48
        assert result["pixel_signatures"]==[hashlib.sha256(expected_pixels).hexdigest()]
        assert any(s["phase"]=="frame" and s["words_80024_80034_80074_81030"]==controls
                   for s in result["clock_controls"])
        if "clock_windows" in result:
            clock_window[0],clock_window[4],clock_window[20]=controls[:3]
            assert any(s["phase"]=="frame" and s["words_80024_to_80074"]==tuple(clock_window)
                       and s["status_426a000"]==0x1f for s in result["clock_windows"])
        print("PASS: deferred single file,",result["samples"],"validated samples")
        return
    assert set(files)==set(closed)
    with tempfile.TemporaryDirectory() as tmp:
        for name, data in files.items():
            (Path(tmp)/name).write_bytes(data)
        result = read_run(Path(tmp)/"HC01.BIN")
    if playback_ends:
        assert 3500<=result["span_ms"]<=3700 and result["samples"]<50, result
    else:
        assert result["samples"]==(12 if fail_at == "H01P0002.BIN" else 542), result
    assert result["completion"]==("partial" if fail_at == "H01P0002.BIN" else "finished")
    assert bool(result["warnings"])==bool(fail_at)
    assert result["stock_size_y_c"]==[(12441600,y,c)]
    assert 0x800 in result["sampled_raw_irqs"]
    assert result["stock_input_words"]==[inputs]
    if table_address != 0xc1806e60 or fail_at == "H01TABLE.BIN":
        assert result["patch_ram"] is None
    else:
        assert result["patch_ram"]["matches_active_row"]
        assert result["patch_ram"]["sha256"] == hashlib.sha256(table).hexdigest()
    active = [s for s in result["clock_and_codec_states"] if s["phase"]=="frame"]
    assert len(active)==1 and active[0]["clock_78_to_88"]==(1,2,3,4,238)
    resources=[s for s in result["resource_states"] if s["phase"]=="frame"]
    assert len(resources)==1 and resources[0]["group2_aliases"]==(0x04281140,0x04281240)
    assert resources[0]["domain_status"]==0x3e and resources[0]["status_1038_to_104c"]==(1,2,3,4,5,6)
    assert active[0]["codec_4f0_c20_d08_4d4_f1c"]==(2,0,0xef86,8294400,13)
    assert any(s["phase"]=="frame" and s["words_80024_80034_80074_81030"]==controls
               for s in result["clock_controls"])
    assert result["stream_prefixes"]==[(i,(bytes([0x65+i])*128).hex(),
                                            (bytes([0xeb-i])*32).hex()) for i in range(2)]
    assert len(result["decoder_setups"]) == 1
    setup = result["decoder_setups"][0]
    assert setup["params"] == (8294400, *([0]*11))
    assert setup["work_words"] == (0x93000000, 0x94000000) and setup["bank_count"] == 1
    assert result["client_bank_table_words"][0][0]==y
    assert result["pixel_signatures"]==[hashlib.sha256(expected_pixels).hexdigest()]
    print(result["completion"], result["samples"], "samples")


if __name__ == "__main__":
    if "--ram" in sys.argv[2:]:
        image=Path(sys.argv[1])
        for options in ({}, {"long_clip":True}, {"cancel":True}, {"never_play":True}):
            run(image,None,playback_ends=True,ram_capture=True,**options)
        run(image,None,ram_capture=True)
        run(image,"HC01.BIN",playback_ends=True,ram_capture=True)
        sys.exit(0)
    for failure in (None, "H01P0002.BIN"):
        run(Path(sys.argv[1]),failure)
    run(Path(sys.argv[1]),None,playback_ends=True)
    run(Path(sys.argv[1]),"H01TABLE.BIN",playback_ends=True)
    run(Path(sys.argv[1]),None,playback_ends=True,table_address=0xdead0000)
