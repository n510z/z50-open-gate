#!/usr/bin/env bash
# Pack Ricoh OSS (GPL) sources to Z:\proshivka\mv10\sources\ricoh-imaging_oss :
# outer tarballs as-is + extracted Stubby + selected Milbeaut-specific kernel files. Local extraction, robocopy to Z:.
X="/c/Users/admin/AppData/Local/Temp/a1ricoh/x"
W="/c/Users/admin/AppData/Local/Temp/a1ricoh/pack"
DST="Z:\\proshivka\\mv10\\sources\\ricoh-imaging_oss"
LOG="Z:/proshivka/isledovania/2026-11-24-socionext-lcd/a1-github/notes/ricoh-oss-log.txt"
mkdir -p "$W" "$DST" 2>/dev/null
step() { echo "[$(date '+%H:%M:%S')] $*" >> "$LOG"; }
copy() { MSYS_NO_PATHCONV=1 robocopy "$(cygpath -w "$1")" "$2" /E /R:2 /W:2 /MT:16 /NFL /NDL /NP /NJH /NJS >> "$LOG.rc" 2>&1; local rc=$?; [ $rc -ge 8 ] && echo "ROBOCOPY FAIL rc=$rc $2" >> "$LOG"; return 0; }

step "pack: start"
# 1) outer tarballs
cp -f "$X/../GRIV_121.tar.gz" "$X/../GRIII_221.tar.gz" "$W/" 2>/dev/null
mkdir -p "$W/_tarballs" && mv -f "$W/GRIV_121.tar.gz" "$W/GRIII_221.tar.gz" "$W/_tarballs/"
cp -f /c/Users/admin/AppData/Local/Temp/a1ricoh/gr4_linux.list /c/Users/admin/AppData/Local/Temp/a1ricoh/gr3_linux.list "$W/_tarballs/"
step "pack: tarballs copied to staging"

# 2) stubby sources (whole)
mkdir -p "$W/GRIV_121" "$W/GRIII_221"
tar -xzf "$X/GRIV_121/stubby-1.00.1.tar.gz" -C "$W/GRIV_121/"
tar -xzf "$X/GRIII_221/stubby-1.21.2.tar.gz" -C "$W/GRIII_221/"
step "pack: stubby extracted"

# 3) GR IV kernel 5.15.182: selected Milbeaut files
cd "$X/GRIV_121" && tar -xzf linux-5.15.182.tar.gz -C "$W/GRIV_121/" \
  'linux-5.15.182/Makefile' \
  --wildcards 'linux-5.15.182/arch/arm/configs/milbeaut*' \
  'linux-5.15.182/arch/arm/boot/dts/sc2000.dtsi' 'linux-5.15.182/arch/arm/boot/dts/sc2000-ricoh.dtsi' \
  'linux-5.15.182/arch/arm/boot/dts/sc2000-clk.h' 'linux-5.15.182/arch/arm/boot/dts/sc2000-gpios.h' \
  'linux-5.15.182/arch/arm/boot/dts/milbeaut-m10v.dtsi' 'linux-5.15.182/arch/arm/boot/dts/milbeaut-m10v-evb.dts' \
  'linux-5.15.182/arch/arm/mach-milbeaut/*' \
  'linux-5.15.182/fs/ipcufs.c' 'linux-5.15.182/fs/ipcufs.h' 'linux-5.15.182/drivers/block/ipcu.c' \
  'linux-5.15.182/drivers/clk/clk-milbeaut.c' 'linux-5.15.182/drivers/clk/clk-mlb01.c' \
  'linux-5.15.182/drivers/tty/serial/milbeaut_usio.c' 'linux-5.15.182/drivers/tty/serial/usio.c' \
  'linux-5.15.182/drivers/spi/spi-sn-usio.c' 'linux-5.15.182/drivers/spi/spi-sni.c' \
  'linux-5.15.182/drivers/dma/milbeaut-xdmac.c' 'linux-5.15.182/drivers/dma/milbeaut-hdmac.c' \
  'linux-5.15.182/drivers/dma/mb8ac0300-xdmac.c' 'linux-5.15.182/drivers/dma/mb8ac0300-hdmac.c' \
  'linux-5.15.182/drivers/reset/reset-exstop.c' 'linux-5.15.182/drivers/usb/dwc3/dwc3-sn.c' \
  'linux-5.15.182/drivers/usb/socionext_drc/*' 'linux-5.15.182/drivers/i2c/busses/i2c-snisc2000.c' \
  'linux-5.15.182/drivers/mmc/host/sdhci_f_sdh30.c' 'linux-5.15.182/drivers/mmc/host/sdhci_f_sdh30.h' \
  'linux-5.15.182/drivers/mmc/host/sdhci-milbeaut.c' 'linux-5.15.182/drivers/pinctrl/pinctrl-milbeaut.c' \
  'linux-5.15.182/drivers/net/ethernet/socionext/*' 'linux-5.15.182/drivers/snihotplug/*' \
  'linux-5.15.182/Documentation/devicetree/bindings/arm/socionext/milbeaut.yaml' \
  'linux-5.15.182/Documentation/devicetree/bindings/timer/socionext,milbeaut-timer.txt' \
  'linux-5.15.182/Documentation/devicetree/bindings/mmc/sdhci-milbeaut.txt' \
  'linux-5.15.182/Documentation/devicetree/bindings/serial/milbeaut-uart.txt' \
  'linux-5.15.182/Documentation/devicetree/bindings/clock/milbeaut-clock.yaml' \
  'linux-5.15.182/Documentation/devicetree/bindings/dma/milbeaut-m10v-xdmac.txt' \
  'linux-5.15.182/Documentation/devicetree/bindings/dma/milbeaut-m10v-hdmac.txt' \
  --wildcards 'linux-5.15.182/include/*milbeaut*' 'linux-5.15.182/include/uapi/linux/*ipcu*' 'linux-5.15.182/include/uapi/linux/mlb_fb*' \
  'linux-5.15.182/include/soc/mlb/*' 'linux-5.15.182/include/dt-bindings/*/*milbeaut*' 'linux-5.15.182/include/video/*fdb*' 'linux-5.15.182/include/video/disp8m*' 'linux-5.15.182/include/video/f_*' 2>> "$LOG.tarerr"
step "pack: GRIV kernel files extracted ($(find "$W/GRIV_121/linux-5.15.182" -type f 2>/dev/null | wc -l) files)"

# 4) GR III kernel (1.21.2): display + IPCU + configs + dts
R3=$(head -1 /c/Users/admin/AppData/Local/Temp/a1ricoh/gr3_linux.list | cut -d/ -f1)
cd "$X/GRIII_221" && tar -xzf linux-kernel-1.21.2.tar.gz -C "$W/GRIII_221/" \
  "$R3/Makefile" \
  --wildcards "$R3/arch/arm/configs/milbeaut*" "$R3/arch/arm/boot/dts/sc2000*" "$R3/arch/arm/boot/dts/milbeaut-m10v*" \
  "$R3/arch/arm/boot/dts/mb86s27*" "$R3/arch/arm/boot/dts/mlb01*" "$R3/arch/arm/mach-milbeaut/*" \
  "$R3/drivers/video/fbdev/mlb_fb*" "$R3/drivers/video/fbdev/mlb_ipcu_fb.c" "$R3/drivers/video/fbdev/socionext/*" \
  "$R3/drivers/sniipcu/*" "$R3/drivers/mailbox/f_ipcu.c" "$R3/drivers/mailbox/snrtos_ipcu.c" "$R3/drivers/mailbox/ipcu_client.c" \
  "$R3/drivers/block/ipcu.c" "$R3/fs/ipcufs*" "$R3/drivers/clk/clk-milbeaut.c" "$R3/drivers/clk/clk-mlb01.c" "$R3/drivers/clk/clk-m8m.c" \
  "$R3/drivers/tty/serial/milbeaut_usio.c" "$R3/drivers/tty/serial/usio.c" "$R3/drivers/spi/spi-sn-usio.c" "$R3/drivers/spi/spi-sni.c" \
  "$R3/drivers/dma/milbeaut-*" "$R3/drivers/reset/reset-exstop.c" "$R3/drivers/usb/dwc3/dwc3-sn.c" "$R3/drivers/usb/socionext_drc/*" \
  "$R3/drivers/i2c/busses/i2c-snisc2000.c" "$R3/drivers/i2c/busses/i2c-sni2c.c" "$R3/drivers/i2c/busses/i2c-srlot.c" \
  "$R3/drivers/mmc/host/sdhci_f_*" "$R3/drivers/mmc/host/sdhci-milbeaut.c" "$R3/drivers/pinctrl/pinctrl-milbeaut.c" \
  "$R3/drivers/pwm/*mlb*" "$R3/drivers/pwm/*milb*" "$R3/include/*milbeaut*" "$R3/include/uapi/linux/*ipcu*" "$R3/include/uapi/linux/mlb_fb*" \
  "$R3/include/soc/mlb/*" "$R3/include/dt-bindings/*/*milbeaut*" "$R3/include/video/*fdb*" "$R3/include/video/disp8m*" "$R3/include/video/f_*" 2>> "$LOG.tarerr"
step "pack: GRIII kernel files extracted ($(find "$W/GRIII_221/$R3" -type f 2>/dev/null | wc -l) files)"
echo "$R3" > "$W/GRIII_221/KERNEL_DIR.txt"

# 5) copy to Z:
copy "$W/_tarballs" "$DST\\_tarballs"
copy "$W/GRIV_121" "$DST\\GRIV_121"
copy "$W/GRIII_221" "$DST\\GRIII_221"
step "pack: robocopy done"
echo "RICOH OSS PACK DONE" >> "$LOG"
