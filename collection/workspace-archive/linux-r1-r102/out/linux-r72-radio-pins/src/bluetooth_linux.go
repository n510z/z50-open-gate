package main

import (
	"encoding/binary"
	"fmt"
	"os"
	"path/filepath"
	"strconv"
	"strings"
	"syscall"
	"unsafe"
)

// Linux HCI raw socket ABI, hci_sock.h and hci.h (32-bit ARM).
func scanBluetooth() []string {
	paths, _ := filepath.Glob("/sys/class/bluetooth/hci[0-9]*")
	if len(paths) == 0 {
		if report, err := os.ReadFile("/run/radio-stage.log"); err == nil {
			if strings.Contains(string(report), "BT library version verified: 1.9") {
				if strings.Contains(string(report), "BT P8.14/15 mux and IPCU verified; idle restored") {
					return []string{"Nikon BT library 1.9 replied.", "P8.14/15 mux verified.", "Bluetooth scanning offline."}
				}
				if strings.Contains(string(report), "BT mux skipped:") {
					return []string{"Nikon BT library 1.9 replied.", "Pin test skipped. See boot log.", "Bluetooth scanning offline."}
				}
				return []string{"Nikon BT library 1.9 replied.", "Stock IPCU link verified.", "Bluetooth scanning offline."}
			}
			if strings.Contains(string(report), "Stock ARM926 ready received") {
				return []string{"Nikon firmware answered.", "BT version query incomplete.", "See USB log for details."}
			}
			if strings.Contains(string(report), "ARM926 staged and verified:") {
				return []string{"Radio image verified.", "Stock boot not confirmed.", "See USB log for details."}
			}
			if strings.Contains(string(report), "DDR read mismatch") {
				return []string{"ARM926 CPU answered.", "DDR value did not match.", "Bluetooth controller offline."}
			}
			if strings.Contains(string(report), "CPU ID not confirmed") {
				return []string{"ARM926 CPU ID missing.", "See /run/radio-stage.log over USB."}
			}
			return []string{"Radio preparation failed.", "See /run/radio-stage.log over USB."}
		}
		return []string{"No Linux HCI controller registered.", "Select Bluetooth to check again."}
	}
	id, err := strconv.ParseUint(strings.TrimPrefix(filepath.Base(paths[0]), "hci"), 10, 16)
	if err != nil {
		return []string{"Invalid HCI controller ID."}
	}
	fd, err := syscall.Socket(31, syscall.SOCK_RAW|syscall.SOCK_CLOEXEC, 1)
	if err != nil {
		return []string{"HCI socket:", err.Error()}
	}
	defer syscall.Close(fd)
	const deviceUp = 0x400448c9
	const inquiry = 0x800448f0
	_, _, errno := syscall.Syscall(syscall.SYS_IOCTL, uintptr(fd), deviceUp, uintptr(id))
	if errno != 0 && errno != syscall.EALREADY {
		return []string{"Controller power:", errno.Error()}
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
		return []string{"Classic inquiry:", errno.Error()}
	}
	if request[8] == 0 {
		return []string{"No discoverable Classic devices.", "Select Bluetooth to scan again."}
	}
	lines := []string{"Nearby Classic devices:"}
	for i := 0; i < int(request[8]) && i < 3; i++ {
		a := request[10+i*14:]
		lines = append(lines, fmt.Sprintf("%02X:%02X:%02X:%02X:%02X:%02X", a[5], a[4], a[3], a[2], a[1], a[0]))
	}
	return lines
}
