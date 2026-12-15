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

func TestCameraVersionExchange(t *testing.T) {
	request := cameraVersionRequest()
	if request[0] != 1 || request[1] != 1 || request[2] != 24 || request[8] != 1 || string(request[12:20]) != "02.60.00" || string(request[24:28]) != "Z 50" {
		t.Fatal("unexpected request layout")
	}
	var sum byte
	for _, b := range request {
		sum += b
	}
	if sum != 255 {
		t.Fatal("request checksum")
	}
	reply := request
	reply[8] = 2
	copy(reply[12:], "02.10.00")
	reply[255] = 255
	for _, b := range reply[:255] {
		reply[255] -= b
	}
	if version, ok := cameraVersionReply(reply[:]); !ok || version != "02.10.00" {
		t.Fatal(version, ok)
	}
	reply[255]++
	if _, ok := cameraVersionReply(reply[:]); ok {
		t.Fatal("accepted damaged reply")
	}
}

func TestCameraReceiveAck(t *testing.T) {
	frame := cameraVersionRequest()
	if !validMCUFrame(frame[:]) {
		t.Fatal("valid transport frame rejected")
	}
	for _, change := range []struct {
		index int
		value byte
	}{{0, 0}, {252, 0}, {253, 0}, {253, 2}, {2, 241}} {
		bad := frame
		bad[255] += bad[change.index] - change.value
		bad[change.index] = change.value
		if validMCUFrame(bad[:]) {
			t.Fatalf("accepted invalid field %d", change.index)
		}
	}
	frame[255]++
	if validMCUFrame(frame[:]) {
		t.Fatal("accepted damaged frame")
	}
}

func TestPowerLeverTransitions(t *testing.T) {
	var lever cameraPowerLever
	for i, value := range []byte{0, 0, 1, 1, 2, 0, 0, 1, 0} {
		if got := lever.turnedOff(value); got != (i == 5 || i == 8) {
			t.Fatalf("transition %d: got %v", i, got)
		}
	}
}

func TestShutdownFinalRequest(t *testing.T) {
	q := cameraFinalRequest()
	if !validMCUFrame(q[:]) || q[0] != 1 || q[1] != 3 || q[2] != 1 || q[3] != 0 || q[8] != 0x0c {
		t.Fatal("unexpected final request")
	}
}

func TestShutdownFinalNotice(t *testing.T) {
	frame := checkedRequest([256]byte{0: 1, 1: 3, 2: 1, 8: 0x0b, 252: 1, 253: 1})
	if !cameraFinalNotice(frame[:]) || cameraFinalNotice(frame[:255]) {
		t.Fatal("wrong result for valid or truncated MCU notice")
	}
	for index, value := range map[int]byte{0: 2, 1: 2, 2: 5, 8: 0x0c, 252: 2, 253: 2} {
		bad := frame
		bad[index] = value
		bad = checkedRequest(bad)
		if cameraFinalNotice(bad[:]) {
			t.Fatalf("unexpected notice with field %d", index)
		}
	}
	frame[255]++
	if cameraFinalNotice(frame[:]) {
		t.Fatal("damaged notice")
	}
}

func TestRadioPrepareStockPacket(t *testing.T) {
	p := cameraRadioPrepare()
	if !validMCUFrame(p[:]) || p[0] != 17 || p[1] != 2 || p[2] != 8 || p[8] != 1 || p[12] != 1 {
		t.Fatal("unexpected stock preparation packet")
	}
}

func TestRadioRequests(t *testing.T) {
	on, off, listener := cameraRadioPower(true), cameraRadioPower(false), cameraRadioListener()
	if !validMCUFrame(on[:]) || !validMCUFrame(off[:]) || !validMCUFrame(listener[:]) {
		t.Fatal("invalid power request")
	}
	if on[8] != 2 || on[12] != 1 || off[8] != 2 || off[12] != 0 || off[13] != 0 {
		t.Fatal("unexpected power request words")
	}
	if listener[8] != 3 || listener[12] != 1 || listener[16] != 0 || listener[252] != 1 || listener[253] != 1 {
		t.Fatal("unexpected listener request")
	}
	// The radio request equals the generic frame with two little-endian words.
	words := []byte{3, 0, 0, 0, 1, 0, 0, 0}
	if generic := cameraFrame(0x11, 2, words); generic != listener {
		t.Fatal("radio request differs from cameraFrame")
	}
	// A 121-byte status frame keeps its length and page fields.
	long := cameraFrame(2, 1, make([]byte, 121))
	if !validMCUFrame(long[:]) || long[2] != 121 || long[3] != 0 || long[252] != 1 || long[253] != 1 || long[129] != 0 {
		t.Fatal("unexpected long frame")
	}
}
