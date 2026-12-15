package main

import (
	"encoding/binary"
	"fmt"
	"io"
	"os"
	"strings"
	"sync/atomic"
	"syscall"
	"time"
	"unsafe"
)

// Reset-mode ARMv5 code, position independent at either SRAM alias.
// All exception vectors park locally. The reset handler returns MIDR and
// a fresh word read from reserved DDR. It has no stack or peripheral access.
var radioTestVectors = [16]uint32{
	0xea000006, 0xea000004, 0xea000003, 0xea000002,
	0xea000001, 0xea000000, 0xeaffffff, 0xeafffffe,
	0xee100f10, // mrc p15, 0, r0, c0, c0, 0
	0xe58f000c, // str r0, [pc, #12] -> SRAM+0x38
	0xe59f100c, // ldr r1, [pc, #12] <- SRAM+0x3c
	0xe5912000, // ldr r2, [r1]
	0xe58f2004, // str r2, [pc, #4] -> SRAM+0x3c
	0xeafffff8, // branch to the local park loop
	0, 0xc1609800,
}

func testRadioCPU(mem *os.File, reset *uint32) (result error) {
	online, err := os.ReadFile("/sys/devices/system/cpu/online")
	if err != nil || strings.TrimSpace(string(online)) != "0-1" {
		return fmt.Errorf("CPU test requires both Cortex-A7 cores online")
	}
	const vectorBase = 0x04008000
	vectors, err := syscall.Mmap(int(mem.Fd()), vectorBase, 4096, syscall.PROT_READ|syscall.PROT_WRITE, syscall.MAP_SHARED)
	if err != nil {
		return err
	}
	defer syscall.Munmap(vectors)
	scratchAddr := radioTestVectors[15]
	if scratchAddr < radioBase+stockRadioSize || scratchAddr > radioEnd-4 || scratchAddr%4 != 0 {
		return fmt.Errorf("invalid CPU test scratch address")
	}
	page, err := syscall.Mmap(int(mem.Fd()), int64(scratchAddr &^ 4095), 4096, syscall.PROT_READ|syscall.PROT_WRITE, syscall.MAP_SHARED)
	if err != nil {
		return err
	}
	defer syscall.Munmap(page)
	scratch := (*uint32)(unsafe.Pointer(&page[scratchAddr&4095]))
	var saved [16]uint32
	word := func(i int) *uint32 { return (*uint32)(unsafe.Pointer(&vectors[4*i])) }
	for i := range saved {
		saved[i] = atomic.LoadUint32(word(i))
	}
	if saved[0] != 0x31474c53 || saved[1] != 0x224 || atomic.LoadUint32(reset) != 1 {
		return fmt.Errorf("unexpected boot checkpoint or core state")
	}
	// C2.60 task 0x102f9874 selects DDR windows before releasing ARM926.
	// FUN_10206808 packs the top address nibbles returned by FUN_101bc7c6.
	banks, err := syscall.Mmap(int(mem.Fd()), 0x20016000, 4096, syscall.PROT_READ, syscall.MAP_SHARED)
	if err != nil {
		return err
	}
	defer syscall.Munmap(banks)
	low := atomic.LoadUint32((*uint32)(unsafe.Pointer(&banks[0x24])))
	high := atomic.LoadUint32((*uint32)(unsafe.Pointer(&banks[0x2c])))
	if low != 0x80000000 || high != 0xc0000000 {
		return fmt.Errorf("unexpected DDR bank bases %08x %08x", low, high)
	}
	windows, err := syscall.Mmap(int(mem.Fd()), 0x04280000, 4096, syscall.PROT_READ|syscall.PROT_WRITE, syscall.MAP_SHARED)
	if err != nil {
		return err
	}
	defer syscall.Munmap(windows)
	selector := (*uint32)(unsafe.Pointer(&windows[0x74]))
	original := atomic.LoadUint32(selector)
	target := low>>28 | (high>>28)<<4
	if original != 0xa4 && original != target {
		return fmt.Errorf("unexpected ARM926 window register %08x", original)
	}
	before := atomic.LoadUint32(scratch)
	rng, err := os.Open("/dev/urandom")
	if err != nil {
		return err
	}
	defer rng.Close()
	var bytes [4]byte
	var nonce uint32
	for nonce == 0 || nonce == ^uint32(0) || nonce == scratchAddr || nonce == before {
		if _, err := io.ReadFull(rng, bytes[:]); err != nil {
			return err
		}
		nonce = binary.LittleEndian.Uint32(bytes[:])
	}
	// Restore the original vector words only after the readback of the hold
	// bit. The two A7 park words at +0xff0 and +0xff8 are never touched.
	defer func() {
		state := atomic.LoadUint32(reset)
		if state&1 == 0 {
			atomic.StoreUint32(reset, state|1)
		}
		if atomic.LoadUint32(reset)&1 == 0 {
			result = fmt.Errorf("could not reassert ARM926 hold; retaining park vectors")
			return
		}
		if atomic.LoadUint32(selector) != original {
			atomic.StoreUint32(selector, original)
		}
		windowRestored := atomic.LoadUint32(selector) == original
		for i, value := range saved {
			atomic.StoreUint32(word(i), value)
		}
		atomic.StoreUint32(scratch, before)
		for i, value := range saved {
			if atomic.LoadUint32(word(i)) != value {
				result = fmt.Errorf("vector restore mismatch at +%#x", i*4)
				return
			}
		}
		if atomic.LoadUint32(scratch) != before {
			result = fmt.Errorf("DDR scratch restore mismatch")
			return
		}
		if !windowRestored {
			result = fmt.Errorf("ARM926 DDR window restore failed")
			return
		}
		fmt.Println("ARM926 hold, vector SRAM and DDR scratch restored")
	}()
	atomic.StoreUint32(scratch, nonce)
	for i, value := range radioTestVectors {
		atomic.StoreUint32(word(i), value)
	}
	for i, value := range radioTestVectors {
		if atomic.LoadUint32(word(i)) != value {
			return fmt.Errorf("test vector readback mismatch at +%#x", i*4)
		}
	}
	if atomic.LoadUint32(scratch) != nonce || atomic.LoadUint32(reset) != 1 {
		return fmt.Errorf("test preflight readback mismatch")
	}
	fmt.Printf("ARM926 DDR windows: before=%02x stock=%02x banks=%08x,%08x\n", original, target, low, high)
	if original != target {
		atomic.StoreUint32(selector, target)
	}
	if atomic.LoadUint32(selector) != target {
		return fmt.Errorf("ARM926 DDR window selection failed")
	}
	atomic.StoreUint32(reset, 0)
	if atomic.LoadUint32(reset)&1 != 0 {
		return fmt.Errorf("ARM926 hold did not release")
	}
	deadline := time.Now().Add(250 * time.Millisecond)
	for time.Now().Before(deadline) {
		if atomic.LoadUint32(word(15)) == nonce {
			break
		}
		time.Sleep(time.Millisecond)
	}
	id, echo := atomic.LoadUint32(word(14)), atomic.LoadUint32(word(15))
	fmt.Printf("ARM926 CPU test: MIDR=%08x sent=%08x received=%08x\n", id, nonce, echo)
	if id>>24 != 0x41 || (id>>4)&0xfff != 0x926 {
		return fmt.Errorf("ARM926 CPU ID not confirmed")
	}
	if echo != nonce {
		return fmt.Errorf("ARM926 answered; DDR read mismatch")
	}
	return nil
}
