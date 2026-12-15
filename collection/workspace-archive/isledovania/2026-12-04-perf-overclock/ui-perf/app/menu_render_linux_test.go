package main

import (
	"bytes"
	"image"
	"testing"
	"time"
)

func TestNativeCursorMatchesFullFrame(t *testing.T) {
	s := &screen{w: uiWidth, h: uiHeight, cameraMode: "yyuv", camera: make([]byte, 0x200000), row: make([]byte, uiWidth*uiHeight*4)}
	var renderer menuRenderer
	d := desktop{page: 2, bluetoothLines: []string{"Bluetooth: ON", "Testing", "Row three"}, x: 143, y: 140}
	check := func(refresh bool) {
		t.Helper()
		if err := renderer.render(s, &d, refresh); err != nil {
			t.Fatal(err)
		}
		im := d.background(d.pageLines())
		paintCursor(im, image.Pt(d.x, d.y))
		want := make([]byte, uiWidth*uiHeight*2)
		lcdEncode(want, uiWidth, uiHeight, im)
		if !bytes.Equal(want, s.camera[:len(want)]) {
			t.Fatalf("cursor (%d,%d), page %d: output differs from full encoding", d.x, d.y, d.page)
		}
	}
	check(true)
	for _, p := range []image.Point{{144, 141}, {143, 142}, {718, 478}, {719, 479}, {0, 0}, {115, 277}} {
		d.x, d.y = p.X, p.Y
		check(false)
	}
	d.bluetoothLines = []string{"Bluetooth: ON", "Updated"}
	check(true)
	d.page = 1
	check(false)
	if bytes.Count(s.camera[0x180000:0x180000+uiWidth*uiHeight], []byte{255}) != uiWidth*uiHeight {
		t.Fatal("alpha plane")
	}
}

func TestPointerSpeedAcrossIntervals(t *testing.T) {
	held := map[string][2]int{"right": {1, 0}}
	for _, schedule := range [][]time.Duration{{10 * time.Millisecond}, {17 * time.Millisecond, 23 * time.Millisecond}} {
		var m pointerMotion
		total := 0
		var elapsed time.Duration
		for i := 0; elapsed < time.Second; i++ {
			dt := min(schedule[i%len(schedule)], time.Second-elapsed)
			elapsed += dt
			dx, dy := m.step(held, dt)
			total += dx
			if dy != 0 {
				t.Fatal("vertical drift")
			}
		}
		if total != 360 {
			t.Fatalf("moved %d pixels per second", total)
		}
		if dx, dy := m.step(nil, 20*time.Millisecond); dx != 0 || dy != 0 {
			t.Fatal("cursor moved after release")
		}
		if dx, _ := m.step(held, time.Second); dx > 18 {
			t.Fatal("jump after stall")
		}
	}
}

func TestCursorRenderCost(t *testing.T) {
	s := &screen{w: uiWidth, h: uiHeight, cameraMode: "yyuv", camera: make([]byte, 0x200000), row: make([]byte, uiWidth*uiHeight*4)}
	d := desktop{page: 2, bluetoothLines: []string{"Bluetooth: ON", "8BitDo Pro 2"}, y: 222}
	var m menuRenderer
	if err := m.render(s, &d, true); err != nil {
		t.Fatal(err)
	}
	start := time.Now()
	for i := 0; i < 240; i++ {
		d.x = i + 1
		if err := m.render(s, &d, false); err != nil {
			t.Fatal(err)
		}
	}
	partial := time.Since(start) / 240
	start = time.Now()
	for i := 0; i < 6; i++ {
		im := d.background(d.pageLines())
		paintCursor(im, image.Pt(i+1, d.y))
		lcdEncodeFormat(s.row, s.w, s.h, im, "yyuv")
		copy(s.camera[:s.w*s.h*2], s.row[:s.w*s.h*2])
	}
	t.Logf("ARM QEMU, RAM surface: cursor region %v/move, full redraw %v/move", partial, time.Since(start)/6)
}
