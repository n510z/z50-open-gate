# Builds Z:\proshivka\github2\releases from finished workspace artifacts (2026-12-16).
# Nothing is rebuilt from source here: files are copied or re-packed, and every
# composed card is checked against the SHA-256 lists published with its parts.
param([string]$W = 'Z:\proshivka', [string]$R = 'Z:\proshivka\github2\releases')

$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.IO.Compression.FileSystem
$log = Join-Path (Split-Path $R) 'tools\releases.log'
"releases start $(Get-Date -Format s)" | Out-File $log -Encoding utf8
function Say($m) { $m | Out-File $log -Append -Encoding utf8; Write-Host $m }
function Sha($p) { (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToLower() }
function Put($src, $dstDir) { New-Item -ItemType Directory -Force $dstDir | Out-Null; Copy-Item -LiteralPath $src -Destination $dstDir -Force }
function Unzip($zip, $dst) { New-Item -ItemType Directory -Force $dst | Out-Null; [IO.Compression.ZipFile]::ExtractToDirectory($zip, $dst) }
function Read-ShaList($p) {
    $h = @{}
    Get-Content -LiteralPath $p | ForEach-Object {
        if ($_ -match '^\s*([0-9a-fA-F]{64})\s+\*?(.+?)\s*$') { $h[$matches[2].Replace('\','/')] = $matches[1].ToLower() }
        elseif ($_ -match '^\s*(.+?)\s+([0-9a-fA-F]{64})\s*$') { $h[$matches[1].Replace('\','/')] = $matches[2].ToLower() }
    }
    $h
}
function Write-ShaList($root, $out) {
    $full = [IO.Path]::GetFullPath($out)
    $lines = Get-ChildItem -LiteralPath $root -Recurse -File | Where-Object { $_.FullName -ne $full -and $_.Name -ne 'SHA256.txt' } | Sort-Object FullName | ForEach-Object {
        "{0}  {1}" -f (Sha $_.FullName), $_.FullName.Substring($root.Length + 1).Replace('\','/')
    }
    $lines | Out-File -LiteralPath $out -Encoding ascii
}

# ================= Linux =================
$L = "$R\linux"
$v32 = "$W\linux4\output\20261215-162602"
$z33A = "$W\linux4-stageA\tested-33A\Z50-33A-from-v32.zip"
$z33B = "$W\linux4-stageB\updates\20261215-224320\Z50-33B-from-33A.zip"
$z33B2 = "$W\linux4-stageB2\release\Z50-33B2-from-33B.zip"
$sega = "$W\linux4-stageB2\sega-builds"
$zR3 = "$sega\20261216-005907\Z50-RETRO3-from-33B2.zip"

# --- incremental updates, exactly as built ---
$U = "$L\updates"
Put $z33A "$U\01-33A-from-v32"; Put "$W\linux4-stageA\tested-33A\Z50-v32-rollback.zip" "$U\01-33A-from-v32"
Get-ChildItem "$W\linux4-stageA\tested-33A" -File -Exclude *.zip | ForEach-Object { Put $_.FullName "$U\01-33A-from-v32" }
Put "$W\linux4-stageA\START-RU.txt" "$U\01-33A-from-v32"
Get-ChildItem (Split-Path $z33B) -File | ForEach-Object { Put $_.FullName "$U\02-33B-from-33A" }
Put "$W\linux4-stageB\backups\Z50-33A-rollback.zip" "$U\02-33B-from-33A"; Put "$W\linux4-stageB\README-RU.md" "$U\02-33B-from-33A"
Get-ChildItem "$W\linux4-stageB2\release" -File | ForEach-Object { Put $_.FullName "$U\03-33B2-from-33B" }
Put "$W\linux4-stageB2\README-RU.md" "$U\03-33B2-from-33B"
$i = 4
foreach ($b in '20261216-002515','20261216-005135','20261216-005907') {
    $name = @{ '20261216-002515'='SEGA'; '20261216-005135'='SEGA2'; '20261216-005907'='RETRO3' }[$b]
    $d = "{0}\{1:D2}-{2}-from-33B2" -f $U, $i, $name; $i++
    Get-ChildItem "$sega\$b" -File | ForEach-Object { Put $_.FullName $d }
}
Say "updates copied"

# --- base v32 full card (as installed on 2026-12-15) ---
$B = "$L\base-v32-full-20261215-162602"
if (-not (Test-Path $B)) { Copy-Item -LiteralPath $v32 -Destination $B -Recurse -Force }
Say "v32 base copied"

# --- FULL CARD 33B.2 + RETRO3 ---
$F = "$L\Z50-Linux-33B2-RETRO3-FULL"
$card = "$F\card"
if (Test-Path $card) { Remove-Item -LiteralPath $card -Recurse -Force }
New-Item -ItemType Directory -Force "$card\RETRO" | Out-Null
foreach ($n in 'WIFI4V.BIN','SURF4V.TGZ','APPS4Z.BIN') { Copy-Item "$v32\$n" $card }
$tmp = Join-Path $env:TEMP "g2-retro3-$(Get-Random)"
Unzip $z33B "$tmp\33B"; Unzip $zR3 "$tmp\R3"
Copy-Item "$tmp\33B\ZIMAGE" $card
foreach ($n in 'INITRD.GZ','Z50.DTB','LNXSTG.BIN','SAPP.BIN') { Copy-Item "$tmp\R3\$n" $card }
Copy-Item "$tmp\R3\RETRO\PLAYER.TGZ" "$card\RETRO\PLAYER.TGZ"
# check each part against the list published next to its source
$ok = $true
$chk = @(
  @{ list = "$sega\20261216-005907\SHA256.txt"; files = 'INITRD.GZ','Z50.DTB','LNXSTG.BIN','SAPP.BIN','RETRO/PLAYER.TGZ' },
  @{ list = "$W\linux4-stageB\updates\20261215-224320\SHA256.txt"; files = @('ZIMAGE') },
  @{ list = "$v32\SHA256.txt"; files = 'WIFI4V.BIN','SURF4V.TGZ','APPS4Z.BIN' }
)
foreach ($c in $chk) {
    $h = Read-ShaList $c.list
    foreach ($cf in $c.files) {
        $act = Sha (Join-Path $card $cf)
        $exp = $h[$cf]; if (-not $exp) { $exp = $h[(Split-Path $cf -Leaf)] }
        if ($exp -and $exp -eq $act) { Say "PASS $cf $act" } elseif (-not $exp) { Say "NOLIST $cf $act ($($c.list))"; } else { Say "FAIL $cf exp $exp act $act"; $ok = $false }
    }
}
Remove-Item $tmp -Recurse -Force
if (-not $ok) { throw 'composed card does not match published hashes' }
Write-ShaList $card "$F\SHA256.txt"
$zip = "$F\Z50-Linux-33B2-RETRO3-FULL-card.zip"
if (Test-Path $zip) { Remove-Item $zip }
[IO.Compression.ZipFile]::CreateFromDirectory($card, $zip, [IO.Compression.CompressionLevel]::Optimal, $false)
"{0}  {1}" -f (Sha $zip), (Split-Path $zip -Leaf) | Out-File "$F\ZIP-SHA256.txt" -Encoding ascii
Put "$sega\20261216-005907\README-RU.md" "$F\notes-RETRO3"; Put "$W\linux4-stageB2\release\CARD-33B2-RU.md" "$F\notes-33B2"
Say "full card done"

# --- sources and build kit ---
foreach ($b in '20261216-002515','20261216-005135','20261216-005907') { Get-ChildItem "$sega\$b" -Filter '*-sources.zip' | ForEach-Object { Put $_.FullName "$L\sources" } }
if (-not (Test-Path "$L\build-kit-stageB2\kit")) { New-Item -ItemType Directory -Force "$L\build-kit-stageB2" | Out-Null; Copy-Item -LiteralPath "$W\linux4-stageB2\kit" -Destination "$L\build-kit-stageB2\kit" -Recurse -Force }
if (-not (Test-Path "$L\build-kit-stageB2\py")) { Copy-Item -LiteralPath "$W\linux4-stageB2\py" -Destination "$L\build-kit-stageB2\py" -Recurse -Force }
Say "linux kit copied"

# ================= Nikon firmware builds (modified EG) =================
$FW = "$R\firmware"
$xm = "$W\open+lut\sd-menu-xm\out"; $xl = "$W\open+lut\sd-menu-xl\out"
Get-ChildItem $xm -File | ForEach-Object { Put $_.FullName "$FW\EG1630XM-latest" }
Get-ChildItem "$W\open+lut\sd-menu-xm\report" -File -Filter *.json | ForEach-Object { Put $_.FullName "$FW\EG1630XM-latest\report" }
Get-ChildItem "$W\open+lut\sd-menu-xm\report" -File -Filter *.log | ForEach-Object { Put $_.FullName "$FW\EG1630XM-latest\report" }
Get-ChildItem $xl -File | ForEach-Object { Put $_.FullName "$FW\EG1630XL" }
Put "$W\open+lut\sd-menu-xl\README-RU.md" "$FW\EG1630XL"; Put "$W\open+lut\sd-menu-xl\USB-XL-OG30-RU.md" "$FW\EG1630XL"
# XM full card: use the author's XM-card.zip; compose from XL only if it is absent
if (-not (Test-Path "$xm\XM-card.zip")) {
$tmp = Join-Path $env:TEMP "g2-xm-$(Get-Random)"
Unzip "$xl\XL-card.zip" $tmp
Remove-Item "$tmp\EG1630XL.BIN"
foreach ($n in 'EG1630XM.BIN','MOD01.Z50','MOD06.Z50','OG30.LAB','PLAYDBG.NKA') { Copy-Item "$xm\$n" $tmp -Force }
Write-ShaList $tmp "$FW\EG1630XM-latest\XM-card-SHA256.txt"
$zip = "$FW\EG1630XM-latest\XM-card.zip"; if (Test-Path $zip) { Remove-Item $zip }
[IO.Compression.ZipFile]::CreateFromDirectory($tmp, $zip, [IO.Compression.CompressionLevel]::Optimal, $false)
Remove-Item $tmp -Recurse -Force
}
foreach ($b in 'ww','wz','xa','xf','xh-r2','xj') {
    $o = "$W\open+lut\sd-menu-$b\out"; $d = "$FW\EG1630$($b.ToUpper())"
    Get-ChildItem $o -File | ForEach-Object { Put $_.FullName $d }
    Get-ChildItem "$W\open+lut\sd-menu-$b\*" -File -Include README-RU.md,WW-TEST-RU.txt,USB-*.md -EA 0 | ForEach-Object { Put $_.FullName $d }
}
Get-ChildItem "$W\open+lut\sd-menu-xh-r2" -File -Filter *.md | ForEach-Object { Put $_.FullName "$FW\EG1630XH-R2" }
foreach ($n in 'EG1630WO.BIN','EG1630WI.BIN') { Put "$W\mv10\apps\out\usbw\$n" "$FW\base-WO-WI-for-emulator" }
Write-ShaList $FW "$FW\SHA256.txt"
Say "firmware done"

# ================= LUT / SD add-on library =================
$LU = "$R\luts-and-sd-addons"
$tmp = Join-Path $env:TEMP "g2-lut-$(Get-Random)"; Unzip "$xl\XL-card.zip" $tmp
Get-ChildItem $tmp -File | Where-Object { $_.Name -notlike 'EG1630*' } | ForEach-Object { Put $_.FullName "$LU\card-addons-XL" }
Remove-Item $tmp -Recurse -Force
Get-ChildItem "$W\open+lut\sd-menu-ww\looks" -Filter *.cube | ForEach-Object { Put $_.FullName "$LU\cube-sources" }
Get-ChildItem "$W\open+lut\sd-menu-mod\out" -Filter *.cube | ForEach-Object { Put $_.FullName "$LU\cube-sources" }
Get-ChildItem "$W\open+lut\sd-menu-ww\out\hue" -File | ForEach-Object { Put $_.FullName "$LU\h32-hue" }
Get-ChildItem "$W\open+lut\sd-menu-ww\out\direct" -File | ForEach-Object { Put $_.FullName "$LU\d4p-direct" }
foreach ($n in 'pack_cube.py','pack_hue.py','library.py','looks.py','cube3d.h','fit_sectors.py','direct4.py') { Put "$W\open+lut\sd-menu-ww\$n" "$LU\tools" }
Write-ShaList $LU "$LU\SHA256.txt"
Say "luts done"

# ================= Windows emulator (QEMU Z50) =================
$E = "$R\emulator-windows"
$es = "$W\emulator\emulator"
& robocopy $es "$E\emulator" /E /R:0 /W:0 /NFL /NDL /NJH /NJS /NP /MT:16 /XD .build .local .tmp .toolchain-x264 backups __pycache__ /XF *.pyc *.bak-* | Out-Null
New-Item -ItemType Directory -Force "$E\emulator\.build\build" | Out-Null
foreach ($n in 'qemu-system-arm.exe','libgcc_s_seh-1.dll','libglib-2.0-0.dll','libiconv-2.dll','libintl-8.dll','libpcre2-8-0.dll','libwinpthread-1.dll','libz-1.dll','zlib1.dll') {
    Copy-Item "$es\.build\build\$n" "$E\emulator\.build\build" -Force
}
Copy-Item "$W\emulator\run-live-camera.ps1" $E -Force
Copy-Item "$W\emulator\AGENTS.md" "$E\AGENTS-emulator-journal.md" -Force
"{0}  qemu-system-arm.exe" -f (Sha "$E\emulator\.build\build\qemu-system-arm.exe") | Out-File "$E\QEMU-SHA256.txt" -Encoding ascii
New-Item -ItemType Directory -Force "$E\firmware" | Out-Null
Say "emulator done"
"releases end $(Get-Date -Format s)" | Out-File $log -Append -Encoding utf8
