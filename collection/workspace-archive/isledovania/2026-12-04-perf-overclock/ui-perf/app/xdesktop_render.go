package main

// Host-test harness copy of xdesktop_linux.go: only the frame pipeline that
// the golden test exercises (openXFrame / needsScan / render / syncXCursor).
// The desktop session, image assembly and Wi-Fi control code stay in the
// full file on Z:; they are not referenced by these unit tests.

import (
	"bytes"
	"encoding/binary"
	"fmt"
	"image"
	"os"
	"sync/atomic"
	"time"
)

var xAvailable, xVisible atomic.Bool
var xStarting atomic.Bool
var xFrames = make(chan *xFrame, 1)

type xFrame struct {
	mapped, pixels, previous []byte
	stride                   int
	rgba                     *image.RGBA
	point                    image.Point
	first                    bool
	lastDamage               time.Time
	damage                   *os.File
	generation               uint32
	lastSweep                time.Time
	input                    *os.File
}

func openXFrame(path string) (*xFrame, error) {
	f, err := os.Open(path)
	if err != nil {
		return nil, err
	}
	defer f.Close()
	info, err := f.Stat()
	if err != nil {
		return nil, err
	}
	if info.Size() < 100 || info.Size() > 8<<20 {
		return nil, fmt.Errorf("unexpected XWD size %d", info.Size())
	}
	data, err := harnessMmap(f.Fd(), 0, int(info.Size()))
	if err != nil {
		return nil, err
	}
	word := func(i int) int { return int(binary.BigEndian.Uint32(data[i*4:])) }
	stride := word(12)
	offset := int64(word(0)) + int64(word(19))*12
	if word(1) != 7 || word(2) != 2 || word(4) != uiWidth || word(5) != uiHeight || word(7) != 0 || word(11) != 32 || word(14) != 0xff0000 || word(15) != 0xff00 || word(16) != 0xff || stride < uiWidth*4 || stride > 8192 || offset < 100 || offset+int64(stride*uiHeight) > int64(len(data)) {
		harnessMunmap(data)
		return nil, fmt.Errorf("unsupported or incomplete Xvfb screen header")
	}
	pixels := data[int(offset) : int(offset)+stride*uiHeight]
	return &xFrame{mapped: data, pixels: pixels, previous: make([]byte, len(pixels)), stride: stride, rgba: image.NewRGBA(image.Rect(0, 0, uiWidth, uiHeight)), first: true}, nil
}

func (f *xFrame) send(op string, x, y int) {
	if f.input != nil {
		fmt.Fprintf(f.input, "%s %d %d\n", op, x, y)
	}
}

// The generation is a hint. Periodic full comparisons also recover from a
// stopped observer or a window drawn without an XDamage notification.
func (f *xFrame) needsScan(now time.Time) bool {
	if f.damage == nil || f.first {
		return true
	}
	var raw [4]byte
	if _, err := f.damage.ReadAt(raw[:], 0); err != nil {
		f.damage.Close()
		f.damage = nil
		return true
	}
	generation := binary.LittleEndian.Uint32(raw[:])
	if generation == f.generation && now.Sub(f.lastSweep) < 350*time.Millisecond {
		return false
	}
	f.generation, f.lastSweep = generation, now
	return true
}

func (f *xFrame) render(s *screen, p image.Point, scan bool) error {
	start := time.Now()
	moved := p != f.point
	if moved || f.first {
		f.send("move", p.X, p.Y)
	}
	damaged := f.first
	if scan || f.first {
		for y := 0; y < uiHeight; y++ {
			row := f.pixels[y*f.stride : y*f.stride+uiWidth*4]
			prev := f.previous[y*f.stride : y*f.stride+len(row)]
			if !f.first && bytes.Equal(row, prev) {
				continue
			}
			// Trim unchanged blocks on both ends. Keep pairs aligned because
			// two LCD pixels share their chroma samples.
			left, right := 0, len(row)
			if !f.first {
				for right-left >= 32 && bytes.Equal(prev[left:left+32], row[left:left+32]) {
					left += 32
				}
				for right-left >= 32 && bytes.Equal(prev[right-32:right], row[right-32:right]) {
					right -= 32
				}
			}
			copy(prev[left:right], row[left:right])
			damaged = true
			if s.camera != nil && !f.first {
				// Straight from Xvfb BGRA bytes to the YYUV staging row and
				// scanout: no RGBA mirror pass on the full frame. f.rgba is
				// only kept fresh where the cursor is composited (below).
				encodeXRows(s.row, (y*s.w+left/4)*2, prev[left:], right-left)
				copyLCDRect(s.camera, s.row, s.w, image.Rect(left/4, y, right/4, y+1))
			} else {
				dest := f.rgba.Pix[y*f.rgba.Stride:]
				for i := left; i < right; i += 4 {
					dest[i], dest[i+1], dest[i+2], dest[i+3] = prev[i+2], prev[i+1], prev[i], 255
				}
			}
		}
	}
	if damaged {
		f.lastDamage = start
	}
	if !damaged && !moved {
		return nil
	}
	if s.camera != nil {
		if f.first {
			if err := s.presentCamera(f.rgba, "yyuv", "ui"); err != nil {
				return err
			}
		} else {
			if moved {
				copyLCDRect(s.camera, s.row, s.w, cursorBounds(f.point, f.rgba.Bounds()))
			}
			// The arrow is composited from f.rgba, and the fast path no longer
			// mirrors the whole screen there: refresh just this rectangle from
			// the live Xvfb bytes first.
			syncXCursor(f.rgba, p, f.pixels, f.stride)
		}
		s.drawCameraCursor(f.rgba, p)
	} else {
		im := image.NewRGBA(f.rgba.Bounds())
		copy(im.Pix, f.rgba.Pix)
		paintCursor(im, p)
		if err := s.present(im); err != nil {
			return err
		}
	}
	recordRender(!damaged && moved, time.Since(start))
	f.point = p
	f.first = false
	return nil
}

// syncXCursor refreshes f.rgba inside the cursor rectangle from the live
// Xvfb bytes. The fast path encodes straight from Xvfb BGRA to YYUV and no
// longer keeps a full RGBA mirror, but drawCameraCursor still composites
// the pointer arrow from f.rgba.
func syncXCursor(im *image.RGBA, p image.Point, src []byte, stride int) {
	r := cursorBounds(p, im.Bounds())
	left, right := r.Min.X*4, r.Max.X*4
	for y := r.Min.Y; y < r.Max.Y; y++ {
		dest := im.Pix[y*im.Stride+left : y*im.Stride+right]
		row := src[y*stride:]
		for i := 0; i+3 < len(dest); i += 4 {
			dest[i], dest[i+1], dest[i+2], dest[i+3] = row[left+i+2], row[left+i+1], row[left+i], 255
		}
	}
}
