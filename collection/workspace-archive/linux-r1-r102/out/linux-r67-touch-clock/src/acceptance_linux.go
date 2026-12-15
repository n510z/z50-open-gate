package main

import (
	"context"
	"encoding/binary"
	"fmt"
	"log"
	"os"
	"runtime"
	"strconv"
	"strings"
	"sync/atomic"
	"syscall"
	"time"
	"unsafe"
)

// Pin a worker thread for its entire lifetime. The Go runtime retires a
// locked OS thread when its goroutine returns.
func pinCPU(cpu uint) error {
	mask := uint32(1) << cpu
	_, _, err := syscall.RawSyscall(syscall.SYS_SCHED_SETAFFINITY, 0, unsafe.Sizeof(mask), uintptr(unsafe.Pointer(&mask)))
	if err != 0 {
		return err
	}
	return nil
}

// Verify anonymous pages allocated by Linux, including their observed PFNs.
// Never map physical memory directly or infer physical placement from a VA.
func checkPages(cpu uint, threshold uint64) (int, error) {
	const size = 8 << 20
	b, err := syscall.Mmap(-1, 0, size, syscall.PROT_READ|syscall.PROT_WRITE, syscall.MAP_PRIVATE|syscall.MAP_ANON)
	if err != nil {
		return 0, err
	}
	defer syscall.Munmap(b)
	for i := range b {
		b[i] = byte((i >> 12) ^ i ^ int(cpu))
	}
	for i, v := range b {
		if v != byte((i>>12)^i^int(cpu)) {
			return 0, fmt.Errorf("memory mismatch at offset %d", i)
		}
	}
	if threshold == 0 {
		return 0, nil
	}
	f, err := os.Open("/proc/self/pagemap")
	if err != nil {
		return 0, err
	}
	defer f.Close()
	page := os.Getpagesize()
	raw := make([]byte, (len(b)/page)*8)
	off := int64(uintptr(unsafe.Pointer(&b[0]))/uintptr(page)) * 8
	if _, err = f.ReadAt(raw, off); err != nil {
		return 0, err
	}
	high := 0
	for i := 0; i < len(raw); i += 8 {
		e := binary.LittleEndian.Uint64(raw[i:])
		pfn := e & ((1 << 55) - 1)
		if e>>63 != 1 || pfn == 0 {
			return 0, fmt.Errorf("physical page unavailable")
		}
		if pfn*uint64(page) >= threshold {
			high++
		}
	}
	runtime.KeepAlive(b)
	return high, nil
}

var frameCount atomic.Uint32

func acceptance() {
	var soak time.Duration
	var checksum string
	var count int
	var threshold uint64
	for _, a := range strings.Fields(read("/proc/cmdline")) {
		if strings.HasPrefix(a, "z50.soakseconds=") {
			n, err := strconv.Atoi(strings.TrimPrefix(a, "z50.soakseconds="))
			if err != nil || n < 1 || n > 3600 {
				log.Print("stage=selftest.fail invalid duration")
				return
			}
			soak = time.Duration(n) * time.Second
		}
		if strings.HasPrefix(a, "z50.logsha256=") {
			checksum = strings.TrimPrefix(a, "z50.logsha256=")
		}
		if strings.HasPrefix(a, "z50.testcpus=") {
			count, _ = strconv.Atoi(strings.TrimPrefix(a, "z50.testcpus="))
		}
		if strings.HasPrefix(a, "z50.highbase=") {
			var err error
			threshold, err = strconv.ParseUint(strings.TrimPrefix(a, "z50.highbase="), 0, 64)
			if err != nil {
				log.Print("stage=selftest.fail invalid highbase")
				return
			}
		}
	}
	if count != 1 && count != 2 {
		return
	}
	want := "0"
	if count == 2 {
		want = "0-1"
	}
	if got := read("/sys/devices/system/cpu/online"); got != want {
		log.Printf("stage=selftest.fail online=%s expected=%s", got, want)
		return
	}
	high, err := checkWorkers(count, threshold)
	if err != nil {
		log.Printf("stage=selftest.fail %v", err)
		return
	}
	log.Printf("stage=selftest.pass cpus=%d high_pages=%d", count, high)
	if soak == 0 {
		return
	}
	if count != 2 || threshold == 0 || len(checksum) != 64 {
		log.Print("stage=soak.fail full profile and card checksum required")
		return
	}
	const card = "/run/z50-log"
	ready := time.Now().Add(90 * time.Second)
	for frameCount.Load() == 0 || read(card+"/Z50LINUX/LOG.ENABLE") == "?" {
		if time.Now().After(ready) {
			log.Print("stage=soak.fail display or SD unavailable")
			return
		}
		time.Sleep(time.Second)
	}
	start := time.Now()
	rounds := 0
	for time.Since(start) < soak {
		before := frameCount.Load()
		readResult := make(chan error, 1)
		go func() { readResult <- verifyCard(card, checksum) }()
		_, err = checkWorkers(count, threshold)
		if err != nil {
			log.Printf("stage=soak.fail %v", err)
			return
		}
		select {
		case err = <-readResult:
			if err != nil {
				log.Printf("stage=soak.fail SD %v", err)
				return
			}
		case <-time.After(90 * time.Second):
			log.Print("stage=soak.fail SD timeout")
			return
		}
		deadline := time.Now().Add(30 * time.Second)
		for frameCount.Load() == before {
			if time.Now().After(deadline) {
				log.Print("stage=soak.fail framebuffer stalled")
				return
			}
			time.Sleep(100 * time.Millisecond)
		}
		rounds++
	}
	log.Printf("stage=soak.pass seconds=%d rounds=%d", int(time.Since(start).Seconds()), rounds)
}

func checkWorkers(count int, threshold uint64) (int, error) {
	ctx, cancel := context.WithTimeout(context.Background(), 90*time.Second)
	defer cancel()
	ring := []chan int{make(chan int, 1), make(chan int, 1)}
	ring[0] <- 0
	type result struct {
		cpu, high int
		err       error
	}
	done := make(chan result, count)
	for i := 0; i < count; i++ {
		go func(cpu int) {
			runtime.LockOSThread()
			r := result{cpu: cpu}
			defer func() { done <- r }()
			if r.err = pinCPU(uint(cpu)); r.err != nil {
				return
			}
			for turn := 0; turn < 128; turn++ {
				select {
				case v := <-ring[cpu]:
					if v != turn*count+cpu {
						r.err = fmt.Errorf("ring sequence %d", v)
						return
					}
					ring[(cpu+1)%count] <- v + 1
				case <-ctx.Done():
					r.err = ctx.Err()
					return
				}
			}
			r.high, r.err = checkPages(uint(cpu), threshold)
		}(i)
	}
	high := 0
	for i := 0; i < count; i++ {
		select {
		case r := <-done:
			if r.err != nil {
				return 0, fmt.Errorf("cpu=%d: %w", r.cpu, r.err)
			}
			log.Printf("stage=selftest.worker cpu=%d exchanges=128 bytes=%d high_pages=%d", r.cpu, 8<<20, r.high)
			high += r.high
		case <-ctx.Done():
			return 0, ctx.Err()
		}
	}
	if threshold != 0 && high == 0 {
		return 0, fmt.Errorf("upper memory not observed")
	}
	return high, nil
}
