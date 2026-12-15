# og-coverage · sensor coverage per mode

[Русская версия](README.ru.md) · result — [../../GUIDE.md, §5](../../GUIDE.md#5-sensor-coverage-and-frame-geometry-measured-2026-12-16)

Estimate the video field relative to a JPEG and inspect a single frame per clip. Requires Python 3.12, av, Pillow and NumPy. Run in a separate copy. The scripts overwrite local JSON reports and images.

## How to shoot

Camera still (tripod or table), do not touch focus or zoom. Take one full 3:2 photo, then a short clip in each mode.

## Run

```powershell
py -3.12 -B extract.py E:/    # frame at 1 s of each clip + the photo -> frames/, shots/, extract.json
py -3.12 -B register.py       # align frames to the photo -> register.json
py -3.12 -B bottom.py         # row discontinuities at the bottom of the frame -> bottom.json
py -3.12 -B overlay.py        # frames on the photo, contact sheet, WIDE with PAR 27/32 -> shots/
```

Check the hard-coded names in all four scripts. The included analysis also reads DSC_0089 as a low-correlation sample.

## Alignment model

`x_photo = sx·u + tx`, `y_photo = sy·v + ty`, where u, v is a frame pixel. The parameters are fitted by edge match (NCC of gradients), from a coarse scale to a fine one.

What the parameters give:
- `sx/sy` — the pixel aspect;
- the rectangle `rect_photo_px` — the visible part of the photo.

The model omits distortion. There is no calibrated uncertainty estimate. Exclude the poor fit of DSC_0089 (NCC 0.52).

## Raw results (2026-12-16)

[extract.json](extract.json), [register.json](register.json), [bottom.json](bottom.json).
