package main

import (
	"encoding/binary"
	"fmt"
	"os"
	"syscall"
	"time"
)

// BTUP04 source 28. The A7 passes five words by address and waits for
// service 3 command 0. The stock reply is four words, ending in zero.
const radioConfigPage = 0xc509d000
const radioConfigOffset = 0x798
const radioConfigSeq = btVersionSequence + 1

func configureStockRadio(mem *os.File, windows, gpio, ipcu radioMMIO) (result error) {
	const node = "/proc/device-tree/reserved-memory/bt-config@c509d000"
	reg, err := os.ReadFile(node + "/reg")
	if err != nil || len(reg) != 8 || binary.BigEndian.Uint32(reg) != radioConfigPage || binary.BigEndian.Uint32(reg[4:]) != 4096 {
		return fmt.Errorf("missing BT argument page reservation")
	}
	if _, err := os.Stat(node + "/no-map"); err != nil {
		return err
	}
	iomem, err := os.ReadFile("/proc/iomem")
	if err != nil || !radioDDRLayout(string(iomem)) {
		return fmt.Errorf("unexpected radio RAM layout")
	}
	page, err := mapRadioPage(mem, radioConfigPage)
	if err != nil {
		return err
	}
	defer syscall.Munmap(page)
	for i, word := range [...]uint32{0, 0, 3000000, 0x00010101, 0x01010100} {
		off := radioConfigOffset + i*4
		page.store(off, word)
		if page.load(off) != word {
			return fmt.Errorf("BT argument readback at word %d", i)
		}
	}
	const selectorMask = 0x44
	initial := windows.load(0x88)
	if initial&selectorMask != selectorMask {
		return fmt.Errorf("unexpected BT group selector %08x", initial)
	}
	prep, err := os.OpenFile("/run/radio-prepare.ready", os.O_CREATE|os.O_EXCL|os.O_WRONLY, 0600)
	if err != nil {
		return err
	}
	prep.Close()
	// One test per boot, including on timeout (a partial TX may have reached the MCU).
	if !waitRadioMarker("/run/radio-prepare.sent", 2*time.Second) {
		os.Remove("/run/radio-prepare.ready")
		return fmt.Errorf("MCU preparation TX missing")
	}
	time.Sleep(539 * time.Millisecond)
	windows.store(0x88, initial&^selectorMask)
	defer func() {
		windows.store(0x88, windows.load(0x88)|selectorMask)
		if windows.load(0x88)&selectorMask != selectorMask {
			result = fmt.Errorf("group selector restore failed: %v", result)
		}
	}()
	if windows.load(0x88)&selectorMask != 0 {
		return fmt.Errorf("BT group selector did not switch")
	}
	const request = "/run/radio-power-test.ready"
	f, err := os.OpenFile(request, os.O_WRONLY|os.O_CREATE|os.O_EXCL, 0600)
	if err != nil {
		return err
	}
	f.Close()
	defer os.Remove(request)
	if !waitRadioMarker("/run/radio-power.sent", 2*time.Second) {
		return fmt.Errorf("no MCU power TX confirmation")
	}
	defer func() {
		if !waitRadioMarker("/run/radio-power.off", 3*time.Second) {
			result = fmt.Errorf("no MCU power-off TX confirmation: %v", result)
		}
	}()
	time.Sleep(76 * time.Millisecond)
	return checkRadioPinMux(gpio, func() error {
		if gpio.load(0x220)&0xc000 != 0xc000 {
			return fmt.Errorf("BT UART mux unavailable")
		}
		box, err := ipcu.sendStockCall([8]uint32{radioConfigSeq, 3, 0, radioConfigPage + radioConfigOffset, 0, 0, 0, 1})
		if err != nil {
			return err
		}
		fmt.Println("BT service 3 config sent")
		ack, reply := false, false
		for end := time.Now().Add(time.Second); time.Now().Before(end); {
			if _, err := os.Stat("/run/radio-power.sent"); err != nil {
				return fmt.Errorf("BT power window closed")
			}
			notification, ok, err := ipcu.receive(3)
			if err != nil {
				return err
			}
			if ok {
				fmt.Printf("BT startup notification seq=%x svc=%x cmd=%x\n", notification[0], notification[1], notification[2])
			}
			if !ack && ipcu.load(box) == 1 && ipcu.load(box+0x38) == 1<<8 {
				ipcu.store(box+0x34, 1<<8)
				ipcu.store(box, 0)
				ack = true
			}
			msg, ok, err := ipcu.receive(4)
			if err != nil {
				return err
			}
			if ok {
				fmt.Printf("BT service 3 reply seq=%x svc=%x cmd=%x result=%x\n", msg[0], msg[1], msg[2], msg[3])
				if msg[0] != radioConfigSeq || msg[1] != 3 || msg[2] != 0 {
					return fmt.Errorf("unexpected BT config reply header")
				}
				if msg[3] != 0 {
					return fmt.Errorf("BT UART open returned %d", int32(msg[3]))
				}
				reply = true
			}
			if ack && reply {
				fmt.Println("BT service 3 config verified")
				return nil
			}
			time.Sleep(time.Millisecond)
		}
		return fmt.Errorf("BT config timeout ack=%t reply=%t", ack, reply)
	})
}

func waitRadioMarker(path string, duration time.Duration) bool {
	for end := time.Now().Add(duration); time.Now().Before(end); {
		if _, err := os.Stat(path); err == nil {
			return true
		}
		time.Sleep(5 * time.Millisecond)
	}
	return false
}
