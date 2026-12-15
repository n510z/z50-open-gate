package main

import "fmt"

// C2.60 BTUP02.BIN, source 22: only EPCR8[15:14] changed and then
// returned to idle. Source 18..21 maps the four UART-side resources.
func checkRadioPinMux(gpio radioMMIO, query func() error) (result error) {
	const port = 0x20
	const epcr = 0x200 + port
	const pins uint32 = 3 << 14
	dir, mux := gpio.load(0x100+port), gpio.load(epcr)
	pull, polarity := gpio.load(0x300+port), gpio.load(0x400+port)
	fmt.Printf("BT P8 baseline DDR=%04x EPCR=%04x PUDER=%04x PUDCR=%04x\n", dir, mux, pull, polarity)
	for _, bank := range []int{9, 10, 11} {
		o := bank * 4
		fmt.Printf("BT P%d baseline data=%04x DDR=%04x EPCR=%04x PUDER=%04x PUDCR=%04x\n",
			bank, gpio.load(o), gpio.load(0x100+o), gpio.load(0x200+o), gpio.load(0x300+o), gpio.load(0x400+o))
	}
	if dir&pins != pins || (mux|pull|polarity)&pins != 0 {
		fmt.Println("BT mux skipped: board differs from Nikon idle")
		return query()
	}
	// Other subsystems own the remaining bits. Restore only these two.
	defer func() {
		gpio.store(epcr, gpio.load(epcr)&^pins)
		if gpio.load(epcr)&pins != 0 {
			result = fmt.Errorf("BT mux restore failed (previous result: %v)", result)
		} else if result == nil {
			fmt.Println("BT P8.14/15 mux and IPCU verified; idle restored")
		}
	}()
	gpio.store(epcr, mux|pins)
	if gpio.load(epcr)&pins != pins {
		return fmt.Errorf("BT mux enable readback failed")
	}
	return query()
}
