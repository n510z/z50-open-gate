// SPDX-License-Identifier: GPL-3.0-or-later
// Z50 YA, explicit APPS invocation only. Read each S112 block twice. No other sensor addresses.
#include "z50.h"
#define U32(a) (*(volatile const uint32_t*)(a))
#define DRIVE 0xc9700000u
#define CAL 0xc9868000u
#define ROWS 1920u
#define BLOCK 0x5860u
#define SIZE (32u+ROWS+8*BLOCK)
static char path[]="A:\\SNP00001.LOG";
static const unsigned offsets[]={0xae3c0,0xb3c20,0xb9480,0xbece0,0xc4540,0xc9da0,0xcf600,0xd4e60};
static int idle(const app_api_t *a) {
    return !*a->stop_request && !U32(0xc24df5f4) && !*(volatile const uint8_t*)0xc18c0609
        && !a->settings_get(0x158e) && U32(0xc18faf48)==DRIVE && U32(0xc18faf4c)==CAL;
}
static int stable(const app_api_t *a, uint8_t *to, uint8_t *scratch, const void *src, unsigned len){
    if(!idle(a))return 0;
    a->memcpy(to,src,len);
    if(!idle(a))return 0;
    a->memcpy(scratch,src,len);
    for(unsigned i=0;i<len;i++)if(to[i]!=scratch[i])return 0;
    return 1;
}
int32_t sensor_main(const app_api_t *a,uint32_t argc,const char *arg) {
    (void)argc;(void)arg;
    if ((uintptr_t)a!=0x11e17aac || a->version!=1 || a->size!=108 ||
        U32(0x11e1fb9c)!=0x32205a58 || (uintptr_t)a->file_open!=0x11e12b9d ||
        (uintptr_t)a->file_close!=0x11e12bc9 || (uintptr_t)a->stop_request!=0xd0395ee4) return -1;
    if (!idle(a))return -2;
    for (unsigned i=1;;i++) {
        if(i>99 || !idle(a))return -3;
        path[9]='0'+i/10;path[10]='0'+i%10;
        z50_file_t f;
        if(!z50_open_read(a,&f,path))break;
        a->file_close(&f);
    }
    uint32_t *p=a->malloc(SIZE+BLOCK,0);
    if(!p)return -4;
    int rc=-5;
    p[0]=0x31504e53;p[1]=SIZE;p[2]=24;p[3]=80;p[4]=8;p[5]=BLOCK;p[6]=0;p[7]=2;
    uint8_t *data=(uint8_t*)(p+8);
    uint8_t *scratch=(uint8_t*)p+SIZE;
    if(!stable(a,data,scratch,(const void*)(DRIVE+0x8d0),ROWS))goto done;
    const uint16_t *rows=(const uint16_t *)data;
    if(rows[13*40+9]!=5600||rows[13*40+12]!=3174||rows[21*40+12]!=3728)goto done;
    for(unsigned i=0;i<8;i++) {
        if(!idle(a))goto done;
        if(!stable(a,data+ROWS+i*BLOCK,scratch,(const void*)(CAL+offsets[i]),BLOCK))goto done;
    }
    for(unsigned i=0;i<(SIZE-32);i++)p[6]=(p[6]^data[i])*16777619u;
    if(!idle(a))goto done;
    rc=z50_save(a,path,p,SIZE)?0:-6;
done:
    a->free(p);
    return rc;
}
