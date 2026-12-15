package main

import (
	"bytes"
	"testing"
)

func TestVideoPlaneAperture(t *testing.T) {
	memory := bytes.Repeat([]byte{0xff}, 4<<20)
	want := bytes.Clone(memory)
	data := make([]byte, videoBytes)
	for i := range data {
		data[i] = byte(i*37 + i/117)
	}
	if paintVideoPlane(memory, data[:len(data)-1], false) || !bytes.Equal(memory, want) {
		t.Fatal("accepted or partially wrote a short frame")
	}
	for y := 0; y < videoH; y++ {
		for x := 0; x < videoW; x++ {
			offset := (112+y)*720 + 168 + x
			want[0x180000+offset] = 0
			want[0x200000+offset] = data[y*videoW+x]
			want[0x280000+offset] = data[(videoH+y)*videoW+x]
		}
	}
	if !paintVideoPlane(memory, data, false) || !bytes.Equal(memory, want) {
		t.Fatal("unexpected change to scanout or overlay")
	}
	if !paintVideoPlane(memory, nil, true) {
		t.Fatal("failed to restore UI")
	}
	for i := 0x180000; i < 0x180000+720*480; i++ {
		want[i] = 255
	}
	if !bytes.Equal(memory, want) {
		t.Fatal("overlay was not restored exactly")
	}
}
