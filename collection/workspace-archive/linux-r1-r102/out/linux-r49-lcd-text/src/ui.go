package main

import (
	_ "embed"
	"fmt"
	"image"
	"image/color"
	"image/draw"
	"os"
	"path/filepath"
	"strconv"
	"strings"
)

//go:embed font.bin
var font []byte

type desktop struct{ x, y, page int }

func shade(r, g, b byte) color.RGBA { return color.RGBA{r, g, b, 255} }

var bg = shade(18, 24, 32)
var panel = shade(36, 47, 60)
var ink = shade(235, 240, 245)
var accent = shade(105, 218, 178)

func rect(im *image.RGBA, x, y, w, h int, c color.RGBA) {
	draw.Draw(im, image.Rect(x, y, x+w, y+h), image.NewUniform(c), image.Point{}, draw.Src)
}
func label(im *image.RGBA, x, y, scale int, s string, c color.RGBA) {
	for _, r := range s {
		if r < 32 || r > 126 {
			r = '?'
		}
		for j := 0; j < 14; j++ {
			b := font[int(r-32)*14+j]
			for i := 0; i < 8; i++ {
				if b&(128>>i) != 0 {
					rect(im, x+i*scale, y+j*scale, scale, scale, c)
				}
			}
		}
		x += 8 * scale
	}
}
func read(path string) string {
	b, e := os.ReadFile(path)
	if e != nil {
		return "?"
	}
	return strings.TrimSpace(string(b))
}
func memory() string {
	vals := map[string]int{}
	for _, line := range strings.Split(read("/proc/meminfo"), "\n") {
		f := strings.Fields(line)
		if len(f) >= 2 {
			vals[f[0]], _ = strconv.Atoi(f[1])
		}
	}
	if vals["MemTotal:"] == 0 {
		return "RAM unknown"
	}
	return fmt.Sprintf("RAM %d / %d MiB used", (vals["MemTotal:"]-vals["MemAvailable:"])/1024, vals["MemTotal:"]/1024)
}
func (d *desktop) frame(width int) *image.RGBA {
	// Pointer and hit testing use the original 400-unit horizontal layout.
	xPos := func(x int) int { return x * width / 400 }
	im := image.NewRGBA(image.Rect(0, 0, width, 240))
	rect(im, 0, 0, width, 240, bg)
	label(im, xPos(14), 8, 2, "Z50 / Linux", ink)
	titles := []string{"System", "Input", "Bluetooth"}
	for i, t := range titles {
		left, right := xPos(10+i*130), xPos(10+i*130+122)
		rect(im, left, 55, right-left, 32, panel)
		label(im, xPos(16+i*130), 64, 1, t, ink)
		if d.page == i {
			rect(im, left, 85, right-left, 2, accent)
		}
	}
	var lines []string
	switch d.page {
	case 0:
		lines = []string{"Online CPUs: " + read("/sys/devices/system/cpu/online"), memory(), "Kernel: " + read("/proc/sys/kernel/osrelease")}
	case 1:
		devices, _ := filepath.Glob("/dev/input/event*")
		lines = []string{fmt.Sprintf("Input devices: %d", len(devices)), "D-pad / stick: move pointer", "OK / Enter / A: click. Tab: next page."}
	case 2:
		adapters, _ := filepath.Glob("/sys/class/bluetooth/hci*")
		lines = []string{fmt.Sprintf("Bluetooth controllers: %d", len(adapters))}
		if len(adapters) == 0 {
			lines = append(lines, "Waiting for a Linux HCI driver.")
		} else {
			lines = append(lines, "Pair via bluetoothctl on console.", "Paired HID devices appear under Input.")
		}
	}
	for i, s := range lines {
		label(im, xPos(14), 108+i*29, 1, s, ink)
	}
	for i := 0; i < 11; i++ {
		rect(im, xPos(d.x), d.y+i, 1+i/2, 1, accent)
	}
	return im
}
func (d *desktop) move(x, y int) { d.x = max(0, min(399, d.x+x)); d.y = max(0, min(239, d.y+y)) }
func (d *desktop) click() {
	if d.y >= 55 && d.y < 87 && d.x >= 10 {
		i := (d.x - 10) / 130
		if i < 3 && (d.x-10)%130 < 122 {
			d.page = i
		}
	}
}
