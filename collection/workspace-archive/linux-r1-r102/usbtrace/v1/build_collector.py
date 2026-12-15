from pathlib import Path
import json,sys
r=Path(r'Z:\proshivka\линукс\usbtrace');m=json.loads((r/'out/manifest.json').read_text())
pa=int(m['ring_pa'],16);size=m['ring_bytes'];signature=int.from_bytes(bytes.fromhex(m['edits'][0]['replacement_hex'])[4:8],'little')
s=r'''/* USBTRACE1 collector. No live MMIO probing or firmware modification. */
#include <stdint.h>
#include "z50_text.h"
#define RING @PA@u
#define SIZE @SIZE@u
static void show(const app_api_t *api,const char *msg) {
 z50_osd_t s;if(!z50_osd(api,&s))return;
 text_line(&s,0,0," USBTRACE 1 SAVE",TEXT_COLUMNS,z50_yuv_pair(255,255,255),z50_yuv_pair(0,0,60));
 text_line(&s,0,2,msg,TEXT_COLUMNS,z50_yuv_pair(255,220,0),z50_yuv_pair(0,0,60));
 z50_osd_flush(api,&s);
}
int32_t trace_main(const app_api_t *api,uint32_t argc,const char *arg) {
 (void)argc;(void)arg;int32_t rc=-1;
 volatile uint32_t *h=(volatile uint32_t *)RING;
 if(*(volatile uint32_t *)0x10053888u!=@SIGN@u) {show(api,"NEED USBTRACE1 FIRMWARE");}
 else if(h[0]!=0x31525455u || h[3]!=1u || h[4]!=128u || h[5]!=1280u || h[6]!=SIZE || h[7]!=RING) {show(api,"INVALID TRACE HEADER");}
 else {
  h[2]=1;__asm__ volatile("dmb sy" ::: "memory");api->tk_dly_tsk(200);
  if(z50_save(api,"A:\\USBTRC.BIN",(const void *)RING,SIZE)) {show(api,"SAVED USBTRC.BIN");rc=0x600d;}
  else {show(api,"SAVE FAILED - RETRY APP");rc=-2;}
 }
 for(uint32_t i=0;i<900u && !*api->stop_request;i++) {
  if(z50_keys(api)&Z50_MENU) { break; }
  api->tk_dly_tsk(33);
 }
 return rc;
}
'''.replace('@PA@',hex(pa)).replace('@SIZE@',str(size)).replace('@SIGN@',hex(signature))
(r/'collector.c').write_text(s,encoding='utf-8')
sys.path.insert(0,r'Z:\proshivka\emulator\tools');import build_nka as b
b.APPS['usbtrace']=([r/'collector.c'],'trace_main','USBTRACE')
data,info=b.build_app('usbtrace');(r/'out/SNAKE.NKA').write_bytes(data);print(info)
