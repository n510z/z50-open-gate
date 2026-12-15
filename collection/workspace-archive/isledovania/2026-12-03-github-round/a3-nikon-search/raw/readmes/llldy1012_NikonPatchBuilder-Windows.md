# Z8 补丁构建器（Windows）/ Z8 Patch Builder for Windows

Nikon Z8 C 3.11 实验补丁的 Windows 图形界面构建工具。它是 [XinmiaoZhao/NikonFirmwarePatch](https://github.com/XinmiaoZhao/NikonFirmwarePatch) v0.5.1 命令行工具的外壳：**不重写任何构建逻辑**，内置与 Release 工具包逐字节相同的运行文件、精简的 CPython 3.12 和 capstone 5.0.7，按同样的四步生成固件。

输入、功能组合与固件身份相同时，本工具产出的 `.bin` 与命令行工具**逐字节一致**。

主窗口 (`docs/images/windows-app-main.png`)

已完成的检查见验证记录 (`docs/verification.md`)：15 种功能组合的应用输出与命令行输出在三项（`.bin`、`manifest.json`、`SHA256SUMS.txt`）上完全一致，四组全选产出上游公布的金标准 SHA-256 `73a151f7…c4bab5`。


## 系统要求

- Windows 10 1903 或更高 / Windows 11，x64
- 需要 .NET Framework 4.8（Windows 10 1903 起随系统提供，Windows 11 为 4.8.1）
- 不需要安装 Python，也不需要编译器

## 使用

1. 解压后运行 `Z8PatchBuilder.exe`。
2. **添加原厂固件。** 把 `Z_8_0311.bin` 拖进窗口，或点固件卡片选择文件。应用先核对长度与 SHA-256，再运行工具包自己的兼容检查。只接受完整的原厂 Z8 C 3.11（99,051,117 字节，SHA-256 `d67413c2…d80d96`）；C 3.12、下载不完整或已打过补丁的文件会被拒绝。
3. **选择功能。** 四张功能卡片可任意组合，右侧显示所选功能的介绍、相机中的入口、操作步骤与已知限制。
4. **填写固件身份。** 版本号为 `NN.NN`，内部标记为一个小写字母加一位数字，两者组成相机中显示的身份（如 `04.08.p0`）。不同功能组合请使用不同身份。`00.xx` 只用于离线测试，不能上机。
5. **选择导出位置并构建。** 每次构建都会新建一个文件夹，名称由身份和功能组成（如 `Z8-04.08.p0-video+photo`），同名时自动加序号，绝不覆盖输入或此前的输出。

构建会依次执行：检查输入 → 构建固件 → 独立核验 → 读回校验。全程约 5–15 秒。

## 导出位置

构建会在你选择的文件夹里**新建**一个子文件夹（如 `Z8-04.08.p0-video+photo`），同名时自动加序号。

**默认位置。** 第一次运行时导出框不是空的：应用优先在**自己所在的文件夹下建一个 `output\` 子目录**并把构建结果放进去，这样产物始终跟着程序走，解压到哪就在哪。如果程序所在位置不可写（`C:\Program Files`、只读 U 盘、网络共享等），就依次退到「文档 → 桌面 → 用户目录」，取第一个真正能写的位置。之后每次启动回填上次使用的位置；上次的位置若已不可写，会自动回到默认值。

选择位置时应用也会立刻做一次写入探测：

- **可写**：导出框下方显示 `↳ Z8-04.08.p0-…\Z_8_0408.bin`；
- **不可写**：立刻出现红色提示并写明原因（没有写入权限 / 路径不存在 / 路径过长 / 磁盘已满 / 文件被占用），构建不会进入风险确认，也就不会白跑十几秒再失败。

常见不可写的位置：系统盘根目录、`C:\Program Files`、**属于其他 Windows 用户的目录**、只读介质，以及部分受管控的网盘同步目录。请改用「文档」或桌面这类你有权限的位置。目标路径接近 260 字符上限时也会先提示。

导出位置不可写 (`docs/images/windows-app-output-denied.png`)

## 输出

每个输出文件夹包含：

- 修改后的固件，按版本命名（如 `Z_8_0408.bin`）；
- `manifest.json`：输入、功能组合、固件身份、修改范围与各文件哈希；
- `SHA256SUMS.txt`。

取消构建会删除本次未完成的输出。独立核验或读回校验未通过时，固件会被改名为 `.bin.unverified`，这样的结果不能安装。

| 风险确认 | 构建结果 | 设置 |
|---|---|---|
|  (`docs/images/windows-app-risk.png`) |  (`docs/images/windows-app-result.png`) |  (`docs/images/windows-app-settings.png`) |

## 命令行模式

便携包也支持无界面调用，便于批处理和回归测试：

```powershell
.\Z8PatchBuilder.exe --cli --input Z_8_0311.bin `
  --features video-recording log-colour still-photo-tools raw-precapture `
  --version 04.08 --tag p0 --output build\all
```

成功时退出码为 0，并把 JSON 摘要写到标准输出；工具输出写到标准错误。另有：
```powershell
# 自检：内置工具包 226 个文件、Python 运行时、功能目录
.\Z8PatchBuilder.exe --self-test --input Z_8_0311.bin

# 检查某个导出位置是否可写（返回 JSON，退出码 0 表示可写）
.\Z8PatchBuilder.exe --probe "D:\照片\固件输出"

# 渲染界面快照（开发用）
.\Z8PatchBuilder.exe --render shot.png --input Z_8_0311.bin --features log-colour
```

## 设置与日志位置

配置、构建历史与崩溃日志默认在 `%LOCALAPPDATA%\Z8PatchBuilder\`：

- `settings.json` — 语言、外观、上次固件与上次导出位置；
- `builds.json` — 身份与功能组合的使用记录（用于换号提醒）；
- `build.log` / `crash.log` — 最近一次构建日志与崩溃堆栈。

需要随身携带配置时，设置环境变量 `Z8_DATA_DIR` 指向任意可写目录即可。

## 内置工具包的自检

每次启动时，应用按 `toolkit/release-manifest.json` 核对内置的 226 个工具文件。任何缺失、改动或长度不符都会在窗口顶部显示横幅并**禁用构建**；此时请重新获取完整压缩包。

设置窗口显示内置工具包版本、源提交和文件核对结果。

## 已知限制

- 离线核验只检查文件、补丁窗口与未改动的字节，**不能证明在相机上安全运行**。安装前请阅读所选功能的已知问题。
- 界面语言为简体中文、繁體中文（台灣用語）和 English，切换后立即生效。
- 相机菜单截图来自上游仓库，是示意画面，不是实拍。
- 仓库不含原厂固件；请按上游 README 的说明自行取得。本工具只生成本地文件，不写存储卡、不更新相机。

## 许可证

内置的工具源码与补丁单元采用 **GPL-3.0-only**，本工具同样以 GPL-3.0-only 发布。Nikon 固件适用其原有许可。本项目与 Nikon 无隶属关系。见 `toolkit/LICENSE` 与 `toolkit/NOTICE.md`。

## 仓库内容

本仓库只保存**应用源码、构建脚本与文档**：

| 内容 | 是否入库 | 说明 |
|---|---|---|
| `src/` `tools/` `docs/` `README.md` `LICENSE` `NOTICE.md` | 是 | 应用代码、构建脚本、文档与界面快照 |
| `vendor/toolkit/` | 否 | 上游 GPL 工具包，由 `tools/fetch-deps.ps1` 下载并按 SHA-256 校验 |
| `runtime/` | 否 | CPython 3.12 embeddable + capstone，构建时生成 |
| `tools/roslyn/` | 否 | 构建用 C# 编译器 |
| `assets/images/` | 否 | 上游相机菜单截图，构建时抓取 |
| `_downloads/` `build/` `dist/` `output/` | 否 | 下载缓存与构建产物 |
| `Z_8_*.bin` | **否** | 原厂固件，受 Nikon 许可约束，仓库不提供也不接收 |

因此克隆后的第一步不是 `dotnet build`，而是先取依赖：

```powershell
powershell -ExecutionPolicy Bypass -File tools\fetch-deps.ps1   # 工具包 / Python / capstone / Roslyn / 截图
powershell -ExecutionPolicy Bypass -File tools\build-runtime.ps1 # 组装内置 Python
powershell -ExecutionPolicy Bypass -File tools\build-app.ps1     # 编译并生成 build\app
```

## 从源码构建

需要 .NET Framework 4.8 与 Roslyn 编译器（本仓库不提交二进制）：

```powershell
powershell -ExecutionPolicy Bypass -File tools\fetch-deps.ps1
powershell -ExecutionPolicy Bypass -File tools\build-runtime.ps1
powershell -ExecutionPolicy Bypass -File tools\build-app.ps1
```

产物在 `build\app`，整个文件夹即便携包。
