package main

// Host-test harness: stand-ins for device-side code that the trimmed file
// set does not link (fbdev presenter, MMIO word accessors, Bluetooth/menu
// helpers). The presentCamera copy mirrors lcd_diagnostic_linux.go for the
// yyuv/ui path, which is the only mode the golden tests use.

import (
	"errors"
	"fmt"
	"image"
	"os"
	"unsafe"
)

type screen struct {
	f                         *os.File
	w, h, stride, bytes, x, y int
	channels                  [4][2]uint32
	row                       []byte
	camera                    []byte
	cameraMode                string
	alphaOpaque               bool
}

func (s *screen) presentCamera(im *image.RGBA, mode, pattern string) error {
	if mode != "yyuv" || pattern != "ui" {
		return fmt.Errorf("harness: unsupported camera mode %q/%q", mode, pattern)
	}
	n := s.w * s.h * 2
	encodeMenuRect(s.row, im, im.Bounds(), nil)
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
	return nil
}

func (s *screen) present(im *image.RGBA) error {
	return errors.New("harness: fbdev present is not exercised here")
}

func read32(m []byte, off int) uint32   { return *(*uint32)(unsafe.Pointer(&m[off])) }
func reg32(m []byte, off int, v uint32) { *(*uint32)(unsafe.Pointer(&m[off])) = v }

func btTurnOn() error                     { return nil }
func btTurnOff() error                    { return nil }
func scanBluetooth() []string             { return nil }
func btIdleLines() []string               { return nil }
func padStatus() (string, string)         { return "", "" }
func connectPad(address string) error     { _ = address; return nil }
func btNote(format string, args ...any)   { _, _ = format, args }
