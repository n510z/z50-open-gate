package main

import (
	"encoding/binary"
	"fmt"
	"image"
	"os"
	"strings"
	"sync"
	"time"
)

type menuRenderer struct {
	base          *image.RGBA // native-resolution menu without the pointer
	lines         []string
	page          int
	point         image.Point
	mode, pattern string
}

const cursorHeight = 22

// LCD chroma is shared by horizontal pairs. Always restore both pixels.
func cursorBounds(p image.Point, bounds image.Rectangle) image.Rectangle {
	return image.Rect(p.X&^1, p.Y, (p.X+11+1)&^1, p.Y+cursorHeight).Intersect(bounds)
}

func copyLCDRect(dst, base []byte, width int, r image.Rectangle) {
	for y := r.Min.Y; y < r.Max.Y; y++ {
		i := (y*width + r.Min.X) * 2
		copy(dst[i:i+r.Dx()*2], base[i:i+r.Dx()*2])
	}
}

// Encode the unscaled menu or its cursor directly from native RGBA rows.
func encodeMenuRect(dst []byte, im *image.RGBA, r image.Rectangle, cursor *image.Point) {
	width := im.Rect.Dx()
	for y := r.Min.Y; y < r.Max.Y; y++ {
		offset := im.PixOffset(r.Min.X, y)
		i := (y*width + r.Min.X) * 2
		var lastPair uint64
		var lastOutput uint32
		for x := r.Min.X; x < r.Max.X; x += 2 {
			p := im.Pix[offset : offset+8]
			pair := binary.LittleEndian.Uint64(p)
			if cursor == nil && x != r.Min.X && pair == lastPair {
				binary.LittleEndian.PutUint32(dst[i:i+4], lastOutput)
				offset += 8
				i += 4
				continue
			}
			r0, g0, b0 := p[0], p[1], p[2]
			r1, g1, b1 := p[4], p[5], p[6]
			if cursor != nil {
				end := cursor.X + (y-cursor.Y)/2
				if x >= cursor.X && x <= end {
					r0, g0, b0 = accent.R, accent.G, accent.B
				}
				if x+1 >= cursor.X && x+1 <= end {
					r1, g1, b1 = accent.R, accent.G, accent.B
				}
			}
			y0, u0, v0 := lcdYCbCr(int(r0), int(g0), int(b0))
			y1, u1, v1 := lcdYCbCr(int(r1), int(g1), int(b1))
			dst[i], dst[i+1], dst[i+2], dst[i+3] = y0, y1, byte((int(u0)+int(u1)+1)/2), byte((int(v0)+int(v1)+1)/2)
			lastPair, lastOutput = pair, binary.LittleEndian.Uint32(dst[i:i+4])
			offset += 8
			i += 4
		}
	}
}

func (s *screen) drawCameraCursor(im *image.RGBA, p image.Point) {
	// Compose in normal RAM first. Only short, contiguous rows touch scanout memory.
	r := cursorBounds(p, im.Bounds())
	for y := r.Min.Y; y < r.Max.Y; y++ {
		var row [24]byte
		n := r.Dx() * 2
		start := (y*s.w + r.Min.X) * 2
		// Keep the background cache pristine while temporarily overlaying this row.
		copy(row[:n], s.row[start:start+n])
		one := image.Rect(r.Min.X, y, r.Max.X, y+1)
		encodeMenuRect(s.row, im, one, &p)
		copy(s.camera[start:start+n], s.row[start:start+n])
		copy(s.row[start:start+n], row[:n])
	}
}

func menuLineRect(i int) image.Rectangle {
	y := 216 + i*58
	return image.Rect(0, y, uiWidth, y+bodyText.height).Intersect(image.Rect(0, 0, uiWidth, uiHeight))
}

func paintCursor(im *image.RGBA, p image.Point) {
	for i := 0; i < cursorHeight; i++ {
		rect(im, p.X, p.Y+i, 1+i/2, 1, accent)
	}
}

func lcdSettings() (string, string, error) {
	b, err := os.ReadFile("/run/lcd-mode")
	if os.IsNotExist(err) {
		return "yyuv", "ui", nil
	}
	if err != nil {
		return "", "", err
	}
	fields := strings.Fields(string(b))
	if len(fields) != 2 {
		return "", "", fmt.Errorf("lcd-mode: expected FORMAT PATTERN")
	}
	return fields[0], fields[1], nil
}

var displayPerf struct {
	sync.Mutex
	frames, cursorFrames  uint64
	lastCursor, maxCursor time.Duration
}

func recordRender(cursorOnly bool, elapsed time.Duration) {
	displayPerf.Lock()
	defer displayPerf.Unlock()
	displayPerf.frames++
	if cursorOnly {
		displayPerf.cursorFrames++
		displayPerf.lastCursor = elapsed
		if elapsed > displayPerf.maxCursor {
			displayPerf.maxCursor = elapsed
		}
	}
}

func displayTiming() string {
	displayPerf.Lock()
	defer displayPerf.Unlock()
	return fmt.Sprintf("frames=%d cursor_frames=%d last_cursor_us=%d max_cursor_us=%d", displayPerf.frames, displayPerf.cursorFrames, displayPerf.lastCursor.Microseconds(), displayPerf.maxCursor.Microseconds())
}

func (m *menuRenderer) render(s *screen, d *desktop, refresh bool) error {
	start := time.Now()
	p := image.Pt(d.x, d.y)
	first := m.base == nil
	mode, pattern := m.mode, m.pattern
	var err error
	if s.camera != nil && (first || refresh) {
		mode, pattern, err = lcdSettings()
		if err != nil {
			return err
		}
	}
	full := first || m.page != d.page || mode != m.mode || pattern != m.pattern
	lines := m.lines
	if refresh || full {
		lines = d.pageLines()
	}
	native := s.camera != nil && mode == "yyuv" && pattern == "ui"
	contentChanged := full
	if full {
		m.base = d.background(lines)
	} else if refresh {
		for i := 0; i < max(len(lines), len(m.lines)); i++ {
			old, text := "", ""
			if i < len(m.lines) {
				old = m.lines[i]
			}
			if i < len(lines) {
				text = lines[i]
			}
			if old == text {
				continue
			}
			r := menuLineRect(i)
			if r.Empty() {
				continue
			}
			contentChanged = true
			rect(m.base, r.Min.X, r.Min.Y, r.Dx(), r.Dy(), bg)
			label(m.base, 25, r.Min.Y, bodyText, text, ink)
			if native {
				encodeMenuRect(s.row, m.base, r, nil)
				copyLCDRect(s.camera, s.row, s.w, r)
			}
		}
	}
	m.page, m.lines, m.mode, m.pattern = d.page, lines, mode, pattern
	if native {
		if full {
			if err := s.presentCamera(m.base, mode, pattern); err != nil {
				return err
			}
		} else if p != m.point {
			copyLCDRect(s.camera, s.row, s.w, cursorBounds(m.point, m.base.Bounds()))
		}
		s.drawCameraCursor(m.base, p)
	} else {
		im := image.NewRGBA(m.base.Bounds())
		copy(im.Pix, m.base.Pix)
		paintCursor(im, p)
		if s.camera != nil {
			err = s.presentCamera(im, mode, pattern)
		} else {
			err = s.present(im)
		}
		if err != nil {
			return err
		}
	}
	recordRender(native && !contentChanged && p != m.point, time.Since(start))
	m.point = p
	return nil
}
