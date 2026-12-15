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
	showPad        bool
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
func (d *desktop) pageLines() []string {
	var lines []string
	switch d.page {
	case 0:
		lines = []string{cpuSummary(), memory(), "Kernel: " + read("/proc/sys/kernel/osrelease")}
		if xAvailable.Load() {
			lines = append(lines, "Open desktop")
		}
	case 1:
		devices, _ := filepath.Glob("/dev/input/event*")
		lines = []string{fmt.Sprintf("Input devices: %d", len(devices)), "D-pad / stick: move pointer", "OK / Enter / A: click. Tab: next page."}
	case 2:
		lines = d.bluetoothLines
		if d.showPad && d.scanResult == nil {
			if target, message := padStatus(); target != "" {
				lines = []string{"Bluetooth: ON", target, message, "Select Bluetooth to scan again"}
			}
		}
		if len(lines) == 0 {
			lines = btIdleLines()
		}
	}
	return lines
}
func (d *desktop) background(lines []string) *image.RGBA {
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
	for i, s := range lines {
		label(im, 25, 216+i*58, bodyText, s, ink)
	}
	return im
}
func (d *desktop) move(x, y int) {
	d.x = max(0, min(uiWidth-1, d.x+x))
	d.y = max(0, min(uiHeight-1, d.y+y))
}

// The first content row of the Bluetooth tab is the power switch.
var btPowerRow = image.Rect(18, 208, 702, 266)

func btAttached() bool {
	matches, _ := filepath.Glob("/sys/class/bluetooth/hci[0-9]*")
	return len(matches) > 0
}

// btStart runs one Bluetooth action off the GUI loop; the result replaces the tab.
func (d *desktop) btStart(on bool, busy string) {
	d.bluetoothLines = []string{busy, "See USB console: bt status"}
	d.scanResult = make(chan []string, 1)
	go func(result chan<- []string, on bool) {
		var lines []string
		if on {
			if err := btTurnOn(); err != nil {
				lines = []string{"Bluetooth: OFF", "Turn-on failed:", err.Error(), "OK on this tab: retry"}
			} else {
				lines = scanBluetooth()
			}
		} else if err := btTurnOff(); err != nil {
			lines = []string{"Bluetooth: power-off failed", err.Error(), "See USB console: bt status"}
		} else {
			lines = btIdleLines()
		}
		result <- lines
	}(d.scanResult, on)
}

func (d *desktop) click() {
	if d.page == 0 && d.y >= 380 && xAvailable.Load() {
		xVisible.Store(true)
		return
	}
	for i := 0; i < 3; i++ {
		if !image.Pt(d.x, d.y).In(tabBounds(i)) {
			continue
		}
		d.page = i
		if i == 2 && d.scanResult == nil {
			d.showPad = false
			if btAttached() {
				d.bluetoothLines = []string{"Scanning for Bluetooth Classic..."}
				d.scanResult = make(chan []string, 1)
				go func(result chan<- []string) { result <- scanBluetooth() }(d.scanResult)
			} else {
				d.btStart(true, "Bluetooth: turning on...")
			}
		}
		return
	}
	if d.page == 2 && d.scanResult == nil && !d.showPad && len(d.bluetoothLines) > 2 && d.bluetoothLines[1] == "Select gamepad to pair:" {
		for row, target := range d.bluetoothLines[2:] {
			y := 208 + (row+2)*58
			if image.Pt(d.x, d.y).In(image.Rect(18, y, 702, y+58)) {
				d.showPad = true
				d.bluetoothLines = []string{"Bluetooth: pairing", target}
				d.scanResult = make(chan []string, 1)
				go func(result chan<- []string, address string) {
					err := connectPad(address)
					if err != nil {
						btNote("Connect %s: %v", address, err)
					}
					result <- []string{"Bluetooth: ON", address}
				}(d.scanResult, target)
				return
			}
		}
	}
	if d.page == 2 && d.scanResult == nil && image.Pt(d.x, d.y).In(btPowerRow) {
		d.showPad = false
		if btAttached() {
			d.btStart(false, "Bluetooth: turning off...")
		} else {
			d.btStart(true, "Bluetooth: turning on...")
		}
	}
}
