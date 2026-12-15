package main

import (
	"log"
	"os"
	"strconv"
	"strings"
	"sync/atomic"
	"syscall"
	"time"
	"unsafe"
)

// initLED is the userspace boot mark on the Nikon Z50 card LED. The kernel's
// z50led=<phys> argument names the write-masked GPIO port register (bit 9,
// mask bit 25). After kernel marks 1-7 the LED is on; /init gives 8 LED-off
// pulses and then switches the LED off for good: "8, then dark" means the
// initramfs userspace runs. Nothing happens without z50led= (QEMU, PC).
// With z50led= the Go log goes to /dev/kmsg, i.e. into the card log.
func initLED() {
	var pa uint64
	for _, a := range strings.Fields(read("/proc/cmdline")) {
		if strings.HasPrefix(a, "z50led=") {
			pa, _ = strconv.ParseUint(strings.TrimPrefix(a, "z50led="), 0, 32)
		}
	}
	if pa == 0 || pa&3 != 0 {
		return
	}
	// No console on the camera: send this process's log to the kernel ring buffer, which the
	// kernel writes to KERNLOG.BIN on the card (z50log=).
	if k, err := os.OpenFile("/dev/kmsg", os.O_WRONLY, 0); err == nil {
		log.SetOutput(k)
		log.SetFlags(0)
		log.SetPrefix("z50-init: ")
	}
	f, err := os.OpenFile("/dev/mem", os.O_RDWR|os.O_SYNC, 0)
	if err != nil {
		log.Print("led: ", err)
		return
	}
	defer f.Close()
	page := int64(pa) &^ 4095
	m, err := syscall.Mmap(int(f.Fd()), page, 4096, syscall.PROT_READ|syscall.PROT_WRITE, syscall.MAP_SHARED)
	if err != nil {
		log.Print("led: ", err)
		return
	}
	defer syscall.Munmap(m)
	reg := (*uint32)(unsafe.Pointer(&m[pa-uint64(page)]))
	set := func(on bool) {
		v := uint32(1 << 25)
		if on {
			v |= 1 << 9
		}
		atomic.StoreUint32(reg, v)
	}
	for i := 0; i < 8; i++ {
		set(false)
		time.Sleep(200 * time.Millisecond)
		set(true)
		time.Sleep(300 * time.Millisecond)
	}
	time.Sleep(1500 * time.Millisecond)
	set(false)
	log.Print("stage=init.led-done")
}
