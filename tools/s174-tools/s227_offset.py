"""S227: test the WI AVC consumer with a staged queue, no camera/firmware writes.

The bridge from the descriptor to the queue is synthetic. It uses the relative
addresses predicted by S226. Offset zero has NOT been demonstrated on real IIP.
"""
import json
import struct
from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_LR, UC_ARM_REG_R0
from s198_refs import (Context, RAM, ROOT, REPORTS, WI, checked, STEP, REF0, REF1,
                       REFS, CFG, GLOBAL, MMIO, PRM, replace)
from s226_alt_profiles import replay_encoder_input_select, require


def consumer(image, cfg, w, h, pitch, pairs):
    """S198 fixture with an explicit plane queue and the 0x438/43C consumer."""
    src = bytearray(image)
    replace(src, STEP, "<I", (0xBDD800,), ((REF1-REF0) & 0xFFFFFFFF,))
    c = Context(bytes(src))
    for addr, size in ((CFG-0x28,0x400),(GLOBAL,0x100),(PRM,0x20000),(MMIO,0x2000)):
        c.map(addr,size)
    c.write(CFG,struct.pack("<8I",*cfg))
    c.write(CFG-0x14,struct.pack("<BBHHHII",0,3,3,15,0,144000000,144000000))
    c.word(PRM,0x314D5250)
    c.word(PRM+4,4)
    c.word(0xD0395EC4,0x3154474F)
    c.write(PRM+0xBE0,struct.pack("<2I",w,h))
    c.write(PRM+0x400,struct.pack("<2H",w,h))
    alloc = iter((RAM,RAM+0x1000,RAM+0x2000))
    queue = [struct.pack("<HHIHHIHH",w,h,y,pitch,0,uv,pitch,0) for y,uv in pairs]
    writes = []

    def hook(u,pc,size,data):
        if pc in (0x10293704,0x104D5EA4):
            u.reg_write(UC_ARM_REG_PC,0x1029310F if pc == 0x10293704 else 0x104D5EAD)
            return
        result = 0
        if pc == 0x1036B60C:
            result = next(alloc)
        elif pc == 0x10293A48 and queue:
            c.write(u.reg_read(UC_ARM_REG_R0),queue.pop(0))
            result = 1
        elif pc == 0x10172E60:
            raise ValueError("WI error branch")
        u.reg_write(UC_ARM_REG_R0,result)
        u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))

    def observe(u,access,addr,size,value,data):
        writes.append((addr-MMIO,value))

    for pc in (0x10293704,0x104D5EA4,0x102BF608,0x1036B60C,0x10172DCE,0x10172DB0,
               0x10293A48,0x10172E60):
        c.u.hook_add(UC_HOOK_CODE,hook,begin=pc,end=pc)
    c.u.hook_add(UC_HOOK_MEM_WRITE,observe,begin=MMIO,end=MMIO+0x1fff)
    c.call(0x102935DC)
    ctx = c.read_word(GLOBAL+0x2C)
    require(c.read_word(ctx+8)==REFS and struct.unpack("<HH",c.u.mem_read(RAM+2,4))==(w,h),
            "unexpected context")
    require(c.call(0x10293114,(1,1))==1 and not queue,"input consumption")
    frame = c.read_word(ctx+12)
    length = c.read_word(REFS+12)
    require(length==pitch*h*3//2,"unexpected size")
    c.call(0x102AB3D6,(ctx,1,0))
    regs = dict(writes)
    require(regs[0x480] == (0x40000000|pitch) and [regs[0x404],regs[0x408]]==[REF0,REF1],
            "unexpected pitch/refs")
    writes.clear()
    c.call(0x102AB2FA,(1,0,frame,0),limit=5000)
    values = [v for reg,v in writes if reg==0x43c]
    order = (2,0,1)  # WI programs one triplet with the last picture first.
    require(values==[n for index in order for n in pairs[min(index,len(pairs)-1)]],
            f"MMIO input mismatch {values} {pairs}")
    return dict(input_bytes=length, reg480=hex(regs[0x480]),order=order,reg43c=[hex(v) for v in values])


def run():
    image = bytes(checked(ROOT/"mv10/apps/out/usbw/EG1630WI.BIN",WI))
    source = REPORTS/"s208-evidence/guard1/during.json"
    cfg = [int(s,16) for s in json.loads(source.read_bytes())["movie_cfg"][:8]]
    pools = {}
    for name in ("s208-evidence/guard1","s209-evidence/guard3","s210-evidence/mid","s214-evidence/take25"):
        p = json.loads((REPORTS/name/"expanded.json").read_bytes())["pools"]
        pools[name] = dict(ring=p["45"][1:3],secondary_slot=p["46"][3])
    base, capacity = pools["s214-evidence/take25"]["ring"]
    require(all(p["ring"]==[0x8af00000,0x25464000] for p in pools.values()),"unexpected pool")
    cases = []
    for w,h,x,pitch in [(3840,2560,128,3984),(3936,2624,128,4080),(3984,2656,0,3984),
                        (4096,2176,0,4096),(4096,2704,0,4096),(4096,2736,0,4096),
                        (4176,2176,128,4320),(4176,2784,128,4320)]:
        r = replay_encoder_input_select(image,w,h,offset_x=x,pitch=pitch,buf_h=h+16,ring_base=base)
        slot = r["slot_bytes"]
        delta = r["delta_uv"]
        count = capacity//slot
        pairs = [(int(r["y_addr"],16)+i*slot+x,int(r["uv_addr"],16)+i*slot+x) for i in range(3)]
        require(delta==((pitch*(h+20)+255)&~255) and pairs[0][0]==base+x,"offset mismatch")
        margin = pitch-x-w
        y_free = delta-(x+pitch*(h-1)+w)
        uv_free = slot-(delta+x+pitch*(h//2-1)+w)
        require(min(margin,y_free,uv_free)>=0 and count*slot<=capacity<(count+1)*slot,"bounds")
        item = dict(width=w,height=h,pitch=pitch,x=x,slot=slot,ring_capacity_slots=count,
                    ring_slack_40=capacity-40*slot,row_margin=margin,
                    unchanged_qemu_x128_row_margin=pitch-128-w,
                    y_tail=y_free,uv_tail=uv_free,ratio_3_2=(2*w==3*h),
                    maxfs_52_fit=w*h//256<=36864)
        item.update(consumer(image,cfg,w,h,pitch,pairs))
        if x == 0:
            # Negative control: a stale +128 crosses the intended row boundary.
            # The consumer only sees addresses. It cannot validate the origin.
            shifted = [(y+128,uv+128) for y,uv in pairs]
            stale = consumer(image,cfg,w,h,pitch,shifted)
            require(stale["reg480"]==item["reg480"] and margin-128<0,
                    "negative control changed")
            item["invalid_plus128_still_forwarded"] = stale["reg43c"]
        if w in (3840,3936):
            archive = ("s208-evidence/guard1/during.json" if w==3840
                       else "s210-evidence/mid/stop-avc.json")
            old = json.loads((REPORTS/archive).read_bytes())
            ring = [int(v,16) for v in old["regions_2d"][0]]
            require(old["coded"]==[w,h] and ring[1:5]==[base,count*slot,slot,count],
                    "archived slot geometry mismatch")
            seen = {}
            for key in ("input3","input5"):
                words = [int(v,16) for v in old[key]]
                require(words[0]==3,"three entries expected")
                seen[key] = []
                for n in range(1,10,3):
                    length,y,uv = words[n:n+3]
                    index,off = divmod(y-base,slot)
                    require(length==item["input_bytes"] and 0<=index<count
                            and off==x and uv-y==delta, "archived input mismatch")
                    seen[key].append(index)
            item.update(archive=archive,slot_indices=seen)
            if w==3936:
                # Second argument of 0x10293114 is 1, bypassing the queue
                # depth precheck. The final two pops explicitly return zero.
                y = base+seen["input3"][0]*slot+x
                short = consumer(image,cfg,w,h,pitch,[(y,y+delta)])
                item["single_input_reg43c"] = short["reg43c"]
                require(short["reg43c"]==[hex(y),hex(y+delta)]*3,"fallback mismatch")
        cases.append(item)
        print(w,h,count,item["reg480"],item["ring_slack_40"],flush=True)
    return dict(wi=WI,snapshots=pools,cases=cases,scope="Unicorn WI descriptor + synthetic queue + native "
                "0x102935DC,0x10293114,0x102AB3D6,0x102AB2FA. No actual IIP/AVC DMA, REC or STOP.")


if __name__=="__main__":
    out = REPORTS/"s227-evidence/offset.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(run(),indent=2)+"\n",encoding="utf8")
