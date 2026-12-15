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
		if err := os.WriteFile("/run/radio-power.release", []byte("done"), 0600); err != nil {
			result = fmt.Errorf("BT power release marker: %w", err)
		}
		if !waitRadioMarker("/run/radio-power.off", 3*time.Second) {
			result = fmt.Errorf("no MCU power-off TX confirmation: %v", result)
		}
	}()
	time.Sleep(76 * time.Millisecond)
	return checkRadioPinMux(gpio, func() error {
		if gpio.load(0x220)&0xc000 != 0xc000 {
			return fmt.Errorf("BT UART mux unavailable")
		}
		config := [8]uint32{radioConfigSeq, 3, 0, radioConfigPage + radioConfigOffset, 0, 0, 0, 1}
		events := classicEvents{}
		status, err := ipcu.stockStartupCall(config, "BT service 3 config", &events)
		if err != nil {
			return err
		}
		if status != 0 {
			return fmt.Errorf("BT UART open returned %d", status)
		}
		fmt.Println("BT service 3 config verified")
		// BTUP04: the next request uses the camera class and a local name.
		// Keep the entire name buffer mapped until after the core is held.
		const nameOffset = 0x900
		var name [256]byte
		copy(name[:], "Nikon Z50")
		for i := 0; i < len(name); i += 4 {
			word := binary.LittleEndian.Uint32(name[i:])
			page.store(nameOffset+i, word)
			if page.load(nameOffset+i) != word {
				return fmt.Errorf("BT name readback failed")
			}
		}
		initCall := [8]uint32{radioConfigSeq + 1, 2, 0, 0x080620, radioConfigPage + nameOffset, 0, 0, 1}
		status, err = ipcu.stockStartupCall(initCall, "BT Classic init", &events)
		if err != nil {
			return err
		}
		if status != 2 {
			return fmt.Errorf("BT Classic init returned %d", status)
		}
		fmt.Println("BT Classic init accepted")
		if err := ipcu.waitClassicEvent(&events, &events.initDone, 5*time.Second); err != nil {
			return fmt.Errorf("Classic init completion: %w", err)
		}
		if events.initStatus != 0 {
			return fmt.Errorf("Classic init event status %d", events.initStatus)
		}
		fmt.Println("BT Classic stack ready")
		inquiry := [8]uint32{radioConfigSeq + 2, 2, 14, 8, 20, 0, 0, 1}
		status, err = ipcu.stockStartupCall(inquiry, "BT inquiry", &events)
		if err != nil {
			return err
		}
		if status != 2 {
			return fmt.Errorf("BT inquiry returned %d", status)
		}
		if err := ipcu.waitClassicEvent(&events, &events.inquiryDone, 13*time.Second); err != nil {
			return fmt.Errorf("Classic inquiry completion: %w", err)
		}
		if events.inquiryStatus != 0 {
			return fmt.Errorf("Classic inquiry event status %d", events.inquiryStatus)
		}
		fmt.Printf("Inquiry complete: %d device reports\n", events.reports)
		return nil
	})
}

func (m radioMMIO) waitClassicEvent(events *classicEvents, done *bool, timeout time.Duration) error {
	for end := time.Now().Add(timeout); !*done; {
		if time.Now().After(end) {
			return fmt.Errorf("event timeout; mailbox busy=%x ch3=%x", m.load(0x900), m.load(0x8c))
		}
		if _, err := os.Stat("/run/radio-power.sent"); err != nil {
			return fmt.Errorf("power window closed")
		}
		if err := m.logStartupEvent(events); err != nil {
			return err
		}
		time.Sleep(time.Millisecond)
	}
	return nil
}

func (m radioMMIO) logStartupEvent(events *classicEvents) error {
	event, ok, err := m.receive(3)
	if ok {
		fmt.Printf("BT startup event %08x\n", event)
		events.observe(event)
	}
	return err
}

func (m radioMMIO) stockStartupCall(call [8]uint32, label string, events *classicEvents) (int32, error) {
	if _, err := os.Stat("/run/radio-power.sent"); err != nil {
		return 0, fmt.Errorf("BT power window closed before %s", label)
	}
	box, err := m.sendStockCall(call)
	if err != nil {
		return 0, err
	}
	fmt.Println(label + " sent")
	var ack, reply bool
	var status int32
	for end := time.Now().Add(time.Second); time.Now().Before(end); {
		if _, err := os.Stat("/run/radio-power.sent"); err != nil {
			return 0, fmt.Errorf("BT power window closed during %s", label)
		}
		if err := m.logStartupEvent(events); err != nil {
			return 0, err
		}
		if !ack && m.load(box) == 1 && m.load(box+0x38) == 1<<8 {
			m.store(box+0x34, 1<<8)
			m.store(box, 0)
			ack = true
		}
		msg, ok, err := m.receive(4)
		if err != nil {
			return 0, err
		}
		if ok {
			fmt.Printf("%s reply seq=%x svc=%x cmd=%x result=%x\n", label, msg[0], msg[1], msg[2], msg[3])
			if msg[0] != call[0] || msg[1] != call[1] || msg[2] != call[2] {
				return 0, fmt.Errorf("unexpected %s reply header", label)
			}
			status = int32(msg[3])
			reply = true
		}
		if ack && reply {
			return status, nil
		}
		time.Sleep(time.Millisecond)
	}
	return 0, fmt.Errorf("%s timeout ack=%t reply=%t", label, ack, reply)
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
