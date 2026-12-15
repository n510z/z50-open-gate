package main

import (
	"bytes"
	"crypto/sha256"
	"encoding/binary"
	"image"
	"os"
	"path/filepath"
	"syscall"
	"testing"
	"time"
)

func TestDesktopBlockVerification(t *testing.T) {
	data := make([]byte, (3<<20)+777)
	data[len(data)-1] = 0xca
	var index []byte
	for pos := 0; pos < len(data); pos += 1 << 20 {
		h := sha256.Sum256(data[pos:min(pos+1<<20, len(data))])
		index = append(index, h[:]...)
	}
	path := filepath.Join(t.TempDir(), "base")
	check := func(b []byte, accept bool) {
		t.Helper()
		if err := os.WriteFile(path, b, 0600); err != nil {
			t.Fatal(err)
		}
		f, err := os.Open(path)
		if err != nil {
			t.Fatal(err)
		}
		defer f.Close()
		if err := verifyDesktopBlocks(f, int64(len(data)), index); (err == nil) != accept {
			t.Fatalf("size=%d err=%v", len(b), err)
		}
	}
	check(data, true)
	check(data[:len(data)-1], false)
	check(append(data, 0), false)
	data[1<<20] ^= 1
	check(data, false)
}

func TestIWSSIDRoundTrip(t *testing.T) {
	for in, want := range map[string]string{
		`\xd0\x94\xd0\xbe\xd0\xbc`: "Дом",
		`a\x5cx20`:                 `a\x20`,
		`\x20guest\x20`:            " guest ",
		`\xff\x00`:                 "\xff\x00",
	} {
		if got := decodeIWSSID(in); got != want {
			t.Errorf("%q: got %q want %q", in, got, want)
		}
	}
}

func TestXDesktopNativeRowsAndPointer(t *testing.T) {
	const stride = uiWidth*4 + 16
	const start = 108 + 12*256
	data := make([]byte, start+stride*uiHeight)
	for i, v := range map[int]int{0: 108, 1: 7, 2: 2, 4: uiWidth, 5: uiHeight, 11: 32, 12: stride, 14: 0xff0000, 15: 0xff00, 16: 0xff, 19: 256} {
		binary.BigEndian.PutUint32(data[i*4:], uint32(v))
	}
	for i := start; i+3 < len(data); i += 4 {
		data[i], data[i+1], data[i+2] = 17, 63, 241
	}
	path := filepath.Join(t.TempDir(), "Xvfb_screen0")
	if err := os.WriteFile(path, data, 0600); err != nil {
		t.Fatal(err)
	}
	frame, err := openXFrame(path)
	if err != nil {
		t.Fatal(err)
	}
	defer syscall.Munmap(frame.mapped)
	s := &screen{w: uiWidth, h: uiHeight, cameraMode: "yyuv", camera: make([]byte, 0x200000), row: make([]byte, uiWidth*uiHeight*4)}
	var snapshot []byte
	ref := image.NewRGBA(image.Rect(0, 0, uiWidth, uiHeight))
	compare := func(p image.Point, scan bool) {
		t.Helper()
		if scan {
			bytes, err := os.ReadFile(path)
			if err != nil {
				t.Fatal(err)
			}
			snapshot = bytes[start:]
		}
		for y := 0; y < uiHeight; y++ {
			for x := 0; x < uiWidth; x++ {
				i, j := y*stride+x*4, y*ref.Stride+x*4
				ref.Pix[j], ref.Pix[j+1], ref.Pix[j+2], ref.Pix[j+3] = snapshot[i+2], snapshot[i+1], snapshot[i], 255
			}
		}
		paintCursor(ref, p)
		want := make([]byte, uiWidth*uiHeight*2)
		lcdEncode(want, uiWidth, uiHeight, ref)
		if !bytes.Equal(want, s.camera[:len(want)]) {
			t.Fatalf("native camera scanout differs from full reference at %v (scan=%t)", p, scan)
		}
	}
	for n, p := range []image.Point{{5, 14}, {uiWidth - 1, uiHeight - 1}, {100, 30}, {100, 31}} {
		if n == 2 {
			w, err := os.OpenFile(path, os.O_WRONLY, 0)
			if err != nil {
				t.Fatal(err)
			}
			_, err = w.WriteAt([]byte{255, 0, 0, 0}, int64(start+stride*20+15*4))
			w.Close()
			if err != nil {
				t.Fatal(err)
			}
		}
		if err := frame.render(s, p, true); err != nil {
			t.Fatal(err)
		}
		compare(p, true)
	}
	if v := frame.rgba.RGBAAt(0, 0); v.R != 241 || v.G != 63 || v.B != 17 {
		t.Fatal("unexpected BGRX channel order", v)
	}
	// Move-only renders (scan=false) must keep the camera in sync too.
	for _, p := range []image.Point{{300, 200}, {299, 201}} {
		if err := frame.render(s, p, false); err != nil {
			t.Fatal(err)
		}
		compare(p, false)
	}
	// Move while the scan is partway through a window redraw. A later
	// slice must preserve the cursor and commit the last row as well.
	frame.scanBudget = time.Nanosecond
	p := image.Pt(67, uiHeight-20)
	w, err := os.OpenFile(path, os.O_WRONLY, 0)
	if err != nil {
		t.Fatal(err)
	}
	_, err = w.WriteAt([]byte{9, 17, 235, 0}, int64(start+(uiHeight-1)*stride+68*4))
	w.Close()
	if err != nil {
		t.Fatal(err)
	}
	if err := frame.render(s, p, true); err != nil || frame.nextRow == 0 {
		t.Fatalf("expected an incomplete first slice: %v", err)
	}
	p.X++
	for frame.nextRow != 0 {
		if err := frame.render(s, p, false); err != nil {
			t.Fatal(err)
		}
	}
	compare(p, true)
}
