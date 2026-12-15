package main

import (
	"bytes"
	"syscall"
	"testing"
	"time"
	"unsafe"
)

func TestPro2Input(t *testing.T) {
	var m padMapping
	report := []byte{3, 0, 0, 15, 128, 128, 128, 128}
	if _, _, ok := m.update(report); !ok {
		t.Fatal("neutral input missed")
	}
	report[4] = 244
	if state, _, _ := m.update(report); state != [3]int{1, 0, 0} {
		t.Fatal(state)
	}
	report[4], report[3] = 128, 7
	if state, _, _ := m.update(report); state != [3]int{-1, -1, 0} {
		t.Fatal(state)
	}
	report[3], report[1] = 15, 4
	if _, learned, _ := m.update(report); !learned {
		t.Fatal("button not learned")
	}
	report[1] = 0
	if state, _, _ := m.update(report); state[2] != 0 {
		t.Fatal(state)
	}
	report[1] = 4
	if state, _, _ := m.update(report); state[2] != 1 {
		t.Fatal(state)
	}
}

func TestClassicPairTransaction(t *testing.T) {
	addr, err := padAddress("E4:17:D8:63:10:40")
	if err != nil || !bytes.Equal(addr, []byte{0x40, 0x10, 0x63, 0xd8, 0x17, 0xe4, 0}) {
		t.Fatal("address order", err)
	}
	var fds [2]int
	// The camera kernel omits AF_UNIX. Connected userspace netlink sockets
	// preserve packet boundaries like the controller's management channel.
	for i := range fds {
		fd, err := syscall.Socket(syscall.AF_NETLINK, syscall.SOCK_RAW, 2)
		if err != nil {
			t.Fatal(err)
		}
		fds[i] = fd
		defer syscall.Close(fd)
		if err := syscall.Bind(fd, &syscall.SockaddrNetlink{Family: syscall.AF_NETLINK, Pid: uint32(3001 + i)}); err != nil {
			t.Fatal(err)
		}
	}
	for i, fd := range fds {
		if err := syscall.Connect(fd, &syscall.SockaddrNetlink{Family: syscall.AF_NETLINK, Pid: uint32(3002 - i)}); err != nil {
			t.Fatal(err)
		}
	}
	result := make(chan error, 1)
	go func() {
		result <- mgmtCommand(fds[0], 0, mgmtPair, append(append([]byte(nil), addr...), 3), addr, 2*time.Second)
	}()
	var buf [80]byte
	read := func() []byte {
		t.Helper()
		ready, err := waitReadable(fds[1], 2000)
		if !ready || err != nil {
			t.Fatal("no command", err)
		}
		n, err := syscall.Read(fds[1], buf[:])
		if err != nil {
			t.Fatal(err)
		}
		return buf[:n]
	}
	if packet := read(); len(packet) != 14 || le.Uint16(packet) != mgmtPair || !bytes.Equal(packet[6:13], addr) || packet[13] != 3 {
		t.Fatal("pair packet", packet)
	}
	confirm := append(append([]byte(nil), addr...), 1, 0, 0, 0, 0)
	other := append([]byte(nil), confirm...)
	other[0]++
	if err := writeMgmt(fds[1], 0, 15, other); err != nil {
		t.Fatal(err)
	}
	if err := writeMgmt(fds[1], 0, 15, confirm); err != nil {
		t.Fatal(err)
	}
	if packet := read(); le.Uint16(packet) != mgmtConfirm || !bytes.Equal(packet[6:], addr) {
		t.Fatal("confirmation for wrong device", packet)
	}
	if err := writeMgmt(fds[1], 0, 1, append([]byte{mgmtPair, 0, 0}, addr...)); err != nil {
		t.Fatal(err)
	}
	if err := <-result; err != nil {
		t.Fatal(err)
	}
}

func TestMgmtControlVersion(t *testing.T) {
	fd, err := syscall.Socket(afBluetooth, syscall.SOCK_RAW, btprotoHCI)
	if err != nil {
		t.Fatal(err)
	}
	defer syscall.Close(fd)
	sa := [3]uint16{afBluetooth, 0xffff, 3}
	_, _, eno := syscall.Syscall(syscall.SYS_BIND, uintptr(fd), uintptr(unsafe.Pointer(&sa)), unsafe.Sizeof(sa))
	if eno != 0 {
		t.Fatal(eno)
	}
	if err := mgmtCommand(fd, 0xffff, 1, nil, nil, 2*time.Second); err != nil {
		t.Fatal(err)
	}
}
