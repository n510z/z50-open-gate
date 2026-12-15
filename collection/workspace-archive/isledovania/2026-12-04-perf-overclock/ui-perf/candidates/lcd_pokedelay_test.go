package main

import (
	"testing"
	"time"
)

func TestLCDPokeDelayFromCmdline(t *testing.T) {
	cases := []struct {
		cmdline string
		want    time.Duration
	}{
		{"rdinit=/init loglevel=7", 2000 * time.Microsecond},
		{"rdinit=/init z50.pokedelay_us=300", 300 * time.Microsecond},
		{"z50.pokedelay_us=50", 100 * time.Microsecond},    // clamped low
		{"z50.pokedelay_us=9999", 2000 * time.Microsecond}, // clamped high
		{"z50.pokedelay_us=abc", 2000 * time.Microsecond},  // ignored
		{"z50.pokedelay_us=", 2000 * time.Microsecond},     // ignored
	}
	for _, c := range cases {
		if got := lcdPokeDelayFrom(c.cmdline); got != c.want {
			t.Errorf("%q: got %v want %v", c.cmdline, got, c.want)
		}
	}
}
