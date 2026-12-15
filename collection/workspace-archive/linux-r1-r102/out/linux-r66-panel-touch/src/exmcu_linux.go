package main

import (
	"encoding/binary"
	"fmt"
	"io"
	"log"
	"os"
	"os/exec"
	"sync/atomic"
	"syscall"
	"time"
	"unsafe"
)

// The kernel creates ttyGS0 during DWC3 probe. On the camera the DMA event
// address can still read zero at that point. Observe the register pair before
// programming SPI; a host connection is not required for this check.
func waitForUSBProbe(m *lcdMMIO, report io.Writer) {
	deadline := time.Now().Add(90 * time.Second)
	var previous uint32
	stable := 0
	for time.Now().Before(deadline) {
		if _, err := os.Stat("/dev/ttyGS0"); err == nil {
			addr, ea := m.read(0x2aa0c400)
			size, es := m.read(0x2aa0c408)
			if ea == nil && es == nil && addr >= 0x81000000 && addr&3 == 0 && size&0xffff == 4096 {
				if addr == previous {
					stable++
				} else {
					stable = 1
				}
				previous = addr
				if stable >= 5 {
					fmt.Fprintf(report, "USB event buffer ready addr=%08x size=%08x\n", addr, size)
					return
				}
			} else {
				stable = 0
			}
		} else {
			stable = 0
		}
		time.Sleep(500 * time.Millisecond)
	}
	fmt.Fprintln(report, "USB probe timeout before SPI setup; starting standalone input")
}

// Send one MCU request on the SoC transmit channel. Each transmitted
// word also fills the local RX FIFO; drain it before shifting the next word.
func sendMCURequest(tx []byte, gpio []byte, off int, frame [256]byte) error {
	if read32(gpio, off)&0x200 == 0 || read32(tx, 0x3c) != 0 {
		return fmt.Errorf("SPI0 not ready")
	}
	for _, setting := range cameraSPISettings {
		original := read32(tx, setting.offset)
		defer reg32(tx, setting.offset, original)
		reg32(tx, setting.offset, setting.value)
		if read32(tx, setting.offset) != setting.value {
			return fmt.Errorf("SPI0 configuration readback at %02x", setting.offset)
		}
	}
	reg32(tx, 0x3c, 1)
	defer reg32(tx, 0x3c, 0)
	deadline := time.Now().Add(250 * time.Millisecond)
	for i := 0; i < len(frame); i += 2 {
		for read32(tx, 0x14)&0x10 != 0 {
			if time.Now().After(deadline) {
				return fmt.Errorf("TX full at word %d", i/2)
			}
		}
		reg32(tx, 0, uint32(binary.LittleEndian.Uint16(frame[i:])))
		for read32(tx, 0x14)&0x20 != 0 {
			if time.Now().After(deadline) {
				return fmt.Errorf("no shift completion at word %d", i/2)
			}
		}
		atomic.LoadUint32((*uint32)(unsafe.Pointer(&tx[4])))
	}
	return nil
}

var cameraSPISettings = [...]struct {
	offset int
	value  uint32
}{{0x08, 2}, {0x0c, 0x2b}, {0x10, 0x0f00}, {0x34, 0x9091}, {0x4c, 0x8080}}

// Retain the latest distinct MCU reports in tmpfs for comparison around the
// physical power-switch transition. Fixed-width ASCII fits the USB cat limit.
type mcuTrace struct {
	file  *os.File
	last  [256][256]byte
	seen  [256]bool
	start time.Time
	count uint32
}

func (t *mcuTrace) record(frame [256]byte) error {
	family := frame[0]
	if t.seen[family] && t.last[family] == frame {
		return nil
	}
	seq := t.count
	line := fmt.Sprintf("%08x %016x %x\n", seq, time.Since(t.start).Microseconds(), frame)
	if _, err := t.file.WriteAt([]byte(line), int64(seq%112)*int64(len(line))); err != nil {
		return err
	}
	t.count++
	t.seen[family] = true
	t.last[family] = frame
	return nil
}

// Stock run 02 released P7.0 with its data latch low, output direction set,
// and pull direction high. Only reproduce the observed change in that state.
func stockOffPin(m *lcdMMIO, journal io.Writer) func() {
	noop := func() {}
	for _, cond := range []struct{ addr, bit uint32 }{
		{0x0428201c, 0}, {0x0428211c, 1}, {0x0428241c, 1},
	} {
		v, err := m.read(cond.addr)
		if err != nil || v&1 != cond.bit {
			fmt.Fprintf(journal, "z50: P7.0 skip reg=%08x value=%08x error=%v\n", cond.addr, v, err)
			return noop
		}
	}
	regs := [...]uint32{0x0428221c, 0x0428231c} // EPCR, PUDER
	var changed []uint32
	restore := func() {
		for i := len(changed) - 1; i >= 0; i-- {
			addr := changed[i]
			if v, err := m.read(addr); err == nil {
				if err = m.write(addr, v|1); err != nil {
					fmt.Fprintln(journal, "z50: P7.0 restore:", err)
				}
			}
		}
	}
	for _, addr := range regs {
		v, err := m.read(addr)
		if err == nil && v&1 != 0 {
			err = m.write(addr, v&^1)
			if err == nil {
				changed = append(changed, addr)
			}
		}
		after, readErr := m.read(addr)
		if err != nil || readErr != nil || after != v&^1 {
			fmt.Fprintf(journal, "z50: P7.0 failed reg=%08x before=%08x after=%08x errors=%v/%v\n", addr, v, after, err, readErr)
			restore()
			return noop
		}
		fmt.Fprintf(journal, "z50: P7.0 reg=%08x before=%08x after=%08x\n", addr, v, after)
	}
	return restore
}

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
	diag := io.MultiWriter(report, os.Stderr)
	fmt.Fprintln(diag, "input: waiting for USB controller initialization")
	waitForUSBProbe(&m, diag)
	if read32(spi, 0x3c) != 0 {
		return fmt.Errorf("SPI1 already enabled")
	}
	// Both stock Z50 input captures agree on this idle RX configuration.
	// Program it before waiting for ready, then check each register independently.
	for _, setting := range cameraSPISettings {
		offset, original := setting.offset, read32(spi, setting.offset)
		defer reg32(spi, offset, original)
		reg32(spi, offset, setting.value)
		actual := read32(spi, offset)
		fmt.Fprintf(diag, "SPI1+%02x: %08x -> %08x\n", offset, original, actual)
		if actual != setting.value {
			return fmt.Errorf("SPI1+%02x readback %08x, expected %08x", offset, actual, setting.value)
		}
	}
	fmt.Fprintf(report, "waiting for SPI1 RX: GPIO=%08x status=%08x format=%08x\n", read32(gpio, off), read32(spi, 0x14), read32(spi, 0x10))
	tx, txBase, err := m.page(0x2c0a0000)
	if err != nil {
		return err
	}
	if err := sendMCURequest(tx[txBase:], gpio, off, cameraVersionRequest()); err != nil {
		fmt.Fprintf(diag, "version request: %v\n", err)
	} else {
		fmt.Fprintln(diag, "version request: shifted 128 words")
	}
	trace := mcuTrace{start: time.Now()}
	trace.file, err = os.Create("/run/mcu-trace.txt")
	if err == nil {
		defer trace.file.Close()
	} else {
		fmt.Fprintln(diag, "MCU trace:", err)
	}
	powerLog := diag
	if kmsg, openErr := os.OpenFile("/dev/kmsg", os.O_WRONLY, 0); openErr == nil {
		defer kmsg.Close()
		powerLog = io.MultiWriter(kmsg, diag)
	} else {
		fmt.Fprintln(diag, "power lever: card console unavailable:", openErr)
	}
	// The existing boot journal mounts only cards prepared with LOG.ENABLE.
	if _, statErr := os.Stat("/run/z50-log/Z50LINUX/LOG.ENABLE"); statErr == nil {
		pf, openErr := os.OpenFile("/run/z50-log/Z50LINUX/POWER.LOG", os.O_CREATE|os.O_APPEND|os.O_WRONLY|os.O_SYNC, 0644)
		if openErr == nil {
			defer pf.Close()
			powerLog = io.MultiWriter(powerLog, pf)
			fmt.Fprintln(powerLog, "z50: power trace boot", read("/proc/sys/kernel/random/boot_id"))
		} else {
			fmt.Fprintln(powerLog, "z50: power trace open:", openErr)
		}
	}
	var leverReported bool
	attempts := 0
	var pending bool
	var frame [256]byte
	var lever cameraPowerLever
	var previousKeys byte
	var versionSeen bool
	var keyChanges int
	var seenFamily [256]bool
	var modeDeadline, finalRequestAt, powerOffAt time.Time
	var observedStatusIDs [256]bool
	for {
		time.Sleep(250 * time.Microsecond)
		if !modeDeadline.IsZero() && time.Now().After(modeDeadline) {
			fmt.Fprintln(powerLog, "z50: mode 3 reply timeout, Linux still running")
			modeDeadline = time.Time{}
		}
		if !finalRequestAt.IsZero() && !time.Now().Before(finalRequestAt) {
			finalRequestAt = time.Time{}
			if err := sendMCURequest(tx[txBase:], gpio, off, cameraFinalRequest()); err != nil {
				fmt.Fprintln(powerLog, "z50: final request failed:", err)
			} else {
				fmt.Fprintln(powerLog, "z50: final request 0c sent")
				observedStatusIDs = [256]bool{}
				powerOffAt = time.Now().Add(120 * time.Millisecond)
			}
		}
		if !powerOffAt.IsZero() && !time.Now().Before(powerOffAt) {
			powerOffAt = time.Time{}
			// lcd_sequence.txt ends with P9.1 configured as a GPIO output.
			// Clear only that output before Linux stops servicing the display.
			const backlightGPIO = 0x04282024
			if err := m.write(backlightGPIO, 0x00020000); err != nil {
				fmt.Fprintln(powerLog, "z50: backlight disable:", err)
			} else if value, err := m.read(backlightGPIO); err != nil || value&2 != 0 {
				fmt.Fprintf(powerLog, "z50: backlight low not confirmed: gpio=%08x error=%v\n", value, err)
			} else {
				fmt.Fprintln(powerLog, "z50: backlight GPIO low")
			}
			restorePin := stockOffPin(&m, powerLog)
			fmt.Fprintln(powerLog, "z50: sync complete, requesting kernel power-off")
			if err := syscall.Reboot(syscall.LINUX_REBOOT_CMD_POWER_OFF); err != nil {
				restorePin()
				fmt.Fprintln(powerLog, "z50: kernel power-off:", err)
				if restoreErr := m.write(backlightGPIO, 0x00020002); restoreErr != nil {
					fmt.Fprintln(powerLog, "z50: backlight restore:", restoreErr)
				}
			}
		}
		ready := read32(gpio, off)&0x400 != 0
		if !ready {
			pending = false
			continue
		}
		if pending || read32(spi, 0x3c) != 0 {
			continue
		}
		pending = true
		// Stock EG 0x1005bf9e clears P6.12 before starting the read.
		// The high half of this GPIO register is the per-pin write mask.
		reg32(gpio, off+4, 0x10000000)
		reg32(spi, 0x3c, 1)
		complete := true
		deadline := time.Now().Add(100 * time.Millisecond)
		for i := 0; i < len(frame); i += 2 {
			for read32(spi, 0x14)&0x10 != 0 && time.Now().Before(deadline) {
			}
			if time.Now().After(deadline) {
				complete = false
				break
			}
			reg32(spi, 0, 0xffff) // dummy clocks on the receive channel
			for read32(spi, 0x14)&0x20 != 0 && time.Now().Before(deadline) {
				// Poll until this word has shifted, as on the working TX path.
			}
			if read32(spi, 0x14)&0x20 != 0 {
				complete = false
				break
			}
			binary.LittleEndian.PutUint16(frame[i:], uint16(read32(spi, 4)))
		}
		reg32(spi, 0x3c, 0)
		valid := complete && validMCUFrame(frame[:])
		if valid {
			// Stock EG 0x1005c010 acknowledges a validated frame on P6.12.
			reg32(gpio, off+4, 0x10001000)
		}
		if valid && trace.file != nil {
			if err := trace.record(frame); err != nil {
				fmt.Fprintln(diag, "MCU trace:", err)
				trace.file = nil
			}
		}
		attempts++
		if attempts <= 16 {
			fmt.Fprintf(diag, "receive=%d complete=%t header=%x\n", attempts, complete, frame[:12])
		}
		if complete {
			if !seenFamily[frame[0]] {
				seenFamily[frame[0]] = true
				var sum byte
				for _, b := range frame {
					sum += b
				}
				fmt.Fprintf(diag, "family=%02x sum=%02x frame=%x\n", frame[0], sum, frame)
			}
			if version, ok := cameraVersionReply(frame[:]); ok && !versionSeen {
				versionSeen = true
				fmt.Fprintf(diag, "MCU version reply: %s\n", version)
			}
			if !modeDeadline.IsZero() && cameraOffModeReply(frame[:]) {
				modeDeadline = time.Time{}
				fmt.Fprintln(powerLog, "z50: MCU confirmed mode 3")
				// Stock run 01: mode reply at 3246 ms, final request at 3348 ms.
				finalRequestAt = time.Now().Add(100 * time.Millisecond)
			}
			if !powerOffAt.IsZero() && valid && frame[0] == 1 && !observedStatusIDs[frame[8]] {
				observedStatusIDs[frame[8]] = true
				fmt.Fprintf(powerLog, "z50: status window route=%d length=%d body=%x\n",
					frame[1], binary.LittleEndian.Uint16(frame[2:4]), frame[8:16])
			}
			if valid && frame[0] == 2 && frame[1] == 2 && binary.LittleEndian.Uint16(frame[2:4]) == 121 && frame[8] == 1 && frame[12] <= 1 {
				if frame[12] == 1 && !lever.on && (!modeDeadline.IsZero() || !finalRequestAt.IsZero() || !powerOffAt.IsZero()) {
					modeDeadline, finalRequestAt, powerOffAt = time.Time{}, time.Time{}, time.Time{}
					fmt.Fprintln(powerLog, "z50: lever ON, cancelled pending shutdown")
				}
				if !leverReported {
					fmt.Fprintf(powerLog, "z50: power lever initial=%d\n", frame[12])
					leverReported = true
				}
				if lever.turnedOff(frame[12]) {
					fmt.Fprintln(powerLog, "z50: power lever ON -> OFF, starting sync")
					syscall.Sync()
					if err := sendMCURequest(tx[txBase:], gpio, off, cameraOffModeRequest()); err != nil {
						fmt.Fprintln(powerLog, "z50: mode 3 transmit failed:", err)
					} else {
						fmt.Fprintln(powerLog, "z50: mode 3 sent, waiting for reply")
						modeDeadline = time.Now().Add(2 * time.Second)
					}
				}
			}
			if keys, ok := decodeCameraButtons(frame[:]); ok {
				if keys != previousKeys && keyChanges < 64 {
					fmt.Fprintf(diag, "button change %02x -> %02x\n", previousKeys, keys)
					keyChanges++
				}
				previousKeys = keys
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
