package main

import (
	"bytes"
	"image"
	"image/color"
	"testing"
)

func TestLCDColors(t *testing.T) {
	for _, c := range []struct{ rgb, yuv [3]byte }{
		{[3]byte{0, 0, 0}, [3]byte{16, 128, 128}},
		{[3]byte{255, 255, 255}, [3]byte{235, 128, 128}},
		{[3]byte{255, 0, 0}, [3]byte{82, 90, 240}},
		{[3]byte{0, 255, 0}, [3]byte{144, 54, 34}},
		{[3]byte{0, 0, 255}, [3]byte{41, 240, 110}},
	} {
		y, u, v := lcdYCbCr(int(c.rgb[0]), int(c.rgb[1]), int(c.rgb[2]))
		if [3]byte{y, u, v} != c.yuv {
			t.Fatalf("%v => %v", c.rgb, [3]byte{y, u, v})
		}
	}
}

func TestLCDPackingAndStride(t *testing.T) {
	// Nonzero bounds and a subimage exercise source stride and origin.
	parent := image.NewRGBA(image.Rect(0, 0, 8, 8))
	im := parent.SubImage(image.Rect(2, 3, 4, 5)).(*image.RGBA)
	im.SetRGBA(2, 3, color.RGBA{255, 0, 0, 255})
	im.SetRGBA(3, 3, color.RGBA{0, 0, 255, 255})
	im.SetRGBA(2, 4, color.RGBA{255, 255, 255, 255})
	im.SetRGBA(3, 4, color.RGBA{0, 0, 0, 255})
	dst := bytes.Repeat([]byte{0xaa}, 12)
	lcdEncode(dst[:8], 2, 2, im)
	want := []byte{82, 41, 165, 175, 235, 16, 128, 128, 0xaa, 0xaa, 0xaa, 0xaa}
	if !bytes.Equal(dst, want) {
		t.Fatalf("%v != %v", dst, want)
	}
	large := make([]byte, 720*480*2)
	lcdEncode(large, 720, 480, im)
	if !bytes.Equal(large[:4], []byte{82, 82, 90, 240}) || !bytes.Equal(large[len(large)-4:], []byte{16, 16, 128, 128}) {
		t.Fatal("scaling corners")
	}
}
