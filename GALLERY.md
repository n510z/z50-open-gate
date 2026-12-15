# z50-open-gate · gallery: Open Gate in pictures

[Русская версия](GALLERY.ru.md) · guide — [GUIDE.md](GUIDE.md)

Frames and charts from the full-sensor-height experiments: what worked, what broke and what it looked like.

Tags: `[CAM]` — captured or measured on the camera, `[QEMU]` — the real firmware in the emulator, `[UNI]` — real ARM code on the Unicorn/PC stand, `[STATIC]` — a calculation, model or mock-up, nothing ran. The images live in the repository; this page only links them.

## 1. `[CAM]` Bitrate of 3840×2160 and 3840×2560

<img src="https://raw.githubusercontent.com/n510z/z50-qemu-emulator/main/workspace-2026-12-16/reports/s210-evidence/rate.png" width="640" alt="rate.png">

H.264 bitrate of camera MOV pairs: 3840×2160 29.97p and 3840×2560 25p. Frame rate and frame count are kept in both modes (S210).

## 2. `[STATIC]` Geometry card 3840×2560

<img src="images/og-geometry-card-k1-2997.png" width="640" alt="og-geometry-card-k1-2997.png">

Geometry card K1 3840×2560 29.97p: sensor window, rows, macroblocks. Computed by the `og_geometry.py` model; 29.97p was never tested on a camera.

## 3. `[STATIC]` The whole sensor for comparison

<img src="images/og-geometry-card-full-matrix.png" width="640" alt="og-geometry-card-full-matrix.png">

For comparison — the whole sensor 5568×3712 (photo, 3:2). The firmware has no video path for the full sensor.

## 4. `[CAM]` Encoder test with 2688 rows

<img src="images/encoder-enctest-2688-rows.jpg" width="640" alt="encoder-enctest-2688-rows.jpg">

Encoder test with 2688 rows: the green band at the bottom is rows the pipeline did not fill.

## 5. `[CAM]` Garbage band on the right (S122)

<img src="images/raw/s122-lv-during-record-band.jpg" width="640" alt="s122-lv-during-record-band.jpg">

Live View during recording on S122: a garbage band on the right — the window width did not match the resizer output.

## 6. `[CAM]` S97, S98 and 1080p close up

<img src="collection/figures/images/open-gate-compare/s98-camera-compare-s97-s98-1080p-wall.png" width="640" alt="s98-camera-compare-s97-s98-1080p-wall.png">

A wall close up: S97 (3280×2160, 13/8 filter, right band), S98 (3840×2160, window 26) and 1080p. Right column — the row pattern amplified 40×.

## 7. `[CAM]` The PDAF row band

<img src="images/og-pdaf-band-x30.png" width="640" alt="og-pdaf-band-x30.png">

The phase-detect (PDAF) row band, modulation amplified 30× (diagnostic only). The 23.976p mode records without this band.

## 8. `[STATIC]` LUT tone curves

<img src="images/lut-tones-curves.png" width="640" alt="lut-tones-curves.png">

LUT tone curves: STOCK, LOG10, LOG12, HASSEY — 8-bit code against exposure stops.

---

More: `images/` (23.976p cards, LUT simulations), `images/raw/` (source frames of S115–S125 and the encoder tests).
