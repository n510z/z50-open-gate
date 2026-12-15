# SAPP linux-r4 — Linux на Z50: второе ядро процессора

**На камере ещё не проверен.** Основа — r3, проверенный на камере 21.11.2026: Linux грузится до `/init`, самотест проходит.

## Что нового относительно r3

- **Второе ядро.** Ядро 1 ждёт в цикле ROM 0x127ac. Linux пишет адрес `secondary_startup` в 0x04008FF0, ключ 0xBABEBABE в 0x04008FF8 и выполняет SEV (метод `nikon,z50-rom-park` в `z50-stages.c`).
- **Процессоры в DT по реальному MPIDR.** Камера показала 0xF00, поэтому описаны 0xF00 и 0xF01.
- **Регистры VFP в журнале.** Ядро пишет `NSACR`/`CPACR`/`ID_PFR1`/`ACTLR`/`MPIDR`: по ним видно, почему нет VFP.
- `/init` проверяет два процессора (`z50.testcpus=2`).

Если ядро 1 не поднимется, Linux через секунду продолжит на одном (`CPU1: failed to come online`), а журнал покажет, на чём оно встало.

Экрана по-прежнему нет: панель включает штатная прошивка через EX-MCU. Этим занимается отдельная работа.

## Установка, запуск, чтение

```powershell
powershell -ExecutionPolicy Bypass -File Z:\proshivka\линукс\out\linux-r4\prepare-card.ps1 -CardRoot E:\
```

Playback + Menu + OK при включении, ждать 5 минут, карту в ПК. Читалка: `python Z:\proshivka\линукс\sapp\read_z50_card.py E:\`.
