package main

import "testing"

func TestCameraButtonReports(t *testing.T) {
	// Family, route, body length and key positions from keymap-e01-rx3.
	// That capture ends before the SPI checksum; supply a valid trailer.
	for bit, offset := range []int{0x2a, 0x2b, 0x2c, 0x2d, 0x52, 0x4b} {
		frame := [256]byte{0: 2, 1: 2, 2: 121, 8: 1, 12: 1, 23: 2, 252: 1, 253: 1}
		frame[offset] = 1
		frame[255] = 255
		for _, b := range frame[:255] {
			frame[255] -= b
		}
		if mask, ok := decodeCameraButtons(frame[:]); !ok || mask != 1<<bit {
			t.Fatalf("offset %x: mask %x valid %t", offset, mask, ok)
		}
		frame[offset] = 0
		if _, ok := decodeCameraButtons(frame[:]); ok {
			t.Fatal("accepted damaged frame")
		}
		frame[255]++
		if mask, ok := decodeCameraButtons(frame[:]); !ok || mask != 0 {
			t.Fatal("lost release")
		}
	}
}
