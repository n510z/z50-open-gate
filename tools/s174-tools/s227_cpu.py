"""Run the WI task monitor formatter on controlled counters. No physical CPU samples."""
import hashlib
import json
from pathlib import Path
import struct

from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_HOOK_CODE, UC_HOOK_INTR
from unicorn.arm_const import (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2,
    UC_ARM_REG_R3, UC_ARM_REG_R12, UC_ARM_REG_SP, UC_ARM_REG_PC, UC_ARM_REG_LR)

ROOT=Path(__file__).resolve().parents[2]
BASE, RAM, END = 0x10020000, 0x80000000, 0x8000F000
WI="11e4ec2479de6061ac94127063c8c6be94179c89a8d85e17549bec7c0fddd180"


def require(cond,reason):
    if not cond:
        raise ValueError(reason)


def probe(image):
    require(hashlib.sha256(image).hexdigest()==WI,"unexpected WI")
    u=Uc(UC_ARCH_ARM,UC_MODE_THUMB)
    u.mem_map(BASE,(len(image)+4095)&~4095)
    u.mem_write(BASE,image)
    u.mem_map(RAM,65536)
    u.mem_map(0xC1800000,4096)
    reg,put=u.reg_read,u.reg_write
    def words(addr,*v):
        u.mem_write(addr,struct.pack("<"+"I"*len(v),*v))
    def read(addr,n):
        return list(struct.unpack("<"+"I"*n,u.mem_read(addr,4*n)))
    # Synthetic records: the first two are deliberately nonzero. They
    # should be skipped, regardless of their hypothetical share of CPU time.
    tasks={1:(1,100,100),2:(2,100,100),3:(1,87,38),4:(2,401,100),
           5:(0,13,7),6:(1,0,0),7:(0,1007,10),8:(3,10,10)}
    samples=[]
    calls=[]
    words(RAM,*tasks.keys())
    pointer=read(0x101AB62C,1)[0]
    require(pointer==0xc1800468,"monitor state")
    words(pointer+16,5000)
    def intercept(u,addr,size,data):
        if addr==0x101aae78:
            words(reg(UC_ARM_REG_R0),RAM)
            put(UC_ARM_REG_R0,len(tasks))
        elif addr==0x101aaffe:
            fmt=reg(UC_ARM_REG_R0)
            if fmt in (0x101ab714,0x101ab744):
                tid=reg(UC_ARM_REG_R2)
                core=reg(UC_ARM_REG_R3) if fmt==0x101ab714 else 0
                units,frac=read(reg(UC_ARM_REG_SP)+(4 if core else 0),2)
                samples.append(dict(task=tid,group=core,percent=units+frac/100))
        put(UC_ARM_REG_PC,reg(UC_ARM_REG_LR))
    def service(u,intr,data):
        code=reg(UC_ARM_REG_R12)
        tid,out,clr=map(reg,(UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2))
        if code==0x801f0200:
            words(tid,0,6000)
            words(out,0)
        elif code==0x80180200:
            info=RAM+0x200+32*tid
            words(out,info,20)
            words(info+16,tasks[tid][0])
        elif code==0x801a0300:
            calls.append([tid,clr])
            words(out,*tasks[tid][1:])
        elif code==0x802e0300:
            u.mem_write(clr,b"TESTTASK")
        else:
            raise ValueError(hex(code))
        put(UC_ARM_REG_R0,0)
    for target in (0x101aae78,0x101aaffe):
        u.hook_add(UC_HOOK_CODE,intercept,begin=target,end=target)
    u.hook_add(UC_HOOK_INTR,service)
    put(UC_ARM_REG_SP,END-64)
    put(UC_ARM_REG_LR,END|1)
    u.emu_start(0x101ab475,END,count=100000)
    require(reg(UC_ARM_REG_PC)==END and read(pointer+16,1)==[6000],"monitor did not finish")
    require(calls==[[3,1],[6,1],[4,1],[5,1],[7,1]],"task filter / clear flag")
    require([(v["task"],v["group"],v["percent"])for v in samples]==
            [(3,1,12.5),(4,2,50.1),(5,0,2.0),(7,0,100.0)],"percentage arithmetic")
    return dict(wi=WI,monitor="0x101ab474",formatter="0x101ab3fc",duration_ms=1000,
                tasks_synthetic=tasks,td_inf_tsk_id_clr=calls,synthetic_output=samples,
                scope="WI scheduler API responses, task list and console mocked. "
                      "Synthetic test only. This run cannot measure real CPU occupancy.")


if __name__=="__main__":
    result=probe((ROOT/"mv10/apps/out/usbw/EG1630WI.BIN").read_bytes())
    target=ROOT/"emulator/reports/s227-evidence/cpu_monitor.json"
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text(json.dumps(result,indent=2)+"\n","utf8")
    print(result["synthetic_output"])
