package main

import (
	"fmt"
	"os"
	"syscall"
)

// Compare immutable instructions at three different pages of the C2.60 ARM926 image.
// An image match alone cannot show that the processor has left reset.
func checkRadioImage() error {
	const reserved = "/proc/device-tree/reserved-memory/radio@c1000000"
	reg, err := os.ReadFile(reserved + "/reg")
	if err != nil || fmt.Sprintf("%x", reg) != "c100000000600000" {
		return fmt.Errorf("radio reservation missing or unexpected")
	}
	if _, err = os.Stat(reserved + "/no-map"); err != nil {
		return err
	}
	f, err := os.Open("/dev/mem")
	if err != nil {
		return err
	}
	defer f.Close()
	matched := 0
	for _, sig := range []struct {
		addr     int64
		expected string
	}{
		{0xc1000060, "0000a0e30010a0e30020a0e30030a0e3"},
		{0xc1076be2, "70b504000025c4f7adfe2069002801d1"},
		{0xc11047ec, "704700000120a0e19200c1e01eff2fe1"},
	} {
		page, err := syscall.Mmap(int(f.Fd()), sig.addr&^4095, 4096, syscall.PROT_READ, syscall.MAP_SHARED)
		if err != nil {
			return fmt.Errorf("map %08x: %w", sig.addr, err)
		}
		offset := int(sig.addr & 4095)
		same := fmt.Sprintf("%x", page[offset:offset+16]) == sig.expected
		if err = syscall.Munmap(page); err != nil {
			return err
		}
		if same {
			matched++
		}
		fmt.Printf("ARM926 address=%08x matches-stock=%t\n", sig.addr, same)
	}
	fmt.Printf("ARM926 C2.60 signatures=%d/3\n", matched)
	return nil
}
