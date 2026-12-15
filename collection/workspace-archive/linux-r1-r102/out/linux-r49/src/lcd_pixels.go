package main

import "image"

// The stock GRIPO=0x02000301 selects bytes Y0,Y1,Cb,Cr, not YUYV.
// DCORE uses studio-range BT.601 YCbCr; chroma is shared by a pixel pair.
func lcdYCbCr(r, g, b int) (byte, byte, byte) {
	y := ((66*r + 129*g + 25*b + 128) >> 8) + 16
	u := ((-38*r - 74*g + 112*b + 128) >> 8) + 128
	v := ((112*r - 94*g - 18*b + 128) >> 8) + 128
	return byte(y), byte(u), byte(v)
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
