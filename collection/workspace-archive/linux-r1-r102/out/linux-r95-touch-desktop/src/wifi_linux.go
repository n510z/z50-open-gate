package main

import (
	"errors"
	"fmt"
	"io"
	"os"
	"path/filepath"
	"strings"
	"sync"
	"syscall"
	"time"
)

const (
	wifiPowerMark = "/run/wifi-power.on"
	wifiHost      = "2a200000.mmc"
	wifiDevice    = "/sys/bus/platform/devices/" + wifiHost
	wifiDriver    = "/sys/bus/platform/drivers/sdhci-milbeaut/"
)

var wifiLock sync.Mutex

// C2.60 C1014840 stops SDIO1 through the SET alias, updates just
// clock group 3's SDIO1 selector with its write-enable bit, then ungates
// through the CLR alias. WT02 recorded selector 1 at 50,000 kHz.
func wifiClock(sys radioMMIO, selector uint32) error {
	const gate = 1 << 6
	sys.store(0x13c, gate)
	if sys.load(0x3c)&gate == 0 {
		return fmt.Errorf("SDIO1 clock did not stop")
	}
	sys.store(0x0c, (0x10|selector)<<24)
	sys.store(0x23c, gate)
	if sys.load(0x3c)&gate != 0 || (sys.load(0x0c)>>24)&0x0f != selector {
		return fmt.Errorf("SDIO1 clock readback failed for selector %d", selector)
	}
	return nil
}

func wifiCommand(w io.Writer, args []string) {
	wifiLock.Lock()
	defer wifiLock.Unlock()
	if len(args) != 1 {
		fmt.Fprintln(w, "usage: wifi status|probe|scan|join|test|stop")
		return
	}
	var err error
	switch args[0] {
	case "status":
		if ip := wifiIPv4(); ip != "" {
			fmt.Fprintln(w, "IPv4", ip)
		}
	case "scan", "join":
		err = wifiClient(w, args[0])
	case "test":
		err = wifiInternetTest(w)
	case "probe", "stop":
		if args[0] == "stop" {
			wifiClientStop()
		}
		err = wifiSetHost(args[0] == "probe")
		if err == nil && args[0] == "probe" {
			end := time.Now().Add(4 * time.Second)
			for {
				functions, _ := filepath.Glob(wifiDevice + "/mmc_host/mmc*/mmc*:*/mmc*:*:*")
				if len(functions) > 0 || time.Now().After(end) {
					break
				}
				time.Sleep(100 * time.Millisecond)
			}
		}
	default:
		fmt.Fprintln(w, "usage: wifi status|probe|scan|join|test|stop")
		return
	}
	if err != nil {
		fmt.Fprintln(w, "Wi-Fi:", err)
	}
	for _, dir := range []string{"/sys/class/mmc_host", "/sys/bus/sdio/devices", "/sys/class/net"} {
		entries, err := os.ReadDir(dir)
		if err != nil {
			fmt.Fprintln(w, err)
			continue
		}
		names := make([]string, 0, len(entries))
		for _, e := range entries {
			names = append(names, e.Name())
		}
		fmt.Fprintln(w, dir, strings.Join(names, " "))
	}
}

func wifiSetHost(on bool) error {
	compatible, err := os.ReadFile(wifiDevice + "/of_node/compatible")
	if err != nil || string(compatible) != "nikon,z50-wifi-sdio\x00" {
		return fmt.Errorf("Wi-Fi controller is missing from the running device tree")
	}
	driver, err := os.Readlink(wifiDevice + "/driver")
	bound := err == nil
	if bound && filepath.Base(driver) != "sdhci-milbeaut" {
		return fmt.Errorf("%s already owns %s", driver, wifiHost)
	}
	if err != nil && !os.IsNotExist(err) {
		return err
	}
	if on && bound {
		return nil
	}
	if !on {
		if _, err := os.Stat(wifiPowerMark); os.IsNotExist(err) && !bound {
			return nil
		}
	}
	f, err := os.OpenFile("/dev/mem", os.O_RDWR|syscall.O_SYNC, 0)
	if err != nil {
		return err
	}
	defer f.Close()
	gpio, err := mapRadioPage(f, 0x04282000)
	if err != nil {
		return err
	}
	defer syscall.Munmap(gpio)
	sys, err := mapRadioPage(f, 0x04281000)
	if err != nil {
		return err
	}
	defer syscall.Munmap(sys)
	const mask = 1 << 3 // P10.3, high throughout stock SDIO activity in WT01
	release := func() error {
		clockErr := wifiClock(sys, 0)
		gpio.store(0x28, mask<<16)
		if gpio.load(0x28)&mask != 0 {
			return errors.Join(clockErr, fmt.Errorf("P10.3 did not return to idle"))
		}
		if err := os.WriteFile(wifiDevice+"/driver_override", []byte("\n"), 0200); err != nil {
			return errors.Join(clockErr, err)
		}
		if err := os.Remove(wifiPowerMark); err != nil && !os.IsNotExist(err) {
			return errors.Join(clockErr, err)
		}
		return clockErr
	}
	if !on {
		if bound {
			if err := os.WriteFile(wifiDriver+"unbind", []byte(wifiHost), 0200); err != nil {
				return err
			}
		}
		return release()
	}
	if _, err := os.Stat(wifiDriver + "2a100000.mmc"); err != nil {
		return fmt.Errorf("waiting for boot SD host: %w", err)
	}
	// R84 enters with the 25 MHz selector and ARM926 in reset.
	if (sys.load(0x0c)|0x10108888)>>24&31 != 0x10 || sys.load(0x3c)&(1<<6) != 0 || sys.load(0x5c)&1 == 0 {
		return fmt.Errorf("unexpected SDIO clock or ARM926 active")
	}
	if gpio.load(0x128)&mask == 0 || gpio.load(0x228)&mask != 0 || gpio.load(0x28)&mask != 0 {
		return fmt.Errorf("P10.3 is not an idle GPIO output")
	}
	if err := os.WriteFile(wifiPowerMark, []byte("on\n"), 0644); err != nil {
		return err
	}
	// Keep the independent Bluetooth request untouched on error or stop.
	ready := false
	for end := time.Now().Add(4 * time.Second); time.Now().Before(end); {
		if strings.HasPrefix(btPowerLevel(), "on ready") && gpio.load(0x2c)&mask != 0 {
			ready = true
			break
		}
		time.Sleep(50 * time.Millisecond)
	}
	if !ready {
		os.Remove(wifiPowerMark)
		return fmt.Errorf("shared radio supply did not become ready: %s", btPowerLevel())
	}
	gpio.store(0x28, mask<<16|mask)
	time.Sleep(150 * time.Millisecond)
	if gpio.load(0x28)&mask == 0 {
		os.Remove(wifiPowerMark)
		return fmt.Errorf("P10.3 did not assert")
	}
	if err := wifiClock(sys, 1); err != nil {
		return errors.Join(err, release())
	}
	if err := os.WriteFile(wifiDevice+"/driver_override", []byte("sdhci-milbeaut"), 0200); err != nil {
		return errors.Join(err, release())
	}
	if err := os.WriteFile(wifiDriver+"bind", []byte(wifiHost), 0200); err != nil {
		return errors.Join(err, release())
	}
	return nil
}
