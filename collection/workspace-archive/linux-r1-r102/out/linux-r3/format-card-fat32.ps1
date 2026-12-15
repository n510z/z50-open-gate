# Turn an SD card (for example the 64 GB exFAT "NIKON Z 50") into a FAT32 card for SAPP, then install linux-r3.
# DESTROYS everything on the card. First copies all its files to Z:\proshivka\card-backup\<label>-<time>.
# Run in an ADMIN PowerShell:
#   powershell -ExecutionPolicy Bypass -File format-card-fat32.ps1 -DriveLetter E
# The script asks you to type the card label to confirm. The FAT32 partition is 31 GiB
# (Windows cannot format bigger FAT32); the rest of a 64 GB card stays unallocated.
param([Parameter(Mandatory=$true)][string]$DriveLetter,
      [string]$BackupRoot = 'Z:\proshivka\card-backup')
$ErrorActionPreference = 'Stop'
$DriveLetter = $DriveLetter.TrimEnd(':', '\').ToUpper()
if ($DriveLetter.Length -ne 1) { throw 'Give one drive letter, for example E' }
if ($DriveLetter -eq $env:SystemDrive.Substring(0,1)) { throw 'That is the system drive.' }
$admin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $admin) { throw 'Run this from an administrator PowerShell (repartitioning needs it).' }
$part = Get-Partition -DriveLetter $DriveLetter
$disk = Get-Disk -Number $part.DiskNumber
if ($disk.IsBoot -or $disk.IsSystem) { throw 'That disk holds Windows. Refusing.' }
if ($disk.BusType -notin @('SD','USB','MMC')) { throw "Disk bus is $($disk.BusType), not an SD/USB card reader. Refusing." }
if ($disk.Size -gt 256GB) { throw 'Disk is bigger than 256 GB, does not look like an SD card. Refusing.' }
$vol = Get-Volume -DriveLetter $DriveLetter
Write-Output ("Card: disk {0} '{1}' {2:N1} GB, volume {3}: '{4}' {5}" -f $disk.Number, $disk.FriendlyName, ($disk.Size/1GB), $DriveLetter, $vol.FileSystemLabel, $vol.FileSystem)
$label = $vol.FileSystemLabel
$typed = Read-Host "ALL data on this card will be erased. Type the card label ('$label') to continue"
if ($typed -cne $label) { throw 'Label not typed exactly. Nothing changed.' }

$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$safe = ($label -replace '[^A-Za-z0-9_-]', '_')
$backup = Join-Path $BackupRoot ("$safe-$stamp")
New-Item -ItemType Directory -Force -Path $backup | Out-Null
Write-Output "Backing up ${DriveLetter}:\ to $backup ..."
robocopy "${DriveLetter}:\" $backup /E /COPY:DAT /R:1 /W:1 /XD 'System Volume Information' /NFL /NDL /NP | Out-Null
if ($LASTEXITCODE -ge 8) { throw "Backup failed (robocopy code $LASTEXITCODE). Card NOT changed. Backup folder: $backup" }
$src = @(Get-ChildItem -LiteralPath "${DriveLetter}:\" -Recurse -File -Force -ErrorAction SilentlyContinue | Where-Object FullName -notmatch 'System Volume Information')
$dst = @(Get-ChildItem -LiteralPath $backup -Recurse -File -Force)
$sb = ($src | Measure-Object Length -Sum).Sum; $db = ($dst | Measure-Object Length -Sum).Sum
if ($src.Count -ne $dst.Count -or $sb -ne $db) { throw "Backup incomplete ($($dst.Count)/$($src.Count) files, $db/$sb bytes). Card NOT changed." }
Write-Output "Backup ok: $($dst.Count) files, $([math]::Round($db/1MB,1)) MB."

Write-Output 'Repartitioning the card: MBR, one 31 GiB FAT32 partition...'
Clear-Disk -Number $disk.Number -RemoveData -RemoveOEM -Confirm:$false
Initialize-Disk -Number $disk.Number -PartitionStyle MBR -ErrorAction SilentlyContinue
if ((Get-Disk -Number $disk.Number).PartitionStyle -ne 'MBR') { Set-Disk -Number $disk.Number -PartitionStyle MBR }
$size = [math]::Min(31GB, (Get-Disk -Number $disk.Number).LargestFreeExtent)
$np = New-Partition -DiskNumber $disk.Number -Size $size -DriveLetter $DriveLetter -MbrType FAT32
try {
    Format-Volume -DriveLetter $DriveLetter -FileSystem FAT32 -NewFileSystemLabel 'Z50SAPP' -Confirm:$false -Force | Out-Null
} catch {
    Write-Output 'Format-Volume refused, trying format.com ...'
    cmd /c "format ${DriveLetter}: /FS:FAT32 /V:Z50SAPP /Q /Y"
    if ($LASTEXITCODE) { throw 'FAT32 format failed. The card is now empty but unformatted; your files are in the backup folder.' }
}
$fs = (Get-Volume -DriveLetter $DriveLetter).FileSystem
if ($fs -ne 'FAT32') { throw "Card came out as $fs, expected FAT32." }
Write-Output "Card ${DriveLetter}: is FAT32 now. Installing SAPP linux-r3..."
& (Join-Path $PSScriptRoot 'prepare-card.ps1') -CardRoot "${DriveLetter}:\"
Write-Output "Your old card files are in $backup (copy photos back later if you want them on the card)."
