package main

// Host benchmark: relative cost of the old two-step X-frame encoding (BGRA
// swap into RGBA mirror + encodeMenuRect) versus the new direct encoder
// (encodeXRows). Host is x86-64, so absolute numbers do not transfer to the
// Cortex-A7; the ratio shows how much work left the hot path.

import (
	"image"
	"image/color"
	"testing"
)

func benchFrame(b *testing.B, direct bool) {
	src := make([]byte, uiWidth*4)
	for i := 0; i < uiWidth; i++ {
		src[i*4], src[i*4+1], src[i*4+2] = byte(i), byte(i>>1), byte(255-i>>2)
	}
	im := image.NewRGBA(image.Rect(0, 0, uiWidth, uiHeight))
	dst := make([]byte, uiWidth*uiHeight*2)
	b.ResetTimer()
	for n := 0; n < b.N; n++ {
		for y := 0; y < uiHeight; y++ {
			if direct {
				encodeXRows(dst, (y*uiWidth)*2, src, len(src))
			} else {
				dest := im.Pix[y*im.Stride:]
				for i := 0; i < uiWidth*4; i += 4 {
					dest[i], dest[i+1], dest[i+2], dest[i+3] = src[i+2], src[i+1], src[i], 255
				}
				encodeMenuRect(dst, im, image.Rect(0, y, uiWidth, y+1), nil)
			}
		}
	}
}

func BenchmarkXFrameOldPath(b *testing.B)  { benchFrame(b, false) }
func BenchmarkXFrameNewPath(b *testing.B)  { benchFrame(b, true) }
func BenchmarkYCbCrOld(b *testing.B) {
	var out [3]byte
	for i := 0; i < b.N; i++ {
		for p := 0; p < 1000; p++ {
			r0, g0, b0 := color.RGBToYCbCr(byte(i), byte(i>>1), byte(i>>2))
			out = [3]byte{r0, g0, b0}
		}
	}
	_ = out
}

func BenchmarkYCbCrPair(b *testing.B) {
	var out [4]byte
	for i := 0; i < b.N; i++ {
		for p := 0; p < 500; p++ {
			out = rgbPair(i)
		}
	}
	_ = out
}

func rgbPair(i int) [4]byte {
	y0, y1, cb, cr := lcdYCbCrPair(i&0xff, (i>>1)&0xff, (i>>2)&0xff, (i>>3)&0xff, (i>>4)&0xff, (i>>5)&0xff)
	return [4]byte{y0, y1, cb, cr}
}
