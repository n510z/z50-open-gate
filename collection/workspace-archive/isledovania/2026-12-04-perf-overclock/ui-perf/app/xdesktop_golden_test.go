package main

import (
	"bytes"
	"encoding/binary"
	"image"
	"os"
	"path/filepath"
	"testing"
)

// refModel reproduces the pre-optimization render semantics independently of
// production code: a full RGBA mirror, a YYUV staging shadow that starts as a
// full presentCamera encode, per-changed-row shadow updates, cursor-rect
// restore on move and the accent arrow composited from the mirror. The
// production fast path (direct Xvfb-to-YYUV, mirror only under the cursor)
// must leave the camera bytes identical to this model.
type refModel struct {
	rgba   *image.RGBA
	prev   []byte
	shadow []byte
	cam    []byte
	first  bool
	point  image.Point
}

func newRefModel() *refModel {
	return &refModel{
		rgba:   image.NewRGBA(image.Rect(0, 0, uiWidth, uiHeight)),
		shadow: make([]byte, uiWidth*uiHeight*2),
		cam:    make([]byte, uiWidth*uiHeight*2),
		first:  true,
	}
}

func (m *refModel) step(px []byte, stride int, p image.Point, scan bool) {
	if m.prev == nil {
		m.prev = make([]byte, stride*uiHeight)
	}
	moved := p != m.point
	damaged := m.first
	if scan || m.first {
		for y := 0; y < uiHeight; y++ {
			row := px[y*stride : y*stride+uiWidth*4]
			pr := m.prev[y*stride : y*stride+uiWidth*4]
			if !m.first && bytes.Equal(row, pr) {
				continue
			}
			copy(pr, row)
			dest := m.rgba.Pix[y*m.rgba.Stride:]
			for i := 0; i < uiWidth*4; i += 4 {
				dest[i], dest[i+1], dest[i+2], dest[i+3] = pr[i+2], pr[i+1], pr[i], 255
			}
			damaged = true
			if !m.first {
				one := image.Rect(0, y, uiWidth, y+1)
				encodeMenuRect(m.shadow, m.rgba, one, nil)
				copyLCDRect(m.cam, m.shadow, uiWidth, one)
			}
		}
	}
	if !damaged && !moved {
		return
	}
	cb := cursorBounds(p, m.rgba.Bounds())
	if m.first {
		encodeMenuRect(m.shadow, m.rgba, m.rgba.Bounds(), nil)
		copy(m.cam, m.shadow)
	} else if moved {
		copyLCDRect(m.cam, m.shadow, uiWidth, cursorBounds(m.point, m.rgba.Bounds()))
	}
	// drawCameraCursor composites the arrow straight into the camera rows.
	for y := cb.Min.Y; y < cb.Max.Y; y++ {
		encodeMenuRect(m.cam, m.rgba, image.Rect(cb.Min.X, y, cb.Max.X, y+1), &p)
	}
	m.point = p
	m.first = false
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
	defer harnessMunmap(frame.mapped)
	s := &screen{w: uiWidth, h: uiHeight, cameraMode: "yyuv", camera: make([]byte, 0x200000), row: make([]byte, uiWidth*uiHeight*4)}
	model := newRefModel()
	compare := func(step int) {
		t.Helper()
		if !bytes.Equal(model.cam, s.camera[:len(model.cam)]) {
			for i := range model.cam {
				if model.cam[i] != s.camera[i] {
					t.Fatalf("step %d: first differing camera byte %d: got %d want %d", step, i, s.camera[i], model.cam[i])
				}
			}
		}
	}
	apply := func() []byte {
		b, err := os.ReadFile(path)
		if err != nil {
			t.Fatal(err)
		}
		// Match openXFrame: the model wants the pixel plane, not the header.
		off := int(binary.BigEndian.Uint32(b)) + int(binary.BigEndian.Uint32(b[19*4:]))*12
		return b[off:]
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
		model.step(apply(), stride, p, true)
		compare(n)
	}
	if v := frame.rgba.RGBAAt(0, 0); v.R != 241 || v.G != 63 || v.B != 17 {
		t.Fatal("unexpected BGRX channel order", v)
	}
	// Move-only renders (scan=false) must keep the camera in sync too.
	for _, p := range []image.Point{{300, 200}, {299, 201}} {
		if err := frame.render(s, p, false); err != nil {
			t.Fatal(err)
		}
		model.step(apply(), stride, p, false)
		compare(4)
	}
	// The mirror is only guaranteed fresh inside the cursor rectangle now.
	cb := cursorBounds(image.Pt(299, 201), frame.rgba.Bounds())
	for y := cb.Min.Y; y < cb.Max.Y; y++ {
		for x := cb.Min.X; x < cb.Max.X; x++ {
			want := model.rgba.RGBAAt(x, y)
			if got := frame.rgba.RGBAAt(x, y); got != want {
				t.Fatalf("cursor-rect mirror at (%d,%d): got %v want %v", x, y, got, want)
			}
		}
	}
}
