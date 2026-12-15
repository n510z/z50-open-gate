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

type desktop struct {
	x, y, page     int
	scanResult     chan []string
	bluetoothLines []string
}

func shade(r, g, b byte) color.RGBA { return color.RGBA{r, g, b, 255} }

var bg = shade(18, 24, 32)
var panel = shade(36, 47, 60)
var ink = shade(235, 240, 245)
var accent = shade(105, 218, 178)

func rect(im *image.RGBA, x, y, w, h int, c color.RGBA) {
	draw.Draw(im, image.Rect(x, y, x+w, y+h), image.NewUniform(c), image.Point{}, draw.Src)
}

const (
	uiWidth         = 720
	uiHeight        = 480
	bodyGlyphWidth  = 16
	bodyGlyphHeight = 32
)

type glyphSet struct {
	width, height int
	masks         []byte
}

var bodyText = glyphSet{bodyGlyphWidth, bodyGlyphHeight, font[:95*bodyGlyphWidth*bodyGlyphHeight]}
var titleText = glyphSet{26, 54, font[95*bodyGlyphWidth*bodyGlyphHeight:]}

func label(im *image.RGBA, x, y int, face glyphSet, s string, c color.RGBA) {
	cell := image.Rect(0, 0, face.width, face.height)
	area := face.width * face.height
	ink := image.NewUniform(c)
	for _, r := range s {
		if r < 32 || r > 126 {
			r = '?'
		}
		offset := int(r-32) * area
		mask := image.Alpha{Pix: face.masks[offset : offset+area], Stride: face.width, Rect: cell}
		draw.DrawMask(im, cell.Add(image.Pt(x, y)), ink, image.Point{}, &mask, image.Point{}, draw.Over)
		x += face.width
	}
}

func tabBounds(i int) image.Rectangle {
	x := 18 + 234*i
	return image.Rect(x, 110, x+220, 174)
}
func read(path string) string {
	b, e := os.ReadFile(path)
	if e != nil {
		return "?"
	}
	return strings.TrimSpace(string(b))
}
func cpuSummary() string {
	count := 0
	for _, line := range strings.Split(read("/proc/cpuinfo"), "\n") {
		key, _, ok := strings.Cut(line, ":")
		if ok && strings.TrimSpace(key) == "processor" {
			count++
		}
	}
	if count == 0 {
		return "CPU online: " + read("/sys/devices/system/cpu/online")
	}
	return fmt.Sprintf("CPU cores online: %d", count)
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
	return fmt.Sprintf("Linux RAM: %d / %d MiB used", (vals["MemTotal:"]-vals["MemAvailable:"])/1024, vals["MemTotal:"]/1024)
}
func (d *desktop) frame() *image.RGBA {
	im := image.NewRGBA(image.Rect(0, 0, uiWidth, uiHeight))
	rect(im, 0, 0, uiWidth, uiHeight, bg)
	label(im, 25, 16, titleText, "Z50 / Linux", ink)
	titles := []string{"System", "Input", "Bluetooth"}
	for i, t := range titles {
		bounds := tabBounds(i)
		rect(im, bounds.Min.X, bounds.Min.Y, bounds.Dx(), bounds.Dy(), panel)
		label(im, bounds.Min.X+11, 126, bodyText, t, ink)
		if d.page == i {
			rect(im, bounds.Min.X, bounds.Max.Y-4, bounds.Dx(), 4, accent)
		}
	}
	var lines []string
	switch d.page {
	case 0:
		lines = []string{cpuSummary(), memory(), "Kernel: " + read("/proc/sys/kernel/osrelease")}
	case 1:
		devices, _ := filepath.Glob("/dev/input/event*")
		lines = []string{fmt.Sprintf("Input devices: %d", len(devices)), "D-pad / stick: move pointer", "OK / Enter / A: click. Tab: next page."}
	case 2:
		lines = d.bluetoothLines
		if len(lines) == 0 {
			lines = []string{"Select Bluetooth to scan."}
		}
	}
	for i, s := range lines {
		label(im, 25, 216+i*58, bodyText, s, ink)
	}
	for i := 0; i < 22; i++ {
		rect(im, d.x, d.y+i, 1+i/2, 1, accent)
	}
	return im
}
func (d *desktop) move(x, y int) {
	d.x = max(0, min(uiWidth-1, d.x+x))
	d.y = max(0, min(uiHeight-1, d.y+y))
}
func (d *desktop) click() {
	for i := 0; i < 3; i++ {
		if image.Pt(d.x, d.y).In(tabBounds(i)) {
			d.page = i
			if i == 2 && d.scanResult == nil {
				d.bluetoothLines = []string{"Scanning for Bluetooth Classic..."}
				d.scanResult = make(chan []string, 1)
				go func(result chan<- []string) { result <- scanBluetooth() }(d.scanResult)
			}
			return
		}
	}
}
