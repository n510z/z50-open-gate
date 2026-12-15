package main

import (
	"context"
	"encoding/hex"
	"fmt"
	"io"
	"net/http"
	"os"
	"os/exec"
	"strings"
	"syscall"
	"time"
)

const wifiDir = "/run/z50-wifi"

// iw escapes non-printable SSID bytes (including UTF-8) and literal
// backslashes as \xNN. Decode exactly once so names round-trip at join.
func decodeIWSSID(s string) string {
	var b strings.Builder
	for len(s) > 0 {
		if len(s) >= 4 && strings.HasPrefix(s, `\x`) {
			if v, err := hex.DecodeString(s[2:4]); err == nil {
				b.WriteByte(v[0])
				s = s[4:]
				continue
			}
		}
		b.WriteByte(s[0])
		s = s[1:]
	}
	return b.String()
}

func wifiTool(limit time.Duration, path string, args ...string) (string, error) {
	ctx, cancel := context.WithTimeout(context.Background(), limit)
	defer cancel()
	b, err := exec.CommandContext(ctx, path, args...).CombinedOutput()
	return strings.TrimSpace(string(b)), err
}

type wifiProcess struct {
	cmd  *exec.Cmd
	done chan struct{}
}

var supplicant, dhcp wifiProcess // protected by wifiLock

func (p *wifiProcess) start(path string, args ...string) error {
	cmd := exec.Command(path, args...)
	if err := cmd.Start(); err != nil {
		return err
	}
	done := make(chan struct{})
	p.cmd, p.done = cmd, done
	go func() { cmd.Wait(); close(done) }()
	return nil
}

func (p *wifiProcess) stop() {
	if p.cmd == nil {
		return
	}
	p.cmd.Process.Signal(syscall.SIGTERM)
	select {
	case <-p.done:
	case <-time.After(2 * time.Second):
		p.cmd.Process.Kill()
		<-p.done
	}
	p.cmd = nil
}

func wifiClientStop() {
	hadLeaseClient := dhcp.cmd != nil
	dhcp.stop()
	supplicant.stop()
	if hadLeaseClient {
		wifiTool(2*time.Second, "/bin/busybox", "ip", "addr", "flush", "dev", "wlan0", "scope", "global")
		os.Remove("/etc/resolv.conf")
	}
}

func wifiIPv4() string {
	text, _ := wifiTool(2*time.Second, "/bin/busybox", "ip", "-4", "addr", "show", "dev", "wlan0")
	for _, line := range strings.Split(text, "\n") {
		fields := strings.Fields(line)
		if len(fields) >= 2 && fields[0] == "inet" {
			return fields[1]
		}
	}
	return ""
}

func wifiInternetTest(w io.Writer) error {
	ip := wifiIPv4()
	if ip == "" {
		return fmt.Errorf("wlan0 has no IPv4 address")
	}
	fmt.Fprintln(w, "wlan0 IPv4", ip)
	const host = "www.msftconnecttest.com"
	answer, err := wifiTool(10*time.Second, "/bin/busybox", "nslookup", host)
	if err != nil {
		return fmt.Errorf("DNS lookup: %s (%w)", answer, err)
	}
	fmt.Fprintln(w, answer)
	if err := wifiHTTPCheck("http://" + host + "/connecttest.txt"); err != nil {
		return fmt.Errorf("HTTP request: %w", err)
	}
	fmt.Fprintln(w, "Internet verified: DNS and HTTP response from", host)
	return nil
}

func wifiHTTPCheck(url string) error {
	const want = "Microsoft Connect Test"
	client := http.Client{
		Timeout:       12 * time.Second,
		CheckRedirect: func(*http.Request, []*http.Request) error { return http.ErrUseLastResponse },
	}
	resp, err := client.Get(url)
	if err != nil {
		return err
	}
	defer resp.Body.Close()
	if resp.StatusCode != http.StatusOK {
		return fmt.Errorf("unexpected HTTP status %d", resp.StatusCode)
	}
	body, err := io.ReadAll(io.LimitReader(resp.Body, int64(len(want)+1)))
	if err != nil {
		return err
	}
	if string(body) != want {
		return fmt.Errorf("unexpected connectivity check response")
	}
	return nil
}

func wifiClient(w io.Writer, action string) error {
	if _, err := os.Stat("/usr/sbin/iw"); err != nil {
		return fmt.Errorf("Wi-Fi client tools missing")
	}
	if err := os.MkdirAll(wifiDir, 0700); err != nil {
		return err
	}
	if err := wifiSetHost(true); err != nil {
		return err
	}
	for until := time.Now().Add(8 * time.Second); ; {
		if _, err := os.Stat("/sys/class/net/wlan0"); err == nil {
			break
		}
		if time.Now().After(until) {
			return fmt.Errorf("wlan0 did not appear")
		}
		time.Sleep(100 * time.Millisecond)
	}
	if msg, err := wifiTool(3*time.Second, "/bin/busybox", "ip", "link", "set", "wlan0", "up"); err != nil {
		return fmt.Errorf("wlan0 up: %s (%w)", msg, err)
	}
	if action == "scan" {
		text, err := wifiTool(20*time.Second, "/usr/sbin/iw", "dev", "wlan0", "scan")
		if err != nil {
			return fmt.Errorf("scan: %s (%w)", text, err)
		}
		count := 0
		var freq, signal string
		for _, line := range strings.Split(text, "\n") {
			field := strings.TrimSpace(line)
			switch {
			case strings.HasPrefix(field, "BSS "):
				freq, signal = "", ""
			case strings.HasPrefix(field, "freq: "):
				freq = strings.TrimPrefix(field, "freq: ")
			case strings.HasPrefix(field, "signal: "):
				signal = strings.TrimPrefix(field, "signal: ")
			case strings.HasPrefix(field, "SSID:"):
				name := strings.TrimPrefix(strings.TrimPrefix(field, "SSID:"), " ")
				fmt.Fprintf(w, "%s MHz  %s  %q\n", freq, signal, decodeIWSSID(name))
				count++
			}
		}
		fmt.Fprintf(w, "Scan complete: %d SSID entries\n", count)
		return nil
	}
	cfg := wifiDir + "/network.conf"
	if _, err := os.Stat(cfg); err != nil {
		return fmt.Errorf("Wi-Fi profile missing; run wifi_connect.py on the USB host")
	}
	wifiClientStop()
	if err := supplicant.start("/sbin/wpa_supplicant", "-Dnl80211", "-iwlan0", "-c", cfg); err != nil {
		return err
	}
	connected := false
	defer func() {
		if !connected {
			wifiClientStop()
		}
	}()
	state := ""
	for until := time.Now().Add(25 * time.Second); time.Now().Before(until); {
		report, _ := wifiTool(2*time.Second, "/sbin/wpa_cli", "-p", wifiDir, "-s", wifiDir, "-i", "wlan0", "status")
		for _, line := range strings.Split(report, "\n") {
			if strings.HasPrefix(line, "wpa_state=") {
				state = strings.TrimPrefix(line, "wpa_state=")
			}
		}
		if state == "COMPLETED" {
			break
		}
		select {
		case <-supplicant.done:
			return fmt.Errorf("wpa_supplicant exited")
		case <-time.After(350 * time.Millisecond):
		}
	}
	if state != "COMPLETED" {
		return fmt.Errorf("association timed out (state %q)", state)
	}
	if err := dhcp.start("/bin/busybox", "udhcpc", "-f", "-n", "-i", "wlan0", "-s", "/etc/wifi-dhcp.sh", "-t", "5", "-T", "3"); err != nil {
		return err
	}
	for until := time.Now().Add(22 * time.Second); time.Now().Before(until); {
		if ip := wifiIPv4(); ip != "" {
			fmt.Fprintln(w, "Wi-Fi connected, IPv4", ip)
			connected = true
			return nil
		}
		select {
		case <-dhcp.done:
			return fmt.Errorf("associated, DHCP client exited before receiving an IPv4 lease")
		case <-time.After(300 * time.Millisecond):
		}
	}
	return fmt.Errorf("associated, DHCP lease timed out")
}
