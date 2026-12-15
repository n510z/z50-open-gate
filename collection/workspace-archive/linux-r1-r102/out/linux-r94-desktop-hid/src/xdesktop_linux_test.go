package main

import (
	"bytes"
	"encoding/binary"
	"image"
	"os"
	"path/filepath"
	"syscall"
	"testing"
)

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
	for n, p := range []image.Point{{5, 14}, {uiWidth - 1, uiHeight - 1}, {100, 30}} {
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
		if err := frame.render(s, p); err != nil {
			t.Fatal(err)
		}
		if v := frame.rgba.RGBAAt(0, 0); v.R != 241 || v.G != 63 || v.B != 17 {
			t.Fatal("unexpected BGRX channel order", v)
		}
		im := image.NewRGBA(frame.rgba.Bounds())
		copy(im.Pix, frame.rgba.Pix)
		paintCursor(im, p)
		want := make([]byte, uiWidth*uiHeight*2)
		lcdEncode(want, uiWidth, uiHeight, im)
		if !bytes.Equal(want, s.camera[:len(want)]) {
			t.Fatalf("frame %d differs from full native encoding", n)
		}
	}
}
