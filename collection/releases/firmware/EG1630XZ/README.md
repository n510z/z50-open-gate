# Nikon Z 50 C2.60 · XZ + ZC3 · 16 December 2026

> Archive notes. Unpublished build artifacts are identified by filename.

[Русский](README.ru.md)

[CAM] JPEG and movie tests on XZ used earlier SD revisions. [UNI] The final 17 looks, OFF and the V5 video test passed offline. Experimental. A firmware change can cause a crash, a lost take or a boot failure. Keep a backup and use only your established Z 50 update method.

- Full card (`XZ-card.zip`) includes one EG, MODS and an empty LOGS folder. Extract at the root of a clean, camera-formatted card. Keep exactly one EG1630*.BIN. Do not combine versions.
- XY → XZ (`XZ-update.zip`) assumes the complete previous XY kit. Back up the card, remove the previous EG from the card and merge the archive. The standalone BIN (`EG1630XZ.BIN`) is already in both archives.
- Already running XZ? Use MODS only (`../../luts-and-sd-addons/XZ-20261216/XZ-MODS.zip`). No firmware change. Back up custom menus first. No CFG is supplied. A saved selection survives.
- [Instructions](https://github.com/n510z/z50-sd-mods/blob/main/docs/35-Z50-XZ.md) · [Measurements](https://github.com/n510z/z50-sd-mods/blob/main/docs/34-Z50-COLOR.md) · Manifest (`XZ-card.zip.sha256.json`)

From the github2 root with Python 3.12 and the official C2.60 package at the indicated path. Use a separate output folder.

```powershell
py -3.12 -B z50-sd-mods\tools\z50fw\z50fw.py latest --package ..\z50-work\Z_50_0260.bin -o C:\tmp\Z50-XZ
py -3.12 -B z50-sd-mods\tools\z50fw\check_xz.py C:\tmp\Z50-XZ\XZ-card.zip
```

SHA-256

- EG1630XZ.BIN  `c1679c641ab17ac2ed6e6fb28cd711f0f1c288fbbe24a642b6a643a0314b7a55`
- XZ-card.zip  `66c4caeb9792afaf2036ca6b4d2512279c6cd9ca3e79bc01f61ae7e1092f306d`
- XZ-update.zip  `8c7ceb54e4a3f09caa20b5b07051be2109086ade1a2656002722ccb58ac6a367`
