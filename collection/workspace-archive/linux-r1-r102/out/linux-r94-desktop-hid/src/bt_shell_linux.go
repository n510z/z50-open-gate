package main

import (
	"crypto/sha256"
	"encoding/base64"
	"errors"
	"fmt"
	"io"
	"os"
	"os/exec"
	"path/filepath"
	"strconv"
	"strings"
	"sync"
	"syscall"
	"time"
)

// btFlowControl enables RTS/CTS on the radio UART.
const btFlowControl = true

const btHelp = "bt status | pins | mcu CODE ARG | frame FAMILY ROUTE HEX | power on|off | open [speed] [flow] | speed N | x HEX [ms] | drain [ms] | patch | attach | detach | close | on | off | scan | pair BDADDR | pad"

// btPinReport prints the radio-side registers through the peek helper of this
// binary: stock resources 8A..8D (P8.13, P8.14, P8.15, P9.0) and A0/B0 (P10.3,
// P11.3) with direction, mux and pulls, the MCU handshake lines, the clock
// gate and UART_2.
func btPinReport(w io.Writer) {
	probes := [][2]string{
		{"0x04282020", "3"}, {"0x0428202c", "1"}, // data P8..P10, P11
		{"0x04282120", "3"}, {"0x0428212c", "1"}, // direction
		{"0x04282220", "3"}, {"0x0428222c", "1"}, // mux
		{"0x04282320", "3"}, {"0x0428232c", "1"}, // pull enable
		{"0x04282420", "3"}, {"0x0428242c", "1"}, // pull direction
		{"0x04282014", "2"}, // MCU handshake lines
		{"0x04280088", "1"}, // clock gate
		{"0x2c090020", "8"}, // UART_2
	}
	for _, probe := range probes {
		c := exec.Command("/proc/self/exe", "peek", probe[0], probe[1])
		c.Stdout, c.Stderr = w, w
		if err := c.Run(); err != nil {
			fmt.Fprintln(w, "[peek ended: "+err.Error()+"]")
		}
	}
}

func btRequestPower(on bool, wait time.Duration) error {
	if on {
		if err := os.WriteFile(btPowerOnMark, []byte("on\n"), 0644); err != nil {
			return err
		}
	} else if err := os.Remove(btPowerOnMark); err != nil && !errors.Is(err, os.ErrNotExist) {
		return err
	}
	if !on {
		if _, err := os.Stat(wifiPowerMark); err == nil {
			return nil // Wi-Fi still owns the common supply.
		}
	}
	want := "off done"
	if on {
		want = "on ready"
	}
	prefix := "off "
	if on {
		prefix = "on "
	}
	// The owner polls the marker; a state read before it reacts is stale.
	started := time.Now()
	before, _ := os.ReadFile(btPowerState)
	end := time.Now().Add(wait)
	state := ""
	for time.Now().Before(end) {
		if b, err := os.ReadFile(btPowerState); err == nil {
			state = strings.TrimSpace(string(b))
			if string(b) == string(before) && time.Since(started) < 300*time.Millisecond {
				time.Sleep(20 * time.Millisecond)
				continue
			}
			if strings.HasPrefix(state, want) {
				return nil
			}
			if strings.HasPrefix(state, prefix+"error") {
				return fmt.Errorf("%s", state)
			}
		}
		time.Sleep(20 * time.Millisecond)
	}
	return fmt.Errorf("power state %q after %s", state, wait)
}

// btMcuRequest hands one line to the transport owner and prints the log lines
// it produced: "CODE ARG" is a family 0x11 request to the power controller,
// "FAMILY ROUTE HEXPAYLOAD" any transport frame.
func btMcuRequest(w io.Writer, line string) {
	if err := os.WriteFile("/run/bt-mcu.send", []byte(line+"\n"), 0644); err != nil {
		fmt.Fprintln(w, "bt error:", err)
		return
	}
	time.Sleep(600 * time.Millisecond)
	text, err := os.ReadFile("/run/exmcu.log")
	if err != nil {
		fmt.Fprintln(w, "bt error:", err)
		return
	}
	var lines []string
	for _, l := range strings.Split(string(text), "\n") {
		if strings.Contains(l, "BT mcu request") || strings.Contains(l, "BT power RX") || strings.Contains(l, "BT reply") {
			lines = append(lines, l)
		}
	}
	if len(lines) > 10 {
		lines = lines[len(lines)-10:]
	}
	fmt.Fprintln(w, strings.Join(lines, "\n"))
}

// btTurnOn raises the module, downloads the Broadcom patch and attaches the
// kernel controller. Each part is also reachable alone from the console.
func btTurnOn() error {
	if err := btRequestPower(true, 3*time.Second); err != nil {
		return err
	}
	if err := btOpen(baud115200, btFlowControl); err != nil {
		return err
	}
	err := btPatchram()
	if err == nil {
		err = btAttach()
	}
	if err != nil {
		return errors.Join(err, btTurnOff())
	}
	return nil
}

func btTurnOff() error {
	bt.mu.Lock()
	if bt.tty >= 0 {
		btDetachLocked()
		syscall.Close(bt.tty)
		bt.tty = -1
	}
	bt.mu.Unlock()
	return btRequestPower(false, 3*time.Second)
}

func btPowerLevel() string {
	state, _ := os.ReadFile(btPowerState)
	return strings.TrimSpace(string(state))
}

func btCommand(w io.Writer, args []string) {
	if len(args) == 0 {
		fmt.Fprintln(w, btHelp)
		return
	}
	var err error
	report := ""
	wait := time.Second
	switch args[0] {
	case "status":
		fmt.Fprintln(w, btStatusText())
		return
	case "pins":
		btPinReport(w)
		return
	case "mcu":
		if len(args) != 3 {
			fmt.Fprintln(w, "usage: bt mcu CODE ARG   (family 0x11 request: 1 prepare, 2 power, 3 listener)")
			return
		}
		btMcuRequest(w, args[1]+" "+args[2])
		return
	case "frame":
		if len(args) != 4 {
			fmt.Fprintln(w, "usage: bt frame FAMILY ROUTE HEXPAYLOAD   (one raw transport frame)")
			return
		}
		btMcuRequest(w, args[1]+" "+args[2]+" "+args[3])
		return
	case "power":
		if len(args) != 2 || args[1] != "on" && args[1] != "off" {
			fmt.Fprintln(w, "usage: bt power on|off")
			return
		}
		err = btRequestPower(args[1] == "on", 3*time.Second)
	case "open":
		speed, flow := uint64(115200), btFlowControl
		if len(args) > 1 {
			if speed, err = strconv.ParseUint(args[1], 10, 32); err == nil && len(args) > 2 {
				flow, err = strconv.ParseBool(args[2])
			}
		}
		if err == nil {
			err = btOpen(uint32(speed), flow)
		}
	case "speed":
		var speed uint64
		if len(args) != 2 {
			fmt.Fprintln(w, "usage: bt speed N")
			return
		}
		if speed, err = strconv.ParseUint(args[1], 10, 32); err == nil {
			err = btSpeed(uint32(speed))
		}
	case "x":
		if len(args) > 2 {
			var ms uint64
			ms, err = strconv.ParseUint(args[2], 10, 32)
			wait = time.Duration(ms) * time.Millisecond
		}
		if len(args) < 2 || err != nil {
			fmt.Fprintln(w, "usage: bt x HEX [wait ms]")
			return
		}
		report, err = btX(args[1], wait)
	case "drain":
		if len(args) > 1 {
			var ms uint64
			if ms, err = strconv.ParseUint(args[1], 10, 32); err == nil {
				wait = time.Duration(ms) * time.Millisecond
			}
		}
		if err == nil {
			var got []byte
			got, err = btDrain(wait)
			report = hexEncode(got) + " (" + strconv.Itoa(len(got)) + " bytes)"
		}
	case "patch":
		err = btPatchram()
	case "attach":
		err = btAttach()
	case "detach":
		err = btDetach()
	case "close":
		err = btClose()
	case "on":
		err = btTurnOn()
	case "off":
		err = btTurnOff()
	case "pair":
		if len(args) != 2 {
			fmt.Fprintln(w, "usage: bt pair BDADDR")
			return
		}
		err = connectPad(args[1])
	case "pad":
		target, message := padStatus()
		fmt.Fprintln(w, target, message)
		return
	case "scan":
		for _, line := range scanBluetooth() {
			fmt.Fprintln(w, line)
		}
		return
	default:
		fmt.Fprintln(w, btHelp)
		return
	}
	if err != nil {
		fmt.Fprintln(w, "bt error:", err)
	} else if report != "" {
		fmt.Fprintln(w, report)
	} else {
		fmt.Fprintln(w, "bt ok; state", btPowerLevel())
	}
}

// activateStaged renames the staged boot files of the card together. The
// stage with the CRC table goes last, so an interrupted set fails its check
// instead of starting with mixed files.
func activateStaged(w io.Writer) {
	const dir = "/run/z50-log"
	var staged []string
	for _, name := range []string{"SAPP.BIN", "INITRD.GZ", "ZIMAGE", "Z50.DTB", "LNXSTG.BIN"} {
		if _, err := os.Stat(filepath.Join(dir, name+".new")); err == nil {
			staged = append(staged, name)
		}
	}
	if len(staged) == 0 {
		fmt.Fprintln(w, "nothing staged in", dir)
		return
	}
	for i, name := range staged {
		target := filepath.Join(dir, name)
		if err := os.Rename(target+".new", target); err != nil {
			// The exFAT rename may refuse to replace: swap explicitly.
			os.Remove(target)
			if err := os.Rename(target+".new", target); err != nil {
				fmt.Fprintf(w, "activate: %s: %v (activated %v)\n", name, err, staged[:i])
				return
			}
		}
	}
	if d, err := os.Open(dir); err == nil {
		d.Sync()
		d.Close()
	}
	fmt.Fprintf(w, "activated %s; power-cycle the camera\n", strings.Join(staged, ", "))
}

// "upload ..." replaces a file on the mounted card through the console, one
// acknowledged line at a time, so later builds need no card removal.
var upload struct {
	sync.Mutex
	name string
	data []byte
	want int
	seq  int
}

func uploadCommand(w io.Writer, args []string) {
	upload.Lock()
	defer upload.Unlock()
	fail := func(text string) {
		upload.name, upload.data, upload.want, upload.seq = "", nil, 0, 0
		fmt.Fprintln(w, "upload error:", text)
	}
	switch {
	case len(args) == 3 && args[0] == "begin":
		size, err := strconv.Atoi(args[2])
		if err != nil || size < 1 || size > 32<<20 {
			fail("usage: upload begin FILE BYTES (1..33554432)")
			return
		}
		upload.name, upload.data, upload.want, upload.seq = args[1], make([]byte, 0, size), size, 0
		fmt.Fprintf(w, "ready %d\n", size)
	case len(args) == 3 && args[0] == "data":
		seq, err := strconv.Atoi(args[1])
		if err != nil || upload.name == "" {
			fail("no upload in progress")
			return
		}
		if seq != upload.seq {
			fmt.Fprintf(w, "again %d\n", upload.seq)
			return
		}
		chunk, err := base64.StdEncoding.DecodeString(args[2])
		if err != nil || len(upload.data)+len(chunk) > upload.want {
			fail("bad chunk")
			return
		}
		upload.data = append(upload.data, chunk...)
		upload.seq++
		fmt.Fprintf(w, "ok %d\n", upload.seq)
	case len(args) == 1 && args[0] == "activate":
		activateStaged(w)
	case len(args) <= 2 && args[0] == "end":
		if upload.name == "" || len(upload.data) != upload.want {
			fail("size mismatch")
			return
		}
		sum := fmt.Sprintf("%x", sha256.Sum256(upload.data))
		if len(args) == 2 && !strings.EqualFold(args[1], sum) {
			fail("sha256 mismatch: received " + sum)
			return
		}
		name := upload.name
		temp := filepath.Join(filepath.Dir(name), ".upload.tmp")
		f, err := os.OpenFile(temp, os.O_CREATE|os.O_TRUNC|os.O_WRONLY, 0644)
		if err == nil {
			_, err = f.Write(upload.data)
		}
		if err == nil {
			err = f.Sync()
		}
		if f != nil {
			f.Close()
		}
		if err == nil {
			err = os.Rename(temp, name)
		}
		if dir, e := os.Open(filepath.Dir(name)); e == nil {
			dir.Sync()
			dir.Close()
		}
		if err != nil {
			fail(err.Error())
			return
		}
		fmt.Fprintf(w, "saved %s %d bytes sha256 %s\n", name, len(upload.data), sum)
		upload.name, upload.data, upload.want, upload.seq = "", nil, 0, 0
	default:
		fail("usage: upload begin FILE BYTES | upload data SEQ BASE64 | upload end [SHA256]")
	}
}
