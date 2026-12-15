# Only lists serial ports (read-only check whether the camera's USB console is attached).
$names = [System.IO.Ports.SerialPort]::GetPortNames()
if (-not $names) { Write-Output "NO_SERIAL_PORTS" }
foreach ($n in $names) {
    $p = New-Object System.IO.Ports.SerialPort $n, 115200, 'None', 8, 'One'
    $p.DtrEnable = $false; $p.RtsEnable = $false
    try { $p.Open(); Write-Output ("PORT {0} OPEN_OK vid={1:x4} pid={2:x4} desc={3}" -f $n, $p.CDHolding, 0, (Get-CimInstance Win32_PnPEntity -Filter "Name like '%($n)%'" | Select-Object -ExpandProperty Name)); $p.Close() }
    catch { Write-Output ("PORT {0} OPEN_FAIL {1}" -f $n, $_.Exception.Message) }
}
