package main

import (
	"image"
	"image/color"
)

// The stock GRIPO=0x02000301 selects bytes Y0,Y1,Cb,Cr, not YUYV.
// Stock GRY2R has unity Y gain (0x40), not studio-range 1.164 gain;
// use full-range BT.601. Chroma is shared by a pixel pair.
func lcdYCbCr(r, g, b int) (byte, byte, byte) {
	return color.RGBToYCbCr(byte(r), byte(g), byte(b))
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
