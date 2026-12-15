# Minimal COM exchange with the Z50 Linux console: CreateFile + SetCommTimeouts + WriteFile/ReadFile only
# (no SetCommState, no DTR/RTS, no break), because .NET SerialPort.Open hangs on the camera (r46/r47).
# Usage: powershell -File z50-raw-com.ps1 [-Port COM3] [-Command help] [-Seconds 6]
param([string]$Port = 'COM3', [string]$Command = 'help', [int]$Seconds = 6)
Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
public static class Z50Com {
    [StructLayout(LayoutKind.Sequential)]
    public struct COMMTIMEOUTS { public uint ReadIntervalTimeout, ReadTotalTimeoutMultiplier, ReadTotalTimeoutConstant, WriteTotalTimeoutMultiplier, WriteTotalTimeoutConstant; }
    [DllImport("kernel32.dll", SetLastError = true, CharSet = CharSet.Unicode)]
    public static extern IntPtr CreateFile(string name, uint access, uint share, IntPtr sa, uint disp, uint flags, IntPtr tmpl);
    [DllImport("kernel32.dll", SetLastError = true)]
    public static extern bool SetCommTimeouts(IntPtr h, ref COMMTIMEOUTS t);
    [DllImport("kernel32.dll", SetLastError = true)]
    public static extern bool WriteFile(IntPtr h, byte[] b, uint n, out uint done, IntPtr ov);
    [DllImport("kernel32.dll", SetLastError = true)]
    public static extern bool ReadFile(IntPtr h, byte[] b, uint n, out uint done, IntPtr ov);
    [DllImport("kernel32.dll")]
    public static extern bool CloseHandle(IntPtr h);
}
'@
function Note([string]$t) { Write-Output ((Get-Date -Format 'HH:mm:ss.fff') + ' ' + $t) }
$h = [Z50Com]::CreateFile("\\.\$Port", [Convert]::ToUInt32('C0000000', 16), 0, [IntPtr]::Zero, 3, 0, [IntPtr]::Zero)
if ($null -eq $h -or $h -eq [IntPtr](-1)) { Note ("CreateFile failed, error " + [Runtime.InteropServices.Marshal]::GetLastWin32Error()); exit 1 }
Note "opened $Port"
$t = New-Object Z50Com+COMMTIMEOUTS
$t.ReadIntervalTimeout = 50; $t.ReadTotalTimeoutConstant = 300; $t.WriteTotalTimeoutConstant = 3000
[void][Z50Com]::SetCommTimeouts($h, [ref]$t)
function Drain([int]$sec) {
    $buf = New-Object byte[] 4096; $all = New-Object System.Collections.Generic.List[byte]
    $sw = [Diagnostics.Stopwatch]::StartNew()
    while ($sw.Elapsed.TotalSeconds -lt $sec) {
        $n = 0
        if (-not [Z50Com]::ReadFile($h, $buf, 4096, [ref]$n, [IntPtr]::Zero)) { Note ("ReadFile error " + [Runtime.InteropServices.Marshal]::GetLastWin32Error()); break }
        for ($i = 0; $i -lt $n; $i++) { $all.Add($buf[$i]) }
    }
    return [Text.Encoding]::ASCII.GetString($all.ToArray())
}
$a = Drain 2
Note "before command: $($a.Length) chars"; if ($a) { Write-Output $a }
$bytes = [Text.Encoding]::ASCII.GetBytes($Command + "`r`n"); $done = 0
$ok = [Z50Com]::WriteFile($h, $bytes, $bytes.Length, [ref]$done, [IntPtr]::Zero)
Note ("WriteFile ok=$ok written=$done" + $(if (-not $ok) { ' error ' + [Runtime.InteropServices.Marshal]::GetLastWin32Error() } else { '' }))
$b = Drain $Seconds
Note "after command: $($b.Length) chars"; if ($b) { Write-Output $b }
[void][Z50Com]::CloseHandle($h)
Note 'closed'
