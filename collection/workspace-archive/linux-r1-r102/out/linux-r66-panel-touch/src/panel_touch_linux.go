package main

import (
	"encoding/binary"
	"fmt"
	"io"
	"log"
	"os"
	"os/exec"
	"path/filepath"
	"syscall"
	"time"
)

// Use only I2C0. The same slave address on I2C2 belongs to the eye sensor.
func touchRead(bus []byte, register byte, data []byte) error {
	const addr = 0x38
	const tx = 0xb06 // stock divisor and 7-bit master settings
	const rx = 0xb07
	if read32(bus, 4)&0x100 != 0 {
		return fmt.Errorf("I2C0 busy")
	}
	wait := func(done func() bool) error {
		deadline := time.Now().Add(30 * time.Millisecond)
		for time.Now().Before(deadline) {
			flags := read32(bus, 0x10)
			if flags&0x2ec != 0 {
				return fmt.Errorf("I2C0 interrupt %#x", flags)
			}
			if done() {
				return nil
			}
		}
		return fmt.Errorf("I2C0 timeout status=%#x irq=%#x", read32(bus, 4), read32(bus, 0x10))
	}
	reg32(bus, 0x10, 0x2ff)
	reg32(bus, 0, tx|0x40)
	reg32(bus, 0xc, uint32(register))
	reg32(bus, 8, addr)
	if err := wait(func() bool { return read32(bus, 0x10)&1 != 0 && read32(bus, 4)&0x100 == 0 }); err != nil {
		return err
	}
	reg32(bus, 0x10, 1)
	reg32(bus, 0, rx|0x40)
	reg32(bus, 0x14, uint32(len(data)))
	reg32(bus, 8, addr)
	for i := range data {
		if err := wait(func() bool { return read32(bus, 4)&0x20 != 0 }); err != nil {
			return err
		}
		data[i] = byte(read32(bus, 0xc))
	}
	return wait(func() bool { return read32(bus, 0x10)&1 != 0 && read32(bus, 4)&0x100 == 0 })
}

func panelTouchWorker() error {
	adapters, _ := filepath.Glob("/sys/class/i2c-adapter/i2c-*")
	if !isZ50() || len(adapters) != 0 {
		return fmt.Errorf("direct I2C0 unavailable")
	}
	f, err := os.OpenFile("/dev/mem", os.O_RDWR|os.O_SYNC, 0)
	if err != nil {
		return err
	}
	defer f.Close()
	bus, err := syscall.Mmap(int(f.Fd()), 0x2c018000, 4096, syscall.PROT_READ|syscall.PROT_WRITE, syscall.MAP_SHARED)
	if err != nil {
		return err
	}
	defer syscall.Munmap(bus)
	original := read32(bus, 0)
	if original != 0 || read32(bus, 4)&0x100 != 0 {
		return fmt.Errorf("I2C0 already active ctrl=%#x", original)
	}
	defer reg32(bus, 0, original)
	var fw [1]byte
	if err := touchRead(bus, 0xa6, fw[:]); err != nil {
		return err
	}
	fmt.Fprintf(os.Stderr, "panel 0x38 firmware register=%02x\n", fw[0])
	var last [5]byte
	for {
		time.Sleep(32 * time.Millisecond)
		var raw [5]byte // number of contacts, first X high/low, Y high/low
		if err := touchRead(bus, 2, raw[:]); err != nil {
			return err
		}
		x := uint16(raw[1]&15)<<8 | uint16(raw[2])
		y := uint16(raw[3]&15)<<8 | uint16(raw[4])
		n := raw[0] & 15
		var msg [5]byte
		if n == 1 && raw[1]>>6 != 1 && raw[1]>>6 != 3 && x < uiWidth && y < uiHeight {
			msg[0] = 1
			binary.LittleEndian.PutUint16(msg[1:3], x)
			binary.LittleEndian.PutUint16(msg[3:], y)
		}
		if msg != last {
			if _, err = os.Stdout.Write(msg[:]); err != nil {
				return err
			}
			last = msg
		}
	}
}

func panelTouchEvents(ch chan<- event) {
	for !lcdReady.Load() {
		time.Sleep(time.Second)
	}
	report, err := os.Create("/run/touch.log")
	if err != nil {
		return
	}
	defer report.Close()
	cmd := exec.Command("/proc/self/exe", "panel-touch")
	cmd.Stderr = report
	pipe, err := cmd.StdoutPipe()
	if err != nil {
		return
	}
	if err = cmd.Start(); err != nil {
		fmt.Fprintln(report, err)
		return
	}
	down := false
	var msg [5]byte
	for {
		if _, err = io.ReadFull(pipe, msg[:]); err != nil {
			break
		}
		if msg[0] != 0 {
			ch <- event{path: "panel", touch: &touchPoint{int(binary.LittleEndian.Uint16(msg[1:3])), int(binary.LittleEndian.Uint16(msg[3:])), !down}}
		}
		down = msg[0] != 0
	}
	err = cmd.Wait()
	fmt.Fprintln(report, "worker ended", err)
	log.Printf("stage=input.touch-exit error=%v", err)
}
