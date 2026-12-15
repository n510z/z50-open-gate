package main

// USB debug console (linux-r8): once the DWC3 gadget is up, g_serial creates /dev/ttyGS0 and the PC
// sees a USB serial port (CDC ACM, 115200, any terminal). Line commands:
//
//	help | perf [sd] | tap X Y | dmesg [N] | cat FILE | ls DIR | write FILE TEXT | peek ADDR [WORDS] | poke ADDR VALUE | bt ... | upload ... | reboot
//
// peek/poke map /dev/mem in a child process ("/init peek ..."): a read of an unclocked block
// raises an external abort, which then only kills that child, never init.

import (
	"bufio"
	"crypto/sha256"
	"fmt"
	"io"
	"log"
	"os"
	"os/exec"
	"sort"
	"strconv"
	"strings"
	"syscall"
	"time"
	"unsafe"
)

// MMIO requires one aligned 32-bit ARM access (r48b fix).
func read32(m []byte, off int) uint32   { return *(*uint32)(unsafe.Pointer(&m[off])) }
func reg32(m []byte, off int, v uint32) { *(*uint32)(unsafe.Pointer(&m[off])) = v }

// memTool runs as "/init peek ADDR WORDS" or "/init poke ADDR VALUE".
func memTool(args []string) int {
	if len(args) < 2 {
		fmt.Println("usage: peek ADDR [WORDS] | poke ADDR VALUE")
		return 2
	}
	addr, err := strconv.ParseUint(args[1], 0, 32)
	if err != nil || addr%4 != 0 {
		fmt.Println("bad address (hex, 4-byte aligned)")
		return 2
	}
	count := uint64(1)
	var value uint64
	if args[0] == "peek" && len(args) > 2 {
		if count, err = strconv.ParseUint(args[2], 0, 32); err != nil || count == 0 || count > 1024 {
			fmt.Println("bad word count (1..1024)")
			return 2
		}
	}
	if args[0] == "poke" {
		if len(args) < 3 {
			fmt.Println("usage: poke ADDR VALUE")
			return 2
		}
		if value, err = strconv.ParseUint(args[2], 0, 32); err != nil {
			fmt.Println("bad value")
			return 2
		}
	}
	f, err := os.OpenFile("/dev/mem", os.O_RDWR|os.O_SYNC, 0)
	if err != nil {
		fmt.Println(err)
		return 1
	}
	defer f.Close()
	base := addr &^ 0xfff
	size := int((addr - base + count*4 + 0xfff) &^ 0xfff)
	m, err := syscall.Mmap(int(f.Fd()), int64(base), size, syscall.PROT_READ|syscall.PROT_WRITE, syscall.MAP_SHARED)
	if err != nil {
		fmt.Println("mmap:", err)
		return 1
	}
	defer syscall.Munmap(m)
	off := int(addr - base)
	if args[0] == "poke" {
		reg32(m, off, uint32(value))
		fmt.Printf("%08x <- %08x, reads %08x\n", addr, value, read32(m, off))
		return 0
	}
	for i := 0; i < int(count); i++ {
		if i%4 == 0 {
			fmt.Printf("%08x:", addr+uint64(i*4))
		}
		fmt.Printf(" %08x", read32(m, off+i*4))
		if i%4 == 3 || i == int(count)-1 {
			fmt.Println()
		}
	}
	return 0
}

// Read a fixed extent without page cache or hashing. Only timing leaves the camera.
func measureCardRead(w io.Writer) error {
	card, err := os.OpenFile("/dev/mmcblk0p1", os.O_RDONLY|syscall.O_DIRECT, 0)
	if err != nil {
		return err
	}
	defer card.Close()
	buf, err := syscall.Mmap(-1, 0, 1<<20, syscall.PROT_READ|syscall.PROT_WRITE, syscall.MAP_PRIVATE|syscall.MAP_ANON)
	if err != nil {
		return err
	}
	defer syscall.Munmap(buf)
	const size = 16 << 20
	start := time.Now()
	for offset := 0; offset < size; offset += len(buf) {
		if _, err := card.ReadAt(buf, int64((4<<20)+offset)); err != nil {
			return err
		}
	}
	d := time.Since(start)
	fmt.Fprintf(w, "direct SD read: %d bytes in %s, %d KiB/s\n", size, d, size*int64(time.Second)/int64(d)/1024)
	return nil
}

func shellCommand(w io.Writer, line string) {
	f := strings.Fields(line)
	if len(f) == 0 {
		return
	}
	switch f[0] {
	case "help":
		fmt.Fprintln(w, "help | perf [sd] | tap X Y | dmesg [N] | cat FILE | ls DIR | write FILE TEXT | peek ADDR [WORDS] | poke ADDR VALUE | mcu | sha256 FILE | bt ... | wifi status|probe|scan|join|stop | upload ... | activate | reboot")
	case "perf":
		if len(f) == 2 && f[1] == "sd" {
			if err := measureCardRead(w); err != nil {
				fmt.Fprintln(w, "direct SD measurement:", err)
			}
		} else {
			fmt.Fprintln(w, displayTiming())
		}
	case "tap":
		if len(f) != 3 {
			fmt.Fprintln(w, "usage: tap X Y")
			return
		}
		x, ex := strconv.Atoi(f[1])
		y, ey := strconv.Atoi(f[2])
		if ex != nil || ey != nil || x < 0 || y < 0 || x >= uiWidth || y >= uiHeight {
			fmt.Fprintln(w, "coordinates outside screen")
			return
		}
		tap := consoleTap{x: x, y: y, applied: make(chan int, 1)}
		select {
		case consoleTaps <- tap:
			fmt.Fprintln(w, "page", <-tap.applied)
		case <-time.After(time.Second):
			fmt.Fprintln(w, "GUI busy")
		}
	case "dmesg":
		n := 60
		if len(f) > 1 {
			n, _ = strconv.Atoi(f[1])
		}
		buf := make([]byte, 1<<17)
		k, err := syscall.Klogctl(3, buf)
		if err != nil {
			fmt.Fprintln(w, err)
			return
		}
		lines := strings.Split(strings.TrimRight(string(buf[:k]), "\n"), "\n")
		if n > 0 && len(lines) > n {
			lines = lines[len(lines)-n:]
		}
		fmt.Fprintln(w, strings.Join(lines, "\n"))
	case "cat":
		if len(f) < 2 {
			fmt.Fprintln(w, "usage: cat FILE")
			return
		}
		b, err := os.ReadFile(f[1])
		if err != nil {
			fmt.Fprintln(w, err)
			return
		}
		if len(b) > 1<<16 {
			b = b[:1<<16]
		}
		w.Write(b)
		fmt.Fprintln(w)
	case "ls":
		dir := "/"
		if len(f) > 1 {
			dir = f[1]
		}
		es, err := os.ReadDir(dir)
		if err != nil {
			fmt.Fprintln(w, err)
			return
		}
		for _, e := range es {
			fmt.Fprintln(w, e.Name())
		}
	case "write":
		if len(f) < 3 {
			fmt.Fprintln(w, "usage: write FILE TEXT")
			return
		}
		if err := os.WriteFile(f[1], []byte(strings.Join(f[2:], " ")+"\n"), 0644); err != nil {
			fmt.Fprintln(w, err)
		} else {
			fmt.Fprintln(w, "ok")
		}
	case "peek", "poke":
		c := exec.Command("/proc/self/exe", f...)
		c.Stdout, c.Stderr = w, w
		if err := c.Run(); err != nil {
			fmt.Fprintln(w, "["+f[0]+" ended: "+err.Error()+"]")
		}
	case "mcu":
		// Compact view of the distinct MCU frames of this boot, in arrival order:
		// sequence, time, family, route, length, then frame bytes 8..27.
		text, err := os.ReadFile("/run/mcu-trace.txt")
		if err != nil {
			fmt.Fprintln(w, err)
			return
		}
		type mcuEntry struct {
			seq  uint64
			body string
		}
		var entries []mcuEntry
		for _, line := range strings.Split(string(text), "\n") {
			parts := strings.Fields(line)
			if len(parts) != 3 || len(parts[2]) < 56 {
				continue
			}
			seq, err := strconv.ParseUint(parts[0], 16, 32)
			if err != nil {
				continue
			}
			usec, _ := strconv.ParseUint(parts[1], 16, 64)
			frame := parts[2]
			entries = append(entries, mcuEntry{seq, fmt.Sprintf("%3d %7d ms  %s %s %s  %s", seq, usec/1000, frame[0:2], frame[2:4], frame[4:8], frame[16:56])})
		}
		sort.Slice(entries, func(i, j int) bool { return entries[i].seq < entries[j].seq })
		for _, e := range entries {
			fmt.Fprintln(w, e.body)
		}
		fmt.Fprintf(w, "%d frames\n", len(entries))
	case "sha256":
		if len(f) < 2 {
			fmt.Fprintln(w, "usage: sha256 FILE...")
			return
		}
		for _, path := range f[1:] {
			data, err := os.ReadFile(path)
			if err != nil {
				fmt.Fprintln(w, path+":", err)
				continue
			}
			fmt.Fprintf(w, "%x  %s\n", sha256.Sum256(data), path)
		}
	case "activate":
		activateStaged(w)
	case "bt":
		btCommand(w, f[1:])
	case "wifi":
		wifiCommand(w, f[1:])
	case "upload":
		uploadCommand(w, f[1:])
	case "reboot":
		syscall.Sync()
		syscall.Reboot(syscall.LINUX_REBOOT_CMD_RESTART)
	default:
		fmt.Fprintln(w, "unknown command; try help")
	}
}

func usbShell() {
	for {
		tty, err := os.OpenFile("/dev/ttyGS0", os.O_RDWR, 0)
		if err != nil {
			time.Sleep(time.Second)
			continue
		}
		log.Print("stage=usb.console /dev/ttyGS0")
		// Keep canonical mode for the line scanner, but do not echo uploads.
		var term syscall.Termios
		if _, _, e := syscall.Syscall(syscall.SYS_IOCTL, tty.Fd(), 0x5401, uintptr(unsafe.Pointer(&term))); e == 0 {
			term.Lflag &^= syscall.ECHO | syscall.ECHONL
			syscall.Syscall(syscall.SYS_IOCTL, tty.Fd(), 0x5402, uintptr(unsafe.Pointer(&term)))
		}
		w := &crlf{tty}
		fmt.Fprintf(w, "\nZ50 Linux debug console. %s\nz50> ", memory())
		sc := bufio.NewScanner(tty)
		for sc.Scan() {
			shellCommand(w, sc.Text())
			fmt.Fprint(w, "z50> ")
		}
		tty.Close()
		time.Sleep(time.Second)
	}
}

// crlf turns \n into \r\n for terminals on the PC side.
type crlf struct{ w io.Writer }

func (c *crlf) Write(p []byte) (int, error) {
	_, err := c.w.Write([]byte(strings.ReplaceAll(string(p), "\n", "\r\n")))
	return len(p), err
}
