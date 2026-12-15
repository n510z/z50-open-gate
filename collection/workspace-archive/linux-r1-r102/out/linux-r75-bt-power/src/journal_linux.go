package main

import (
	"bytes"
	"crypto/sha256"
	"fmt"
	"io"
	"log"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"sync"
	"syscall"
	"time"
)

type bootJournal struct {
	mu      sync.Mutex
	pending bytes.Buffer
	file    *os.File
}

func (j *bootJournal) Write(p []byte) (int, error) {
	j.mu.Lock()
	defer j.mu.Unlock()
	if j.file != nil {
		n, err := j.file.Write(p)
		if err == nil {
			err = j.file.Sync()
		}
		return n, err
	}
	if j.pending.Len()+len(p) <= 65536 {
		j.pending.Write(p)
	}
	return len(p), nil
}

func (j *bootJournal) attach(dir string) error {
	j.mu.Lock()
	defer j.mu.Unlock()
	// Only use an explicitly prepared card. Keep each boot in its own file.
	if _, err := os.Stat(filepath.Join(dir, "Z50LINUX", "LOG.ENABLE")); err != nil {
		return err
	}
	id := strings.TrimSpace(read("/proc/sys/kernel/random/boot_id"))
	if len(id) != 36 {
		return fmt.Errorf("missing Linux boot ID")
	}
	f, err := os.OpenFile(filepath.Join(dir, "Z50LINUX", "boot-"+id+".log"), os.O_CREATE|os.O_EXCL|os.O_WRONLY, 0644)
	if err != nil {
		return err
	}
	if _, err = f.Write(j.pending.Bytes()); err == nil {
		err = f.Sync()
	}
	if err != nil {
		f.Close()
		return err
	}
	j.pending.Reset()
	j.file = f
	return nil
}

func (j *bootJournal) mountLogCard() {
	var dev, expected string
	for _, arg := range strings.Fields(read("/proc/cmdline")) {
		if strings.HasPrefix(arg, "z50.logsha256=") {
			expected = strings.TrimPrefix(arg, "z50.logsha256=")
		}
		if strings.HasPrefix(arg, "z50.logdev=/dev/") {
			dev = strings.TrimPrefix(arg, "z50.logdev=")
		}
	}
	if dev == "" {
		log.Print("journal: serial only (z50.logdev unset)")
		return
	}
	const dir = "/run/z50-log"
	if err := os.MkdirAll(dir, 0755); err != nil {
		log.Print(err)
		return
	}
	last := ""
	for {
		var err error
		for _, fs := range []string{"exfat", "vfat"} {
			err = syscall.Mount(dev, dir, fs, syscall.MS_NODEV|syscall.MS_NOSUID|syscall.MS_NOEXEC, "")
			if err == nil {
				if expected != "" {
					if err = verifyCard(dir, expected); err != nil {
						log.Printf("stage=sd.read-failed error=%v", err)
						syscall.Unmount(dir, 0)
						return
					}
					log.Print("stage=sd.read-verified")
				}
				if err = j.attach(dir); err != nil {
					log.Print("journal: ", err)
					syscall.Unmount(dir, 0)
					return
				}
				log.Print("stage=sd.journal-attached")
				saveKernelLog(dir)
				if isZ50() {
					// On this board the startup diagnostic releases the ARM926
					// and changes the pin mux. Defer it until the normal devices
					// are up, including successful USB host enumeration.
					fmt.Fprintln(j, "stage=radio.wait-for-input-and-usb")
					for {
						_, inputErr := os.Stat("/run/exmcu.ready")
						if lcdReady.Load() && inputErr == nil && read(cameraUDC+"/state") == "configured" {
							break
						}
						time.Sleep(time.Second)
					}
					stage := "radio-stage-pins"
					staged, stageErr := exec.Command("/proc/self/exe", stage).CombinedOutput()
					fmt.Fprintf(j, "stage=radio.stage error=%v\n%s", stageErr, staged)
					if err := os.WriteFile("/run/radio-stage.log", staged, 0644); err != nil {
						log.Printf("radio staging report: %v", err)
					}
					if stageErr == nil && bytes.Contains(staged, []byte("BT library version verified: 1.9")) {
						if err := os.WriteFile("/run/radio-power-test.ready", []byte("ready"), 0644); err != nil {
							log.Printf("radio power test marker: %v", err)
						}
					}
					result, probeErr := exec.Command("/proc/self/exe", "radio-image-check").CombinedOutput()
					if _, err := fmt.Fprintf(j, "stage=radio.image-check error=%v\n%s", probeErr, result); err != nil {
						log.Printf("radio journal: %v", err)
					}
				}
				return
			}
		}
		if err.Error() != last {
			log.Printf("journal: waiting for %s: %v", dev, err)
			last = err.Error()
		}
		time.Sleep(2 * time.Second)
	}
}

func startJournal() *bootJournal {
	j := new(bootJournal)
	log.SetOutput(io.MultiWriter(os.Stderr, j))
	log.Print("stage=init.enter")
	return j
}

func verifyCard(dir, expected string) error {
	f, err := os.Open(filepath.Join(dir, "Z50LINUX", "initramfs.cpio.gz"))
	if err != nil {
		return err
	}
	defer f.Close()
	hash := sha256.New()
	if _, err = io.Copy(hash, f); err != nil {
		return err
	}
	if fmt.Sprintf("%x", hash.Sum(nil)) != expected {
		return fmt.Errorf("initramfs SHA-256 mismatch")
	}
	return nil
}

// Read existing kernel messages through a separate cursor, without consuming
// the global syslog buffer. Keep the pre-SD history beside the userspace log.
func saveKernelLog(dir string) {
	fd, err := syscall.Open("/dev/kmsg", syscall.O_RDONLY|syscall.O_NONBLOCK, 0)
	if err != nil {
		log.Print("kmsg: ", err)
		return
	}
	defer syscall.Close(fd)
	path := filepath.Join(dir, "Z50LINUX", "kernel-"+read("/proc/sys/kernel/random/boot_id")+".log")
	f, err := os.OpenFile(path, os.O_CREATE|os.O_EXCL|os.O_WRONLY, 0644)
	if err != nil {
		log.Print(err)
		return
	}
	defer f.Close()
	buf := make([]byte, 65536)
	for written := 0; written < 4<<20; {
		n, err := syscall.Read(fd, buf)
		if err == syscall.EAGAIN || n == 0 && err == nil {
			break
		}
		if err != nil {
			log.Print("kmsg: ", err)
			break
		}
		if _, err = f.Write(buf[:n]); err != nil {
			log.Print("kmsg: ", err)
			return
		}
		written += n
	}
	if err := f.Sync(); err != nil {
		log.Print(err)
		return
	}
	log.Print("stage=sd.kernel-log-synced")
}
