# Nikon Z 50 · firmware releases

> Archive notes. Unpublished build artifacts are identified by filename.

[Русский](README.ru.md)

**[YA firmware and complete SD kit](https://github.com/n510z/z50-sd-mods/blob/main/YA.md)** · [SHA-256](EG1630YA-candidate/SHA256.txt) · [PC builder](https://github.com/n510z/z50-sd-mods/blob/main/YA.md)

YA · [Build from one repository](https://github.com/n510z/z50-sd-mods/blob/main/YA.md). Experimental build tested in Unicorn. `latest` produces XZ.

**16 December 2026** · [XZ downloads and SHA-256](EG1630XZ/README.md). The folder EG1630XM-latest retains its historical name. Experimental firmware can cause lost recordings or a boot failure. See the release instructions before installation. [SHA256.txt](SHA256.txt) covers the listed artifacts. YA has a [separate SHA-256 manifest](EG1630YA-candidate/SHA256.txt).

## Rebuild XZ with the complete SD kit

Run in PowerShell from the **github2 root**. Keep the full `z50-sd-mods` tree. Use Python 3.12 and your official Nikon Z 50 C2.60 package. Replace the input path if needed and choose a new output directory. No camera, SD card, compiler or third-party Python packages are required.

```powershell
py -3.12 -B z50-sd-mods\tools\z50fw\z50fw.py latest --package ..\z50-work\Z_50_0260.bin -o C:\tmp\Z50-XZ
py -3.12 -B z50-sd-mods\tools\z50fw\check_xz.py C:\tmp\Z50-XZ\XZ-card.zip
```

`latest` is pinned to XZ. It rebuilds the image from patches and assembles the verified kit. `check_xz.py` checks the ZIP against the local reference hashes. Expect `PASS 99 files`, including one EG image and 98 SD files, plus the empty `MODS/LOGS/` directory. The 10 menus expose OG25, OG30, 17 shared looks and OFF. The kit includes ZC3 and CAL VIDEO V5. The BIN alone omits the SD content. These commands write to the PC only. The last physical video sweep used V4. The final kit passed offline tests.

[Build guide](https://github.com/n510z/z50-sd-mods/blob/main/FIRMWARE-BUILD.md) · [XZ](https://github.com/n510z/z50-sd-mods/blob/main/docs/35-Z50-XZ.md)
