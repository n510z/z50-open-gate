package main

import (
	"bytes"
	"fmt"
	"strings"
	"sync"
	"syscall"
	"time"
	"unsafe"
)

const (
	mgmtPair       = 0x19
	mgmtCancelPair = 0x1a
	mgmtConfirm    = 0x1c
)

func padAddress(text string) ([]byte, error) {
	if len(text) != 17 || len(strings.Split(text, ":")) != 6 {
		return nil, fmt.Errorf("invalid Bluetooth address")
	}
	for _, part := range strings.Split(text, ":") {
		if len(part) != 2 {
			return nil, fmt.Errorf("invalid Bluetooth address")
		}
	}
	raw, err := hexDecode(text)
	if err != nil || len(raw) != 6 {
		return nil, fmt.Errorf("invalid Bluetooth address")
	}
	return []byte{raw[5], raw[4], raw[3], raw[2], raw[1], raw[0], 0}, nil // BR/EDR
}

func writeMgmt(fd int, index, cmd uint16, payload []byte) error {
	msg := make([]byte, 6+len(payload))
	le.PutUint16(msg, cmd)
	le.PutUint16(msg[2:], index)
	le.PutUint16(msg[4:], uint16(len(payload)))
	copy(msg[6:], payload)
	for {
		n, err := syscall.Write(fd, msg)
		if err == syscall.EINTR {
			continue
		}
		if err == nil && n != len(msg) {
			return fmt.Errorf("short management write")
		}
		return err
	}
}

// Accept Just Works only for the address explicitly selected in the GUI or console.
func mgmtCommand(fd int, index, cmd uint16, data, peer []byte, wait time.Duration) error {
	if err := writeMgmt(fd, index, cmd, data); err != nil {
		return err
	}
	end := time.Now().Add(wait)
	var buf [2048]byte
	for time.Now().Before(end) {
		ready, err := waitReadable(fd, 300)
		if err == syscall.EINTR {
			continue
		}
		if err != nil {
			return err
		}
		if !ready {
			continue
		}
		n, err := syscall.Read(fd, buf[:])
		if err == syscall.EINTR || err == syscall.EAGAIN {
			continue
		}
		if err != nil {
			return err
		}
		if n == 0 {
			return fmt.Errorf("management channel closed")
		}
		if n < 6 || le.Uint16(buf[2:]) != index || int(le.Uint16(buf[4:])) != n-6 {
			continue
		}
		p := buf[6:n]
		switch le.Uint16(buf[:]) {
		case 1, 2: // Command Complete / Command Status
			if len(p) < 3 {
				continue
			}
			op, status := le.Uint16(p), p[2]
			if op == mgmtConfirm && status != 0 && cmd == mgmtPair {
				return fmt.Errorf("confirmation status 0x%02x", status)
			}
			if op != cmd {
				continue
			}
			if len(p) >= 10 && cmd == mgmtPair && !bytes.Equal(p[3:10], peer) {
				continue
			}
			if status != 0 && !(cmd == mgmtPair && status == 0x13) {
				return fmt.Errorf("command %04x status 0x%02x", cmd, status)
			}
			if le.Uint16(buf[:]) == 1 || status == 0x13 {
				return nil
			}
		case 0x000f: // User Confirm Request
			if cmd == mgmtPair && len(p) >= 12 && bytes.Equal(p[:7], peer) {
				if p[7] == 0 {
					_ = writeMgmt(fd, index, 0x001d, peer)
					return fmt.Errorf("numeric comparison required")
				}
				if err := writeMgmt(fd, index, mgmtConfirm, peer); err != nil {
					return err
				}
			}
		case 0x000e, 0x0010: // PIN / passkey request, unsupported by the pad UI
			if cmd == mgmtPair && len(p) >= 7 && bytes.Equal(p[:7], peer) {
				reply := uint16(0x17)
				if le.Uint16(buf[:]) == 0x10 {
					reply = 0x1f
				}
				_ = writeMgmt(fd, index, reply, peer)
				return fmt.Errorf("remote requires a PIN")
			}
		}
	}
	if cmd == mgmtPair {
		_ = writeMgmt(fd, index, mgmtCancelPair, peer)
	}
	return fmt.Errorf("command %04x timed out", cmd)
}

func pairPad(index uint16, addr []byte) error {
	fd, err := syscall.Socket(afBluetooth, syscall.SOCK_RAW|syscall.SOCK_CLOEXEC, btprotoHCI)
	if err != nil {
		return err
	}
	defer syscall.Close(fd)
	sa := [3]uint16{afBluetooth, 0xffff, 3} // HCI_CHANNEL_CONTROL
	_, _, eno := syscall.Syscall(syscall.SYS_BIND, uintptr(fd), uintptr(unsafe.Pointer(&sa)), unsafe.Sizeof(sa))
	if eno != 0 {
		return eno
	}
	for _, cmd := range []uint16{0x05, 0x0b, 0x09} { // power, SSP, bondable
		if err := mgmtCommand(fd, index, cmd, []byte{1}, nil, 8*time.Second); err != nil {
			return err
		}
	}
	return mgmtCommand(fd, index, mgmtPair, append(append([]byte(nil), addr...), 3), addr, 32*time.Second)
}

func padChannel(addr []byte, psm uint16) (int, error) {
	fd, err := syscall.Socket(afBluetooth, syscall.SOCK_SEQPACKET|syscall.SOCK_CLOEXEC|syscall.SOCK_NONBLOCK, 0)
	if err != nil {
		return -1, err
	}
	ok := false
	defer func() {
		if !ok {
			syscall.Close(fd)
		}
	}()
	// sockaddr_l2: family, little-endian PSM, bdaddr, CID, address type, padding.
	var sa [14]byte
	le.PutUint16(sa[:], afBluetooth)
	le.PutUint16(sa[2:], psm)
	copy(sa[4:10], addr[:6])
	_, _, eno := syscall.Syscall(syscall.SYS_CONNECT, uintptr(fd), uintptr(unsafe.Pointer(&sa)), uintptr(len(sa)))
	if eno != 0 {
		if eno != syscall.EINPROGRESS && eno != syscall.EINTR {
			return -1, eno
		}
		deadline := time.Now().Add(10 * time.Second)
		for {
			p := pollFd{Fd: int32(fd), Events: 4}
			left := time.Until(deadline).Milliseconds()
			if left <= 0 {
				return -1, syscall.ETIMEDOUT
			}
			n, _, e := syscall.Syscall(syscall.SYS_POLL, uintptr(unsafe.Pointer(&p)), 1, uintptr(left))
			if e == syscall.EINTR {
				continue
			}
			if e != 0 {
				return -1, e
			}
			if n == 0 {
				return -1, syscall.ETIMEDOUT
			}
			result, err := syscall.GetsockoptInt(fd, syscall.SOL_SOCKET, syscall.SO_ERROR)
			if err != nil {
				return -1, err
			}
			if result != 0 {
				return -1, syscall.Errno(result)
			}
			break
		}
	}
	ok = true
	return fd, nil
}

var padSession struct {
	sync.Mutex
	busy            bool
	target, message string
}
var padInput = make(chan event, 32)

func padStatus() (string, string) {
	padSession.Lock()
	defer padSession.Unlock()
	return padSession.target, padSession.message
}

func padMessage(s string) {
	padSession.Lock()
	padSession.message = s
	padSession.Unlock()
	btNote("Gamepad: %s", s)
}

func connectPad(target string) error {
	addr, err := padAddress(target)
	if err != nil {
		return err
	}
	padSession.Lock()
	if padSession.busy {
		padSession.Unlock()
		return fmt.Errorf("gamepad session already active")
	}
	padSession.busy, padSession.target, padSession.message = true, target, "Pairing..."
	padSession.Unlock()
	success := false
	defer func() {
		if !success {
			padSession.Lock()
			padSession.busy = false
			padSession.Unlock()
		}
	}()
	bt.mu.Lock()
	index := bt.dev
	bt.mu.Unlock()
	if index < 0 {
		return fmt.Errorf("enable Bluetooth first")
	}
	if err = pairPad(uint16(index), addr); err != nil {
		padMessage("Pair failed: " + err.Error())
		return err
	}
	padMessage("Paired; opening HID channels")
	control, err := padChannel(addr, 0x11)
	if err != nil {
		padMessage("Paired; HID control: " + err.Error())
		return err
	}
	input, err := padChannel(addr, 0x13)
	if err != nil {
		syscall.Close(control)
		padMessage("Paired; HID input: " + err.Error())
		return err
	}
	padMessage("Connected; release stick and buttons")
	success = true
	go readPad(control, input, target)
	return nil
}

func readPad(control, input int, target string) {
	path := "bluetooth/" + target
	defer func() {
		syscall.Close(input)
		syscall.Close(control)
		padInput <- event{path: path, gone: true}
		padMessage("Disconnected")
		padSession.Lock()
		padSession.busy = false
		padSession.Unlock()
	}()
	var mapping padMapping
	var buf [256]byte
	suppressClick := false
	for {
		ready, err := waitReadable(input, 1000)
		if err == syscall.EINTR {
			continue
		}
		if err != nil {
			return
		}
		if !ready {
			continue
		}
		n, err := syscall.Read(input, buf[:])
		if err == syscall.EINTR || err == syscall.EAGAIN {
			continue
		}
		if err != nil || n == 0 {
			return
		}
		if n < 2 || buf[0] != 0xa1 {
			continue
		} // HIDP DATA(Input)
		fresh := mapping.rest == nil
		state, learned, valid := mapping.update(buf[1:n])
		if !valid {
			continue
		}
		if fresh {
			padMessage("Press A once to assign click")
		}
		if learned {
			suppressClick = true
			padMessage("Stick: pointer   A: click")
		}
		if suppressClick {
			if !learned && state[2] == 0 {
				suppressClick = false
			}
			state[2] = 0
		}
		for i, v := range state {
			if mapping.old[i] == v {
				continue
			}
			ev := event{path: path, kind: 3, code: uint16(i), value: v}
			if i == 2 {
				ev.kind, ev.code = 1, 304
			}
			padInput <- ev
		}
		mapping.old = state
	}
}
