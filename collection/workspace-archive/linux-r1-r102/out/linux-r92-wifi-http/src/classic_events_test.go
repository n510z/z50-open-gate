package main

import "testing"

func TestClassicEventRouting(t *testing.T) {
	var e classicEvents
	for _, msg := range [][8]uint32{{1, 2, 0, 0x1000}, {1, 3, 0, 0x2000}, {1, 2, 1, 0x2000}, {1, 2, 0, 0x2000, 0, 0, 0, 1}} {
		e.observe(msg)
	}
	if e.initDone {
		t.Fatal("unrelated or acceptance message marked init complete")
	}
	e.observe([8]uint32{2, 2, 0, 0x2000, 0})
	e.observe([8]uint32{3, 2, 0, 0x4006})
	e.observe([8]uint32{4, 2, 0, 0x4007, 0x19})
	if !e.initDone || e.initStatus != 0 || e.reports != 1 || !e.inquiryDone || e.inquiryStatus != 0x19 {
		t.Fatal(e)
	}
}
