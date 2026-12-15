package main

import (
	"log"
	"os"
	"strings"
	"syscall"
	"unsafe"
)

func loadBootModules() {
	list, err := os.ReadFile("/modules/order")
	if err != nil {
		log.Print(err)
		return
	}
	log.Printf("Loading boot modules: %s", list)
	zero := byte(0)
	for _, name := range strings.Fields(string(list)) {
		b, err := os.ReadFile("/modules/" + name)
		if err != nil || len(b) == 0 {
			log.Printf("missing module %s", name)
			continue
		}
		_, _, e := syscall.Syscall(syscall.SYS_INIT_MODULE, uintptr(unsafe.Pointer(&b[0])), uintptr(len(b)), uintptr(unsafe.Pointer(&zero)))
		if e != 0 && e != syscall.EEXIST {
			log.Printf("module %s: %v", name, e)
		}
	}
}
