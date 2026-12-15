package main

import "encoding/binary"

// Offsets from the Z50 family-2 frame in the E-01 camera captures.
var cameraButtons = [...]struct {
	offset int
	code   uint16
}{{0x2a, 106}, {0x2b, 105}, {0x2c, 103}, {0x2d, 108}, {0x52, 28}, {0x4b, 15}}

func decodeCameraButtons(frame []byte) (byte, bool) {
	if len(frame) != 256 || frame[0] != 2 || binary.LittleEndian.Uint16(frame[2:4]) != 121 || frame[8] != 1 {
		return 0, false
	}
	var sum, buttons byte
	for _, v := range frame {
		sum += v
	}
	if sum != 255 {
		return 0, false
	}
	for i, button := range cameraButtons {
		v := frame[button.offset]
		if v > 1 {
			return 0, false
		}
		buttons |= v << i
	}
	return buttons, true
}
