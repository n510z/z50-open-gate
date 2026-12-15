package main

import (
	"crypto/sha256"
	"encoding/binary"
	"fmt"
	"io"
	"os"
	"strings"
	"sync/atomic"
	"syscall"
	"unsafe"
)

const radioBase = 0xc1000000
const stockRadioSize = 0x246ec0
const stockRadioDigest = "c79725dfba665288168f047d2d3b3ceede1041de0295e5850675a38f9dde584e"

func radioReservation() error {
	const reserved = "/proc/device-tree/reserved-memory/radio@c1000000"
	reg, err := os.ReadFile(reserved + "/reg")
	if err != nil || fmt.Sprintf("%x", reg) != "c100000000600000" {
		return fmt.Errorf("unexpected ARM926 memory reservation: %x (%v)", reg, err)
	}
	_, err = os.Stat(reserved + "/no-map")
	return err
}

func readStockRadio(r io.Reader) ([]byte, error) {
	image, err := io.ReadAll(io.LimitReader(r, stockRadioSize+1))
	if err != nil {
		return nil, err
	}
	digest := fmt.Sprintf("%x", sha256.Sum256(image))
	if len(image) != stockRadioSize || digest != stockRadioDigest {
		return nil, fmt.Errorf("unexpected ARM926 image: bytes=%d sha256=%s", len(image), digest)
	}
	return image, nil
}

// Transfer only to the no-map DDR reservation. Vector SRAM, address-window
// configuration and reset control remain owned by the board boot sequence.
func stageRadioImage() error {
	if !isZ50() {
		return fmt.Errorf("requires Nikon Z50")
	}
	if err := radioReservation(); err != nil {
		return err
	}
	// The upper-bank fallback has a different physical kernel placement.
	iomem, err := os.ReadFile("/proc/iomem")
	if err != nil || !strings.Contains(string(iomem), "81000000-c0ffffff : System RAM\n") ||
		!strings.Contains(string(iomem), "c1600000-dfbfffff : System RAM\n") {
		return fmt.Errorf("requires R67 full DDR layout with ARM926 memory excluded")
	}
	source, err := os.Open("/run/z50-log/Z50LINUX/ARM926.BIN")
	if err != nil {
		return err
	}
	defer source.Close()
	image, err := readStockRadio(source)
	if err != nil {
		return err
	}
	mem, err := os.OpenFile("/dev/mem", os.O_RDWR|os.O_SYNC, 0)
	if err != nil {
		return err
	}
	defer mem.Close()
	control, err := syscall.Mmap(int(mem.Fd()), 0x04281000, 4096, syscall.PROT_READ, syscall.MAP_SHARED)
	if err != nil {
		return err
	}
	defer syscall.Munmap(control)
	reset := (*uint32)(unsafe.Pointer(&control[0x5c]))
	if atomic.LoadUint32(reset)&1 == 0 {
		return fmt.Errorf("ARM926 reset is released")
	}
	ram, err := syscall.Mmap(int(mem.Fd()), radioBase, len(image), syscall.PROT_READ|syscall.PROT_WRITE, syscall.MAP_SHARED)
	if err != nil {
		return err
	}
	defer syscall.Munmap(ram)
	for off := 0; off < len(image); off += 4 {
		if off%4096 == 0 && atomic.LoadUint32(reset)&1 == 0 {
			return fmt.Errorf("ARM926 reset released during copy at %#x", off)
		}
		atomic.StoreUint32((*uint32)(unsafe.Pointer(&ram[off])), binary.LittleEndian.Uint32(image[off:]))
	}
	// Read every word back from the physical mapping, independently of the SD buffer.
	for off := 0; off < len(image); off += 4 {
		got := atomic.LoadUint32((*uint32)(unsafe.Pointer(&ram[off])))
		want := binary.LittleEndian.Uint32(image[off:])
		if got != want {
			return fmt.Errorf("ARM926 readback at %#x: got %08x want %08x", radioBase+uint32(off), got, want)
		}
	}
	if atomic.LoadUint32(reset)&1 == 0 {
		return fmt.Errorf("ARM926 reset released during readback")
	}
	fmt.Printf("ARM926 staged and verified: bytes=%d sha256=%s reset=held\n", len(image), stockRadioDigest)
	return nil
}

// Compare immutable instructions at three different pages of the C2.60 ARM926 image.
// An image match alone cannot show that the processor has left reset.
func checkRadioImage() error {
	if err := radioReservation(); err != nil {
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
