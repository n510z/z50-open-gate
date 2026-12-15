package main

import (
	"encoding/binary"
	"fmt"
	"log"
	"os"
	"path/filepath"
	"strconv"
	"strings"
	"syscall"
	"unsafe"
)

// A raw HCI socket verifies the running kernel independently of the radio.
func logBluetoothCore() {
	fd, err := syscall.Socket(31, syscall.SOCK_RAW|syscall.SOCK_CLOEXEC, 1)
	if err != nil {
		log.Printf("stage=bluetooth.core error=%v", err)
		return
	}
	syscall.Close(fd)
	paths, err := filepath.Glob("/sys/class/bluetooth/hci[0-9]*")
	if err == nil {
		log.Printf("stage=bluetooth.core socket=ready controllers=%d", len(paths))
	}
}

// Content of the Bluetooth tab when nothing is running.
func btIdleLines() []string {
	lines := []string{"Bluetooth: OFF", "OK on this tab: turn on"}
	if _, err := os.Stat("/sys/class/bluetooth"); err != nil {
		lines = append(lines, "Kernel without Bluetooth core.")
	} else if _, err := os.Stat(btTtyPath); err != nil {
		lines = append(lines, "Kernel without the radio UART.")
	} else {
		lines = append(lines, "Kernel Bluetooth core and UART ready.")
	}
	return lines
}

func btControllerLines() []string {
	path, err := filepath.EvalSymlinks("/sys/class/bluetooth/hci0")
	if err != nil {
		return []string{"Bluetooth: ON"}
	}
	address := strings.TrimSpace(read(path + "/address"))
	return []string{"Bluetooth: ON  hci0  " + address}
}

// scanBluetooth lists nearby Classic devices of the attached controller.
func scanBluetooth() []string {
	paths, _ := filepath.Glob("/sys/class/bluetooth/hci[0-9]*")
	if len(paths) == 0 {
		return append([]string{"Bluetooth: OFF", "No Linux controller attached."}, btIdleLines()[2:]...)
	}
	lines := btControllerLines()
	id, err := strconv.ParseUint(strings.TrimPrefix(filepath.Base(paths[0]), "hci"), 10, 16)
	if err != nil {
		return append(lines, "Invalid HCI controller ID.")
	}
	fd, err := syscall.Socket(31, syscall.SOCK_RAW|syscall.SOCK_CLOEXEC, 1)
	if err != nil {
		return append(lines, "HCI socket:", err.Error())
	}
	defer syscall.Close(fd)
	const deviceUp = 0x400448c9
	const inquiry = 0x800448f0
	_, _, errno := syscall.Syscall(syscall.SYS_IOCTL, uintptr(fd), deviceUp, uintptr(id))
	if errno != 0 && errno != syscall.EALREADY {
		return append(lines, "Controller power:", errno.Error())
	}

	// Ten-byte aligned inquiry header followed by packed 14-byte inquiry_info entries.
	// Bound results to the three address rows that fit on the camera display.
	var request [10 + 3*14]byte
	binary.LittleEndian.PutUint16(request[:2], uint16(id))
	request[2] = 1                               // request fresh results
	copy(request[4:7], []byte{0x33, 0x8b, 0x9e}) // General Inquiry Access Code
	request[7], request[8] = 5, 3
	_, _, errno = syscall.Syscall(syscall.SYS_IOCTL, uintptr(fd), inquiry, uintptr(unsafe.Pointer(&request[0])))
	if errno != 0 {
		return append(lines, "Classic inquiry:", errno.Error())
	}
	if request[8] == 0 {
		return append(lines, "No discoverable Classic devices.", "Select Bluetooth to scan again.")
	}
	lines = append(lines, "Nearby Classic devices:")
	for i := 0; i < int(request[8]) && i < 3; i++ {
		a := request[10+i*14:]
		lines = append(lines, fmt.Sprintf("%02X:%02X:%02X:%02X:%02X:%02X", a[5], a[4], a[3], a[2], a[1], a[0]))
	}
	return lines
}
