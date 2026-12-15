package main

import (
	_ "embed"
	"fmt"
	"image"
	"image/color"
	"os"
	"os/exec"
	"syscall"
	"time"
)

//go:embed lcd_reference.bin
var lcdReference []byte

// Console: write /run/lcd-mode FORMAT PATTERN
// FORMAT: yyuv, signed, rgb565, rgba. PATTERN: ui, bars, black, gray, white, or reference (YYUV only).
// The mode is volatile; reboot returns to the original YYUV startup sequence.
func (s *screen) presentCamera(im *image.RGBA, mode, pattern string) error {
	if mode != "yyuv" && mode != "signed" && mode != "rgb565" && mode != "rgba" {
		return fmt.Errorf("unknown LCD format %q", mode)
	}
	if pattern == "reference" && mode != "yyuv" {
		return fmt.Errorf("reference requires yyuv")
	}
	if pattern != "ui" && pattern != "reference" {
		colors := []color.RGBA{{0, 0, 0, 255}, {255, 255, 255, 255}, {255, 0, 0, 255}, {0, 255, 0, 255}, {0, 0, 255, 255}, {128, 128, 128, 255}, {255, 255, 0, 255}, {0, 255, 255, 255}}
		switch pattern {
		case "black":
			colors = colors[0:1]
		case "white":
			colors = colors[1:2]
		case "gray":
			colors = colors[5:6]
		case "bars":
		default:
			return fmt.Errorf("unknown LCD pattern %q", pattern)
		}
		im = image.NewRGBA(image.Rect(0, 0, 720, 480))
		for y := 0; y < 480; y++ {
			for x := 0; x < 720; x++ {
				im.SetRGBA(x, y, colors[x*len(colors)/720])
			}
		}
	}
	if pattern == "reference" {
		const colorBytes = 720 * 480 * 2
		if len(lcdReference) != colorBytes+720*480 {
			return fmt.Errorf("invalid reference frame size")
		}
		copy(s.camera[:colorBytes], lcdReference[:colorBytes])
		copy(s.camera[0x180000:], lcdReference[colorBytes:])
		s.alphaOpaque = false
	} else {
		n := s.w * s.h * 2
		if mode == "yyuv" && pattern == "ui" {
			encodeMenuRect(s.row, im, im.Bounds(), nil)
		} else {
			n = lcdEncodeFormat(s.row, s.w, s.h, im, mode)
		}
		// Keep A8 outside both the 16-bit and 32-bit colour buffers.
		if !s.alphaOpaque {
			var opaque [720]byte
			for i := range opaque {
				opaque[i] = 255
			}
			for y := 0; y < s.h; y++ {
				copy(s.camera[0x180000+y*s.w:], opaque[:s.w])
			}
			s.alphaOpaque = true
		}
		copy(s.camera[:n], s.row[:n])
	}
	if mode != s.cameraMode {
		cmd := exec.Command("/proc/self/exe", "lcd-mode", mode)
		if out, err := cmd.CombinedOutput(); err != nil {
			return fmt.Errorf("lcd mode: %w: %s", err, out)
		}
		s.cameraMode = mode
	}
	return nil
}

func cameraLCDMode(mode string) error {
	if !isZ50() {
		return fmt.Errorf("not a Nikon Z50")
	}
	format, order, stride, alpha := uint32(0x30001), uint32(0x02000301), uint32(1440), uint32(255)
	switch mode {
	case "yyuv", "signed":
	case "rgb565":
		format, order, alpha = 0x30003, 0x03020100, 255
	case "rgba":
		format, order, stride, alpha = 0x30000, 0x03000102, 2880, 255
	default:
		return fmt.Errorf("unknown LCD format")
	}
	f, err := os.OpenFile("/dev/mem", os.O_RDWR|os.O_SYNC, 0)
	if err != nil {
		return err
	}
	defer f.Close()
	m := lcdMMIO{f: f, pages: make(map[uint32][]byte)}
	defer func() {
		for _, p := range m.pages {
			syscall.Munmap(p)
		}
	}()
	writes := [][2]uint32{{0x20146100, 2}, {0x20146200, format}, {0x20146210, order}, {0x20146440, 0xdfc00000}, {0x201464c0, 0xdfd80000}, {0x20146500, stride}, {0x20146540, 720}, {0x20146880, alpha}, {0x20146100, 1}, {0x20145410, 0}}
	for _, w := range writes {
		if err = m.write(w[0], w[1]); err != nil {
			return err
		}
		// A USB command completed its MMIO readback before the next command.
		if _, err = m.read(w[0]); err != nil {
			return err
		}
		time.Sleep(2 * time.Millisecond)
	}
	// The first mode commit can report active frames while the panel stays black.
	// Repeat the five writes that made this same GUI visible on the camera.
	if mode == "yyuv" {
		for _, w := range [][2]uint32{{0x20146100, 2}, {0x20146200, format}, {0x20146880, alpha}, {0x20146100, 1}, {0x20145410, 0}} {
			time.Sleep(200 * time.Millisecond)
			if err = m.write(w[0], w[1]); err != nil {
				return err
			}
			if _, err = m.read(w[0]); err != nil {
				return err
			}
		}
	}
	return nil
}
