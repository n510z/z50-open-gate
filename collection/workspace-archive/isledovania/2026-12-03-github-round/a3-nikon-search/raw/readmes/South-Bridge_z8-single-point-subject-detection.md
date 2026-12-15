# Z8 Single-Point AF Subject Detection / Z8 单点 AF 拍摄对象侦测

[English](#english) | [简体中文](#简体中文)

> **Unofficial community project. Not affiliated with Nikon. Flash at your own risk.**
> **非官方项目，与尼康无关；刷机有风险，请自行承担。**

---

## English

### What this is

A patch set and build toolkit that enables **subject detection in Single-point AF** on the Nikon Z8, using the detection engine that already exists in the official firmware, plus a menu entry to enable it per AF area mode.

Tested on **Nikon Z8 firmware C 3.11** (the patch line reports itself as `04.47` internally). QEMU smoke tests and real-camera tests were performed by the author.

### Features

| Feature | Status |
|---|---|
| Subject detection box in **Single-point AF** (photo) | ✅ real camera |
| **AF point box + detection box coexist**, no flicker / no solid red box | ✅ real camera |
| Menu entry **A → "a Active subject detection options"** (photo, after a16; video g6 equivalent groundwork) | ✅ real camera |
| Checkbox toggling **refreshes immediately** (no cursor move needed) | ✅ real camera |
| **Checkbox state persists** across power-off (battery pull) and standby/resume | ✅ real camera |
| HUD **subject-type icon** next to the AF-area-mode icon | ❌ not solved (see `docs/05-known-issues.md`) |

### Two builds

| Build | Core | Runtime | Use |
|---|---|---|---|
| **v36-lite** (recommended) | 1,552 B menu/UI-only | **no** Fenestra menu, no PTP/RTOS/Linux/module/AF observer | daily use: same AF features, minimal attack surface |
| v35 (full) | 278,310 B | includes Fenestra menu + PTP debug/observer | debugging / development |

Both builds have the same AF behaviour: single-point detection box, AF box + detection box
coexistence, instant checkbox redraw, persistent checkbox.

### What is *not* in this repo

- **No Nikon firmware** and no complete patched firmware image. You must own a legal copy of the official Z8 update and generate the patched image locally.
- No Nikon keys or signing material.

### How it works (short version)

1. The Z8 already contains the full detection engine. Single-point AF simply was not wired into the detection request/producer path.
2. This project injects a small producer shim (derived from the Z9 5.30 behaviour) plus a set of mode masks, so single-point AF produces valid detection candidates.
3. A two-word display patch switches the UI state for single-point detection to the existing "combo" state, which draws both the AF point box and the detection list, and fills the AF rectangle from the current descriptor.
4. Checkbox persistence reuses an **unused aligned gap inside an existing factory settings block**: the AF mask words are moved there, so the factory settings save/restore carries them across power cycles — no custom flash driver, no boot changes.
5. Everything is applied **in place**; no code is moved and the boot prefix is never touched.

### Quick start

```bash
# 1) Obtain the official Z8 C3.11 update (Z_8_0311.bin) and decrypt it to eg.bin
#    with the community key tool (nikon-fw-key-tool). MAIN = eg.bin[:81807709].

# 2) Build the patched MAIN (requires Python 3):
#    recommended, no Fenestra runtime:
python3 tools/build_v36lite.py --stock-main /path/to/stock_main.bi --out z8-af0447-fenestra-v36lite.main
# expected SHA256:
#   84c9b6f66dcd33dacfe89fe98ca61249df79e88c8d6b01cbdab727ac73df493f

#    full Fenestra runtime (debug build):
python3 tools/build_v35.py --stock-main /path/to/stock_main.bi --out z8-af0447-fenestra-v35.main
# expected SHA256:
#   52106caeea1eeeb6b63b6d0bdb1ac814f5d2233928d914d78a042fce50bb39a1

# 3) Repack the MAIN into an upgrade package with the community packager
#    (see docs/02-build.md), then flash the resulting .bin normally.
```

### Repository layout

```
data/af0447-spans.json   39 composition spans (menu/observer) for the official MAIN
data/af0447-spans-lite.json  same spans, branch targets into the lite core (v36-lite)
data/core.bin            resident AF observer core (278,310 B, placed at 0x401A0000)
data/core-hooks.json     37 hook words for the core
data/core_lite.bin       menu/UI-only core (1,552 B) for v36-lite
data/core-lite-hooks.json 33 hook words for the lite core
data/arena_v35.bin       relocated arena: producer shim + Z9 5.30 slice + dual-box stub
data/patches.json        26 patches for v35 (identity 04.47.s8)
data/patches-lite.json   26 patches for v36-lite (identity 04.47.l1)
tools/build_v35.py       applies the full build to an official MAIN, verifies SHA-256
tools/build_v36lite.py   applies the lite build, verifies SHA-256
docs/                    mechanism, build, merge-with-NFP, test record, known issues
```

### Compatibility / safety

- Target: **Z8 C 3.11** official firmware. Other versions are *not* supported by these offsets.
- Boot region is never modified; the build script asserts the boot prefix is unchanged.
- Always keep the official update at hand for rollback.
- This is a research project; there is a real risk of bricking or data loss.

### License

GPL-3.0. See `LICENSE`.

### Credits

- Inspired by the community [NikonFirmwarePatch](https://github.com/XinmiaoZhao/NikonFirmwarePatch) project, whose settings-gap persistence technique is used here.
- Firmware composition/tooling derived from the Fenestra Z8 C3.11 research tree.

---

## 简体中文

### 这是什么

本项目提供一组补丁与构建工具，让 **尼康 Z8 的单点 AF 也能使用拍摄对象侦测**（复用官方固件里已有的检测引擎），并新增按 AF 区域模式逐项启用的菜单。

目标固件：**Nikon Z8 C 3.11**（补丁线内部版本号显示为 `04.47`）。作者已做 QEMU 冒烟与真机验证。

### 功能

| 功能 | 状态 |
|---|---|
| 照片**单点 AF** 出现拍摄对象识别框 | ✅ 真机 |
| **AF 对焦小框 + 识别框共存**，不闪失、无实心红框 | ✅ 真机 |
| 菜单 **A 对焦 →「a 活动拍摄对象侦测选项」**（a16 之后；视频 g6 基础设施同源） | ✅ 真机 |
| 勾选/取消**立即刷新**（无需移动光标） | ✅ 真机 |
| 勾选状态**持久化**：关机取电池、待机休眠唤醒后保留 | ✅ 真机 |
| HUD 拍摄对象类型图标（AF 区域图标旁） | ❌ 未解决（见 `docs/05-known-issues.md`） |

### 仓库里**没有**什么

- **不含尼康固件**，也不含完整的改好固件镜像；需要你自备官方 Z8 升级包并在本地生成。
- 不含尼康密钥/签名材料。

### 原理（简版）

1. Z8 本身已带完整检测引擎，单点 AF 只是没接入检测请求/producer 链。
2. 项目注入一个小型 producer shim（行为对齐 Z9 5.30）+ 一组模式掩码，让单点 AF 产生有效检测候选。
3. 显示层两个字的补丁把单点检测态的 UI 状态切到固件已有的"组合"状态，同时按当前 descriptor 填 AF 矩形 ⇒ 双框共存。
4. 持久化复用**原厂设置块内未被使用的对齐空隙**存放 AF mask，靠原厂设置保存/恢复机制跨重启保留——不需要自写 flash 驱动，也不改 boot。
5. 全部为**原位覆盖**，不移动代码，boot 前缀零改动。

### 快速开始

```bash
# 1) 自备官方 Z8 C3.11 升级包 Z_8_0311.bin，用社区 key 工具解密得到 eg.bin
#    MAIN = eg.bin[:81807709]

# 2) 构建补丁后的 MAIN（需要 Python 3）：
#    推荐：不含 Fenestra 运行时的精简版
python3 tools/build_v36lite.py --stock-main /path/to/stock_main.bi --out z8-af0447-fenestra-v36lite.main
# 期望 SHA256：
#   84c9b6f66dcd33dacfe89fe98ca61249df79e88c8d6b01cbdab727ac73df493f

#    完整 Fenestra 运行时（调试版）：
python3 tools/build_v35.py --stock-main /path/to/stock_main.bi --out z8-af0447-fenestra-v35.main
# 期望 SHA256：
#   52106caeea1eeeb6b63b6d0bdb1ac814f5d2233928d914d78a042fce50bb39a1

# 3) 用社区打包工具把 MAIN 封回升级包（见 docs/02-build.md），再按正常流程刷机
```

### 兼容与安全

- 仅针对 **Z8 C 3.11**；其它版本偏移不保证。
- 不改 boot 区；构建脚本会断言 boot 前缀不变。
- 请保留官方升级包用于回退；刷机有变砖/数据丢失风险。

### 许可证

GPL-3.0，见 `LICENSE`。

### 致谢

- 持久化思路来自社区项目 [NikonFirmwarePatch](https://github.com/XinmiaoZhao/NikonFirmwarePatch)。
- 固件组合与工具链来自 Fenestra Z8 C3.11 研究树。
