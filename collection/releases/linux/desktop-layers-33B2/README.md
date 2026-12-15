# Linux 33B.2 + RETRO3 desktop layers

> Archive notes. Unpublished build artifacts are identified by filename.

[Русский](README.ru.md) · [SHA-256](SHA256.txt) · [Installation](https://github.com/n510z/z50-linux/blob/main/GUIDE.md)

Add these two files to the nine release files (`../Z50-Linux-33B2-RETRO3-FULL/card/`). To package all 11 files automatically, run this on Windows from the `github2` root.

```powershell
py -3.12 -B z50-linux/build_retro3.py --restore
```

Both files come from `linux4-stageB2/runs/v3d/release`. Sizes and SHA-256 values match `etc/z50-desktop/{image,media}.{bytes,sha256}` in INITRD.GZ and the [SDK manifest](../build-kit-stageB2/kit/sha256.json).

- `DESK3D.SFS` (303,878,144 bytes) is required for the desktop. The [startup routine](https://github.com/n510z/z50-linux/blob/main/src-linux4-stageB2/initrd-src/xdesktop_linux.go#L603) returns `desktop layer absent` if both the file and the older numbered parts are missing.
- `MEDIA3D.SFS` (114,307,072 bytes) supplies applications. The [loader](https://github.com/n510z/z50-linux/blob/main/src-linux4-stageB2/initrd-src/xdesktop_linux.go#L535) permits the desktop to start without this layer.

User profile and Bluetooth images, games and saves are excluded. QEMU uses a separate test HOME95.IMG. A physical Z50 cold boot from a clean card still needs testing.
