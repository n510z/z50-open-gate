/* SPDX-License-Identifier: GPL-3.0-or-later
 * Z3D1. Node index = r + n*(g+n*b). Units = 1/65535, signed to
 * preserve excursions outside nominal gamut until AFTER interpolation. */
#ifndef Z50_CUBE3D_H
#define Z50_CUBE3D_H
#include <stdint.h>
typedef struct {
    uint32_t magic,n;
    int32_t lo[3],hi[3];
    int32_t rgb[][3];
} cube_t;
_Static_assert(sizeof(cube_t)==32,"cube ABI");

static int valid_header(const cube_t *c) {
    if (c->magic!=0x3144335a || c->n<2 || c->n>65) return 0;
    for (unsigned i=0;i<3;i++)
        if (c->lo[i]<-1048576 || c->hi[i]>1048576 || c->lo[i]>=c->hi[i]) return 0;
    return 1;
}
typedef struct { uint32_t frac,stride; } axis_t;
static inline void order(axis_t *x,axis_t *y) {
    if (x->frac < y->frac) { axis_t tmp=*x; *x=*y; *y=tmp; }
}
/* Each fraction is Q16 with 1.0 represented by 65536. Divide in two
 * stages for large domains so a Cortex-A7 needs no 64-bit division. */
static inline uint32_t fraction(unsigned rem,unsigned span) {
    if (span<=65535) return ((rem<<16)+span/2)/span;
    unsigned high=(rem<<8)/span;
    return (high<<8)+((((rem<<8)-high*span)<<8)+span/2)/span;
}
static inline void lookup3(const cube_t *c,uint16_t p[3]) {
    axis_t ax[3];
    unsigned offset=0, stride=1, n=c->n;
    for (unsigned i=0;i<3;i++) {
        int v=(int)p[i]-c->lo[i];
        unsigned width=c->hi[i]-c->lo[i];
        unsigned x=(v<0?0:(unsigned)v>width?width:(unsigned)v)*(n-1);
        unsigned low=x/width;
        if (low==n-1) low--;
        ax[i].frac=fraction(x-low*width,width);
        ax[i].stride=stride;
        offset+=low*stride;
        stride*=n;
    }
    order(&ax[0],&ax[1]); order(&ax[1],&ax[2]); order(&ax[0],&ax[1]);
    const int32_t (*a)[3]=c->rgb+offset;
    const int32_t (*b)[3]=a+ax[0].stride;
    const int32_t (*d)[3]=b+ax[1].stride;
    const int32_t (*e)[3]=d+ax[2].stride;
    for (unsigned k=0;k<3;k++) {
        int64_t y=(int64_t)(*a)[k]*(65536-ax[0].frac)
                 +(int64_t)(*b)[k]*(ax[0].frac-ax[1].frac)
                 +(int64_t)(*d)[k]*(ax[1].frac-ax[2].frac)
                 +(int64_t)(*e)[k]*ax[2].frac;
        p[k]=y<=0?0:y>=65535LL*65536?65535:(uint16_t)((y+32768)>>16);
    }
}
static void render3(const cube_t *c,uint16_t *pixels,unsigned count) {
    for (;count;count--,pixels+=3) lookup3(c,pixels);
}
#endif
