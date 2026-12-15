# Assembles Z:\proshivka\github2 from Z:\proshivka\github (state 2026-12-07)
# plus everything produced in the workspace up to 2026-12-16.
# Safe to re-run: robocopy only adds/updates files in github2, never touches sources.
#
# Never copied: commercial game ROMs (ROMS\, *.sfc, *.smc, *.gen), user Wi-Fi/BT/home
# images (Z50LINUX\, BTSTORE*, HOME95*, wpa_supplicant*), stock Nikon firmware
# containers (Z_50_*.bin, Z_30_*.bin, Z_6_*.bin, firmware\extracted), build caches.
param([string]$W = 'Z:\proshivka', [string]$G2 = 'Z:\proshivka\github2', [int]$MaxBytes = 5000000)

$ErrorActionPreference = 'Continue'
$log = Join-Path $G2 'tools\assemble.log'
New-Item -ItemType Directory -Force (Split-Path $log) | Out-Null
"assemble start $(Get-Date -Format s)" | Out-File $log -Encoding utf8

$XD = @('.build','.git','__pycache__','.ruff_cache','.pytest_cache','.tmp','.local','.toolchain',
        '.toolchain-x264','.zcode','node_modules','backups','Z50LINUX','ROMS','roms','work','logs',
        'extracted','qemu-bundle','pyvenv','.codex','.agents','python-libs','site-packages')
$XF = @('*.pyc','*.img','*.iso','*.sfc','*.smc','*.gen','*.sms','*.gba','*.mov','*.mp4','*.avi',
        '*.raw','*.dng','*.nef','*.7z','*.sqlite','wpa_supplicant*','*.psk','BTSTORE*','HOME95*',
        'Z_50_*.bin','Z_30_*.bin','Z_6_*.bin','z50-eg-stock*','*.pkl','*.npy','*.tar.gz')

function Copy-Tree([string]$src, [string]$dst, [string[]]$moreXD = @(), [string[]]$moreXF = @(),
                   [int]$max = $MaxBytes, [string[]]$only = @('*.*')) {
    if (-not (Test-Path -LiteralPath $src)) { "MISSING $src" | Out-File $log -Append -Encoding utf8; return }
    $a = @($src, $dst) + $only + @('/E','/R:0','/W:0','/NFL','/NDL','/NJH','/NP','/MT:16','/XJ')
    if ($max -gt 0) { $a += "/MAX:$max" }
    $a += '/XD'; $a += ($XD + $moreXD)
    $a += '/XF'; $a += ($XF + $moreXF)
    $out = & robocopy @a
    $rc = $LASTEXITCODE
    "[$rc] $src -> $dst" | Out-File $log -Append -Encoding utf8
    ($out | Select-String -Pattern '^\s*(Dirs|Files|Bytes)\s*:') | ForEach-Object { "      $($_.Line.Trim())" } | Out-File $log -Append -Encoding utf8
}

function Copy-Files([string]$srcDir, [string]$dst, [string[]]$names) {
    New-Item -ItemType Directory -Force $dst | Out-Null
    $a = @($srcDir, $dst) + $names + @('/R:0','/W:0','/NFL','/NDL','/NJH','/NJS','/NP')
    & robocopy @a | Out-Null
    "[$LASTEXITCODE] files $srcDir -> $dst : $($names -join ',')" | Out-File $log -Append -Encoding utf8
}

# ---------- 0. the old collection as it was on 2026-12-07 ----------
Copy-Tree "$W\github" $G2 -max 0

# ---------- 1. project-wide state 2026-12-16 ----------
$ps = "$G2\project-state-2026-12-16"
Copy-Files "$W\open+lut" $ps @('00-INDEX-AND-SUMMARY-RU.md','10-Z50-EXPERIMENTS-MEMORY-RU.md','11-Z50-STAGES-RU.md','14-Z50-ROADMAP-RU.md')
Copy-Files $W "$ps\owner-summaries" @('final.txt','final2.txt')

# ---------- 2. emulator (QEMU Z50) ----------
$em = "$G2\z50-qemu-emulator\workspace-2026-12-16"
Copy-Tree "$W\emulator" $em -moreXD @('output','firmware','firmware-builds','upstream','dist','.build-*','build-s*','frame-scene*')
Copy-Tree "$W\emulator\emulator\qemu" "$G2\z50-qemu-emulator\patches\qemu-overlay-2026-12-15" -max 0
Copy-Tree "$W\emulator\emulator\models" "$G2\z50-qemu-emulator\patches\models-2026-12-15" -max 0

# ---------- 3. open gate + SD add-on firmware line ----------
$og = "$G2\z50-open-gate"
foreach ($t in 's172-tools','s173-tools','s174-tools') { Copy-Tree "$W\open+lut\$t" "$og\tools\$t" }
$sd = "$G2\z50-sd-mods"
Get-ChildItem "$W\open+lut" -Directory -Filter 'sd-menu*' | ForEach-Object {
    # XM Play4 and later are curated separately. Never merge personal card backups or replace offline fixtures.
    if ($_.Name -match '^sd-menu-x(m-play4|[n-z])$') { return }
    Copy-Tree $_.FullName "$sd\builds\$($_.Name)" -moreXF @('*.BIN','*.zip') -moreXD @('card-backup')
}
Copy-Tree "$W\open+lut\audio-hw" "$G2\z50-linux\research-2026-12\audio-hw-stock"
# top-level handoff documents: split by topic
$ogDocs = '01-*','03-*','04-*','05-*','06-*','07-*','08-*','12-*','13-*','15-*','16-*','17-Z50-AUDIT*','18-*','19*','22-*','23-*','26-Z50-S232*','28-*','29-*','30-*','32-*','zve10-*.json'
$sdDocs = '02-*','09-*','17-Z50-SD-MOD*','20-*','21-*','25-*','26-Z50-WY*','31-*'
Copy-Files "$W\open+lut" "$og\docs\dec2026" $ogDocs
Copy-Files "$W\open+lut" "$sd\docs" $sdDocs
Copy-Files "$W\open+lut" "$G2\z50-linux\docs\dec2026" @('24-Z50-AUDIO-HW-RU.md')

# ---------- 4. Linux ----------
$lx = "$G2\z50-linux"
Copy-Tree "$W\linux4-stageB2" "$lx\src-linux4-stageB2" -moreXD @('kit','py','runs','backups','release','sega-builds','output','updates')
Copy-Tree "$W\linux4" "$lx\src-linux4-v32" -moreXD @('kit','py','output','runs')
foreach ($s in 'linux4-stageA','linux4-stageB') {
    Copy-Tree "$W\$s" "$lx\src-$s" -moreXD @('kit','py','output','updates','tested-33A','boot','initrd-src','kernel','userspace')
}
Copy-Tree "$W\linux4-stageB2\runs" "$lx\research-2026-12\stageB2-runs" -max 2000000
Copy-Tree "$W\linux4-stageB2\sega-builds" "$lx\research-2026-12\sega-builds-logs" -moreXF @('Z50-*.zip')
Copy-Tree "$W\linux3" "$lx\research-2026-12\linux3" -max 2000000 -moreXD @('kit','py','output','release','before')
Copy-Tree "$W\linux2" "$lx\research-2026-12\linux2-r103" -max 2000000 -moreXD @('kit','py','output')
Copy-Tree "$W\линукс" "$G2\workspace-archive\linux-r1-r102" -max 1000000 -moreXD @('kit','py','output','release','dist','buildenv')

# ---------- 5. mv10 (USB remote, live tools, fwpatch, docs) ----------
$mv = "$G2\z50-firmware-re\mv10-workspace"
Copy-Tree "$W\mv10\apps" "$mv\apps" -max 2000000 -moreXD @('out','captures','frames','dump','dumps')
foreach ($d in 'docs','evidence','notes','tools') { Copy-Tree "$W\mv10\$d" "$mv\$d" -max 2000000 }
Copy-Files "$W\mv10" $mv @('*.md')

# ---------- 6. older research layers that were only partly in github ----------
$wa = "$G2\workspace-archive"
Copy-Tree "$W\isledovania" "$wa\isledovania" -max 2000000
Copy-Tree "$W\firewere\docs" "$wa\firewere-docs" -max 2000000
Copy-Tree "$W\zf-research" "$wa\zf-research" -max 1000000 -only @('*.md','*.txt','*.py','*.json','*.ps1')
Copy-Tree "$W\z50-work" "$wa\z50-work" -max 1000000 -only @('*.md','*.txt','*.py','*.json')
Copy-Tree "$W\from-c-desktop" "$wa\from-c-desktop" -max 1000000 -only @('*.md','*.txt','*.py','*.json')
Copy-Files $W "$wa\owner-videos" @('IMG_7180.mp4','IMG_7182.mp4')
Copy-Files $W "$wa" @('codexthreads*.txt')

"assemble trees done $(Get-Date -Format s)" | Out-File $log -Append -Encoding utf8
