"""Build an r49 card kit using the unchanged camera-proven r48 kernel/loader.

Usage: python build_lcd_release.py [--ddr2g] NEW_OUTPUT_DIRECTORY
Requires Go 1.24+, dtc and the Python dependencies of sapp/build_sapp_linux.py.
Does not write to the camera or an SD card.
"""
import argparse
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'sapp'))
from build_sapp_linux import write_kit
from make_lcd_sequence import generate
from pack import entry
from extract_wifi import extract as extract_wifi


def meta(data):
    return {'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()}


BT_UART_DTS = '''    bt_uart_clk: clock-bt-uart { compatible = "fixed-clock"; #clock-cells = <0>; clock-frequency = <100000000>; };
    bt-uart@2c090020 { compatible = "socionext,milbeaut-usio-uart"; reg = <0x2c090020 0x10>; interrupts = <0 158 4>, <0 159 4>; interrupt-names = "rx", "tx"; clocks = <&bt_uart_clk>; };
'''

# The board-specific compatible keeps the bridge idle until "wifi probe"
# has brought up the shared radio supply and checked the clock selector.
WIFI_DTS = '''    sdio1_clk: clock-sdio1 { compatible = "fixed-clock"; #clock-cells = <0>; clock-frequency = <50000000>; };
    mmc@2a200000 {
        compatible = "nikon,z50-wifi-sdio";
        reg = <0x2a200000 0x1000>;
        interrupts = <0 201 4>;
        clocks = <&sdio1_clk>, <&sdio1_clk>;
        clock-names = "core", "iface";
        bus-width = <4>;
        max-frequency = <50000000>;
        cap-sd-highspeed;
        fujitsu,cmd-dat-delay-select;
        sdhci-caps-mask = <0x7 0>; /* cap at SD high speed, 50 MHz */
        non-removable;
        no-sd;
        no-mmc;
        #address-cells = <1>;
        #size-cells = <0>;
        wifi@1 { compatible = "brcm,bcm4329-fmac"; reg = <1>; };
    };
'''


def map_ddr_boot_service(image):
    """Add the service section to the ARMv7 decompressor's temporary identity map."""
    import keystone
    if hashlib.sha256(image).hexdigest() != '523a4b141015d85ae6c8494403b70e5142392a15f0b0e9be2f1963f7ac0432f8':
        raise ValueError('unexpected decompressor build')
    start, loop, end = 0x4dc, 0x504, 0x550
    arm = keystone.Ks(keystone.KS_ARCH_ARM, keystone.KS_MODE_ARM)
    # The page table is 16 KiB aligned. Clearing bits 14..17 then yields
    # the original 256 KiB-aligned RAM base in one instruction.
    prefix = """
        sub r3,r4,#0x4000
        bfc r3,#0,#14
        mov r0,r3
        bic r9,r3,#0x3c000
        add r10,r9,#0x10000000
        mov r1,#0x12
        orr r1,r1,#0xc00
        add r2,r3,#0x4000
    """
    # Retain the section-building loop and both mappings for the running PC.
    # r12 is live across this routine. r9 is scratch once the loop ends.
    suffix = """
        orr r1,r6,#4
        orr r1,r1,#0xc00
        orr r9,r1,#0xa0000000
        add r0,r3,#0x2800
        str r9,[r0]
        mov r2,pc,lsr #20
        orr r1,r1,r2,lsl #20
        add r0,r3,r2,lsl #2
        str r1,[r0],#4
        add r1,r1,#0x100000
        str r1,[r0]
        mov pc,lr
    """
    code = bytes(arm.asm(prefix)[0]) + image[loop:0x528] + bytes(arm.asm(suffix)[0])
    assert len(code) == end-start
    return image[:start] + code + image[end:]


def build(output, full_ddr=False, kernel_dir=None, wifi_report=None, wifi_tools=None, desktop_image=None, bluetoothd=None, settings_image=None, media_image=None, youtube_library=None):
    if youtube_library and not media_image:
        raise ValueError('YouTube playback requires the VLC media layer')
    if media_image and (not desktop_image or settings_image):
        raise ValueError('the media layer includes settings and requires a base desktop')
    if settings_image and not desktop_image:
        raise ValueError('the settings layer requires the desktop image')
    if bluetoothd and not desktop_image:
        raise ValueError('Bluetooth desktop requires a desktop image')
    if desktop_image and not wifi_tools:
        raise ValueError('desktop requires the Wi-Fi userspace')
    if wifi_tools and not wifi_report:
        raise ValueError("Wi-Fi userspace requires the SDIO Wi-Fi kit")
    if wifi_report and not kernel_dir:
        raise ValueError("Wi-Fi requires an SDIO-enabled camera kernel")
    if kernel_dir and not full_ddr:
        raise ValueError("the Bluetooth kernel requires the camera DDR profile")
    if output.exists():
        raise ValueError('output must be a new directory')
    go = os.environ.get('Z50_GO', str(ROOT / 'buildenv/z50-go-sdk/go/bin/go.exe'))
    dtc = os.environ.get('Z50_DTC', str(ROOT / 'buildenv/temp-tools/z50-dtc-181/mingw64/bin/dtc.exe'))
    (ROOT / 'lcd_sequence.txt').write_text(generate(), encoding='ascii')
    with tempfile.TemporaryDirectory(prefix='z50-lcd-') as td:
        tmp = Path(td)
        sdk = ROOT / 'buildenv/z50-go-sdk'
        if 'Z50_GO' not in os.environ and not (sdk / 'go/src/net/http/client.go').is_file():
            archive = sdk / 'go.zip'
            if hashlib.sha256(archive.read_bytes()).hexdigest() != 'b751a1136cb9d8a2e7ebb22c538c4f02c09b98138c7c8bfb78a54a4566c013b1':
                raise ValueError('expected the bundled Go 1.24.4 Windows SDK')
            with zipfile.ZipFile(archive) as z:
                z.extractall(tmp)
            go = str(tmp / 'go/bin/go.exe')
        env = dict(os.environ, GOOS='linux', GOARCH='arm', GOARM='7,softfloat', CGO_ENABLED='0')
        subprocess.run([go, 'build', '-trimpath', '-ldflags=-s -w', '-o', str(tmp / 'init'), '.'], cwd=ROOT, env=env, check=True)
        app = (tmp / 'init').read_bytes()
        assert app[:6] == b'\x7fELF\x01\x01' and struct.unpack_from('<H', app, 18)[0] == 40
        archive = b''.join(entry(d, 0o40755, ino=i) for i,d in enumerate(('dev','proc','sys','run','lib','lib/firmware','lib/firmware/brcm'),1))
        archive += entry('dev/console', 0o20600, ino=20, major=5, minor=1)
        archive += entry('init', 0o100755, app, 21)
        # The Broadcom patch of this very module, extracted from the stock image.
        patch = ROOT / 'firmware/brcm/BCM4345C0.hcd'
        subprocess.run([sys.executable, '-I', str(ROOT / 'extract_bt_patch.py'), str(ROOT / 'buildenv/work/eg.bin'), str(patch), '--check'], check=True, stdout=subprocess.DEVNULL)
        archive += entry('lib/firmware/brcm/BCM4345C0.hcd', 0o100644, patch.read_bytes(), 22)
        next_ino = 23
        if wifi_report:
            blobs = extract_wifi((ROOT/'buildenv/work/eg.bin').read_bytes(), wifi_report.read_bytes())
            for name in ('brcmfmac43455-sdio.bin', 'brcmfmac43455-sdio.nikon,z50.txt'):
                archive += entry('lib/firmware/brcm/' + name, 0o100644, blobs[name], next_ino)
                next_ino += 1
        if wifi_tools:
            import tarfile
            files = {}
            with tarfile.open(wifi_tools, 'r:') as tar:
                for item in tar:
                    name = item.name.removeprefix('./')
                    if not item.isfile() or not re.fullmatch(r'(bin|sbin|usr/sbin|usr/lib|lib|lib/firmware)/[\w.+-]+', name) or name in files:
                        raise ValueError(f'unexpected Wi-Fi archive member: {item.name}')
                    data = tar.extractfile(item).read()
                    if not name.startswith('lib/firmware/'):
                        # The Z50 R88 CPU feature list omits VFP. Hard-float
                        # armv7 binaries delivered SIGILL on the camera.
                        if (len(data) < 52 or data[:6] != b'\x7fELF\x01\x01' or
                                struct.unpack_from('<H', data, 18)[0] != 40 or
                                struct.unpack_from('<I', data, 36)[0] & 0x400):
                            raise ValueError(f'expected soft-float ARM ELF: {name}')
                    files[name] = (0o100755, data)
            required = {'bin/busybox','sbin/wpa_supplicant','sbin/wpa_cli','usr/sbin/iw','lib/ld-linux.so.3','lib/firmware/regulatory.db','lib/firmware/regulatory.db.p7s'}
            if not required.issubset(files):
                raise ValueError('incomplete Wi-Fi userspace')
            files['etc/wifi-dhcp.sh'] = (0o100755, (ROOT/'wifi-dhcp.sh').read_bytes().replace(b'\r\n', b'\n'))
            for dirname in ('bin','etc','sbin','usr','usr/lib','usr/sbin'):
                archive += entry(dirname, 0o40755, ino=next_ino)
                next_ino += 1
            for name,(mode,content) in sorted(files.items()):
                archive += entry(name, mode, content, ino=next_ino)
                next_ino += 1
        if desktop_image:
            with desktop_image.open('rb') as image_file:
                if image_file.read(4) != b'hsqs':
                    raise ValueError('desktop image must be SquashFS')
                image_file.seek(0)
                desktop_digest = hashlib.file_digest(image_file, 'sha256').hexdigest()
            archive += entry('etc/z50-desktop', 0o40755, ino=next_ino)
            next_ino += 1
            photo = (ROOT/'desktop/wallpaper.jpg').read_bytes()
            archive += entry('etc/z50-desktop/wallpaper.jpg', 0o100644, photo, next_ino)
            next_ino += 1
            # Independent digests let both A7 cores verify the base while SD I/O
            # continues. The trusted initramfs contains the complete ordered index.
            with desktop_image.open('rb') as base:
                blocks = b''.join(hashlib.sha256(chunk).digest()
                                  for chunk in iter(lambda: base.read(1 << 20), b''))
            archive += entry('etc/z50-desktop/image.blocks', 0o100644, blocks, next_ino)
            next_ino += 1
            if settings_image:
                layer = settings_image.read_bytes()
                if layer[:4] != b'hsqs':
                    raise ValueError('the settings layer must be SquashFS')
                archive += entry('etc/z50-desktop/apps.sfs', 0o100644, layer, next_ino)
                next_ino += 1
            if media_image:
                with media_image.open('rb') as media:
                    if media.read(4) != b'hsqs':
                        raise ValueError('the media layer must be SquashFS')
                    media.seek(0)
                    media_digest = hashlib.file_digest(media, 'sha256').hexdigest()
                with media_image.open('rb') as media:
                    blocks = b''.join(hashlib.sha256(chunk).digest()
                                      for chunk in iter(lambda: media.read(1 << 20), b''))
                archive += entry('etc/z50-desktop/media.blocks', 0o100644, blocks, next_ino)
                next_ino += 1
                for name, value in [('media.sha256', media_digest), ('media.bytes', str(media_image.stat().st_size))]:
                    archive += entry('etc/z50-desktop/'+name, 0o100644, value.encode(), next_ino)
                    next_ino += 1
            if bluetoothd:
                daemon = bluetoothd.read_bytes()
                # Debian bookworm armel bluez 5.66-1+deb12u2, from the signed archive.
                if hashlib.sha256(daemon).hexdigest() != 'd6c4e360f7b095d5eb1dc4737a3a80ea2221b477cda732533dc9e0a5ecd99aa7':
                    raise ValueError('unexpected armel bluetoothd')
                helpers = ['bt-bus.conf', 'bluetooth.py']
                for name, data in [('bluetoothd',daemon)] + [(n,(ROOT/'desktop'/n).read_bytes().replace(b'\r\n',b'\n')) for n in helpers]:
                    archive += entry('etc/z50-desktop/'+name, 0o100644, data, next_ino)
                    next_ino += 1
            if youtube_library:
                archive += entry('etc/z50-desktop/yt.sha256', 0o100644, hashlib.sha256(youtube_library.read_bytes()).hexdigest().encode(), next_ino)
                next_ino += 1
            for name in ('browser.py','youtube.py','lcd_video.py','focus.py','input.py','jwmrc','mount.sh','session.sh','bluetooth-store.sh','launch.sh','image.bytes','image.sha256'):
                if name == 'image.sha256':
                    data = desktop_digest.encode()
                elif name == 'image.bytes':
                    data = str(desktop_image.stat().st_size).encode()
                else:
                    data = (ROOT/'desktop'/name).read_bytes().replace(b'\r\n',b'\n')
                archive += entry('etc/z50-desktop/'+name,0o100644,data,next_ino)
                next_ino += 1
        archive += entry('TRAILER!!!', 0, ino=next_ino)
        initrd = gzip.compress(archive, mtime=0)
        bundle = tmp / 'bundle'
        shutil.copytree(ROOT / 'out/release-sapp2-r48', bundle)
        dts = (bundle / 'board.dts').read_text()
        dts = re.sub(r'linux,initrd-end=<0x[0-9a-f]+>', f'linux,initrd-end=<0x{0xa8100000+len(initrd):x}>', dts)
        dts = dts.replace('z50_stages.rampd=0', 'z50_stages.rampd=0 z50_stages.lcd_mode=0 z50.logdev=/dev/mmcblk0p1')
        early_sd = bool(kernel_dir and re.search(r' [a-zA-Z] sd_handover_ms$', (kernel_dir / 'System.map').read_text(), re.M))
        if early_sd:
            dts = dts.replace('loglevel=7', 'loglevel=3').replace('z50_stages.pgdump=1', 'z50_stages.pgdump=0 z50_stages.sd_handover_ms=3000')
            if 'z50_stages.sd_handover_ms=3000' not in dts:
                raise ValueError('early SD handover was not configured')
        # Hardware is YYUV, not RGB565. Do not expose a falsely labelled fb0.
        dts, n = re.subn(r'framebuffer@dfc00000\s*\{[^}]+\};', '', dts)
        assert n == 1 and 'region@dfc00000' in dts
        if full_ddr:
            dts, count = re.subn(r'memory@a0000000\s*\{\s*device_type\s*=\s*"memory";\s*reg\s*=\s*<0xa0000000 0x40000000>;',
                                 'memory@80000000 { device_type = "memory"; reg = <0x80000000 0x80000000>;', dts)
            assert count == 1
            # Radio HCI UART (unit 2 of the USIO block). The C2.60 UART driver
            # derives a 100 MHz peripheral clock from bit 16 of 0x04281020;
            # UART_2_RX/TX are SPI 158/159 of the shared GIC.
            assert dts.count('    timer {') == 1
            dts = dts.replace('    timer {', BT_UART_DTS + (WIFI_DTS if wifi_report else '') + '    timer {')
            # Keep the fixed early logging mailbox and ARM vector service out of the allocator.
            # C2.60 clears a second runtime area through 0xc16098ff on reset.
            dts = dts.replace('region@dfc00000 {', 'region@a0000000 { reg = <0xa0000000 0x4000>; }; radio@c1000000 { reg = <0xc1000000 0x60a000>; no-map; }; bt-config@c509d000 { reg = <0xc509d000 0x1000>; no-map; }; region@dfc00000 {')
        (bundle / 'board.dts').write_text(dts, encoding='ascii')
        subprocess.run([dtc, '-I', 'dts', '-O', 'dtb', '-o', str(bundle/'board.dtb'), str(bundle/'board.dts')], check=True)
        (bundle / 'initramfs.cpio.gz').write_bytes(initrd)
        manifest = json.loads((bundle / 'manifest.json').read_text())
        if kernel_dir:
            for dest, source in (('zImage', 'arch/arm/boot/zImage'), ('System.map', 'System.map'), ('kernel.config', '.config')):
                shutil.copy2(kernel_dir / source, bundle / dest)
            config = set((bundle / 'kernel.config').read_text().splitlines())
            if wifi_report:
                required = {line for line in (ROOT/'kernel/z50-wifi.config').read_text().splitlines() if line.endswith('=y')}
                missing = (required | {'CONFIG_MMC_SDHCI_MILBEAUT=y'}) - config
                if missing:
                    raise ValueError(f'missing Wi-Fi kernel options: {sorted(missing)}')
            for option in ('NET', 'BT', 'BT_LE', 'BT_BREDR', 'BT_HCIUART', 'BT_HCIUART_H4', 'SERIAL_MILBEAUT_USIO', 'COMMON_CLK', 'USB_G_SERIAL', 'HIGHMEM', 'SMP'):
                if f'CONFIG_{option}=y' not in config:
                    raise ValueError(f'missing built-in {option}')
            original = set((ROOT / 'out/release-sapp2-r48/kernel.config').read_text().splitlines())
            missing = {option for option in original if option.endswith('=y')} - config
            if missing:
                raise ValueError(f'lost camera kernel options: {sorted(missing)}')
            raw_kernel = (kernel_dir / 'arch/arm/boot/Image').read_bytes()
            kernel_hash = meta((bundle / 'zImage').read_bytes())['sha256']
            raw_hash = meta(raw_kernel)['sha256']
            manifest['direct_kernel'] = {'zImage_sha256': kernel_hash, 'Image_sha256': raw_hash}
            symbols = {}
            for line in (bundle / 'System.map').read_text().splitlines():
                address, _, name = line.split()[:3]
                if name in ('_text', '_end'):
                    symbols[name] = int(address, 16)
            footprint = symbols['_end'] - symbols['_text']
            for region in manifest['regions_end_exclusive']:
                if region[0] == 'kernel':
                    region[2] = region[1] + footprint
                elif region[0] == 'zImage':
                    region[2] = region[1] + (bundle / 'zImage').stat().st_size
            manifest['files']['System.map'] = meta((bundle / 'System.map').read_bytes())
        for name in manifest['files']:
            manifest['files'][name] = meta((bundle/name).read_bytes())
        for region in manifest['regions_end_exclusive']:
            if region[0] == 'initramfs': region[2] = region[1] + len(initrd)
            if region[0] == 'dtb': region[2] = region[1] + (bundle/'board.dtb').stat().st_size
        if full_ddr:
            for region in manifest['regions_end_exclusive']:
                if region[0] in ('kernel', 'zImage'):
                    region[1] -= 0x20000000
                    region[2] -= 0x20000000
            manifest['regions_end_exclusive'].append(['boot-service',0xa0000000,0xa0004000])
            manifest['regions_end_exclusive'].append(['bt-config', 0xc509d000, 0xc509e000])
            manifest['regions_end_exclusive'].append(['radio', 0xc1000000, 0xc160a000])
            manifest['ddr'] = 'Load files in the original window, switch DDR from boot SRAM with IRQs masked, verify 32 sample addresses, locate and CRC-check staged regions before kernel entry.'
        regions = sorted(manifest['regions_end_exclusive'], key=lambda r:r[1])
        for left,right in zip(regions,regions[1:]):
            assert left[2] <= right[1], (left,right)
        manifest['hardware_validation'] = 'pending'
        manifest['r49'] = 'Unchanged r48 kernel; r48b 32-bit MMIO; userspace LCD replay+island3+TG; reserved YYUV+A8; legacy lcd_mode=0; no incorrect RGB565 simplefb.'
        if full_ddr:
            manifest['card_kernel_format'] = 'Image'
            manifest['upper_bank_boot'] = 'On verified Image at 0xc0008000, enter it in place with DTB at 0xc8000000, initrd at 0xc8100000, and RAM limited to the upper 1 GiB.'
            manifest['r49'] = manifest['r49'].replace('Unchanged r48 kernel', 'Host-inflated r48 kernel, direct ARM entry')
        if kernel_dir:
            manifest.pop('r49', None)
            manifest['r84'] = ('R48 camera patches; Linux Bluetooth core with the H4 line discipline and the Milbeaut USIO driver; userspace drives the BCM43455 over UART_2 from the A7 with ARM926 held: MCU power, Broadcom patchram from the stock image, hci0. '
                               'R79: the stock handshake with the power controller (listener request before prepare, replies to its status frames), prepare-off after power-off, GPIO data writes carry the pin mask, TCFLSH ioctl value, P8.13 released while on, bt pins / bt mcu / mcu console reports. '
                               'R80: bt open works (TCFLSH result), bt frame FAMILY ROUTE HEX sends any transport frame, console frames of any family are logged for a moment. R81: console baud rates in bits per second, configured as raw 8N1 on the radio UART. R82: confirmed 115200 baud with RTS/CTS for all patch records and post-launch requests; corrected Linux H4 attach and handling of interrupted reads. R83: select a discovered Classic gamepad, pair through Linux management and route HID input to the cursor. R84: cached native YYUV menu, partial cursor updates and elapsed-time pointer movement.')
        if wifi_report:
            manifest['r85'] = 'BCM43455 SDIO bring-up. Probe explicitly from USB after the R84 radio power sequence.'
            manifest['r86'] = 'Enable the SDIO1 CMD/DAT delay measured in stock WT03. Wi-Fi enumeration pending hardware test.'
            manifest['r87'] = 'Fixed 1.8 V SDIO1 signaling from initial power-up. CMD5 returned three functions on hardware; kernel enumeration pending.'
        if wifi_tools:
            manifest['armel_wifi_tools_sha256'] = hashlib.sha256(wifi_tools.read_bytes()).hexdigest()
            manifest['r90'] = 'Enable ARM kuser helpers for the soft-float Wi-Fi clients.'
            manifest['r91'] = 'Use the private runtime directory for wpa_cli sockets and add wifi test for DNS and HTTP.'
            manifest['r92'] = 'Use the Go HTTP client for the connectivity check on Cortex-A7.'
        (bundle/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
        kit_name = 'linux-r75f-classic-events' if full_ddr else 'linux-r49'
        if kernel_dir:
            kit_name = 'linux-r87-wifi-1v8' if wifi_report else 'linux-r84-cursor'
        if wifi_tools:
            kit_name = 'linux-r92-wifi-http'
        if desktop_image:
            for key in ('SQUASHFS','BLK_DEV_LOOP','OVERLAY_FS','USER_NS','PID_NS','SECCOMP_FILTER'):
                if 'CONFIG_'+key+'=y' not in config:
                    raise ValueError('desktop requires CONFIG_'+key)
            kit_name = 'linux-r93-desktop-webkit'
            if bluetoothd:
                for key in ('HID_GENERIC','UHID','BT_HIDP','INPUT_EVDEV'):
                    if 'CONFIG_'+key+'=y' not in config:
                        raise ValueError('Bluetooth desktop requires CONFIG_'+key)
                kit_name = 'linux-r95-touch-desktop'
            if media_image:
                kit_name = 'linux-r102-early-desktop' if early_sd else 'linux-r102-desktop'
        write_kit(bundle, output, powerup='stocknopd', kit=kit_name, full_ddr=full_ddr,
                  raw_digest=raw_hash if kernel_dir else None)
        if desktop_image:
            shutil.copyfile(desktop_image, output/'DESK93.SFS')
            kit_manifest = output/'manifest.json'
            kit = json.loads(kit_manifest.read_text())
            kit['card_root']['DESK93.SFS'] = {'bytes': desktop_image.stat().st_size, 'sha256': desktop_digest}
            if youtube_library:
                shutil.copyfile(youtube_library, output/'YT101.ZIP')
                kit['card_root']['YT101.ZIP'] = meta(youtube_library.read_bytes())
            if media_image:
                with media_image.open('rb') as media:
                    index = 0
                    while part := media.read(16 << 20):
                        name = f'M{media_digest[:7].upper()}.{index:03d}'
                        (output/name).write_bytes(part)
                        kit['card_root'][name] = meta(part)
                        index += 1
            kit_manifest.write_text(json.dumps(kit,indent=2)+'\n')
            shutil.copytree(ROOT/'desktop',output/'src-desktop',ignore=shutil.ignore_patterns('__pycache__'))
        installer = (ROOT/'out/linux-r48/prepare-card.ps1').read_text(encoding='utf-8-sig')
        (output/'prepare-card.ps1').write_text(installer.replace('linux-r48',kit_name),encoding='utf-8-sig')
        shutil.copytree(bundle, output/'release')
        src = output/'src'
        src.mkdir()
        for pattern in ('*.go','*.bin','go.mod','lcd_sequence.txt','make_lcd_sequence.py','build_lcd_release.py'):
            for p in ROOT.glob(pattern): shutil.copy2(p,src/p.name)
        if wifi_report:
            shutil.copy2(ROOT/'extract_wifi.py', src)
            for name in ('z50-wifi-sdhci.patch', 'z50-wifi.config'):
                shutil.copy2(ROOT/'kernel'/name, output/'release'/name)
        if early_sd:
            shutil.copy2(ROOT/'kernel/z50-sd-handover-time.patch', output/'release')
        if wifi_tools:
            for name in ('wifi-dhcp.sh','build_wifi_armel.py','wifi_connect.py','bt_console.py',
                         'smoke_wifi.py','pack.py'):
                shutil.copy2(ROOT/name, src/name)
        print('Built',output)
        print('INITRD.GZ',meta(initrd))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ddr2g', action='store_true', help='build an experimental 2 GiB DDR profile')
    parser.add_argument('--kernel-dir', type=Path, help='compiled R76 kernel output')
    parser.add_argument('--wifi-report', type=Path, help='verified WLANID.BIN capture for the Wi-Fi kit')
    parser.add_argument('--wifi-tools', type=Path, help='soft-float runtime tar produced by build_wifi_armel.py')
    parser.add_argument('--desktop-image', type=Path)
    parser.add_argument('--settings-image', type=Path)
    parser.add_argument('--media-image', type=Path)
    parser.add_argument('--youtube-library', type=Path, help='CPython 3.11 archive produced by desktop/pack_youtube.py')
    parser.add_argument('--bluetoothd', type=Path, help='Debian bookworm armel bluetoothd for desktop HID')
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    build(args.output.resolve(), args.ddr2g, args.kernel_dir, args.wifi_report, args.wifi_tools,args.desktop_image,args.bluetoothd,args.settings_image,args.media_image,args.youtube_library)
