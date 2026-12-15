package main

import (
	"encoding/binary"
	"errors"
	"fmt"
	"os"
	"strings"
	"sync"
	"syscall"
	"time"
	"unsafe"
)

// Linux HCI UART line discipline (N_HCI), 32-bit user ABI.
const (
	ldiscHCI      = 15
	ioctlTCGETS   = 0x5401
	ioctlTCSETS   = 0x5402
	ioctlTCFLSH   = 0x540b
	ioctlTIOCGETD = 0x5422
	ioctlTIOCSETD = 0x5423
	hciUARTProto  = 0x400455c8 // HCIUARTSETPROTO, _IOW('U', 200, int)
	hciUARTDevice = 0x800455ca // HCIUARTGETDEVICE, _IOR('U', 202, int)
	hciUARTFlags  = 0x400455cb // HCIUARTSETFLAGS, _IOW('U', 203, int)
	hciUARTH4     = 0
	hciResetInit  = 1 << 1 // HCI_UART_RESET_ON_INIT
	baud115200    = 115200
	baud3000000   = 3000000
	cflagCRTSCTS  = 0x80000000
	pollIn        = 0x1
)

type pollFd struct {
	Fd      int32
	Events  int16
	Revents int16
}

// waitReadable reports input within the given time; 0 returns at once.
func waitReadable(fd int, ms int) (bool, error) {
	p := pollFd{Fd: int32(fd), Events: pollIn}
	_, _, e := syscall.Syscall(syscall.SYS_POLL, uintptr(unsafe.Pointer(&p)), 1, uintptr(ms))
	if e != 0 {
		return false, e
	}
	return p.Revents != 0, nil
}

// Linux HCI raw socket ABI (32-bit ARM): sockaddr_hci and hci_filter.
const (
	afBluetooth   = 31
	btprotoHCI    = 1
	hciChannelRaw = 0
	solHCI        = 0
	hciFilter     = 2
	btTtyPath     = "/dev/ttyUSI0"
	btPatchPath   = "/lib/firmware/brcm/BCM4345C0.hcd"
	btPowerOnMark = "/run/bt-power.on"
	btPowerState  = "/run/bt-power.state"
)

var errBtTimeout = errors.New("no HCI response")
var btStarted = time.Now()

// One owner for the radio UART. The descriptor stays open while the line
// discipline is attached; everything here goes through the kernel tty layer.
type btCtl struct {
	mu    sync.Mutex
	tty   int // raw tty, or -1
	raw   int // HCI raw socket of the attached controller, or -1
	dev   int
	flow  bool
	speed uint32
}

var bt = &btCtl{tty: -1, raw: -1, dev: -1}

var btLog struct {
	sync.Mutex
	lines []string
}

func btNote(format string, a ...any) {
	line := fmt.Sprintf("%7d ms  %s", time.Since(btStarted).Milliseconds(), fmt.Sprintf(format, a...))
	fmt.Println("BT " + line)
	btLog.Lock()
	btLog.lines = append(btLog.lines, line)
	if len(btLog.lines) > 160 {
		btLog.lines = btLog.lines[len(btLog.lines)-160:]
	}
	btLog.Unlock()
}

func btIoctl(fd int, request uintptr, arg unsafe.Pointer) error {
	_, _, e := syscall.Syscall(syscall.SYS_IOCTL, uintptr(fd), request, uintptr(arg))
	if e != 0 {
		return e
	}
	return nil
}

// Console and radio commands use bits per second. Only termios uses B* codes.
var btBaudCodes = map[uint32]uint32{
	50:      syscall.B50,
	75:      syscall.B75,
	110:     syscall.B110,
	134:     syscall.B134,
	150:     syscall.B150,
	200:     syscall.B200,
	300:     syscall.B300,
	600:     syscall.B600,
	1200:    syscall.B1200,
	1800:    syscall.B1800,
	2400:    syscall.B2400,
	4800:    syscall.B4800,
	9600:    syscall.B9600,
	19200:   syscall.B19200,
	38400:   syscall.B38400,
	57600:   syscall.B57600,
	115200:  syscall.B115200,
	230400:  syscall.B230400,
	460800:  syscall.B460800,
	500000:  syscall.B500000,
	576000:  syscall.B576000,
	921600:  syscall.B921600,
	1000000: syscall.B1000000,
	1152000: syscall.B1152000,
	1500000: syscall.B1500000,
	2000000: syscall.B2000000,
	2500000: syscall.B2500000,
	3000000: syscall.B3000000,
	3500000: syscall.B3500000,
	4000000: syscall.B4000000,
}

func btOptionsLocked(speed uint32) error {
	code, ok := btBaudCodes[speed]
	if !ok {
		return fmt.Errorf("unsupported UART baud rate %d", speed)
	}
	var t syscall.Termios
	if err := btIoctl(bt.tty, ioctlTCGETS, unsafe.Pointer(&t)); err != nil {
		return err
	}
	t.Iflag, t.Oflag, t.Lflag = 0, 0, 0
	t.Cflag = syscall.CS8 | syscall.CLOCAL | syscall.CREAD | code
	if bt.flow {
		t.Cflag |= cflagCRTSCTS
	}
	t.Cc[syscall.VMIN], t.Cc[syscall.VTIME] = 0, 0
	if err := btIoctl(bt.tty, ioctlTCSETS, unsafe.Pointer(&t)); err != nil {
		return err
	}
	bt.speed = speed
	// TCIOFLUSH: the tty ioctl takes the queue selector as the value itself.
	if _, _, e := syscall.Syscall(syscall.SYS_IOCTL, uintptr(bt.tty), ioctlTCFLSH, 2); e != 0 {
		return e
	}
	return nil
}

func btOpen(speed uint32, flow bool) error {
	bt.mu.Lock()
	defer bt.mu.Unlock()
	if bt.tty >= 0 {
		return fmt.Errorf("UART already open")
	}
	fd, err := syscall.Open(btTtyPath, syscall.O_RDWR|syscall.O_NOCTTY|syscall.O_NONBLOCK|syscall.O_CLOEXEC, 0)
	if err != nil {
		return fmt.Errorf("open %s: %w", btTtyPath, err)
	}
	bt.tty, bt.flow = fd, flow
	if err := btOptionsLocked(speed); err != nil {
		syscall.Close(fd)
		bt.tty = -1
		return err
	}
	btNote("UART %s open at %d baud, hardware flow %t", btTtyPath, speed, flow)
	return nil
}

func btSpeed(speed uint32) error {
	bt.mu.Lock()
	defer bt.mu.Unlock()
	if bt.tty < 0 {
		return fmt.Errorf("UART not open")
	}
	if bt.raw >= 0 {
		return fmt.Errorf("controller hci%d is attached; detach first", bt.dev)
	}
	if err := btOptionsLocked(speed); err != nil {
		return err
	}
	btNote("UART speed %d", speed)
	return nil
}

func btClose() error {
	bt.mu.Lock()
	defer bt.mu.Unlock()
	if bt.tty < 0 {
		return fmt.Errorf("UART not open")
	}
	if bt.raw >= 0 {
		btDetachLocked()
	}
	syscall.Close(bt.tty)
	bt.tty = -1
	btNote("UART closed")
	return nil
}

func btReadWithin(fd int, buf []byte, wait time.Duration) (int, error) {
	ready, err := waitReadable(fd, int(wait/time.Millisecond))
	if err != nil || !ready {
		return 0, err
	}
	n, err := syscall.Read(fd, buf)
	if n < 0 {
		n = 0
	}
	if err == syscall.EAGAIN {
		return 0, nil
	}
	return n, err
}

func writeAll(fd int, b []byte) error {
	for len(b) > 0 {
		n, err := syscall.Write(fd, b)
		if err != nil {
			return err
		}
		b = b[n:]
	}
	return nil
}

func hciCollect(fd int, opcode uint16, wait time.Duration, stream []byte) (byte, []byte, []byte, error) {
	end := time.Now().Add(wait)
	for {
		remain := time.Until(end)
		if remain <= 0 {
			return 0, nil, stream, errBtTimeout
		}
		tmp := make([]byte, 8192)
		n, err := btReadWithin(fd, tmp, remain)
		if err != nil {
			return 0, nil, stream, err
		}
		stream = append(stream, tmp[:n]...)
		var packets [][]byte
		packets, stream = hciPackets(stream)
		for _, p := range packets {
			if p[0] != 4 {
				continue
			}
			if status, params, ok := hciReply(p[1:], opcode); ok {
				return status, params, stream, nil
			}
		}
	}
}

// Before the line discipline is attached the tty carries HCI packets directly.
func (c *btCtl) hciRaw(opcode uint16, params []byte, wait time.Duration) (byte, []byte, error) {
	pkt := append([]byte{1, byte(opcode), byte(opcode >> 8), byte(len(params))}, params...)
	if err := writeAll(c.tty, pkt); err != nil {
		return 0, nil, err
	}
	status, data, _, err := hciCollect(c.tty, opcode, wait, nil)
	return status, data, err
}

func (c *btCtl) step(name string, opcode uint16, params []byte, wait time.Duration) (byte, []byte, error) {
	status, data, err := c.hciRaw(opcode, params, wait)
	if err != nil {
		btNote("%s: opcode %04x: %v", name, opcode, err)
		return 0, nil, err
	}
	btNote("%s: opcode %04x status=%02x data=%x", name, opcode, status, data)
	return status, data, nil
}

func (c *btCtl) drain(wait time.Duration) ([]byte, error) {
	end := time.Now().Add(wait)
	var got []byte
	for {
		remain := time.Until(end)
		if remain <= 0 {
			return got, nil
		}
		tmp := make([]byte, 4096)
		n, err := btReadWithin(c.tty, tmp, remain)
		if err != nil {
			return got, err
		}
		got = append(got, tmp[:n]...)
	}
}

// btDrain returns bytes received within the next wait, for inspection.
func btDrain(wait time.Duration) ([]byte, error) {
	bt.mu.Lock()
	defer bt.mu.Unlock()
	if bt.tty < 0 {
		return nil, fmt.Errorf("UART not open")
	}
	if bt.raw >= 0 {
		return nil, fmt.Errorf("controller hci%d is attached", bt.dev)
	}
	return bt.drain(wait)
}

// btX sends an arbitrary HCI command on whichever transport is active.
func btX(spec string, wait time.Duration) (string, error) {
	bt.mu.Lock()
	defer bt.mu.Unlock()
	if bt.tty < 0 {
		return "", fmt.Errorf("UART not open")
	}
	raw, err := hexDecode(spec)
	if err != nil || len(raw) < 2 {
		return "", fmt.Errorf("hex bytes required: opcode (little-endian) and parameters")
	}
	opcode := binary.LittleEndian.Uint16(raw)
	fd := bt.tty
	if bt.raw >= 0 {
		fd = bt.raw
	}
	pkt := append([]byte{1, raw[0], raw[1], byte(len(raw) - 2)}, raw[2:]...)
	if err := writeAll(fd, pkt); err != nil {
		return "", err
	}
	status, data, _, err := hciCollect(fd, opcode, wait, nil)
	if err != nil && !errors.Is(err, errBtTimeout) {
		return "", err
	}
	return replyText(status, data, err), nil
}

func replyText(status byte, data []byte, err error) string {
	if errors.Is(err, errBtTimeout) {
		return "no response"
	}
	return fmt.Sprintf("status=%02x data=%x", status, data)
}

func btHciSocket(dev int) (int, error) {
	fd, err := syscall.Socket(afBluetooth, syscall.SOCK_RAW|syscall.SOCK_CLOEXEC, btprotoHCI)
	if err != nil {
		return -1, err
	}
	var addr [6]byte
	binary.LittleEndian.PutUint16(addr[0:], afBluetooth)
	binary.LittleEndian.PutUint16(addr[2:], uint16(dev))
	binary.LittleEndian.PutUint16(addr[4:], hciChannelRaw)
	_, _, e := syscall.Syscall(syscall.SYS_BIND, uintptr(fd), uintptr(unsafe.Pointer(&addr[0])), 6)
	if e != 0 {
		syscall.Close(fd)
		return -1, e
	}
	// hci_filter: type_mask, event_mask[2], opcode. Keep ACL and event packets.
	var filter [16]byte
	binary.LittleEndian.PutUint32(filter[4:], 0xffffffff)
	binary.LittleEndian.PutUint32(filter[8:], 0xffffffff)
	filter[0] = 1<<2 | 1<<4
	_, _, e = syscall.Syscall6(syscall.SYS_SETSOCKOPT, uintptr(fd), solHCI, hciFilter, uintptr(unsafe.Pointer(&filter[0])), 16, 0)
	if e != 0 {
		syscall.Close(fd)
		return -1, e
	}
	if err := syscall.SetNonblock(fd, true); err != nil {
		syscall.Close(fd)
		return -1, err
	}
	return fd, nil
}

func btAttach() error {
	bt.mu.Lock()
	defer bt.mu.Unlock()
	if bt.tty < 0 {
		return fmt.Errorf("UART not open")
	}
	if bt.raw >= 0 {
		return fmt.Errorf("controller hci%d already attached", bt.dev)
	}
	ld := ldiscHCI
	if err := btIoctl(bt.tty, ioctlTIOCSETD, unsafe.Pointer(&ld)); err != nil {
		return fmt.Errorf("line discipline N_HCI: %w", err)
	}
	flags := hciResetInit
	proto := hciUARTH4
	var dev int32 = -1
	err := btIoctl(bt.tty, hciUARTFlags, unsafe.Pointer(&flags))
	if err == nil {
		err = btIoctl(bt.tty, hciUARTProto, unsafe.Pointer(&proto))
	}
	if err == nil {
		err = btIoctl(bt.tty, hciUARTDevice, unsafe.Pointer(&dev))
	}
	if err != nil || dev < 0 {
		ld = 0
		btIoctl(bt.tty, ioctlTIOCSETD, unsafe.Pointer(&ld))
		return fmt.Errorf("attach: %v dev=%d", err, dev)
	}
	raw, err := btHciSocket(int(dev))
	if err != nil {
		btDetachLocked()
		return fmt.Errorf("raw socket: %w", err)
	}
	bt.raw, bt.dev = raw, int(dev)
	btNote("Linux controller hci%d attached over %s", dev, btTtyPath)
	return nil
}

func btDetachLocked() {
	if bt.raw >= 0 {
		syscall.Close(bt.raw)
		bt.raw = -1
	}
	ld := 0
	btIoctl(bt.tty, ioctlTIOCSETD, unsafe.Pointer(&ld))
	if bt.dev >= 0 {
		btNote("controller hci%d detached", bt.dev)
	}
	bt.dev = -1
}

func btDetach() error {
	bt.mu.Lock()
	defer bt.mu.Unlock()
	if bt.tty < 0 || bt.raw < 0 {
		return fmt.Errorf("controller not attached")
	}
	btDetachLocked()
	return nil
}

// btPatchram is the Broadcom download of btbcm.c and of the stock ARM926
// stack (reset, Download Minidriver, Write RAM records, Launch RAM), done
// here before the kernel transport is attached so that every reply is logged.
// The stock stack sends the whole patch at 115200 baud and only then switches
// to 3 Mbaud; Linux asks the minidriver for 3 Mbaud first. Both are tried.
func btPatchram() error {
	bt.mu.Lock()
	defer bt.mu.Unlock()
	if bt.tty < 0 {
		return fmt.Errorf("UART not open")
	}
	if bt.raw >= 0 {
		return fmt.Errorf("controller hci%d is attached; detach first", bt.dev)
	}
	data, err := os.ReadFile(btPatchPath)
	if err != nil {
		return err
	}
	records, err := parsePatch(data)
	if err != nil {
		return err
	}
	c := bt
	if err := btOptionsLocked(baud115200); err != nil {
		return err
	}
	const settle = 1500 * time.Millisecond
	if _, _, err := c.step("Reset", 0x0c03, nil, settle); err != nil {
		btNote("continuing without a Reset reply")
	}
	if _, _, err := c.step("Download Minidriver", 0xfc2e, nil, settle); err != nil {
		return err
	}
	time.Sleep(50 * time.Millisecond)
	baud := make([]byte, 6)
	binary.LittleEndian.PutUint32(baud[2:], 3000000)
	if _, _, err := c.hciRaw(0xfc18, baud, settle); err != nil {
		btNote("Update Baudrate: %v; patch goes at 115200 baud like the stock stack", err)
		c.drain(100 * time.Millisecond)
	} else {
		if err := btOptionsLocked(baud3000000); err != nil {
			return err
		}
		btNote("UART speed %d before the patch", bt.speed)
	}
	time.Sleep(20 * time.Millisecond)
	started := time.Now()
	for i, r := range records {
		status, _, err := c.hciRaw(r.opcode, r.params, 3*time.Second)
		if err != nil {
			return fmt.Errorf("record %d opcode %04x: %w", i, r.opcode, err)
		}
		if status != 0 {
			return fmt.Errorf("record %d opcode %04x status %02x", i, r.opcode, status)
		}
	}
	btNote("Patch %s: %d records in %d ms at %d baud", btPatchPath, len(records), time.Since(started).Milliseconds(), bt.speed)
	time.Sleep(250 * time.Millisecond)
	if bt.speed != baud3000000 {
		if err := btOptionsLocked(baud3000000); err != nil {
			return err
		}
	}
	if _, _, err := c.step("Reset after launch", 0x0c03, nil, settle); err != nil {
		// The launched firmware may have chosen another rate.
		btNote("no reply at %d baud; trying 115200", bt.speed)
		if err := btOptionsLocked(baud115200); err != nil {
			return err
		}
		if _, _, err := c.step("Reset after launch", 0x0c03, nil, settle); err != nil {
			return fmt.Errorf("no HCI reply after launch: %w", err)
		}
	}
	btNote("patchram complete, UART at %d baud", bt.speed)
	return nil
}

func btStatusText() string {
	bt.mu.Lock()
	state := "off"
	if _, err := os.Stat(btPowerOnMark); err == nil {
		state = "on"
	}
	text := fmt.Sprintf("power marker %s; uart %s at %d baud, flow %t; controller %s",
		state, map[bool]string{true: "open", false: "closed"}[bt.tty >= 0], bt.speed, bt.flow,
		map[bool]string{true: fmt.Sprintf("hci%d", bt.dev), false: "none"}[bt.raw >= 0])
	bt.mu.Unlock()
	btLog.Lock()
	lines := append([]string{text}, btLog.lines...)
	btLog.Unlock()
	return strings.Join(lines, "\n")
}
