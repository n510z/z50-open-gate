# Linux 33B.2 + RETRO3 · nine-file archive

> Archive notes. Unpublished build artifacts are identified by filename.

[Русский](README-RU.md) · [Installation guide](https://github.com/n510z/z50-linux/blob/main/GUIDE.md) · [Build instructions](https://github.com/n510z/z50-linux/blob/main/README.md)

**A clean card requires additional files.** The historical ZIP labelled FULL contains only nine files. Add [the desktop and application layers](../desktop-layers-33B2/README.md). To package all eleven files from the supplied binaries, run this in Windows PowerShell from the collection root.

```powershell
py -3.12 -B z50-linux/build_retro3.py --restore
```

The [archive manifest](SHA256.txt) covers five files from RETRO3 (20261216-005907), ZIMAGE from 33B and three unchanged v32 assets (WIFI4V.BIN, SURF4V.TGZ and APPS4Z.BIN). The new output directory has its own eleven-file manifest. The boot test and PCM sink tests do not establish speaker quality or cold boot reliability on a physical Z50.
