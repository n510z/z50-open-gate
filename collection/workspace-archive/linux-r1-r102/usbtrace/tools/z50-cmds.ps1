# Runs several Z50 Linux console commands over one COM open (WinAPI, like z50-raw-com.ps1) and logs the output.
# Usage: powershell -File z50-cmds.ps1 -Port COM3 -Log out.log -Wait 3 'cmd one' 'cmd two' ...
param([string]$Port = 'COM3', [string]$Log = '', [double]$Wait = 3, [Parameter(ValueFromRemainingArguments = $true)][string[]]$Commands)
Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
public static class Z50Com2 {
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
$out = New-Object System.Text.StringBuilder
function Note([string]$t) { $l = (Get-Date -Format 'HH:mm:ss.fff') + ' ' + $t; Write-Output $l; [void]$out.AppendLine($l) }
$h = [Z50Com2]::CreateFile("\\.\$Port", [Convert]::ToUInt32('C0000000', 16), 0, [IntPtr]::Zero, 3, 0, [IntPtr]::Zero)
if ($null -eq $h -or $h -eq [IntPtr](-1)) { Note ("CreateFile failed, error " + [Runtime.InteropServices.Marshal]::GetLastWin32Error()); exit 1 }
$t = New-Object Z50Com2+COMMTIMEOUTS
$t.ReadIntervalTimeout = 50; $t.ReadTotalTimeoutConstant = 200; $t.WriteTotalTimeoutConstant = 3000
[void][Z50Com2]::SetCommTimeouts($h, [ref]$t)
# Reads until the prompt "z50> " arrives or $sec pass without it.
function Drain([double]$sec) {
    $buf = New-Object byte[] 8192; $all = New-Object System.Collections.Generic.List[byte]
    $sw = [Diagnostics.Stopwatch]::StartNew()
    while ($sw.Elapsed.TotalSeconds -lt $sec) {
        $n = 0
        if (-not [Z50Com2]::ReadFile($h, $buf, 8192, [ref]$n, [IntPtr]::Zero)) { Note ("ReadFile error " + [Runtime.InteropServices.Marshal]::GetLastWin32Error()); break }
        for ($i = 0; $i -lt $n; $i++) { $all.Add($buf[$i]) }
        if ($n -eq 0 -and $all.Count -ge 5) {
            $tail = [Text.Encoding]::ASCII.GetString($all.GetRange($all.Count - 5, 5).ToArray())
            if ($tail -eq 'z50> ') { break }
        }
    }
    return [Text.Encoding]::ASCII.GetString($all.ToArray())
}
$a = Drain 1.5
if ($a) { [void]$out.AppendLine($a); Write-Output $a }
foreach ($c in $Commands) {
    $bytes = [Text.Encoding]::ASCII.GetBytes($c + "`r`n"); $done = 0
    if (-not [Z50Com2]::WriteFile($h, $bytes, $bytes.Length, [ref]$done, [IntPtr]::Zero)) { Note ("WriteFile failed for '$c', error " + [Runtime.InteropServices.Marshal]::GetLastWin32Error()); break }
    $b = Drain $Wait
    [void]$out.AppendLine($b); Write-Output $b
}
[void][Z50Com2]::CloseHandle($h)
if ($Log) { [IO.File]::WriteAllText($Log, $out.ToString()) }
