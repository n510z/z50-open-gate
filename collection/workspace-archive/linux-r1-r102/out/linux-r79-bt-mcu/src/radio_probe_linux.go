package main

import (
	"crypto/sha256"
	"encoding/binary"
	"fmt"
	"io"
	"os"
	"strconv"
	"strings"
	"sync/atomic"
	"syscall"
	"unsafe"
)

const radioBase = 0xc1000000
const radioEnd = 0xc160a000
const stockRadioSize = 0x246ec0
const stockRadioDigest = "c79725dfba665288168f047d2d3b3ceede1041de0295e5850675a38f9dde584e"

func radioReservation() error {
	const reserved = "/proc/device-tree/reserved-memory/radio@c1000000"
	reg, err := os.ReadFile(reserved + "/reg")
	if err != nil || len(reg) != 8 || binary.BigEndian.Uint32(reg) != radioBase || binary.BigEndian.Uint32(reg[4:]) != radioEnd-radioBase {
		return fmt.Errorf("unexpected ARM926 memory reservation: %x (%v)", reg, err)
	}
	_, err = os.Stat(reserved + "/no-map")
	return err
}

// Kernel memory resources can be split or rounded at section boundaries.
// Require RAM in both banks and reject every System RAM overlap.
func radioDDRLayout(iomem string) bool {
	var lower, upper bool
	for _, line := range strings.Split(iomem, "\n") {
		span, label, ok := strings.Cut(strings.TrimSpace(line), " : ")
		if !ok || label != "System RAM" {
			continue
		}
		left, right, ok := strings.Cut(span, "-")
		lo, e1 := strconv.ParseUint(left, 16, 64)
		hi, e2 := strconv.ParseUint(right, 16, 64)
		if !ok || e1 != nil || e2 != nil || hi < lo || ((lo < radioEnd && hi >= radioBase) || (lo < radioConfigPage+4096 && hi >= radioConfigPage)) {
			return false
		}
		lower = lower || (lo < 0xc0000000 && hi < radioBase)
		upper = upper || lo >= radioEnd
	}
	return lower && upper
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

// The CPU test returns the core to reset before staging the stock image.
func stageRadioImage(pinsReady bool) error {
	if !isZ50() {
		return fmt.Errorf("requires Nikon Z50")
	}
	if err := radioReservation(); err != nil {
		return err
	}
	// The upper-bank fallback has a different physical kernel placement.
	iomem, err := os.ReadFile("/proc/iomem")
	if err != nil || !radioDDRLayout(string(iomem)) {
		return fmt.Errorf("requires full DDR layout with ARM926 runtime memory excluded")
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
	control, err := syscall.Mmap(int(mem.Fd()), 0x04281000, 4096, syscall.PROT_READ|syscall.PROT_WRITE, syscall.MAP_SHARED)
	if err != nil {
		return err
	}
	defer syscall.Munmap(control)
	reset := (*uint32)(unsafe.Pointer(&control[0x5c]))
	if atomic.LoadUint32(reset)&1 == 0 {
		return fmt.Errorf("ARM926 reset is released")
	}
	if err := testRadioCPU(mem, reset); err != nil {
		return err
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
	return probeStockRadio(mem, reset, ram, pinsReady)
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
