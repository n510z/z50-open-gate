package main

import (
	"encoding/binary"
	"fmt"
	"io"
	"log"
	"os"
	"os/exec"
	"syscall"
	"time"
)

// Keep acquisition outside PID 1, as with the LCD MMIO worker. SPI1 receives
// MCU frames. SPI0 carries outgoing MCU commands and is never opened here.
func readCameraButtons() error {
	if !isZ50() {
		return fmt.Errorf("requires Nikon Z50")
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
	gpio, off, err := m.page(0x04282014)
	if err != nil {
		return err
	}
	spi, base, err := m.page(0x2c0a0100)
	if err != nil {
		return err
	}
	spi = spi[base:]
	report, err := os.Create("/run/exmcu.log")
	if err != nil {
		return err
	}
	defer report.Close()
	fmt.Fprintf(report, "waiting for SPI1 RX: GPIO=%08x status=%08x format=%08x\n", read32(gpio, off), read32(spi, 0x14), read32(spi, 0x10))
	attempts := 0
	var pending bool
	var frame [256]byte
	for {
		time.Sleep(8 * time.Millisecond)
		ready := read32(gpio, off)&0x400 != 0
		if !ready {
			pending = false
			continue
		}
		if pending || read32(spi, 0x3c) != 0 {
			continue
		}
		pending = true
		format := read32(spi, 0x10)
		reg32(spi, 0x10, format&^0x1f00|0xf00)
		reg32(spi, 0x3c, 1)
		complete := true
		deadline := time.Now().Add(100 * time.Millisecond)
		for i := 0; i < len(frame); i += 2 {
			if read32(spi, 0x14)&0x10 != 0 {
				complete = false
				break
			}
			reg32(spi, 0, 0xffff) // dummy clocks on the receive channel
			for read32(spi, 0x14)&0x20 != 0 && time.Now().Before(deadline) {
				time.Sleep(10 * time.Microsecond)
			}
			if read32(spi, 0x14)&0x20 != 0 {
				complete = false
				break
			}
			binary.LittleEndian.PutUint16(frame[i:], uint16(read32(spi, 4)))
		}
		reg32(spi, 0x3c, 0)
		reg32(spi, 0x10, format)
		attempts++
		if attempts <= 16 {
			fmt.Fprintf(report, "receive=%d complete=%t header=%x\n", attempts, complete, frame[:12])
		}
		if complete {
			if keys, ok := decodeCameraButtons(frame[:]); ok {
				if _, err := os.Stdout.Write([]byte{keys}); err != nil {
					return err
				}
			}
		}
	}
}

func cameraButtonEvents(ch chan<- event) {
	for !lcdReady.Load() {
		time.Sleep(100 * time.Millisecond)
	}
	cmd := exec.Command("/proc/self/exe", "exmcu-rx")
	cmd.Stderr = os.Stderr
	pipe, err := cmd.StdoutPipe()
	if err != nil {
		log.Print(err)
		return
	}
	if err := cmd.Start(); err != nil {
		log.Print(err)
		return
	}
	defer func() {
		ch <- event{path: "exmcu", gone: true}
		log.Printf("stage=input.exmcu-exit error=%v", cmd.Wait())
	}()
	var previous byte
	var state [1]byte
	for {
		if _, err := io.ReadFull(pipe, state[:]); err != nil {
			return
		}
		for i, button := range cameraButtons {
			if (previous^state[0])&(1<<i) != 0 {
				ch <- event{path: "exmcu", kind: 1, code: button.code, value: int((state[0] >> i) & 1)}
			}
		}
		previous = state[0]
	}
}
