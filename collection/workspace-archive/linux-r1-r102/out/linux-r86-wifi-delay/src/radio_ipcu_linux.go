package main

import (
	"encoding/binary"
	"fmt"
	"os"
	"sync/atomic"
	"syscall"
	"time"
	"unsafe"
)

// Register offsets follow the M10V f_ipcu driver. The Nikon C2.60 endpoints
// use mode 4 for notifications on channel 3 and mode 0 for calls on channel 8.
type radioMMIO []byte

func (m radioMMIO) load(off int) uint32 {
	return atomic.LoadUint32((*uint32)(unsafe.Pointer(&m[off])))
}

func (m radioMMIO) store(off int, value uint32) {
	atomic.StoreUint32((*uint32)(unsafe.Pointer(&m[off])), value)
}

func mapRadioPage(f *os.File, address int64) (radioMMIO, error) {
	return syscall.Mmap(int(f.Fd()), address, 4096, syscall.PROT_READ|syscall.PROT_WRITE, syscall.MAP_SHARED)
}

func mailboxOffset(mar uint32) (int, bool) {
	offset := int(mar & 0xfff)
	return offset, offset >= 0x100 && offset <= 0x480 && (offset-0x100)%0x80 == 0
}

func (m radioMMIO) receive(channel int) ([8]uint32, bool, error) {
	var data [8]uint32
	mar := m.load(0x80 + 4*channel)
	if mar&0x1000 == 0 {
		return data, false, nil
	}
	box, valid := mailboxOffset(mar)
	if !valid {
		return data, false, fmt.Errorf("bad IPCU channel %d MAR=%08x", channel, mar)
	}
	src, dest := m.load(box), m.load(box+0x18)
	if (src != 1<<11 && src != 1<<12) || dest != 1<<channel {
		return data, false, fmt.Errorf("unexpected IPCU route ch=%d src=%04x dest=%04x", channel, src, dest)
	}
	count := len(data)
	if channel == 4 {
		count = 4
	}
	for i := 0; i < count; i++ {
		data[i] = m.load(box + 0x40 + 4*i)
	}
	m.store(box+0x14, 1<<channel)
	if channel == 4 {
		m.store(box+0x30, 1<<channel)
	}
	return data, true, nil
}

// Only the stock, synchronous GetBtLibVersion request (no pointer arguments).
const btVersionSequence = 0x71500001

func (m radioMMIO) sendStockCall(words [8]uint32) (int, error) {
	for index := 0; index < 8; index++ {
		box := 0x100 + index*0x80
		if m.load(0x900)&(1<<index) != 0 || m.load(box) != 0 {
			continue
		}
		m.store(box, 1)
		if m.load(box) != 1 {
			continue
		}
		m.store(box+4, 0)
		for i, word := range words {
			m.store(box+0x40+4*i, word)
		}
		m.store(box+0x10, 1<<8)
		m.store(box+8, 1)
		return box, nil
	}
	return 0, fmt.Errorf("no free IPCU mailbox for radio call")
}

func (m radioMMIO) observeStockBoot(stock radioMMIO) error {
	query := 0
	ready, answered := false, false
	deadline := time.Now().Add(3 * time.Second)
	for time.Now().Before(deadline) {
		msg, ok, err := m.receive(3)
		if err != nil {
			return err
		}
		if ok {
			fmt.Printf("Stock IPCU notification seq=%d service=%d cmd=%d arg0=%08x sync=%d\n", msg[0], msg[1], msg[2], msg[3], msg[7])
			if !ready && msg[1] == 0 && msg[2] == 1 && msg[7] == 0 {
				ready = true
				fmt.Println("Stock ARM926 ready received")
				query, err = m.sendStockCall([8]uint32{btVersionSequence, 2, 0x20, 0, 0, 0, 0, 1})
				if err != nil {
					return err
				}
			}
		}
		if query != 0 && m.load(query) == 1 && m.load(query+0x38) == 1<<8 {
			m.store(query+0x34, 1<<8)
			m.store(query, 0)
			query = 0
		}
		reply, present, err := m.receive(4)
		if err != nil {
			return err
		}
		if present {
			fmt.Printf("Stock IPCU reply seq=%08x service=%d cmd=%02x result=%08x\n", reply[0], reply[1], reply[2], reply[3])
			// C2.60 returns a pointer to the immutable four-byte literal "1.9\0".
			if !ready || reply != [8]uint32{btVersionSequence, 2, 0x20, 0xc104e008} || stock.load(0x4e008) != 0x00392e31 {
				return fmt.Errorf("unexpected BT version reply")
			}
			answered = true
		}
		if answered && query == 0 {
			return nil
		}
		time.Sleep(time.Millisecond)
	}
	return fmt.Errorf("stock IPCU timeout ready=%t reply=%t request=%#x busy=%02x ch3=%08x ch4=%08x", ready, answered, query, m.load(0x900), m.load(0x8c), m.load(0x90))
}

// Both CPUs can see all mailboxes. Only clear this transaction's routes,
// once ARM926 is held again and only if the peripheral was idle at entry.
func (m radioMMIO) finishRadioMailboxes() error {
	for box := 0x100; box <= 0x480; box += 0x80 {
		src := m.load(box)
		if src == 0 {
			continue
		}
		mask := uint32(1<<3 | 1<<4)
		if src == 1 {
			mask = 1 << 8
		} else if src != 1<<11 && src != 1<<12 {
			return fmt.Errorf("unexpected mailbox owner %04x", src)
		}
		dst, ack := m.load(box+0x18), m.load(box+0x38)
		if (dst|ack)&^mask != 0 {
			return fmt.Errorf("unexpected mailbox route dst=%04x ack=%04x", dst, ack)
		}
		m.store(box+0x14, dst)
		m.store(box+0x34, ack)
		m.store(box+8, 0)
		m.store(box, 0)
	}
	if m.load(0x900) != 0 {
		return fmt.Errorf("IPCU still busy after stock boot")
	}
	return nil
}

func probeStockRadio(mem *os.File, reset *uint32, image radioMMIO, pinsReady bool) (result error) {
	ipcu, err := mapRadioPage(mem, 0x04250000)
	if err != nil {
		return err
	}
	defer syscall.Munmap(ipcu)
	vec, err := mapRadioPage(mem, 0x04008000)
	if err != nil {
		return err
	}
	defer syscall.Munmap(vec)
	windows, err := mapRadioPage(mem, 0x04280000)
	if err != nil {
		return err
	}
	defer syscall.Munmap(windows)
	original := windows.load(0x74)
	if atomic.LoadUint32(reset) != 1 || (original != 0xa4 && original != 0xc8) || ipcu.load(0x900) != 0 {
		return fmt.Errorf("unexpected stock boot reset, windows or IPCU busy")
	}
	for i := 0; i < 8; i++ {
		if ipcu.load(0x100+i*0x80) != 0 {
			return fmt.Errorf("stock boot mailbox %d already owned", i)
		}
	}
	var saved [16]uint32
	for i := range saved {
		saved[i] = vec.load(4 * i)
	}
	if saved[0] != 0x31474c53 || saved[1] != 0x224 || image.load(0x20) != 0xc1000060 {
		return fmt.Errorf("unexpected stock reset vector or boot checkpoint")
	}
	defer func() {
		atomic.StoreUint32(reset, 1)
		if atomic.LoadUint32(reset) != 1 {
			result = fmt.Errorf("stock ARM926 hold failed after %v", result)
			return
		}
		windows.store(0x74, original)
		for i, word := range saved {
			vec.store(4*i, word)
		}
		for i, word := range saved {
			if vec.load(4*i) != word {
				result = fmt.Errorf("stock SRAM restore failed at %d after %v", i, result)
				return
			}
		}
		if err := ipcu.finishRadioMailboxes(); err != nil || windows.load(0x74) != original {
			result = fmt.Errorf("stock boot cleanup windows=%02x mailbox=%v after %v", windows.load(0x74), err, result)
			return
		}
		fmt.Println("Stock ARM926 held; vectors and windows restored; IPCU idle")
		if result == nil {
			fmt.Println("BT library version verified: 1.9")
		}
	}()
	for i := range saved {
		vec.store(4*i, binary.LittleEndian.Uint32(image[4*i:]))
	}
	windows.store(0x74, 0xc8)
	for i := range saved {
		if vec.load(4*i) != image.load(4*i) {
			return fmt.Errorf("stock vector readback failed at %d", i)
		}
	}
	if windows.load(0x74) != 0xc8 || atomic.LoadUint32(reset) != 1 {
		return fmt.Errorf("stock boot window or hold readback failed")
	}
	atomic.StoreUint32(reset, 0)
	if atomic.LoadUint32(reset) != 0 {
		return fmt.Errorf("stock ARM926 did not leave reset")
	}
	if pinsReady {
		gpio, err := mapRadioPage(mem, 0x04282000)
		if err != nil {
			return err
		}
		defer syscall.Munmap(gpio)
		fmt.Printf("BT group selector before mux=%08x\n", windows.load(0x88))
		if err := ipcu.observeStockBoot(image); err != nil {
			return err
		}
		fmt.Println("BT library version verified: 1.9")
		return configureStockRadio(mem, windows, gpio, ipcu)
	}
	fmt.Println("BT mux skipped: display initialization incomplete")
	return ipcu.observeStockBoot(image)
}
