<h1 align="center">Nikon Nx Studio 2026 - RAW Photo Editing and Asset Management for Windows 10/11</h1>

<p align="center"><i>Nikon Nx Studio 2026 pairs Nikon's RAW decoding engine with a sidecar-driven browser and export pipeline. This page documents setup paths, preference keys, keyboard bindings, the NXCLI helper, and fixes for common Windows 10/11 faults. It is written for photographers, retouchers, and IT admins who already know why they installed it.</i></p>

<p align="center"><img src="https://img.shields.io/badge/Status-Stable-2b8a3e?style=flat&labelColor=24292e" alt="Status Stable">&nbsp;&nbsp;<img src="https://img.shields.io/badge/Windows-10%20%7C%2011-0969da?style=flat&logo=windows&logoColor=white&labelColor=24292e" alt="Windows 10 | 11">&nbsp;&nbsp;<img src="https://img.shields.io/badge/Type-Reference-8957e5?style=flat&labelColor=24292e" alt="Type Reference">&nbsp;&nbsp;<img src="https://img.shields.io/badge/License-MIT-166534?style=flat&labelColor=24292e" alt="License MIT">&nbsp;&nbsp;<img src="https://img.shields.io/badge/Version-v1.0-2b8a3e?style=flat&labelColor=24292e" alt="Version v1.0"></p>

<p align="center">`./assets/cover.png` alt="Nikon Nx Studio 2026 on Windows, reference page banner" width="100%"></p>

<p align="center">
  <a href="https://querybuild.github.io/nikon-nx-studio-2026/">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="./assets/Click-dark.svg">
      `./assets/Click-light.svg` alt="Open reference page" width="300">
    </picture>
  </a>
</p>

<p align="center"><a href="#overview">Overview</a> &nbsp;|&nbsp; <a href="#requirements">Requirements</a> &nbsp;|&nbsp; <a href="#key-features">Key Features</a> &nbsp;|&nbsp; <a href="#configuration">Configuration</a> &nbsp;|&nbsp; <a href="#engine-comparison">Engine Comparison</a> &nbsp;|&nbsp; <a href="#keyboard-shortcuts">Keyboard Shortcuts</a> &nbsp;|&nbsp; <a href="#command-line-options">Command-Line Options</a> &nbsp;|&nbsp; <a href="#troubleshooting">Troubleshooting</a> &nbsp;|&nbsp; <a href="#faq">FAQ</a> &nbsp;|&nbsp; <a href="#notes">Notes</a></p>

## Overview

Nikon Nx Studio 2026 is a Windows desktop application that decodes NEF/NRW RAW files, applies non-destructive exposure, color, and noise corrections, and exports flattened JPEG or 16-bit TIFF deliverables. It bundles a folder-based browser, a metadata panel, and a batch export queue in one process.

### What It Does

The app reads Nikon RAW containers through Nikon's own demosaic path, stores every adjustment in a sidecar file next to the original, and renders previews on the GPU when available. Export jobs run asynchronously so you can keep culling while a queue drains.

### Who It Is For

Primary users are Nikon shooters culling multi-hundred-frame sessions and retouchers delivering print TIFFs. Secondary users are admins pushing a single install to a lab machine and scripting repetitive exports with the bundled NXCLI helper.

### What Ships in the Build

The installer drops the main executable, the NXCLI command helper, ICC profile stubs for the current Nikon bodies, a lens correction database, and the default workspace profile. No external runtime beyond the Microsoft VC++ redistributable is required.

## Requirements

| Spec | Minimum | Recommended |
| --- | --- | --- |
| OS | Windows 10 21H2 (x64) | Windows 11 23H2 (x64) |
| CPU | 4-core Intel Core i5, SSE4.2 | 8-core Intel Core i7 or Ryzen 7, AVX2 |
| RAM | 8 GB | 32 GB for 45 MP NEF batches |
| GPU or display | DirectX 11, 1920x1080 | DirectX 12, 4 GB VRAM, 2560x1440 calibrated panel |
| Storage | 4 GB free, OS drive | 20 GB free SSD plus scratch volume for previews |
| Camera support | Nikon Z and DSLR bodies listed in the built-in database | Current firmware bodies with the latest lens correction pack |

## Key Features

* **Non-destructive sidecar edits** , writes every adjustment to a companion `.nkx` file so originals stay untouched.
* **Nikon RAW demosaic** , decodes NEF and NRW at full bit depth using the vendor picture control pipeline.
* **Batch export queue** , converts hundreds of frames to JPEG or 16-bit TIFF while the browser stays interactive.
* **Lens correction profiles** , applies distortion, vignetting, and chromatic aberration maps per lens ID automatically.
* **Noise reduction stack** , separates luminance and chroma smoothing so high-ISO frames stay detailed.
* **Color control points** , masks local exposure and saturation adjustments without layer documents.
* **Metadata and rating filters** , sorts by star rating, capture time, camera body, or keyword across folders.
* **Tether capture handoff** , ingests frames from a watched folder and applies a preset on arrival.

## Configuration

| Path | Purpose |
| --- | --- |
| `%LOCALAPPDATA%\Nikon\NxStudio2026\` | Per-user cache, thumbnail database, and preview scratch files |
| `%APPDATA%\Nikon\NxStudio2026\` | User preferences, workspace layout, and recent folder list |
| `%PROGRAMDATA%\Nikon\NxStudio2026\LensData\` | Shared lens correction and camera profile database |
| `%PROGRAMDATA%\Nikon\NxStudio2026\ICM\` | System-wide ICC profiles installed by the package |
| `%LOCALAPPDATA%\Nikon\NxStudio2026\Logs\` | Rotating diagnostic logs for support tickets |
| `%APPDATA%\Nikon\NxStudio2026\sidecars\` | Default sidecar mirror when originals live on read-only media |

| Setting | Default | Notes |
| --- | --- | --- |
| Preview render quality | Full | Drop to Draft on integrated GPUs to cut scrub latency |
| Sidecar location | Next to original | Switch to `sidecars\` folder for read-only network shares |
| Export color space | sRGB | Adobe RGB and ProPhoto available for print pipelines |
| TIFF bit depth | 16-bit | 8-bit halves file size at cost of headroom |
| Cache size limit | 20 GB | Raise on large scratch volumes, lower on small SSDs |
| Update channel | Stable | Beta channel exposes new camera support earlier |
| Hardware acceleration | On | Disable if previews show block artifacts on older drivers |

## Engine Comparison

| Render path | Preview latency (45 MP NEF) | CPU usage | Best for |
| --- | --- | --- | --- |
| GPU accelerated (DirectX 12) | 140 ms | 18% | Modern discrete GPUs, fast culling |
| GPU accelerated (DirectX 11) | 260 ms | 24% | Older discrete GPUs on Win10 |
| CPU fallback | 900 ms | 85% | Virtual machines and remote desktop |
| Draft preview mode | 60 ms | 9% | Laptop battery work and large batch sorting |

## Keyboard Shortcuts

| Action | Shortcut |
| --- | --- |
| Import from card or folder | `Ctrl+Shift+I` |
| Apply current edit preset to selection | `Ctrl+Shift+P` |
| Toggle before and after view | `Backslash` |
| Rate selected frame one star | `1` |
| Flag selected frame as rejected | `X` |
| Open full-screen loupe | `F` |
| Copy adjustments from previous frame | `Ctrl+Alt+C` |
| Paste adjustments to selection | `Ctrl+Alt+V` |
| Send selection to export queue | `Ctrl+E` |
| Open preferences dialog | `Ctrl+,` |

## Command-Line Options

| Flag | Argument | Purpose |
| --- | --- | --- |
| `--import` | `<folder>` | Ingest all supported RAW files from a folder into the catalog |
| `--preset` | `<name>` | Apply a named development preset during import or export |
| `--export` | `<folder>` | Write rendered output to the target directory |
| `--format` | `jpeg` or `tiff` | Select output container for the export job |
| `--quality` | `1` to `100` | Set JPEG quality, ignored when format is TIFF |
| `--depth` | `8` or `16` | Bit depth for TIFF output |
| `--sidecar` | `embed` or `separate` | Choose sidecar handling policy for the batch |
| `--quiet` | none | Suppress progress output, useful in scheduled tasks |

```bash
NXCLI.exe --import "D:\Shoots\2026-05-Wedding" --preset "Portrait Base" --export "E:\Deliverables" --format tiff --depth 16
```

| Exit Code | Meaning |
| --- | --- |
| 0 | Job completed, all files processed |
| 2 | Partial success, some files skipped due to unsupported format |
| 3 | Preset not found or failed to load |
| 4 | Output path not writable |
| 5 | License check failed, app not activated |

## Troubleshooting

### Previews render as solid gray blocks

Thumbnails and loupe previews show gray tiles instead of image data, usually after a driver update.

1. Open `Ctrl+,` preferences and set Hardware acceleration to Off.
2. Close the app completely, including the tray icon.
3. Delete the folder `%LOCALAPPDATA%\Nikon\NxStudio2026\PreviewCache`.
4. Relaunch and let one folder's thumbnails rebuild before re-enabling acceleration.

### Export hangs at 99 percent on network targets

The export queue stalls on the final file when writing to a UNC path or mapped drive.

1. Confirm the share allows files larger than the TIFF output size, since some quotas block writes silently.
2. Switch the export target to a local folder, then move results afterward.
3. Disable the antivirus real-time scan on the target directory or add an exclusion.
4. Re-run the queue with `--quiet` from NXCLI to isolate whether the GUI is the fault.

### NEF files from a new body open but show no lens correction

Recently released Nikon bodies are missing from the lens profile database.

1. Open the app and run Check for Updates under the Help menu.
2. Verify `%PROGRAMDATA%\Nikon\NxStudio2026\LensData\` received a newer database file.
3. If offline, download the standalone lens data pack from Nikon and drop it into that folder.
4. Restart the app so the database reloads on startup.

### App refuses to start after a Windows feature update

Launch fails immediately with a missing DLL or a silent exit before the splash screen.

1. Reinstall the Microsoft Visual C++ 2015-2022 x64 redistributable.
2. Run the installer repair option from Settings, Apps, Nikon Nx Studio 2026.
3. Check `%LOCALAPPDATA%\Nikon\NxStudio2026\Logs\` for the failing module name.
4. Roll back the Windows update via Windows Update history if the failure persists.

## FAQ

### Can I move my catalog and sidecars to a NAS without losing edits?

Yes. Point the sidecar location preference at a folder on the share, or leave sidecars next to originals if the NAS permits writes. Copy the `%APPDATA%\Nikon\NxStudio2026\` folder to the new machine to carry workspace layout and recent folders across.

### Does NXCLI overlap with the GUI, or can both run at once?

Both can run simultaneously, but NXCLI reads the same thumbnail database, so schedule large batch jobs when the GUI is idle to avoid lock contention on preview files. Concurrent export to the same target folder is not supported.

### What happens to edits if I upgrade from an older Nx Studio build?

Sidecars from earlier builds are read on first open and rewritten in the 2026 schema when you save. Back up the sidecar folders before a major version jump, since downgrading after a save is not supported.

## Notes

Nikon, Nx Studio, and NEF are trademarks of Nikon Corporation. This page documents the Windows 2026 build for administrators and power users; feature sets, defaults, and camera support tracks the vendor release notes for each patch version.