package main

import (
	"encoding/binary"
	"fmt"
	"io"
	"log"
	"os"
	"os/exec"
	"path/filepath"
	"sync/atomic"
	"syscall"
	"time"
	"unsafe"
)

// The I2C data register pops its FIFO on each physical 32-bit load.
func panelLoad(m []byte, off int) uint32 {
	return atomic.LoadUint32((*uint32)(unsafe.Pointer(&m[off])))
}

func panelStore(m []byte, off int, value uint32) {
	atomic.StoreUint32((*uint32)(unsafe.Pointer(&m[off])), value)
}

// Use only I2C0. The same slave address on I2C2 belongs to the eye sensor.
func touchRead(bus []byte, register byte, data []byte) error {
	const addr = 0x38
	const tx = 0xb0e // divisor, ACK enable, 7-bit address, master
	const rx = tx | 1
	if panelLoad(bus, 4)&0x100 != 0 {
		return fmt.Errorf("I2C0 busy")
	}
	wait := func(done func() bool) error {
		deadline := time.Now().Add(30 * time.Millisecond)
		for time.Now().Before(deadline) {
			flags := panelLoad(bus, 0x10)
			if flags&0x2ec != 0 {
				return fmt.Errorf("I2C0 interrupt %#x", flags)
			}
			if done() {
				return nil
			}
		}
		return fmt.Errorf("I2C0 timeout status=%#x irq=%#x", panelLoad(bus, 4), panelLoad(bus, 0x10))
	}
	panelStore(bus, 0x10, 0x2ff)
	panelStore(bus, 0, tx|0x40)
	panelStore(bus, 0xc, uint32(register))
	panelStore(bus, 8, addr)
	if err := wait(func() bool { return panelLoad(bus, 0x10)&1 != 0 && panelLoad(bus, 4)&0x100 == 0 }); err != nil {
		return err
	}
	panelStore(bus, 0x10, 1)
	panelStore(bus, 0, rx|0x40)
	panelStore(bus, 0x14, uint32(len(data)))
	panelStore(bus, 8, addr)
	for i := range data {
		if err := wait(func() bool { return panelLoad(bus, 4)&0x20 != 0 }); err != nil {
			return err
		}
		data[i] = byte(panelLoad(bus, 0xc))
	}
	return wait(func() bool { return panelLoad(bus, 0x10)&1 != 0 && panelLoad(bus, 4)&0x100 == 0 })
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
	// Nikon's I2C0 descriptor has clock ID 0x10018. Clock word 1,
	// bit 24 is active low; its CLR/SET aliases only affect this channel.
	clocks, err := syscall.Mmap(int(f.Fd()), 0x04281000, 4096, syscall.PROT_READ|syscall.PROT_WRITE, syscall.MAP_SHARED)
	if err != nil {
		return err
	}
	defer syscall.Munmap(clocks)
	const clockBit = 1 << 24
	if panelLoad(clocks, 0x3c)&clockBit != 0 {
		panelStore(clocks, 0x23c, clockBit)
		defer panelStore(clocks, 0x13c, clockBit)
		if panelLoad(clocks, 0x3c)&clockBit != 0 {
			return fmt.Errorf("I2C0 clock did not enable")
		}
	}
	original := panelLoad(bus, 0)
	if original != 0 || panelLoad(bus, 4)&0x100 != 0 {
		return fmt.Errorf("I2C0 already active ctrl=%#x", original)
	}
	defer func() {
		panelStore(bus, 0, 0x40)
		panelStore(bus, 0x10, 0x2ff)
		panelStore(bus, 0, original)
	}()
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
	logged := 0
	var msg [5]byte
	for {
		if _, err = io.ReadFull(pipe, msg[:]); err != nil {
			break
		}
		if msg[0] != 0 {
			x, y := int(binary.LittleEndian.Uint16(msg[1:3])), int(binary.LittleEndian.Uint16(msg[3:]))
			ch <- event{path: "panel", touch: &touchPoint{x, y, !down}}
			if !down && logged < 8 {
				fmt.Fprintf(report, "panel press x=%d y=%d\n", x, y)
				logged++
			}
		}
		down = msg[0] != 0
	}
	err = cmd.Wait()
	fmt.Fprintln(report, "worker ended", err)
	log.Printf("stage=input.touch-exit error=%v", err)
}
