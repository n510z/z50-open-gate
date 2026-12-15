package main

import (
	"encoding/binary"
	"fmt"
	"io"
	"log"
	"os"
	"os/exec"
	"strconv"
	"strings"
	"sync/atomic"
	"syscall"
	"time"
	"unsafe"
)

// One scheduled Bluetooth power step. run returns true when the SPI channel
// is busy and the step should be tried again.
type btAction struct {
	at   time.Time
	name string
	run  func() (bool, error)
}

// Send one MCU request on the SoC transmit channel. Each transmitted
// word also fills the local RX FIFO; drain it before shifting the next word.
func sendMCURequest(tx []byte, gpio []byte, off int, frame [256]byte) error {
	if read32(gpio, off)&0x200 == 0 || read32(tx, 0x3c) != 0 {
		return fmt.Errorf("SPI0 not ready")
	}
	for _, setting := range cameraSPISettings {
		original := read32(tx, setting.offset)
		defer reg32(tx, setting.offset, original)
		reg32(tx, setting.offset, setting.value)
		if read32(tx, setting.offset) != setting.value {
			return fmt.Errorf("SPI0 configuration readback at %02x", setting.offset)
		}
	}
	reg32(tx, 0x3c, 1)
	defer reg32(tx, 0x3c, 0)
	deadline := time.Now().Add(250 * time.Millisecond)
	for i := 0; i < len(frame); i += 2 {
		for read32(tx, 0x14)&0x10 != 0 {
			if time.Now().After(deadline) {
				return fmt.Errorf("TX full at word %d", i/2)
			}
		}
		reg32(tx, 0, uint32(binary.LittleEndian.Uint16(frame[i:])))
		for read32(tx, 0x14)&0x20 != 0 {
			if time.Now().After(deadline) {
				return fmt.Errorf("no shift completion at word %d", i/2)
			}
		}
		atomic.LoadUint32((*uint32)(unsafe.Pointer(&tx[4])))
	}
	return nil
}

var cameraSPISettings = [...]struct {
	offset int
	value  uint32
}{{0x08, 2}, {0x0c, 0x2b}, {0x10, 0x0f00}, {0x34, 0x9091}, {0x4c, 0x8080}}

// Retain the latest distinct MCU reports in tmpfs for comparison around the
// physical power-switch transition. Fixed-width ASCII fits the USB cat limit.
type mcuTrace struct {
	file  *os.File
	last  [256][256]byte
	seen  [256]bool
	start time.Time
	count uint32
}

func (t *mcuTrace) record(frame [256]byte) error {
	family := frame[0]
	if t.seen[family] && t.last[family] == frame {
		return nil
	}
	seq := t.count
	line := fmt.Sprintf("%08x %016x %x\n", seq, time.Since(t.start).Microseconds(), frame)
	if _, err := t.file.WriteAt([]byte(line), int64(seq%112)*int64(len(line))); err != nil {
		return err
	}
	t.count++
	t.seen[family] = true
	t.last[family] = frame
	return nil
}

// Stock run 02 released P7.0 with its data latch low, output direction set,
// and pull direction high. Only reproduce the observed change in that state.
func stockOffPin(m *lcdMMIO, journal io.Writer) func() {
	noop := func() {}
	for _, cond := range []struct{ addr, bit uint32 }{
		{0x0428201c, 0}, {0x0428211c, 1}, {0x0428241c, 1},
	} {
		v, err := m.read(cond.addr)
		if err != nil || v&1 != cond.bit {
			fmt.Fprintf(journal, "z50: P7.0 skip reg=%08x value=%08x error=%v\n", cond.addr, v, err)
			return noop
		}
	}
	regs := [...]uint32{0x0428221c, 0x0428231c} // EPCR, PUDER
	var changed []uint32
	restore := func() {
		for i := len(changed) - 1; i >= 0; i-- {
			addr := changed[i]
			if v, err := m.read(addr); err == nil {
				if err = m.write(addr, v|1); err != nil {
					fmt.Fprintln(journal, "z50: P7.0 restore:", err)
				}
			}
		}
	}
	for _, addr := range regs {
		v, err := m.read(addr)
		if err == nil && v&1 != 0 {
			err = m.write(addr, v&^1)
			if err == nil {
				changed = append(changed, addr)
			}
		}
		after, readErr := m.read(addr)
		if err != nil || readErr != nil || after != v&^1 {
			fmt.Fprintf(journal, "z50: P7.0 failed reg=%08x before=%08x after=%08x errors=%v/%v\n", addr, v, after, err, readErr)
			restore()
			return noop
		}
		fmt.Fprintf(journal, "z50: P7.0 reg=%08x before=%08x after=%08x\n", addr, v, after)
	}
	return restore
}

func readCameraButtons() error {
	if !isZ50() {
		return fmt.Errorf("requires Nikon Z50")
	}
	f, err := os.OpenFile("/dev/mem", os.O_RDWR|os.O_SYNC, 0)
	if err != nil {
		return err
	}
	defer f.Close()
	m := lcdMMIO{f: f, pages: make(map[uint32][]byte)}
	defer func() {
		for _, p := range m.pages {
			syscall.Munmap(p)
		}
	}()
	gpio, off, err := m.page(0x04282014)
	if err != nil {
		return err
	}
	spi, base, err := m.page(0x2c0a0100)
	if err != nil {
		return err
	}
	spi = spi[base:]
	report, err := os.Create("/run/exmcu.log")
	if err != nil {
		return err
	}
	defer report.Close()
	diag := io.MultiWriter(report, os.Stderr)
	// The card normally mounts before DWC3 probes. Allow time to open the
	// persistent power log, but bring up SPI even without a mounted card.
	deadline := time.Now().Add(20 * time.Second)
	for time.Now().Before(deadline) {
		if _, err := os.Stat("/run/z50-log/Z50LINUX/LOG.ENABLE"); err == nil {
			break
		}
		time.Sleep(200 * time.Millisecond)
	}
	powerLog := diag
	if kmsg, openErr := os.OpenFile("/dev/kmsg", os.O_WRONLY, 0); openErr == nil {
		defer kmsg.Close()
		powerLog = io.MultiWriter(kmsg, diag)
	} else {
		fmt.Fprintln(diag, "power lever: card console unavailable:", openErr)
	}
	// The existing boot journal mounts only cards prepared with LOG.ENABLE.
	if _, statErr := os.Stat("/run/z50-log/Z50LINUX/LOG.ENABLE"); statErr == nil {
		pf, openErr := os.OpenFile("/run/z50-log/Z50LINUX/POWER.LOG", os.O_CREATE|os.O_APPEND|os.O_WRONLY|os.O_SYNC, 0644)
		if openErr == nil {
			defer pf.Close()
			powerLog = io.MultiWriter(powerLog, pf)
			fmt.Fprintln(powerLog, "z50: power trace boot", read("/proc/sys/kernel/random/boot_id"))
		} else {
			fmt.Fprintln(powerLog, "z50: power trace open:", openErr)
		}
	}
	fmt.Fprintln(powerLog, "z50: starting lever receiver independently of USB")
	if read32(spi, 0x3c) != 0 {
		return fmt.Errorf("SPI1 already enabled")
	}
	// Both stock Z50 input captures agree on this idle RX configuration.
	// Program it before waiting for ready, then check each register independently.
	for _, setting := range cameraSPISettings {
		offset, original := setting.offset, read32(spi, setting.offset)
		defer reg32(spi, offset, original)
		reg32(spi, offset, setting.value)
		actual := read32(spi, offset)
		fmt.Fprintf(diag, "SPI1+%02x: %08x -> %08x\n", offset, original, actual)
		if actual != setting.value {
			return fmt.Errorf("SPI1+%02x readback %08x, expected %08x", offset, actual, setting.value)
		}
	}
	fmt.Fprintf(report, "waiting for SPI1 RX: GPIO=%08x status=%08x format=%08x\n", read32(gpio, off), read32(spi, 0x14), read32(spi, 0x10))
	tx, txBase, err := m.page(0x2c0a0000)
	if err != nil {
		return err
	}
	if err := sendMCURequest(tx[txBase:], gpio, off, cameraVersionRequest()); err != nil {
		fmt.Fprintf(diag, "version request: %v\n", err)
	} else {
		fmt.Fprintln(diag, "version request: shifted 128 words")
	}
	trace := mcuTrace{start: time.Now()}
	trace.file, err = os.Create("/run/mcu-trace.txt")
	if err == nil {
		defer trace.file.Close()
	} else {
		fmt.Fprintln(diag, "MCU trace:", err)
	}
	var leverReported bool
	attempts := 0
	var pending bool
	var frame [256]byte
	var lever cameraPowerLever
	var previousKeys byte
	var versionSeen bool
	var keyChanges int
	var seenFamily [256]bool
	var modeDeadline, releaseAt, observeAt time.Time
	var restorePin func()
	var notice, replied, dark bool
	// This transport's single owner also owns Bluetooth power. PID 1 requests
	// a level through a marker file. C2.60 (BTUP03/04 and nka/bt_start_trace.c):
	// prepare request; +10 ms the P8.13 latch; +539 ms clock gate 0x44; +541 ms
	// power request; +557 ms UART pins muxed; +657 ms UART open. A0/B0 (P10.3,
	// P11.3) are outputs. 8A (P8.13) and 8D (P9.0) are module lines read as
	// pulled-up inputs; P9.0 falls about 100 ms after the power request.
	const btSelector = 0x04280088
	const btSelectorMask = 0x44
	const btMux = 0x04282220 // EPCR8: P8.14/P8.15
	const btMuxPins = 3 << 14
	const btEnableData = 0x0428202c // port 11 data: P11.3, stock resource B0
	const btEnableDDR = 0x0428212c
	const btEnablePin = 1 << 3
	const btWakeData = 0x04282020 // port 8 data: P8.13, stock resource 8A
	const btWakeDDR = 0x04282120
	const btWakePin = 1 << 13
	const btModuleLine = 0x04282024 // port 9 data: P9.0, stock resource 8D
	const btModulePin = 1 << 0
	var btQueue []btAction
	var btOn, btWanted, btBusy bool
	var btWakeOutput uint32 // P8.13 direction before the first on sequence
	btWakeConfigured := false
	btOn, btWanted = true, true // unknown at boot: command an off sequence once
	btState := func(level bool, text string) {
		if level {
			text = "on " + text
		} else {
			text = "off " + text
		}
		os.WriteFile("/run/bt-power.state", []byte(text+"\n"), 0644)
	}
	btSend := func(frame [256]byte) (bool, error) {
		if read32(gpio, off)&0x200 == 0 || read32(tx[txBase:], 0x3c) != 0 {
			return true, nil
		}
		err := sendMCURequest(tx[txBase:], gpio, off, frame)
		return false, err
	}
	// A port data register changes only the pins named in the high half of the
	// written word (camera test: 0x00080008 sets P11.3, 0x00000008 does nothing).
	// Direction registers are written plainly and retried with the mask when
	// that does not take; mux, pull and clock registers take plain writes.
	const gpioDataFirst, gpioDataLast = 0x04282000, 0x0428203c
	const gpioDirFirst, gpioDirLast = 0x04282100, 0x0428213c
	btRegister := func(addr, mask, value uint32) error {
		v, err := m.read(addr)
		if err != nil {
			return err
		}
		word := v&^mask | value
		if addr >= gpioDataFirst && addr <= gpioDataLast {
			word = mask<<16 | value
		}
		if err := m.write(addr, word); err != nil {
			return err
		}
		after, err := m.read(addr)
		if err == nil && after&mask != value && addr >= gpioDirFirst && addr <= gpioDirLast {
			if err = m.write(addr, mask<<16|value); err == nil {
				after, err = m.read(addr)
			}
		}
		if err == nil && after&mask != value {
			err = fmt.Errorf("readback %08x at %08x", after, addr)
		}
		fmt.Fprintf(powerLog, "z50: BT register %08x: %08x -> %08x\n", addr, v, after)
		return err
	}
	btPower := func(on bool) func() (bool, error) {
		return func() (bool, error) { return btSend(cameraRadioPower(on)) }
	}
	btEnable := func(high bool) error {
		if err := btRegister(btEnableDDR, btEnablePin, btEnablePin); err != nil {
			return err
		}
		value := uint32(0)
		if high {
			value = btEnablePin
		}
		return btRegister(btEnableData, btEnablePin, value)
	}
	// Stock reads 8A as a pulled-up input while Bluetooth is on and only sets
	// its latch; the state left by the boot drives the pin, so release it first.
	btWakeRelease := func() (bool, error) {
		if !btWakeConfigured {
			v, err := m.read(btWakeDDR)
			if err != nil {
				return false, err
			}
			btWakeOutput = v & btWakePin
			btWakeConfigured = true
		}
		if err := btRegister(btWakeDDR, btWakePin, 0); err != nil {
			fmt.Fprintf(powerLog, "z50: BT wake pin release: %v (continuing)\n", err)
		}
		if err := btRegister(btWakeData, btWakePin, btWakePin); err != nil {
			fmt.Fprintf(powerLog, "z50: BT wake latch: %v (continuing)\n", err)
		}
		return false, nil
	}
	btWakeRestore := func() (bool, error) {
		if btWakeConfigured {
			return false, btRegister(btWakeDDR, btWakePin, btWakeOutput)
		}
		return false, nil
	}
	btModuleLineText := func() string {
		v, err := m.read(btModuleLine)
		if err != nil {
			return "P9.0=?"
		}
		return fmt.Sprintf("P9.0=%d", v&btModulePin)
	}
	// The controller answers a request with code 4 and expects the SoC's reply.
	var btReplyCode uint32
	var btListenerPending, btListenerOk bool
	var btListenerDeadline time.Time
	var btTraceUntil time.Time
	btModuleLineLog := func() (bool, error) {
		fmt.Fprintf(powerLog, "z50: BT module line %s listener=%t\n", btModuleLineText(), btListenerOk)
		return false, nil
	}
	btListenerStart := func() (bool, error) {
		retry, err := btSend(cameraRadioListener())
		if !retry && err == nil {
			btListenerPending, btListenerOk = true, false
			btListenerDeadline = time.Now().Add(time.Second)
		}
		return retry, err
	}
	btListenerWait := func() (bool, error) {
		if btListenerPending && time.Now().Before(btListenerDeadline) {
			return true, nil
		}
		if btListenerPending {
			fmt.Fprintln(powerLog, "z50: BT listener reply missing after 1 s; continuing")
		} else {
			fmt.Fprintf(powerLog, "z50: BT listener reply ok=%t\n", btListenerOk)
		}
		btListenerPending = false
		return false, nil
	}
	btSequence := func(on bool, now time.Time) []btAction {
		if !on {
			// Stock "stop all" (FUN_102ec58c): pins and clock gate to idle, power
			// off, 60 ms later prepare off.
			return []btAction{
				{now, "pin mux restore", func() (bool, error) { return false, btRegister(btMux, btMuxPins, 0) }},
				{now.Add(1 * time.Millisecond), "wake pin restore", btWakeRestore},
				{now.Add(2 * time.Millisecond), "enable pin low", func() (bool, error) { return false, btEnable(false) }},
				{now.Add(3 * time.Millisecond), "group selector restore", func() (bool, error) { return false, btRegister(btSelector, btSelectorMask, btSelectorMask) }},
				{now.Add(4 * time.Millisecond), "power off request", btPower(false)},
				{now.Add(64 * time.Millisecond), "prepare off request", func() (bool, error) { return btSend(cameraRadioRequest(1, 0)) }},
				{now.Add(164 * time.Millisecond), "module line", btModuleLineLog},
			}
		}
		// Stock preparation (FUN_102ec5dc): listener request, completion, then
		// the prepare request; the power request follows 539 ms later in the trace.
		return []btAction{
			{now, "listener request", btListenerStart},
			{now.Add(100 * time.Millisecond), "listener reply", btListenerWait},
			{now.Add(110 * time.Millisecond), "prepare request", func() (bool, error) { return btSend(cameraRadioPrepare()) }},
			{now.Add(112 * time.Millisecond), "enable pin high", func() (bool, error) { return false, btEnable(true) }},
			{now.Add(120 * time.Millisecond), "wake pin release", btWakeRelease},
			{now.Add(649 * time.Millisecond), "group selector", func() (bool, error) { return false, btRegister(btSelector, btSelectorMask, 0) }},
			{now.Add(651 * time.Millisecond), "power on request", btPower(true)},
			{now.Add(667 * time.Millisecond), "pin mux", func() (bool, error) { return false, btRegister(btMux, btMuxPins, btMuxPins) }},
			{now.Add(810 * time.Millisecond), "module line", btModuleLineLog},
		}
	}
	// The console leaves a one-line "code argument" request here; the owner of
	// the transport sends it as a family 17 frame and logs the reply.
	const btMcuSend = "/run/bt-mcu.send"
	var nextRadioCheck time.Time
	os.Remove(btMcuSend)
	btMcuRequest := func() {
		b, err := os.ReadFile(btMcuSend)
		if err != nil {
			return
		}
		os.Remove(btMcuSend)
		text := strings.TrimSpace(string(b))
		f := strings.Fields(text)
		var frame [256]byte
		switch len(f) {
		case 2: // family 0x11 request: code and argument
			code, e1 := strconv.ParseUint(f[0], 0, 32)
			arg, e2 := strconv.ParseUint(f[1], 0, 32)
			if e1 != nil || e2 != nil {
				fmt.Fprintf(powerLog, "z50: BT mcu request %q: bad numbers\n", text)
				return
			}
			frame = cameraRadioRequest(uint32(code), uint32(arg))
		case 3: // any transport frame: family, route, payload as hex
			family, e1 := strconv.ParseUint(f[0], 0, 8)
			route, e2 := strconv.ParseUint(f[1], 0, 8)
			payload, e3 := hexDecode(f[2])
			if e1 != nil || e2 != nil || e3 != nil || len(payload) > 240 {
				fmt.Fprintf(powerLog, "z50: BT mcu request %q: bad frame\n", text)
				return
			}
			frame = cameraFrame(byte(family), byte(route), payload)
		default:
			return
		}
		retry, err := btSend(frame)
		fmt.Fprintf(powerLog, "z50: BT mcu request %s sent retry=%t err=%v\n", text, retry, err)
		// Show the controller's answer to any family for a moment.
		btTraceUntil = time.Now().Add(1500 * time.Millisecond)
	}
	if _, err := os.Stat("/run/bt-power.on"); err == nil {
		os.Remove("/run/bt-power.on")
	}
	os.Remove("/run/bt-power.state")
	const backlightGPIO = 0x04282024
	for {
		time.Sleep(250 * time.Microsecond)
		if !modeDeadline.IsZero() && time.Now().After(modeDeadline) {
			fmt.Fprintln(powerLog, "z50: mode 3 reply timeout, Linux still running")
			modeDeadline = time.Time{}
		}
		if !releaseAt.IsZero() && !time.Now().Before(releaseAt) {
			releaseAt = time.Time{}
			// Stock run 02 releases P7.0 around 103 ms after the mode request.
			restorePin = stockOffPin(&m, powerLog)
			if err := m.write(backlightGPIO, 0x00020000); err != nil {
				fmt.Fprintln(powerLog, "z50: backlight disable:", err)
			} else {
				dark = true
			}
			observeAt = time.Now().Add(2 * time.Second)
		}
		if restorePin != nil && notice && !replied {
			// Wait for the existing SPI ready signal before issuing the reply.
			if read32(gpio, off)&0x200 != 0 && read32(tx[txBase:], 0x3c) == 0 {
				replied = true // a partial shift must not be sent twice
				if err := sendMCURequest(tx[txBase:], gpio, off, cameraFinalRequest()); err != nil {
					fmt.Fprintln(powerLog, "z50: final 0c TX error:", err)
				} else {
					fmt.Fprintln(powerLog, "z50: final 0c sent after MCU 0b")
				}
			}
		}
		if !observeAt.IsZero() && !time.Now().Before(observeAt) {
			observeAt = time.Time{}
			fmt.Fprintf(powerLog, "z50: SoC still running after OFF, notice=%t txAttempt=%t; listening for ON\n", notice, replied)
		}
		now := time.Now()
		// A status frame from the controller is answered on the next pass,
		// once the receive shift has released the channel.
		if btReplyCode != 0 {
			retry, err := btSend(cameraRadioRequest(btReplyCode, 0))
			if err != nil {
				fmt.Fprintf(powerLog, "z50: BT reply %d failed: %v\n", btReplyCode, err)
			}
			if !retry || err != nil {
				if err == nil {
					fmt.Fprintf(powerLog, "z50: BT reply %d sent\n", btReplyCode)
				}
				btReplyCode = 0
			}
		}
		if !btBusy && !now.Before(nextRadioCheck) {
			// These files carry human-initiated radio requests. The SPI
			// receive, button and power paths keep their independent timing.
			nextRadioCheck = now.Add(20 * time.Millisecond)
			if _, err := os.Stat(btMcuSend); err == nil {
				btMcuRequest()
			}
			want := false
			if _, err := os.Stat(btPowerOnMark); err == nil {
				want = true
			} else if _, err := os.Stat(wifiPowerMark); err == nil {
				want = true
			}
			if want != btWanted {
				btWanted = want
				if want != btOn {
					btBusy = true
					btState(want, "busy")
					btQueue = btSequence(want, now)
				} else if btOn {
					// Already there: answer with the current level.
					btState(true, "ready "+btModuleLineText())
				} else {
					btState(false, "done")
				}
			}
		}
		for len(btQueue) > 0 && !now.Before(btQueue[0].at) {
			step := btQueue[0]
			btQueue = btQueue[1:]
			retry, err := step.run()
			if err == nil && retry {
				step.at = now.Add(20 * time.Millisecond)
				btQueue = append([]btAction{step}, btQueue...)
				continue
			}
			if err == nil {
				fmt.Fprintf(powerLog, "z50: BT %s done\n", step.name)
			}
			if err != nil {
				btQueue = nil
				fmt.Fprintf(powerLog, "z50: BT %s failed: %v\n", step.name, err)
			}
			if len(btQueue) == 0 {
				btBusy = false
				btOn = err == nil && btWanted
				if err != nil {
					btState(btWanted, "error: "+step.name+": "+err.Error())
				} else if btOn {
					// Stock: 0 once the module is up; 1 means pulled up, no module.
					btState(true, "ready "+btModuleLineText())
				} else {
					btState(false, "done "+btModuleLineText())
				}
			}
		}
		ready := read32(gpio, off)&0x400 != 0
		if !ready {
			pending = false
			continue
		}
		if pending || read32(spi, 0x3c) != 0 {
			continue
		}
		pending = true
		// Stock EG 0x1005bf9e clears P6.12 before starting the read.
		// The high half of this GPIO register is the per-pin write mask.
		reg32(gpio, off+4, 0x10000000)
		reg32(spi, 0x3c, 1)
		complete := true
		deadline := time.Now().Add(100 * time.Millisecond)
	receiveWords:
		for i := 0; i < len(frame); i += 2 {
			if i%16 == 0 && !time.Now().Before(deadline) {
				complete = false
				break
			}
			for read32(spi, 0x14)&0x10 != 0 {
				if !time.Now().Before(deadline) {
					complete = false
					break receiveWords
				}
			}
			reg32(spi, 0, 0xffff) // dummy clocks on the receive channel
			for read32(spi, 0x14)&0x20 != 0 {
				if !time.Now().Before(deadline) {
					complete = false
					break receiveWords
				}
			}
			binary.LittleEndian.PutUint16(frame[i:], uint16(read32(spi, 4)))
		}
		reg32(spi, 0x3c, 0)
		valid := complete && validMCUFrame(frame[:])
		if valid {
			// Stock EG 0x1005c010 acknowledges a validated frame on P6.12.
			reg32(gpio, off+4, 0x10001000)
		}
		if complete && (frame[0] == 0x11 || time.Now().Before(btTraceUntil)) {
			code := binary.LittleEndian.Uint32(frame[8:12])
			arg := binary.LittleEndian.Uint32(frame[12:16])
			fmt.Fprintf(powerLog, "z50: BT power RX valid=%t family=%02x route=%d len=%d code=%d arg=%d payload=%x\n", valid, frame[0], frame[1], binary.LittleEndian.Uint16(frame[2:4]), code, arg, frame[8:24])
			if valid && frame[0] == 0x11 {
				// Stock FUN_102465ee answers the controller's status (code 4)
				// with 6, or 5 when it reports a problem, and its code 6 with 8.
				switch code {
				case 4:
					if arg == 0 {
						btReplyCode = 6
					} else {
						btReplyCode = 5
					}
					if btListenerPending {
						btListenerOk, btListenerPending = arg == 0, false
					}
				case 6:
					btReplyCode = 8
				}
			}
		}
		if valid && trace.file != nil {
			if err := trace.record(frame); err != nil {
				fmt.Fprintln(diag, "MCU trace:", err)
				trace.file = nil
			}
		}
		attempts++
		if attempts <= 16 {
			fmt.Fprintf(diag, "receive=%d complete=%t header=%x\n", attempts, complete, frame[:12])
		}
		if complete {
			if !seenFamily[frame[0]] {
				seenFamily[frame[0]] = true
				var sum byte
				for _, b := range frame {
					sum += b
				}
				fmt.Fprintf(diag, "family=%02x sum=%02x frame=%x\n", frame[0], sum, frame)
			}
			if version, ok := cameraVersionReply(frame[:]); ok && !versionSeen {
				versionSeen = true
				fmt.Fprintf(diag, "MCU version reply: %s\n", version)
			}
			if !modeDeadline.IsZero() && cameraOffModeReply(frame[:]) {
				modeDeadline = time.Time{}
				fmt.Fprintln(powerLog, "z50: MCU confirmed mode 3")
				releaseAt = time.Now().Add(100 * time.Millisecond)
			}
			if (!modeDeadline.IsZero() || !releaseAt.IsZero() || restorePin != nil) && !notice && cameraFinalNotice(frame[:]) {
				notice = true
				fmt.Fprintln(powerLog, "z50: MCU final 0b received")
			}
			if valid && frame[0] == 2 && frame[1] == 2 && binary.LittleEndian.Uint16(frame[2:4]) == 121 && frame[8] == 1 && frame[12] <= 1 {
				if frame[12] == 1 && !lever.on && (!modeDeadline.IsZero() || !releaseAt.IsZero() || restorePin != nil) {
					modeDeadline, releaseAt, observeAt = time.Time{}, time.Time{}, time.Time{}
					if restorePin != nil {
						restorePin()
						restorePin = nil
					}
					if dark {
						if err := m.write(backlightGPIO, 0x00020002); err != nil {
							fmt.Fprintln(powerLog, "z50: backlight restore:", err)
						}
						dark = false
					}
					fmt.Fprintln(powerLog, "z50: lever ON while SoC powered; Linux receiver active")
				}
				if !leverReported {
					fmt.Fprintf(powerLog, "z50: power lever initial=%d\n", frame[12])
					leverReported = true
					if err := os.WriteFile("/run/exmcu.ready", []byte("ready\n"), 0644); err != nil {
						fmt.Fprintln(diag, "input ready marker:", err)
					}
				}
				if lever.turnedOff(frame[12]) {
					notice, replied = false, false
					fmt.Fprintln(powerLog, "z50: power lever ON -> OFF, starting sync")
					syscall.Sync()
					if err := sendMCURequest(tx[txBase:], gpio, off, cameraOffModeRequest()); err != nil {
						fmt.Fprintln(powerLog, "z50: mode 3 transmit failed:", err)
					} else {
						fmt.Fprintln(powerLog, "z50: mode 3 sent, waiting for reply")
						modeDeadline = time.Now().Add(2 * time.Second)
					}
				}
			}
			if keys, ok := decodeCameraButtons(frame[:]); ok {
				if keys != previousKeys && keyChanges < 64 {
					fmt.Fprintf(diag, "button change %02x -> %02x\n", previousKeys, keys)
					keyChanges++
				}
				if keys != previousKeys {
					previousKeys = keys
					if _, err := os.Stdout.Write([]byte{keys}); err != nil {
						return err
					}
				}
			}
		}
	}
}

func cameraButtonEvents(ch chan<- event) {
	for !lcdReady.Load() {
		time.Sleep(100 * time.Millisecond)
	}
	cmd := exec.Command("/proc/self/exe", "exmcu-rx")
	cmd.Stderr = os.Stderr
	pipe, err := cmd.StdoutPipe()
	if err != nil {
		log.Print(err)
		return
	}
	if err := cmd.Start(); err != nil {
		log.Print(err)
		return
	}
	defer func() {
		ch <- event{path: "exmcu", gone: true}
		log.Printf("stage=input.exmcu-exit error=%v", cmd.Wait())
	}()
	var previous byte
	var state [1]byte
	for {
		if _, err := io.ReadFull(pipe, state[:]); err != nil {
			return
		}
		for i, button := range cameraButtons {
			if (previous^state[0])&(1<<i) != 0 {
				ch <- event{path: "exmcu", kind: 1, code: button.code, value: int((state[0] >> i) & 1)}
			}
		}
		previous = state[0]
	}
}
