package main

import (
	"encoding/binary"
	"errors"
	"fmt"
	"image"
	"image/draw"
	"image/jpeg"
	"log"
	"os"
	"os/exec"
	"path/filepath"
	"syscall"
	"time"
	"unsafe"
)

var le = binary.LittleEndian

func ioctl(f *os.File, request uintptr, b []byte) error {
	_, _, e := syscall.Syscall(syscall.SYS_IOCTL, f.Fd(), request, uintptr(unsafe.Pointer(&b[0])))
	if e != 0 {
		return e
	}
	return nil
}

type screen struct {
	f                         *os.File
	w, h, stride, bytes, x, y int
	channels                  [4][2]uint32
	row                       []byte
	camera                    []byte
	cameraMode                string
	alphaOpaque               bool
	videoVisible              bool
}

func openScreen() (*screen, error) {
	if isZ50() {
		return openCameraScreen()
	}
	f, e := os.OpenFile("/dev/fb0", os.O_RDWR, 0)
	if e != nil {
		return nil, e
	}
	valid := false
	defer func() {
		if !valid {
			f.Close()
		}
	}()
	var v, k [160]byte
	if e = ioctl(f, 0x4600, v[:]); e != nil {
		return nil, e
	}
	if e = ioctl(f, 0x4602, k[:]); e != nil {
		return nil, e
	}
	u := func(i int) int { return int(le.Uint32(v[i:])) }
	s := &screen{f: f, w: u(0), h: u(4), x: u(16), y: u(20), bytes: u(24) / 8, stride: int(le.Uint32(k[44:]))}
	// fb_fix_screeninfo offsets here are the 32-bit ARM userspace ABI.
	if le.Uint32(k[24:]) != 0 || le.Uint32(k[32:]) != 2 || (u(24) != 16 && u(24) != 24 && u(24) != 32) || s.w < 1 || s.h < 1 || s.w > 8192 || s.h > 8192 || (int64(s.x)+int64(s.w))*int64(s.bytes) > int64(s.stride) || (int64(s.y)+int64(s.h))*int64(s.stride) > int64(le.Uint32(k[20:])) {
		return nil, errors.New("unsupported framebuffer layout")
	}
	for i := range s.channels {
		p := 32 + i*12
		off, n := le.Uint32(v[p:]), le.Uint32(v[p+4:])
		if n > 8 || off+n > uint32(u(24)) || u(p+8) != 0 {
			return nil, errors.New("unsupported pixel channels")
		}
		s.channels[i] = [2]uint32{off, n}
	}
	s.row = make([]byte, s.w*s.h*s.bytes)
	valid = true
	return s, nil
}
func (s *screen) present(im *image.RGBA) error {
	for y := 0; y < s.h; y++ {
		for x := 0; x < s.w; x++ {
			p := im.PixOffset(x*im.Bounds().Dx()/s.w, y*im.Bounds().Dy()/s.h)
			var pixel uint32
			for i, ch := range s.channels {
				pixel |= ((uint32(im.Pix[p+i])*((1<<ch[1])-1) + 127) / 255) << ch[0]
			}
			for i := 0; i < s.bytes; i++ {
				s.row[(y*s.w+x)*s.bytes+i] = byte(pixel >> (8 * i))
			}
		}
	}
	if s.x == 0 && s.stride == s.w*s.bytes {
		_, err := s.f.WriteAt(s.row, int64(s.y)*int64(s.stride))
		return err
	}
	pitch := s.w * s.bytes
	for y := 0; y < s.h; y++ {
		if _, err := s.f.WriteAt(s.row[y*pitch:(y+1)*pitch], int64(s.y+y)*int64(s.stride)+int64(s.x*s.bytes)); err != nil {
			return err
		}
	}
	return nil
}

type touchPoint struct {
	x, y  int
	press bool
}

type event struct {
	touch      *touchPoint
	path       string
	kind, code uint16
	value      int
	gone       bool
	peripheral bool
}

// EVIOCGPROP identifies a direct-input surface (INPUT_PROP_DIRECT).
// Consume one synchronized single-touch report before moving or clicking.
func directTouch(f *os.File, spans map[uint16][2]int) bool {
	var props [4]byte
	var keys [64]byte
	return ioctl(f, 0x80044509, props[:]) == nil && props[0]&2 != 0 &&
		ioctl(f, 0x80404521, keys[:]) == nil && keys[330/8]&(1<<(330%8)) != 0 &&
		spans[0][1] > spans[0][0] && spans[1][1] > spans[1][0]
}

func screenCoordinate(raw int, span [2]int, size int) int {
	offset := int64(max(span[0], min(span[1], raw))) - int64(span[0])
	return int(offset * int64(size-1) / (int64(span[1]) - int64(span[0])))
}

func input(path string, ch chan<- event) {
	defer func() { ch <- event{path: path, gone: true} }()
	f, e := os.Open(path)
	if e != nil {
		return
	}
	defer f.Close()
	spans := map[uint16][2]int{}
	var point [2]int
	for _, axis := range []uint16{0, 1} {
		var data [24]byte
		if ioctl(f, uintptr(0x80184540+uint32(axis)), data[:]) == nil {
			point[axis] = int(int32(le.Uint32(data[:4])))
			spans[axis] = [2]int{int(int32(le.Uint32(data[4:]))), int(int32(le.Uint32(data[8:])))}
		}
	}
	touch := directTouch(f, spans)
	var deviceID [8]byte
	bluetooth := ioctl(f, 0x80084502, deviceID[:]) == nil && le.Uint16(deviceID[:]) == 5 // BUS_BLUETOOTH
	down, clicked := false, false
	var buf [16 * 32]byte
	for {
		n, e := f.Read(buf[:])
		if e != nil {
			return
		}
		for p := 0; p+16 <= n; p += 16 {
			kind, code := le.Uint16(buf[p+8:]), le.Uint16(buf[p+10:])
			v := int(int32(le.Uint32(buf[p+12:])))
			if kind == 0 && code == 3 {
				return
			}
			if touch {
				switch {
				case kind == 0 && code == 3: // SYN_DROPPED: reopen and query current coordinates.
					return
				case kind == 3 && code <= 1:
					point[code] = v
				case kind == 1 && code == 330:
					down = v != 0
				case kind == 0 && code == 0:
					if down {
						x := screenCoordinate(point[0], spans[0], uiWidth)
						y := screenCoordinate(point[1], spans[1], uiHeight)
						ch <- event{path: path, touch: &touchPoint{x, y, !clicked}}
					}
					clicked = down
				}
				continue
			}
			if kind == 3 && code <= 1 {
				s := spans[code]
				r := int64(s[1]) - int64(s[0])
				if r <= 0 {
					continue
				}
				pos := 2*(int64(v)-int64(s[0])) - r
				v = 0
				if pos > r/4 {
					v = 1
				}
				if pos < -r/4 {
					v = -1
				}
			}
			if kind >= 1 && kind <= 3 {
				ch <- event{path: path, kind: kind, code: code, value: v, peripheral: bluetooth}
			}
		}
	}
}

type consoleTap struct {
	x, y    int
	applied chan int
}

var consoleTaps = make(chan consoleTap)

func gui() {
	d := desktop{x: 144, y: 140}
	active := map[string]bool{}
	held := map[string][2]int{}
	ch := padInput
	if isZ50() {
		go cameraButtonEvents(ch)
		go panelTouchEvents(ch)
	}
	var s *screen
	dirty := true
	shown := false
	var renderer menuRenderer
	refresh := true
	nextMaintenance := time.Time{}
	lastStep := time.Now()
	var motion pointerMotion
	lastErr := ""
	var frame *xFrame
	var hid desktopHID
	var wasX bool
	var nextX time.Time
	var interactiveUntil time.Time
	var splash *image.RGBA
	var nextSplash time.Time
	var splashPhase int
	click := func() {
		if xStarting.Load() && !xVisible.Load() {
			return
		}
		if frame != nil && xVisible.Load() {
			frame.send("click", d.x, d.y)
			nextX = time.Time{}
			interactiveUntil = time.Now().Add(400 * time.Millisecond)
			return
		}
		d.click()
	}
	timer := time.NewTicker(time.Second / 60)
	defer timer.Stop()
	for {
		select {
		case frame = <-xFrames:
			dirty = true
		case packet := <-videoPackets:
			allowed := s != nil && (packet.data == nil || (frame != nil && xVisible.Load() && s.alphaOpaque))
			packet.done <- allowed && s.videoPlane(packet.data)
		case lines := <-d.scanResult:
			d.bluetoothLines = lines
			d.scanResult = nil
			refresh = true
			dirty = true
		case tap := <-consoleTaps:
			d.x, d.y = tap.x, tap.y
			click()
			refresh = true
			dirty = true
			tap.applied <- d.page
		case e := <-ch:
			if xVisible.Load() && e.kind == 1 {
				nextX = time.Time{}
				interactiveUntil = time.Now().Add(400 * time.Millisecond)
			}
			if e.touch != nil {
				d.x, d.y = e.touch.x, e.touch.y
				if e.touch.press {
					click()
					refresh = true
				}
				dirty = true
				continue
			}
			id := fmt.Sprintf("%s:%d:%d", e.path, e.kind, e.code)
			if e.gone {
				hid.release(frame, e.path)
				delete(active, e.path)
				for key := range held {
					if len(key) > len(e.path) && key[:len(e.path)+1] == e.path+":" {
						delete(held, key)
					}
				}
				continue
			}
			if e.peripheral && frame != nil && xVisible.Load() && hid.forward(frame, e, d.x, d.y) {
				continue
			}
			switch e.kind {
			case 1:
				dirs := map[uint16][2]int{105: {-1, 0}, 106: {1, 0}, 103: {0, -1}, 108: {0, 1}, 544: {0, -1}, 545: {0, 1}, 546: {-1, 0}, 547: {1, 0}}
				if dir, ok := dirs[e.code]; ok {
					if e.value == 0 {
						delete(held, id)
					} else if e.value == 1 {
						held[id] = dir
						d.move(dir[0]*6, dir[1]*6)
					}
				}
				if e.value == 1 {
					switch e.code {
					case 28, 352, 272, 304:
						click()
						refresh = true
					case 15:
						if frame != nil && xVisible.Load() {
							frame.send("tab", d.x, d.y)
						} else {
							d.page = (d.page + 1) % 3
						}
					}
				}
			case 2:
				if e.code == 0 {
					d.move(e.value, 0)
				} else if e.code == 1 {
					d.move(0, e.value)
				}
			case 3:
				switch e.code {
				case 0, 16:
					held[id] = [2]int{e.value, 0}
				case 1, 17:
					held[id] = [2]int{0, e.value}
				}
			}
			dirty = true
		case <-timer.C:
			now := time.Now()
			if !now.Before(nextMaintenance) {
				nextMaintenance = now.Add(1800 * time.Millisecond)
				refresh = true
				paths, _ := filepath.Glob("/dev/input/event*")
				for _, p := range paths {
					if !active[p] {
						active[p] = true
						log.Printf("stage=input.discovered device=%s", p)
						go input(p, ch)
					}
				}
				if s == nil {
					var err error
					s, err = openScreen()
					if err == nil {
						log.Printf("stage=display.open width=%d height=%d", s.w, s.h)
					}
					if err != nil && err.Error() != lastErr {
						log.Print(err)
						lastErr = err.Error()
					}
				}
				dirty = true
			}
			dx, dy := motion.step(held, now.Sub(lastStep))
			lastStep = now
			if dx != 0 || dy != 0 {
				ox, oy := d.x, d.y
				d.move(dx, dy)
				dirty = dirty || d.x != ox || d.y != oy
			}
			showX := frame != nil && xVisible.Load()
			if showX != wasX {
				if !showX && s != nil && s.videoVisible {
					s.videoPlane(nil)
				}
				if !showX {
					hid.release(frame, "")
				}
				renderer = menuRenderer{}
				if frame != nil {
					frame.first = true
				}
				refresh, dirty, wasX = true, true, showX
			}
			if showX && s != nil {
				splash = nil
				p := image.Pt(d.x, d.y)
				due := !now.Before(nextX)
				// Sample a new damage generation only after finishing the
				// previous pass, so a redraw behind the scan is observed.
				scan := frame.nextRow == 0 && due && frame.needsScan(now)
				if s.camera != nil {
					frame.scanBudget = 10 * time.Millisecond
				}
				if scan || p != frame.point || frame.first || frame.nextRow != 0 {
					if err := frame.render(s, p, scan); err != nil {
						log.Print(err)
						xVisible.Store(false)
					}
				}
				if due {
					interval := time.Second / 15
					if frame.damage != nil || now.Before(interactiveUntil) {
						interval = time.Second / 25
					} else if now.Sub(frame.lastDamage) > time.Second {
						interval = time.Second / 6
					}
					nextX = now.Add(interval)
				}
				continue
			}
			if s != nil && xStarting.Load() && !showX {
				if splash == nil {
					var err error
					splash, err = showStartupPhoto(s)
					if err != nil {
						log.Printf("desktop startup photo: %v", err)
						xStarting.Store(false)
					} else {
						frameCount.Add(1)
						log.Print("stage=display.first-frame desktop-splash")
					}
				} else if !now.Before(nextSplash) && s.camera != nil {
					drawLoading(splash, splashPhase)
					r := image.Rect(282, 416, 316, 450)
					encodeMenuRect(s.row, splash, r, nil)
					copyLCDRect(s.camera, s.row, s.w, r)
					splashPhase = (splashPhase + 1) % 8
					nextSplash = now.Add(125 * time.Millisecond)
				}
				continue
			}
			if dirty && s != nil {
				if err := renderer.render(s, &d, refresh); err != nil {
					log.Print(err)
					if s.camera != nil {
						syscall.Munmap(s.camera)
					}
					s.f.Close()
					renderer = menuRenderer{}
					s = nil
					shown = false
				} else {
					frameCount.Add(1)
					if !shown {
						shown = true
						log.Print("stage=display.first-frame")
					}
				}
				dirty = false
				refresh = false
			}
		}
	}
}
func drawLoading(im *image.RGBA, phase int) {
	dots := [...]image.Point{{0, -12}, {9, -9}, {12, 0}, {9, 9}, {0, 12}, {-9, 9}, {-12, 0}, {-9, -9}}
	for i, p := range dots {
		v := byte(65 + 26*((i-phase+8)%8))
		rect(im, 297+p.X, 431+p.Y, 5, 5, shade(v, v, v))
	}
}

func showStartupPhoto(s *screen) (*image.RGBA, error) {
	f, err := os.Open("/etc/z50-desktop/wallpaper.jpg")
	if err != nil {
		return nil, err
	}
	defer f.Close()
	photo, err := jpeg.Decode(f)
	if err != nil {
		return nil, err
	}
	im := image.NewRGBA(image.Rect(0, 0, uiWidth, uiHeight))
	draw.Draw(im, im.Bounds(), photo, photo.Bounds().Min, draw.Src)
	rect(im, 274, 410, 172, 47, panel)
	label(im, 321, 417, bodyText, "Loading", ink)
	drawLoading(im, 0)
	if s.camera != nil {
		return im, s.presentCamera(im, "yyuv", "ui")
	}
	return im, s.present(im)
}

func main() {
	if len(os.Args) == 2 && os.Args[1] == "desktop-session" {
		if err := pivotDesktop(); err != nil {
			fmt.Fprintln(os.Stderr, err)
			os.Exit(1)
		}
		return
	}
	if len(os.Args) == 2 && os.Args[1] == "usb-recovery" {
		if err := cameraUSBRecovery(); err != nil {
			fmt.Fprintln(os.Stderr, err)
			os.Exit(1)
		}
		return
	}
	if len(os.Args) == 2 && (os.Args[1] == "radio-stage" || os.Args[1] == "radio-stage-pins") {
		if err := stageRadioImage(os.Args[1] == "radio-stage-pins"); err != nil {
			fmt.Fprintln(os.Stderr, err)
			os.Exit(1)
		}
		return
	}
	if len(os.Args) == 2 && os.Args[1] == "panel-touch" {
		if err := panelTouchWorker(); err != nil {
			fmt.Fprintln(os.Stderr, err)
			os.Exit(1)
		}
		return
	}
	if len(os.Args) == 2 && os.Args[1] == "radio-image-check" {
		if err := checkRadioImage(); err != nil {
			fmt.Fprintln(os.Stderr, err)
			os.Exit(1)
		}
		return
	}
	if len(os.Args) == 2 && os.Args[1] == "exmcu-rx" {
		if err := readCameraButtons(); err != nil {
			fmt.Fprintln(os.Stderr, err)
			os.Exit(1)
		}
		return
	}
	if len(os.Args) == 3 && os.Args[1] == "lcd-mode" {
		if err := cameraLCDMode(os.Args[2]); err != nil {
			fmt.Fprintln(os.Stderr, err)
			os.Exit(1)
		}
		return
	}
	if len(os.Args) > 1 && os.Args[1] == "lcd-init" {
		if err := cameraLCDInit(); err != nil {
			fmt.Fprintln(os.Stderr, err)
			os.Exit(1)
		}
		return
	}
	if len(os.Args) > 1 && (os.Args[1] == "peek" || os.Args[1] == "poke") {
		os.Exit(memTool(os.Args[1:]))
	}
	j := startJournal()
	if os.Getpid() == 1 {
		for _, m := range [][2]string{{"devtmpfs", "/dev"}, {"proc", "/proc"}, {"sysfs", "/sys"}} {
			os.MkdirAll(m[1], 0755)
			if e := syscall.Mount(m[0], m[1], m[0], 0, ""); e != nil && e != syscall.EBUSY {
				log.Print(e)
			}
		}
	}
	if os.Getpid() == 1 {
		log.Print("stage=filesystems.ready")
		startCameraLCD()
		initLED(j)
		go j.mountLogCard()
		if _, err := os.Stat("/etc/z50-desktop/wallpaper.jpg"); err == nil {
			xStarting.Store(true)
		}
		go func() {
			defer xStarting.Store(false)
			if err := startXDesktop(); err != nil {
				log.Printf("stage=desktop.failed error=%v", err)
			}
		}()
		log.Print("stage=modules.begin")
		loadBootModules()
		log.Print("stage=modules.done")
		logBluetoothCore()
		go acceptance()
		go usbShell()
		if isZ50() {
			go func() {
				cmd := exec.Command("/proc/self/exe", "usb-recovery")
				cmd.Stdout, cmd.Stderr = j, j
				if err := cmd.Run(); err != nil {
					log.Printf("stage=usb.recovery-exit error=%v", err)
				}
			}()
		}
	}
	log.Printf("Z50 Linux GUI started. Online CPUs %s. %s", read("/sys/devices/system/cpu/online"), memory())
	gui()
}
