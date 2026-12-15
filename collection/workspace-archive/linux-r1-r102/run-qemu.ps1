param([string]$Qemu)
$ErrorActionPreference = 'Stop'
if (-not $Qemu) {
    $found = Get-Command qemu-system-arm -ErrorAction SilentlyContinue
    if ($found) { $Qemu = $found.Source } else { $Qemu = Join-Path $env:TEMP 'z50-go-sdk/qemu/qemu-system-arm.exe' }
}
if (-not (Test-Path -LiteralPath $Qemu)) { throw 'Specify the path to qemu-system-arm.exe with -Qemu' }
Push-Location $PSScriptRoot
try {
    & $Qemu -M 'virt,highmem=off' -cpu cortex-a7 -smp 2 -m 512 -kernel out/zImage -initrd out/qemu.cpio.gz -append 'console=ttyAMA0 rdinit=/init' -device 'virtio-gpu-pci,xres=800,yres=480' -device virtio-keyboard-pci -device virtio-mouse-pci -serial stdio
    exit $LASTEXITCODE
} finally { Pop-Location }

