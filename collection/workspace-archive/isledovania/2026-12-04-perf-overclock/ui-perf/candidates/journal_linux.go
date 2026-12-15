package main

import (
	"bytes"
	"crypto/sha256"
	"fmt"
	"io"
	"log"
	"os"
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
					// A desktop kit can boot from a card with logging turned off.
					// Keep the volume mounted so its verified image remains visible.
					if os.IsNotExist(err) && len(read("/etc/z50-desktop/image.sha256")) == 64 {
						log.Print("stage=sd.desktop-mounted (journal disabled)")
						return
					}
					log.Print("journal: ", err)
					syscall.Unmount(dir, 0)
					return
				}
				log.Print("stage=sd.journal-attached")
				saveKernelLog(dir)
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
	// From here on the boot story is kept in the printk ring (KERNLOG) and in
	// this journal, so the live card console can go quiet: each otherwise
	// printed kernel line costs a synchronous sector write to the log
	// partition, which contends with the desktop image reads at boot.
	// Warnings and worse still print. z50.loud in bootargs restores the
	// bootargs loglevel. Klogctl passes len(buf) as the syslog argument, and
	// SYSLOG_ACTION_CONSOLE_LEVEL takes the level from that argument (the
	// same trick busybox "dmesg -n" uses).
	if !strings.Contains(read("/proc/cmdline"), "z50.loud") {
		if _, err := syscall.Klogctl(8, make([]byte, 4)); err != nil {
			log.Print("console loglevel: ", err)
		}
	}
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
