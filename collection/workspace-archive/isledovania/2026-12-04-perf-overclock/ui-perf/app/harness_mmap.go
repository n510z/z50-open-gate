package main

// Host-test harness shims: the Windows host has no syscall.Mmap, so the
// harness copies of openXFrame and the LCD code call these instead. On the
// device the candidate files keep syscall.Mmap unchanged; this shim exists
// only so the identical render/encode logic runs in host unit tests.

import (
	"errors"
	"syscall"
	"unsafe"
)

var (
	modKernel32         = syscall.NewLazyDLL("kernel32.dll")
	procCreateFileMap   = modKernel32.NewProc("CreateFileMappingW")
	procMapViewOfFile   = modKernel32.NewProc("MapViewOfFile")
	procUnmapViewOfFile = modKernel32.NewProc("UnmapViewOfFile")
)

func harnessMmap(fd uintptr, offset int64, length int) ([]byte, error) {
	if length <= 0 {
		return nil, errors.New("harnessMmap: bad length")
	}
	handle, _, _ := procCreateFileMap.Call(fd, 0, uintptr(syscall.PAGE_READONLY),
		uintptr(uint64(offset)>>32), uintptr(uint64(offset)&0xffffffff), 0)
	if handle == 0 {
		return nil, errors.New("harnessMmap: CreateFileMappingW failed")
	}
	addr, _, err := procMapViewOfFile.Call(handle, uintptr(syscall.FILE_MAP_READ),
		uintptr(uint64(offset)>>32), uintptr(uint64(offset)&0xffffffff), uintptr(length))
	if addr == 0 {
		return nil, err
	}
	return unsafe.Slice((*byte)(unsafe.Pointer(addr)), length), nil
}

func harnessMunmap(b []byte) error {
	if len(b) == 0 {
		return nil
	}
	addr := uintptr(unsafe.Pointer(&b[0]))
	r, _, err := procUnmapViewOfFile.Call(addr)
	if r == 0 {
		return err
	}
	return nil
}
