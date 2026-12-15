package main

import (
	"encoding/binary"
	"image"
	"image/color"
	"math/rand"
	"testing"
)

// TestLCDYCbCrPairMatchesStdlib proves the pair encoder is bit-identical to
// the standard library path used before the optimization: two RGBToYCbCr
// calls plus the (u0+u1+1)/2 chroma average. Every (r,g) combination is
// checked with four blues and a spread of second pixels, which covers the
// cb/cr clamp corners (0/0, 255/255 and mixed averages); a random sweep of
// full pairs closes the remaining space.
func TestLCDYCbCrPairMatchesStdlib(t *testing.T) {
	steps := []int{0, 1, 7, 63, 127, 191, 255}
	for r := 0; r < 256; r++ {
		for g := 0; g < 256; g++ {
			for _, b := range [4]int{0, 85, 128, 255} {
				y0, u0, v0 := color.RGBToYCbCr(uint8(r), uint8(g), uint8(b))
				for _, d := range steps {
					r1, g1, b1 := (r+d)&0xff, (g*2+d)&0xff, (b^d)&0xff
					y1, u1, v1 := color.RGBToYCbCr(uint8(r1), uint8(g1), uint8(b1))
					want := [4]byte{y0, y1, byte((int(u0) + int(u1) + 1) / 2), byte((int(v0) + int(v1) + 1) / 2)}
					py0, py1, pcb, pcr := lcdYCbCrPair(r, g, b, r1, g1, b1)
					got := [4]byte{py0, py1, pcb, pcr}
					if got != want {
						t.Fatalf("pair (%d,%d,%d)+(%d,%d,%d): got %v want %v", r, g, b, r1, g1, b1, got, want)
					}
				}
			}
		}
	}
	rng := rand.New(rand.NewSource(20261204))
	for i := 0; i < 200000; i++ {
		c := [6]uint8{uint8(rng.Intn(256)), uint8(rng.Intn(256)), uint8(rng.Intn(256)),
			uint8(rng.Intn(256)), uint8(rng.Intn(256)), uint8(rng.Intn(256))}
		y0, u0, v0 := color.RGBToYCbCr(c[0], c[1], c[2])
		y1, u1, v1 := color.RGBToYCbCr(c[3], c[4], c[5])
		want := [4]byte{y0, y1, byte((int(u0) + int(u1) + 1) / 2), byte((int(v0) + int(v1) + 1) / 2)}
		py0, py1, pcb, pcr := lcdYCbCrPair(int(c[0]), int(c[1]), int(c[2]), int(c[3]), int(c[4]), int(c[5]))
		got := [4]byte{py0, py1, pcb, pcr}
		if got != want {
			t.Fatalf("random pair %v: got %v want %v", c, got, want)
		}
	}
}

// TestEncodeXRowsMatchesMenuEncoder checks the direct Xvfb BGRA encoder
// against the old two-step path: swap B,G,R into an RGBA image, then encode
// with encodeMenuRect. The pair-skip behaviour on constant runs is included.
func TestEncodeXRowsMatchesMenuEncoder(t *testing.T) {
	rng := rand.New(rand.NewSource(20261204))
	for caseIndex := 0; caseIndex < 64; caseIndex++ {
		const pixels = 720
		src := make([]byte, pixels*4)
		style := caseIndex % 4
		for x := 0; x < pixels; x++ {
			switch {
			case style == 0 || x < 8: // random
				for i := 0; i < 4; i++ {
					src[x*4+i] = byte(rng.Intn(256))
				}
			case style == 1: // flat run: pair-skip path
				v := byte(rng.Intn(256))
				src[x*4], src[x*4+1], src[x*4+2] = v, v, v
			case style == 2 && x%7 == 0: // occasional change inside flat run
				src[x*4], src[x*4+1], src[x*4+2] = byte(x), byte(x>>1), byte(x>>2)
			default: // smooth gradient (chroma averaging path)
				src[x*4], src[x*4+1], src[x*4+2] = byte(x*3), byte(x*5), byte(255 - x*2)
			}
		}
		ref := image.NewRGBA(image.Rect(0, 0, pixels, 1))
		for x := 0; x < pixels; x++ {
			ref.SetRGBA(x, 0, color.RGBA{src[x*4+2], src[x*4+1], src[x*4], 255})
		}
		want := make([]byte, pixels*2)
		encodeMenuRect(want, ref, ref.Bounds(), nil)
		got := make([]byte, pixels*2)
		encodeXRows(got, 0, src, len(src))
		for i := range want {
			if got[i] != want[i] {
				t.Fatalf("case %d byte %d: got %d want %d", caseIndex, i, got[i], want[i])
			}
		}
	}
}

// TestEncodeXRowsWordLayout guards the staging-row offset contract used by
// xFrame.render: writing at (x*2) lands the YYUV word for pixel pair x.
func TestEncodeXRowsWordLayout(t *testing.T) {
	src := make([]byte, 8)
	for i := range src {
		src[i] = byte(i)
	}
	dst := make([]byte, 8)
	encodeXRows(dst, 4, src, 8)
	r0, g0, b0 := int(src[2]), int(src[1]), int(src[0])
	r1, g1, b1 := int(src[6]), int(src[5]), int(src[4])
	y0, y1, cb, cr := lcdYCbCrPair(r0, g0, b0, r1, g1, b1)
	if binary.LittleEndian.Uint32(dst[4:]) != uint32(y0)|uint32(y1)<<8|uint32(cb)<<16|uint32(cr)<<24 {
		t.Fatalf("word misplaced: %v", dst)
	}
	if binary.LittleEndian.Uint32(dst[:4]) != 0 {
		t.Fatal("prefix clobbered")
	}
}
