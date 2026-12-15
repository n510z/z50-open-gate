package main

import (
	"encoding/binary"
	"image"
	"image/color"
)

// The stock GRIPO=0x02000301 selects bytes Y0,Y1,Cb,Cr, not YUYV.
// Stock GRY2R has unity Y gain (0x40), not studio-range 1.164 gain;
// use full-range BT.601. Chroma is shared by a pixel pair.
func lcdYCbCr(r, g, b int) (byte, byte, byte) {
	return color.RGBToYCbCr(byte(r), byte(g), byte(b))
}

// lcdYCbCrPair converts a horizontal pixel pair into one YYUV word. The
// arithmetic is bit-identical to two color.RGBToYCbCr calls plus the chroma
// averaging used by encodeMenuRect (checked against the reference by
// TestLCDYCbCrPairMatchesStdlib); it exists so one function call and no
// bounds checks cover both pixels of a pair.
func lcdYCbCrPair(r0, g0, b0, r1, g1, b1 int) (byte, byte, byte, byte) {
	// Same fixed-point constants and clamps as image/color.RGBToYCbCr.
	// 19595+38470+7471 == 65536 keeps y in [0,255]; -11056-21712+32768 == 0
	// and 32768-27440-5328 == 0 bound cb/cr, so uint8() handles the clamps.
	y0 := (19595*r0 + 38470*g0 + 7471*b0 + 1<<15) >> 16
	y1 := (19595*r1 + 38470*g1 + 7471*b1 + 1<<15) >> 16
	cb := -11056*r0 - 21712*g0 + 32768*b0 + 257<<15
	if uint32(cb)&0xff000000 == 0 {
		cb >>= 16
	} else {
		cb = ^(cb >> 31)
	}
	cb1 := -11056*r1 - 21712*g1 + 32768*b1 + 257<<15
	if uint32(cb1)&0xff000000 == 0 {
		cb1 >>= 16
	} else {
		cb1 = ^(cb1 >> 31)
	}
	cr := 32768*r0 - 27440*g0 - 5328*b0 + 257<<15
	if uint32(cr)&0xff000000 == 0 {
		cr >>= 16
	} else {
		cr = ^(cr >> 31)
	}
	cr1 := 32768*r1 - 27440*g1 - 5328*b1 + 257<<15
	if uint32(cr1)&0xff000000 == 0 {
		cr1 >>= 16
	} else {
		cr1 = ^(cr1 >> 31)
	}
	u0, u1 := int(uint8(cb)), int(uint8(cb1))
	v0, v1 := int(uint8(cr)), int(uint8(cr1))
	return uint8(y0), uint8(y1), byte((u0 + u1 + 1) / 2), byte((v0 + v1 + 1) / 2)
}

// encodeXRows converts n bytes of an Xvfb BGRA row (little-endian 32bpp
// ZPixmap: B,G,R,reserved) into YYUV starting at dstOff in the staged
// output row. n must be a multiple of 8: chroma is shared by pixel pairs.
// Repeated input pairs reuse the previous output word, which keeps flat
// background rows at two operations per 8 pixels.
func encodeXRows(dst []byte, dstOff int, src []byte, n int) {
	var lastPair uint64
	var lastOut uint32
	for i := 0; i < n; i += 8 {
		pair := binary.LittleEndian.Uint64(src[i:])
		if i != 0 && pair == lastPair {
			binary.LittleEndian.PutUint32(dst[dstOff:], lastOut)
			dstOff += 4
			continue
		}
		b0, g0, r0 := src[i], src[i+1], src[i+2]
		b1, g1, r1 := src[i+4], src[i+5], src[i+6]
		y0, y1, cb, cr := lcdYCbCrPair(int(r0), int(g0), int(b0), int(r1), int(g1), int(b1))
		word := uint32(y0) | uint32(y1)<<8 | uint32(cb)<<16 | uint32(cr)<<24
		binary.LittleEndian.PutUint32(dst[dstOff:], word)
		lastPair, lastOut = pair, word
		dstOff += 4
	}
}

func lcdEncode(dst []byte, width, height int, im *image.RGBA) {
	b := im.Bounds()
	for y := 0; y < height; y++ {
		for x := 0; x < width; x += 2 {
			p := im.PixOffset(b.Min.X+x*b.Dx()/width, b.Min.Y+y*b.Dy()/height)
			q := im.PixOffset(b.Min.X+(x+1)*b.Dx()/width, b.Min.Y+y*b.Dy()/height)
			y0, u0, v0 := lcdYCbCr(int(im.Pix[p]), int(im.Pix[p+1]), int(im.Pix[p+2]))
			y1, u1, v1 := lcdYCbCr(int(im.Pix[q]), int(im.Pix[q+1]), int(im.Pix[q+2]))
			i := (y*width + x) * 2
			dst[i], dst[i+1] = y0, y1
			dst[i+2] = byte((int(u0) + int(u1) + 1) / 2)
			dst[i+3] = byte((int(v0) + int(v1) + 1) / 2)
		}
	}
}

func lcdEncodeFormat(dst []byte, width, height int, im *image.RGBA, mode string) int {
	if mode == "yyuv" || mode == "signed" {
		lcdEncode(dst, width, height, im)
		if mode == "signed" {
			for i := 0; i < width*height*2; i += 4 {
				dst[i+2] ^= 128
				dst[i+3] ^= 128
			}
		}
		return width * height * 2
	}
	b := im.Bounds()
	bytes := 2
	if mode == "rgba" {
		bytes = 4
	}
	for y := 0; y < height; y++ {
		for x := 0; x < width; x++ {
			p := im.PixOffset(b.Min.X+x*b.Dx()/width, b.Min.Y+y*b.Dy()/height)
			i := (y*width + x) * bytes
			if bytes == 4 {
				copy(dst[i:i+4], im.Pix[p:p+4])
				dst[i+3] = 255
			} else {
				v := (uint16(im.Pix[p]>>3) << 11) | (uint16(im.Pix[p+1]>>2) << 5) | uint16(im.Pix[p+2]>>3)
				dst[i], dst[i+1] = byte(v), byte(v>>8)
			}
		}
	}
	return width * height * bytes
}
