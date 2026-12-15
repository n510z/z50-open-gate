import struct
BASE=0x10020000
d=open(r'Z:\proshivka\emulator\firmware\extracted\z50-eg-stock.bin','rb').read()
end=0x10560000-BASE
pools={}
for i in range(0,end,4):
    v=struct.unpack_from('<I',d,i)[0]
    if 0x04200000<=v<=0x0420ffff or 0x00100000<=v<=0x001001ff: pools[BASE+i]=v
for off in range(0,end,2):
    hw=d[off]|d[off+1]<<8; a=BASE+off
    if hw>>11==0b01001:
        la=((a+4)&~3)+(hw&0xff)*4
        if la in pools: print(hex(a),'ldr =',hex(pools[la]))
    elif hw&0xff7f==0xf85f:
        hw2=d[off+2]|d[off+3]<<8; imm=hw2&0xfff
        la=((a+4)&~3)+(imm if hw&0x80 else -imm)
        if la in pools: print(hex(a),'ldr.w =',hex(pools[la]))
