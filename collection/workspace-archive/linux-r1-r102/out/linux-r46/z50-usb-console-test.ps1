# Z50 Linux USB console check (g_serial VID 0525 PID A4A7, /dev/ttyGS0 on the camera, prompt "z50> ").
# Step 1 only reads (the camera sends its greeting by itself = bulk IN), step 2 sends one command (bulk OUT).
# Every step is logged with the PC clock to compare with the camera KERNLOG (r46 queue/done/event lines).
# Usage: powershell -ExecutionPolicy Bypass -File z50-usb-console-test.ps1 [-Command help] [-Log path]
param([string]$Command = 'help', [string]$Log = (Join-Path $PSScriptRoot ('usb-console-' + (Get-Date -Format 'yyyyMMdd-HHmmss') + '.log')))
$ErrorActionPreference = 'Stop'
function Note([string]$t) { $line = (Get-Date -Format 'HH:mm:ss.fff') + ' ' + $t; Write-Output $line; Add-Content -LiteralPath $Log -Value $line -Encoding utf8 }

$dev = Get-PnpDevice -PresentOnly | Where-Object { $_.InstanceId -match 'VID_0525&PID_A4A7' } | Select-Object -First 1
if (-not $dev) { Note 'camera gadget (VID 0525 PID A4A7) not present'; exit 1 }
Note "device: $($dev.FriendlyName) status $($dev.Status) $($dev.InstanceId)"
$port = (Get-PnpDeviceProperty -InstanceId $dev.InstanceId -KeyName DEVPKEY_Device_FriendlyName).Data -replace '.*\((COM\d+)\).*', '$1'
Note "port: $port"

$p = New-Object System.IO.Ports.SerialPort $port, 115200, 'None', 8, 'One'
$p.ReadTimeout = 200
$p.WriteTimeout = 3000
$p.DtrEnable = $true
$p.RtsEnable = $true
function ReadFor([double]$sec) {
    $got = ''
    $t = [Diagnostics.Stopwatch]::StartNew()
    while ($t.Elapsed.TotalSeconds -lt $sec) {
        try { $got += $p.ReadExisting() } catch { Note "read error: $($_.Exception.Message)"; break }
        Start-Sleep -Milliseconds 100
    }
    return $got
}
try {
    $p.Open()
    Note 'step 1: port open (DTR/RTS on), reading 10 s without sending'
    $a = ReadFor 10
    Note "step 1: $($a.Length) chars received"
    if ($a) { Note ("--- camera:`n" + $a + "`n---") }
    Note "step 2: sending '$Command'"
    try { $p.Write($Command + "`n"); Note 'step 2: write accepted' } catch { Note "step 2: write FAILED: $($_.Exception.Message)" }
    $b = ReadFor 8
    Note "step 2: $($b.Length) chars received"
    if ($b) { Note ("--- camera:`n" + $b + "`n---") }
} catch {
    Note "ERROR: $($_.Exception.Message)"
} finally {
    try { if ($p.IsOpen) { $p.Close() }; Note 'port closed' } catch { Note "close error: $($_.Exception.Message)" }
}
Note "log: $Log"
