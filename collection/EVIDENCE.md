# Evidence review · 16 December 2026

[Русский](EVIDENCE.ru.md) · [Builds and releases](README.md)

December 7 summaries survived alongside later updates. Some limitations stayed in the present tense and English and Russian tables evolved separately. The link checker could not compare figures with logs. This review separates the build, test environment and measurement.

| Claim | Evidence | Limit |
|---|---|---|
| [Linux H.264](https://github.com/n510z/z50-linux/blob/main/docs/dec2026/4K-PLAYBACK.md) | [CAM] Early hardware test at 2.1 fps. After clock setup, wait times imply 42.1 fps. The player presented 117 frames in 5.488 s and 404 in 22.795 s. | 21.3 and 17.7 fps in two 4K runs. LCD refresh was not measured. |
| [Sound and games](https://github.com/n510z/z50-linux/blob/main/research-2026-12/linux3/docs/31-HANDOFF-Z50-LINUX-AUDIO-CPU-RU.md) | [CAM] SNES on v32 with temporary pcm33. 22.8–28.0 logic ticks/s. The LCD received 13.9 fps in a separate window. | [QEMU] [RETRO3 tests](https://github.com/n510z/z50-linux/tree/main/research-2026-12/sega-builds-logs/20261216-005907) used a PCM sink. Camera validation of this kit is pending. |
| [Linux kit](https://github.com/n510z/z50-linux/releases/tag/retro3-33b2) | The old ZIP passed nine hashes but omitted two layers. The new ZIP contains 11 verified files. | A manifest covers only the files it lists. |
| [Open Gate](../docs/dec2026/30-Z50-S238-WV-4096-RU.md) | [CAM] WV over USB, 4096×2304, 663 frames decoded. | [948 frames in DSC_0059](../docs/dec2026/32-Z50-OG30-HISTORY-RU.md) were counted in the index. [XZ](https://github.com/n510z/z50-sd-mods/blob/main/docs/35-Z50-XZ.md) offers OG25 and OG30 only. |
| [LUTs](https://github.com/n510z/z50-sd-mods/blob/main/docs/34-Z50-COLOR.md) | [CAM] JPEG and MOV sequences came from earlier XZ variants. [UNI] Bench tests covered the picker, 17 profiles and OFF. | Internal ISP precision, recorded ZC3 colour accuracy and CAL VIDEO V5 require separate camera tests. |
| [YA Picture Control](https://github.com/n510z/z50-sd-mods/blob/main/experiments/ya-isp/README.md) | [UNI] XZ stayed at WAIT ISP4 after source recovery. YA reached ready four ticks later in photo and video. | The 10.5 s delay is a test input. Physical cold start remains unmeasured. |
| [S239](https://github.com/n510z/z50-qemu-emulator/blob/main/workspace-2026-12-16/reports/s239-evidence/wv-og30-long/verified.json) | [QEMU] 372 decoded frames at 3216×2160. | Virtual card. Does not measure physical sensor throughput. |
| [Ghidra](https://github.com/n510z/z50-firmware-re/blob/main/z50-ghidra/index/README.md) | [STATIC] 51,615 distinct EG addresses. The [server run](https://github.com/n510z/z50-firmware-re/blob/main/z50-ghidra/docs/server-run.md) decompiled 47,007 of 47,052 successfully. | Different datasets. |
| [SAPP example](https://github.com/n510z/z50-sapp/blob/main/README.md) | [UNI] Tested on PC. | No camera run of this example. |

[Original RETRO3 tests](https://github.com/n510z/z50-linux/blob/main/README.md) measured 60.15 ticks/s for SNES NTSC and 59.46 for Sega with zero PCM queue drops. NES and SNES PAL also showed `dropped=0` on the second run on another host.

In the [RETRO3 recheck](https://github.com/n510z/z50-linux/blob/main/research-2026-12/sega-builds-logs/retro3-recheck-20261216/README.md), NES produced PCM even though its startup assertion timed out. The first SNES PAL run reported drops. Extending the test wait confirmed NES MODE=4, but MOV delivered 8,469 samples against a 60,000 minimum. The full test failed. Test status and observed output are recorded separately.

## Reproducing the checks

From github2 run `py -3.12 -B tools/check_evidence.py` and `py -3.12 -B tools/check_links.py EVIDENCE.ru.md EVIDENCE.md`. The first matches selected numbers to logs and files. The second checks relative paths in the main guides. Scanned archives include early hypotheses and failed tests. Use the date of the original report. Manual review focused on summaries, builds and disputed numbers. Individual archival claims have not all been independently verified.
