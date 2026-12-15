# Stops only the recorder processes started from this experiment folder (emurec.py).
$procs = Get-CimInstance Win32_Process -Filter "Name = 'python.exe'" | Where-Object { $_.CommandLine -like '*emurec.py*' -or $_.CommandLine -like '*gui-latest.ppm*' }
foreach ($p in $procs) { Write-Output ("stop pid {0}: {1}" -f $p.ProcessId, $p.CommandLine); Stop-Process -Id $p.ProcessId -Force }
if (-not $procs) { Write-Output "no recorder processes" }
