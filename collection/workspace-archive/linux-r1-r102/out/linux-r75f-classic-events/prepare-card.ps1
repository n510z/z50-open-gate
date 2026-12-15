# SAPP linux-r75f-classic-events: install the Linux boot kit on the SD card (FAT32 or exFAT as the camera formats it, MBR).
# Usage:  powershell -ExecutionPolicy Bypass -File prepare-card.ps1 -CardRoot E:\
# Never formats. Earlier BOOTLOG.BIN / KERNLOG.BIN / report files are moved into a backup folder first.
[CmdletBinding(SupportsShouldProcess)]
param([Parameter(Mandatory=$true)][string]$CardRoot)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath $CardRoot).Path
if ($root -notmatch '^[A-Za-z]:\\?$') { throw 'Specify an SD drive root, for example E:\' }
$letter = $root.Substring(0,1)
if ($letter -eq $env:SystemDrive.Substring(0,1)) { throw 'System drive is not an SD card.' }
$fs = (Get-Volume -DriveLetter $letter).FileSystem
# Boot ROM 0x9a1c: MBR, first partition only, types 1/4/6/7/0xb/0xc/0xe/0x1b/0x1c/0x1e;
# 0xe10c: FAT12/16 -> 0xda08, FAT32 -> 0xdb1e, type 7 -> exFAT parser 0xdf48 (NoFatChain handled at 0xef40).
if ($fs -notin @('FAT32','exFAT','FAT')) { throw "The card is $fs. The camera boot ROM reads FAT12/16/32 and exFAT only. This script never formats." }
$part = Get-Partition -DriveLetter $letter
$disk = Get-Disk -Number $part.DiskNumber
if ($disk.PartitionStyle -ne 'MBR') { throw "The card has a $($disk.PartitionStyle) partition table; the boot ROM reads MBR only. Format the card in the camera." }
$first = Get-Partition -DiskNumber $disk.Number | Sort-Object Offset | Select-Object -First 1
if ($first.PartitionNumber -ne $part.PartitionNumber) { throw 'The boot ROM reads only the first partition, and this volume is not it.' }
if ($part.MbrType -notin @(1,4,6,7,11,12,14,27,28,30)) { throw "MBR partition type $($part.MbrType) is not one the boot ROM accepts." }
Write-Output "Card: $fs, MBR type $($part.MbrType), first partition: readable by the boot ROM."
$manifest = Get-Content -Raw -LiteralPath (Join-Path $PSScriptRoot 'manifest.json') | ConvertFrom-Json
$files = @($manifest.card_root.PSObject.Properties.Name)
foreach ($name in $files) {
    $h = (Get-FileHash -LiteralPath (Join-Path $PSScriptRoot $name) -Algorithm SHA256).Hash
    if ($h -ne $manifest.card_root.$name.sha256) { throw "Bad kit file: $name" }
}
$conflicts = @(Get-ChildItem -LiteralPath $root -File -Force | Where-Object { $_.Name -match '^SAPP.*\.BIN$' -and $_.Name -ine 'SAPP.BIN' })
if ($conflicts.Count) { throw ('Move other SAPP files out of the card root first: ' + ($conflicts.Name -join ', ')) }
if ($PSCmdlet.ShouldProcess($root, 'Install SAPP linux-r75f-classic-events')) {
    $keep = @('SAPP.BIN','LNXSTG.BIN','BOOTLOG.BIN','KERNLOG.BIN','KERNLOG.TXT','Z50REPORT.TXT','ZIMAGE','Z50.DTB','INITRD.GZ','R29-README.txt','CURRENT-LINUX.txt')
    $backup = Join-Path $root ('linux-backup-' + (Get-Date -Format 'yyyyMMdd-HHmmss'))
    foreach ($name in $keep) {
        $p = Join-Path $root $name
        if (Test-Path -LiteralPath $p) {
            if (-not (Test-Path -LiteralPath $backup)) { New-Item -ItemType Directory -Path $backup | Out-Null }
            Move-Item -LiteralPath $p -Destination (Join-Path $backup $name)
        }
    }
    # KERNLOG.BIN first, on a card with free space it is allocated in one run
    foreach ($name in @('KERNLOG.BIN') + ($files | Where-Object { $_ -ne 'KERNLOG.BIN' })) {
        $dest = Join-Path $root $name
        Copy-Item -LiteralPath (Join-Path $PSScriptRoot $name) -Destination $dest -Force
        if ((Get-FileHash -LiteralPath $dest -Algorithm SHA256).Hash -ne $manifest.card_root.$name.sha256) { throw "Card read-back mismatch: $name" }
    }
    $extents = & fsutil file queryextents (Join-Path $root 'KERNLOG.BIN') 2>$null
    if ($LASTEXITCODE -eq 0) {
        $n = @($extents | Where-Object { $_ -match 'LCN' }).Count
        if ($n -gt 1) { Write-Warning "KERNLOG.BIN is in $n pieces: the kernel log will be off (loader logs 0x8d). Use a card with more free space." }
        else { Write-Output 'KERNLOG.BIN is contiguous.' }
    }
    if (Test-Path -LiteralPath $backup) { Write-Output "Previous logs moved to $backup" }
    Write-Output 'Kit installed and verified. Eject the card safely, then: Playback + Menu + OK while switching the camera on.'
}




