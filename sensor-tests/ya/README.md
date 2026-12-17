# SENSOR PLUS · Z50 C2.60 YA

[Results](../README.md) · [Future tests](../NEXT.md) · [Home](../../README.md) · [Русский](README.ru.md)

[Source](plus.c) reads 24 records and eight blocks. It aborts before saving on a second-read mismatch. The [builder](build_plus.py) checks the exact binary SHA-256 of the app the owner tested on one physical Z50. Commands run in temporary storage on a PC and never install the app. Do not use YA addresses on other firmware.

Use Python 3.12 and [Arm GNU Toolchain](https://developer.arm.com/downloads/-/arm-gnu-toolchain-downloads) with arm-none-eabi-gcc on PATH. The reference used xPack GNU Arm 15.2.1-1.1. Other compilers may produce different bytes. Only the last command needs a [locally built YA](https://github.com/n510z/z50-sd-mods/blob/main/README.md) under private. The [basic comparison](../README.md) requires neither a compiler nor firmware.

### Windows PowerShell

```powershell
py -3.12 sensor-tests/ya/build_plus.py
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install unicorn==2.1.4
.\.venv\Scripts\python.exe sensor-tests/ya/check_plus.py private/EG1630YA.BIN
```

### macOS

```sh
python3.12 sensor-tests/ya/build_plus.py
python3.12 -m venv .venv
.venv/bin/python -m pip install unicorn==2.1.4
.venv/bin/python sensor-tests/ya/check_plus.py private/EG1630YA.BIN
```

[The 13 ARM tests](check_plus.py) use the YA copy routine, public S22 records, synthetic calibration and simulated file services. Cases cover success, an existing file, video mode, busy state, layout mismatch, stop, allocation failure, bad geometry, short write, failed open, data changing between reads, cancellation during copy and all 99 slots occupied. Expect PASS for each. The third bank is unmapped. Tested locally on Windows. macOS commands are provided for reproduction.

[The SNP1 extractor](extract_plus.py) writes private data. Run it only from a local directory outside the repository. Use [compare.py](../compare.py) for aggregate comparisons.
