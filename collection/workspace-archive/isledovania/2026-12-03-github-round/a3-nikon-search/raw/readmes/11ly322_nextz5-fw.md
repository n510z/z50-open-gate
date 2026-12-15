# NextZ5 — Nikon Z 5 / EXPEED 6 固件容器工具链

> 解密 · 解析 · 重打包 · 校验 ｜ decrypt · parse · repack · verify

NextZ5 是一套面向 **Nikon Z 5（EXPEED 6 平台）** 固件容器（`Z_5_0150.bin`）的开源研究工具：
把官方升级包拆成模块、验证每一层校验、按需重打包成相机能接受的裸模块，并在此之上提供
**Z5 Extensions 全功能集成包**（v1.2 起）。

- **不做**：破解版权、绕过硬件保险、提供官方固件下载镜像。
- **需要**：你自己从尼康官网下载的官方固件；以及一台你拥有的相机。

> 目的：互操作性研究与固件格式记录。修改固件有风险，请只在自有设备上使用。

---

## 1. 功能总览

### 1.1 工具链（本仓库主体）

| 能力 | 入口 | 说明 |
| --- | --- | --- |
| 容器解密 | `tools/decrypt.py` | 官方 `.bin` → 头部 + 明文 body（`.dec`） |
| 只读校验 | `tools/verify.py` | 目录、模块 CRC、包 CRC、尾部 14 字节零 |
| 模块构建 | `tools/mkmodule.py` | `.bi` 载荷 → 可刷写 `EG1650??.BIN`（改版本、打补丁、补 CRC） |
| 容器库 | `tools/z5fw.py` | CRC16、XOR 掩码、解析、校验、加解密、重打包 |
| 共用 CLI | `tools/z5fw_cli.py` | `decrypt` / `verify` 两个子命令的实现 |
| 掩码数据 | `masks/z5_xor_tables.json` | 从固件恢复的 T1/T2/T3（各 256 B），跨机型通用 |

### 1.2 扩展功能（v1.2 集成包）

v1.2 起，Release 提供**完整可安装包**：固件 1.96 + 卡上模块 `Z5APP.BIN`，合计 20 项功能：

自定义快门声音 · 中英文菜单 · 直方图与水平仪同框 · 取景网格 3×3/2×2 ·
照片高光显示（斑马纹） · 待机唤醒修复 · 竖拍显示与触控（测试） · 焦距显示 ·
电量百分比 · 扩展功能菜单 · 自定义 DISP（DISP0–3） · B 门定时 · 照片画幅 4:3/5:4/2.33:1 ·
胶片颗粒 FUJI400/HP5（含 NEF XMP） · 电脑读取照片加速 · 测试记录 · 双卡/慢卡开机加载 ·
USB 直连 PTP（实验） · 连拍提速（测试，仅 AF-S）

逐项说明、菜单路径、已知问题与署名见 **docs/extensions.md (`docs/extensions.md`)**。

> 架构要点：固件只保留很小的钩子；功能代码在卡上的 `Z5APP.BIN`。
> 删掉 `Z5APP.BIN` 相机即回到原厂行为（钩子仍在但不生效）。

---

## 2. 快速开始

### 2.1 环境

| 项目 | 要求 |
| --- | --- |
| Python | 3.10+（只用标准库） |
| 输入 | 官方 `Z_5_0150.bin`（36,011,790 B，SHA-256 `efc0ce70…7ee776`） |
| 系统 | Windows / Linux / macOS 均可；本仓库在 Windows 上开发验证 |

### 2.2 四条命令

```bash
# 1) 解密：官方容器 → 头部 + 明文 body
python tools/decrypt.py Z_5_0150.bin -o Z_5_0150.dec

# 2) 校验：目录、模块 CRC、包 CRC
python tools/verify.py Z_5_0150.bin

# 3) 构建只改版本号的模块（文件名里的 ?? 决定相机显示的版本）
python tools/mkmodule.py --payload eg1650_015001.bi --ver 1.51.0 -o EG165051.BIN

# 4) 打补丁（示例：verify 恒返回 0）
python tools/mkmodule.py --payload eg1650_015001.bi --ver 1.52.0 \
    --patch 1B6E10:00207047 -o EG165052.BIN
```

- `payload` 是模块**去掉末尾 2 字节 CRC** 的内容。
- `--patch` 的偏移是**模块内偏移**，不是文件偏移，也不是运行地址。
- 输出文件名必须遵循 `EG1650??.BIN`（`??` = 目标次版本两位），否则相机不会触发更新。

### 2.3 安装扩展（v1.2）

1. 卡根目录只放 `EG165096.BIN` → 设定菜单 → 固件版本 → 更新到 1.96；完成后关机取电池片刻。
2. 解压 `Z5Extensions-card.zip`，把 `card/` 内容复制到卡根目录：
   `Z5APP.BIN`、`SHUTTER\MENU.DAT`、`SHUTTER\1..5.WAV`、`Z5LOG\DIAG01..20.BIN`。
3. 开机后设定菜单最后一行出现“扩展功能”即生效。

完整步骤与故障排查见 Release 中的 `INSTALL-zh.md`。

---

## 3. 仓库结构

| 路径 | 内容 |
| --- | --- |
| tools/z5fw.py (`tools/z5fw.py`) | 容器库：CRC16、掩码、解析、校验、解密、重打包 |
| tools/z5fw_cli.py (`tools/z5fw_cli.py`) | `decrypt` / `verify` 两个命令的共用实现 |
| tools/decrypt.py (`tools/decrypt.py`) | 容器 → 解密镜像（`.dec`） |
| tools/verify.py (`tools/verify.py`) | 只读校验：目录、模块 CRC、尾部 CRC |
| tools/mkmodule.py (`tools/mkmodule.py`) | payload → 可刷写模块（改版本、打补丁、追加 CRC） |
| masks/z5_xor_tables.json (`masks/z5_xor_tables.json`) | 从固件恢复的 XOR 掩码表（T1/T2/T3，各 256 B） |
| docs/format.md (`docs/format.md`) | 容器与模块格式、CRC 约定、字段表 |
| docs/digest.md (`docs/digest.md`) | 头部摘要链、EXPEED 6 KDF、加载基址 |
| docs/patches.md (`docs/patches.md`) | 常用补丁位：verify、900 s、24 h、码率表、空洞 |
| docs/flashing.md (`docs/flashing.md`) | 裸模块刷写流程、失败判读与恢复 |
| docs/extensions.md (`docs/extensions.md`) | Z5 Extensions 全功能集成、安装与署名 |
| LICENSE (`LICENSE`) / NOTICE.md (`NOTICE.md`) | MIT 许可证 / 版权、商标与第三方声明 |

---

## 4. 已验证的事实（真机）

- 容器格式完全解析：20 字节头部摘要 + 12 字节未知 + 32 字节明文空格 + 目录 + 模块 + 尾部 CRC。
- 容器与模块使用同一套 XOR 掩码（周期 16 MiB），对 Z 5 / Z 6 / Z 7II / Z 50 / Z 6II / Z 8 通用。
- 模块可单独重打包：`payload + be16(crc16(payload))`，不需要外层容器摘要。
- 相机原生接受 SD 卡上的裸模块 `EG1650??.BIN`，校验模块 CRC 后写入并重启运行。
- **版本比较取文件名**：`EG1650??.BIN` 的 `??` 是次版本两位；模块内 `Ver.` 只用于显示。
- 用裸模块通道写入改过代码的模块（`verify` 补丁）后，版本页显示新版本且新代码在运行
  ⇒ 机身侧的容器摘要校验被绕过。
- 1.50 → 1.51 → 1.52 的真机阶梯已验证；1.53 起的功能补丁（码率 135 Mbps 等）亦在机上确认。

---

## 5. 原理速览

```
文件  [0x00:0x14]  SHA1(body[0x20:] || K8)      头部摘要
      [0x14:0x20]  12 字节未知
      [0x20:...]   body（从 body 局部 0x20 起 XOR 加密）
body  [0x00:0x20]  32 个 ASCII 空格（明文哨兵）
      [0x20]       u32 模块数
      [0x24]       u32 目录长度 = 48 + 32×N
      [0x30...]    N × {名字[16], offset u32, length u32, 8 个 0}
      ...          模块首尾相接，每个模块尾 2 字节 CRC16
      end-16       2 字节包 CRC + 14 个 0
```

- **CRC16**：poly `0x1021`、init 0、不反射、无 xorout；`crc16(data || crc) == 0`。
- **XOR 掩码**：`plain[i] = cipher[i] ^ T1[i&0xFF] ^ T2[(i>>8)&0xFF] ^ T3[(i>>16)&0xFF]`。
- **摘要链**：`verify → digest_entry → KDF` 生成 K8，再算 `SHA1(body[0x20:] || K8)` 比较。
- **K8**：`ROM[0x10000088..0x90] XOR keystream`；keystream 由 KDF 用两张 256 B 表生成，
  8 字节种子在平台 ROM 里，固件镜像内没有。
- **结论**：改过的容器无法重算合法头部 ⇒ 可行路径是**裸模块**（不走容器摘要）。
- **加载基址**：`0x10020000`（不是 `0x10000000`）。
- **代码空洞**：模块最后 4096 B 全零，可放 stub，文件长度不变。

细节与证据：docs/format.md (`docs/format.md`)、docs/digest.md (`docs/digest.md`)。

---

## 6. 版本与兼容性

| 项目 | 值 |
| --- | --- |
| 目标机型 | Nikon Z 5 |
| 固件基础 | C 1.50（`Z_5_0150.bin`） |
| 集成固件版本 | 1.96（完整包）/ 1.97（对照件） |
| 项目版本 | v1.2.0（Release 标签） |
| 卡上模块 | `Z5APP.BIN`（上游 B46，109,504 B） |
| 已验证机型 | Z 5（真机）；掩码表对 E6 其它机型做过解密验证 |

> **固件版本 ≠ 项目版本**：v1.0.0 与 v1.2.0 发布的是同一固件 1.96；v1.2 补齐卡上模块与
> 安装包，功能这时才真正可用。

---

## 7. 常见问题（FAQ）

**Q1：为什么改过的容器不能直接刷？**
头部摘要是 `SHA1(body || K8)`，K8 依赖 ROM 里的 8 字节种子；种子不在固件里，静态拿不到，
所以改过的 body 无法重签。裸模块通道不校验这个摘要，因此成为可行路径。

**Q2：相机提示“1.50 → 1.50”或不更新？**
版本来自文件名的 `??`。要让相机认为有更新，文件名必须编码更高的次版本，且与模块内
`Ver.` 保持一致（如 `EG165051.BIN` + `Ver.01.51.00`）。

**Q3：刷完版本页显示没变？**
版本页只显示主/次两位，补丁位（第三段）不显示也不参与比较。以设定菜单的“固件版本”与
更新界面的“当前 → 目标”两条一起判断。

**Q4：`verify.py` 很慢？**
`crypt()` 是纯 Python 逐字节 XOR，36 MB 约需 50–60 秒。只做校验时这是正常耗时；
不在本仓库的优化范围内。

**Q5：扩展功能不出现？**
确认卡根目录有 `Z5APP.BIN`、固件是 1.96、`SHUTTER/MENU.DAT` 与 `Z5LOG` 已放好。
删掉 `Z5APP.BIN` 会回到原厂行为。

**Q6：能装 APK / EXE 吗？**
不能。Z 5 是裸机 RTOS，没有 Android/Windows 运行时；可安装的“第三方软件”形态就是
自制固件模块 + 卡上模块。

---

## 8. 发布

| Release | 内容 |
| --- | --- |
| v1.0.0 | 工具链 + 固件样本（官方 1.50/1.40、1.51/1.52、1.88、1.96/1.97） |
| v1.2.0 | **完整集成包**：1.96/1.97、`Z5Extensions-card.zip`、`INSTALL-zh.md`、上游声明、校验值 |
| v1.3.0 | **录制修复 + 卡模块 fix25**：固件 1.99（恢复录制、29:59 未解除）；d8/Overlays Golden+Diagonal，3px 全白线仅自定义 DISP 页；删除不可用的码率菜单 |
| v1.4.0 | **卡模块 fix33**（固件不变，仍 1.99）：FILM 页改 7 行（关闭/FUJI400/HP5/强度/NEF写入/Grain/Color）；质感 Standard/Fine 同时写进 NEF 的 `crd:` 颗粒（32/40 与 26/34）；修复 Overlays/照片画幅/FILM 文字槽重号导致的偶发乱码 |
| v1.5.0 | **卡模块 fix35 + 侧载胶片配方**（固件不变，仍 1.99）：`FILM → Color` 改用卡上 `\NIKON\CUSTOMPC\*.NP3`；首次进 FILM 页自动导入 C-1 起（最多 9 个）；1–4 档映射 C-1..C-4；附 FUJI 400 / PROVIA 100F / VELVIA 100 / ACROS 100 四份配方（Neutral/Monochrome + 自定义曲线 + 饱和度） |
| v1.6.0 | **卡模块 fix52**（固件不变，仍 1.99）：颗粒恢复为 WonderLantern Z5 原版实现（jpeg_a42/a43/a44 + a48_crd，FILM 页回到 6 行：关闭/FUJI400/HP5/强度/NEF写入/Color，无 Grain Standard/Fine）；保留侧载胶片配方与 Color→C-1..C-4 |

发布页：<https://github.com/11ly322/nextz5-fw/releases>

---

## 9. 开发与验证

```bash
# 语法检查
python -m py_compile tools/*.py

# 只读校验（需要自备官方固件）
python tools/verify.py Z_5_0150.bin          # RESULT: OK

# 解密结果可重复
python tools/decrypt.py Z_5_0150.bin -o a.dec
```

- 改动 `masks/` 或 `tools/z5fw.py` 后，至少跑一次 `verify` 与一次 `decrypt` 比对。
- 不要提交固件、`.dec`、密钥或个人路径；`.gitignore` 已覆盖常见后缀与目录。

---

## 10. 法律与风险

- 固件是 Nikon 的版权作品。本仓库**只包含自己写的代码与从分析中得到的事实数据**，
  不包含固件本体、解密镜像或相机 dump。
- 修改/刷入固件可能导致设备变砖、数据丢失、保修失效；风险由操作者承担。
- 部分司法辖区对规避技术措施的工具/数据有额外限制；使用前请确认当地法律。
- 本项目与尼康公司无关，未获授权或支持。详见 NOTICE.md (`NOTICE.md`)。

## 11. License 与致谢

- 本仓库自写代码以 **MIT** 发布，见 LICENSE (`LICENSE`)。
- 扩展功能与卡上模块来自 **Wonder Lantern Z5 Extensions**（MIT）；
  模块加载器/SDK 来自 **z5mod**（MIT）；字体来自 **Noto Sans / Noto Sans CJK SC**（OFL 1.1）。
- 完整声明与署名见 NOTICE.md (`NOTICE.md`) 与 docs/extensions.md (`docs/extensions.md`)。
- 1.3 的卡模块、d8 网格、自定义 DISP 与模拟器参考的完整署名见
  docs/ATTRIBUTION.md (`docs/ATTRIBUTION.md`)；1.3 发布说明见
  docs/RELEASE-1.3.md (`docs/RELEASE-1.3.md`)。
