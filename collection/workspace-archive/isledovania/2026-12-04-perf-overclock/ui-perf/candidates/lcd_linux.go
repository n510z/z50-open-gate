package main

import (
	"bufio"
	"bytes"
	_ "embed"
	"fmt"
	"log"
	"os"
	"os/exec"
	"strconv"
	"strings"
	"sync/atomic"
	"syscall"
	"time"
)

// Generated from camera runs 91-94, with scanout redirected to reserved DDR.
//
//go:embed lcd_sequence.txt
var lcdSequence string

var lcdReady atomic.Bool

func isZ50() bool {
	b, _ := os.ReadFile("/proc/device-tree/compatible")
	return bytes.Contains(b, []byte("nikon,z50\x00"))
}

func startCameraLCD() {
	if !isZ50() {
		return
	}
	// The DT also sets lcd_mode=0, before the old colour-bar kthread starts.
	if err := os.WriteFile("/sys/module/z50_stages/parameters/lcd_mode", []byte("0"), 0644); err != nil {
		log.Printf("stage=lcd.disable-legacy error=%v", err)
		return
	}
	go func() {
		os.MkdirAll("/run", 0755)
		f, err := os.Create("/run/lcd.log")
		if err != nil {
			log.Print(err)
			return
		}
		defer f.Close()
		// An external abort in MMIO must not kill PID 1.
		for attempt := 1; attempt <= 3; attempt++ {
			fmt.Fprintf(f, "lcd-init attempt %d\n", attempt)
			cmd := exec.Command("/init", "lcd-init")
			cmd.Stdout, cmd.Stderr = f, f
			if err := cmd.Run(); err != nil {
				log.Printf("stage=lcd.failed attempt=%d error=%v details=/run/lcd.log", attempt, err)
				if attempt < 3 {
					time.Sleep(time.Second * time.Duration(attempt))
				}
				continue
			}
			lcdReady.Store(true)
			log.Print("stage=lcd.scanout-ready format=YYUV size=720x480")
			return
		}
	}()
}

type lcdMMIO struct {
	f     *os.File
	pages map[uint32][]byte
}

func (m *lcdMMIO) page(addr uint32) ([]byte, int, error) {
	base := addr &^ 4095
	p := m.pages[base]
	if p == nil {
		var err error
		p, err = syscall.Mmap(int(m.f.Fd()), int64(base), 4096, syscall.PROT_READ|syscall.PROT_WRITE, syscall.MAP_SHARED)
		if err != nil {
			return nil, 0, err
		}
		m.pages[base] = p
	}
	return p, int(addr - base), nil
}

func (m *lcdMMIO) write(addr, value uint32) error {
	p, off, err := m.page(addr)
	if err == nil {
		reg32(p, off, value)
	}
	return err
}

func (m *lcdMMIO) read(addr uint32) (uint32, error) {
	p, off, err := m.page(addr)
	if err != nil {
		return 0, err
	}
	return read32(p, off), nil
}

func (m *lcdMMIO) wait(addr, mask, value uint32) error {
	deadline := time.Now().Add(time.Second)
	for {
		v, err := m.read(addr)
		if err != nil {
			return err
		}
		if v&mask == value {
			return nil
		}
		if time.Now().After(deadline) {
			return fmt.Errorf("timeout reg=%08x value=%08x mask=%08x want=%08x", addr, v, mask, value)
		}
		time.Sleep(time.Millisecond)
	}
}

// lcdPokeDelay is the settling pause after every register write of the LCD
// replay (1082 writes: 2 ms default ≈ 2.2 s of pure waiting). The genuine
// sync points are the SPI TX wait (0x2c0a0914) and the power-domain wait
// (0x0428700c), so a boot can replay faster via bootargs, e.g.
// z50.pokedelay_us=300. The clamp keeps a pause and never exceeds the
// measured default: panel words were tuned empirically over USB.
func lcdPokeDelay() time.Duration {
	return lcdPokeDelayFrom(read("/proc/cmdline"))
}

func lcdPokeDelayFrom(cmdline string) time.Duration {
	const def = 2000
	us := def
	for _, arg := range strings.Fields(cmdline) {
		if strings.HasPrefix(arg, "z50.pokedelay_us=") {
			if n, err := strconv.Atoi(strings.TrimPrefix(arg, "z50.pokedelay_us=")); err == nil {
				us = n
			}
		}
	}
	if us < 100 {
		us = 100
	}
	if us > def {
		us = def
	}
	return time.Duration(us) * time.Microsecond
}

func cameraLCDInit() error {
	if !isZ50() {
		return fmt.Errorf("not a Nikon Z50")
	}
	f, err := os.OpenFile("/dev/mem", os.O_RDWR|os.O_SYNC, 0)
	if err != nil {
		return err
	}
	defer f.Close()
	m := lcdMMIO{f: f, pages: make(map[uint32][]byte)}
	defer func() {
		for _, p := range m.pages {
			syscall.Munmap(p)
		}
	}()
	// This entire 4 MiB window is reserved/no-map in the release DT.
	fb, err := syscall.Mmap(int(f.Fd()), 0xdfc00000, 0x400000, syscall.PROT_READ|syscall.PROT_WRITE, syscall.MAP_SHARED)
	if err != nil {
		return err
	}
	defer syscall.Munmap(fb)
	for i := 0; i < 720*480*2; i += 4 {
		copy(fb[i:i+4], []byte{0, 0, 128, 128})
	}
	for i := 0; i < 720*480; i++ {
		fb[0x180000+i] = 255
	}
	for i := 0; i < 0x80000; i++ {
		fb[0x200000+i] = 16
	}
	// NV16/YCbCr422 chroma has one byte per pixel, not half a frame.
	// Initializing only 256 KiB leaves the bottom 116 rows undefined.
	for i := 0; i < 720*480; i++ {
		fb[0x280000+i] = 128
	}
	s := bufio.NewScanner(strings.NewReader(lcdSequence))
	line := 0
	for s.Scan() {
		line++
		fields := strings.Fields(s.Text())
		if len(fields) == 0 {
			continue
		}
		if strings.HasPrefix(fields[0], "#") {
			fmt.Println(s.Text())
			continue
		}
		if fields[0] == "delay" {
			ms, e := strconv.Atoi(fields[1])
			if e != nil {
				return e
			}
			time.Sleep(time.Duration(ms) * time.Millisecond)
			continue
		}
		if len(fields) != 3 || fields[0] != "poke" {
			return fmt.Errorf("bad sequence line %d", line)
		}
		a, e := strconv.ParseUint(fields[1], 0, 32)
		if e != nil {
			return e
		}
		v, e := strconv.ParseUint(fields[2], 0, 32)
		if e != nil {
			return e
		}
		if e = m.write(uint32(a), uint32(v)); e != nil {
			return fmt.Errorf("line %d: %w", line, e)
		}
		// Preserve ordering and allow settling between register writes. The
		// original USB replay had much longer command round trips.
		time.Sleep(lcdPokeDelay())
		if a == 0x2c0a0900 { // TX must finish BEFORE disabling SPI or releasing CS.
			if e = m.wait(0x2c0a0914, 5, 4); e != nil {
				return e
			}
		}
		if a == 0x04287010 { // Require power-domain completion before TG access.
			if e = m.wait(0x0428700c, 0x3c, 0x3c); e != nil {
				return e
			}
		}
	}
	if err = s.Err(); err != nil {
		return err
	}
	// A stale status bit is not evidence of running frames: clear twice.
	for i := 0; i < 2; i++ {
		if err = m.write(0x20145214, 0x00110000); err != nil {
			return err
		}
		if err = m.wait(0x20145214, 0x00010000, 0x00010000); err != nil {
			return err
		}
	}
	for _, a := range []uint32{0x20145214, 0x20146200, 0x20146210, 0x20146440, 0x201464c0, 0x20144210, 0x20144220} {
		v, e := m.read(a)
		if e != nil {
			return e
		}
		fmt.Printf("%08x: %08x\n", a, v)
	}
	fmt.Println("lcd-init PASS: repeating frame flag, YYUV scanout in reserved DDR")
	return nil
}

func openCameraScreen() (*screen, error) {
	if !lcdReady.Load() {
		return nil, fmt.Errorf("camera display initialization pending; see /run/lcd.log")
	}
	f, err := os.OpenFile("/dev/mem", os.O_RDWR|os.O_SYNC, 0)
	if err != nil {
		return nil, err
	}
	m, err := syscall.Mmap(int(f.Fd()), 0xdfc00000, 0x200000, syscall.PROT_READ|syscall.PROT_WRITE, syscall.MAP_SHARED)
	if err != nil {
		f.Close()
		return nil, err
	}
	return &screen{f: f, w: 720, h: 480, stride: 1440, bytes: 2, camera: m, row: make([]byte, 720*480*4)}, nil
}
