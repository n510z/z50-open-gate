# YA · early Picture Control entry

> Archive notes. Unpublished build artifacts are identified by filename.

[Русский](README.ru.md)

**[Ready SD kit](https://github.com/n510z/z50-sd-mods/blob/main/YA.md)** · [compact PC builder](https://github.com/n510z/z50-sd-mods/blob/main/YA.md) · [single-repository instructions](https://github.com/n510z/z50-sd-mods/blob/main/YA.md)

> **The project author tested YA on a physical Nikon Z50.** This firmware is still experimental. An update can fail and leave the camera unable to start. If that happens, read the [Z50 SAPP recovery guide](https://github.com/n510z/z50-sapp/blob/main/docs/rescue-guide.md) before attempting recovery. Recovery is not guaranteed.

The main [XZ release](../EG1630XZ/README.md) is preserved.

[YA-card.zip](https://github.com/n510z/z50-sd-mods/blob/main/YA.md) contains EG1630YA.BIN and the same 98 MODS files as XZ. Updating MODS alone leaves the previous firmware behaviour intact. The XZ 2160 30P label is retained for CAL compatibility checks. Look for YA LOADING ISP and YA ISP READY in the picker. [SHA-256](SHA256.txt)

Open **i → Picture Control** and choose a profile. While waiting, OK cannot commit the pending choice. MENU cancels. Press OK after YA ISP READY appears. An idle timeout of roughly 12 seconds cancels and closes the picker. Reopen to retry. The status appears in the LUT menu. There is no separate power-on badge.

[Code, comparison with XZ and limitations](https://github.com/n510z/z50-sd-mods/blob/main/experiments/ya-isp/README.md). Build into a new directory from github2

```powershell
py -3.12 -B z50-sd-mods\experiments\ya-isp\build_ya.py --package ..\z50-work\Z_50_0260.bin -o C:\tmp\Z50-YA
```
