#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Декодер CLKSTOP1..5 (CHIPTOP) Nikon Z50: 0x04280078 + (n-1)*4.

Имена полей — из GPL-исходников на тот же кристалл (SC2000A / M-10V):
  * sources/m10v_mono/linux-bsp/linux-4.4.15/arch/arm/boot/dts/sc2000-clk.h  (bXXXCK)
  * sources/m10v_mono/linux-bsp/linux-4.4.15/drivers/clk/clk-mlb01.c        (_mgc_enable / mgc_is_enabled)
  * sources/m10v_ca7_rtos/.../MILB_Header/include/Top/_chiptop.h            (union io_chiptop_clkstopN)
  * sources/m10v_ca7_rtos/.../MILB_API/include/{dd_top.h,im_disp.h}          (Dd_Top_Set_CLKSTOP3_x(val): field = 0x02|val)

Протокол поля (2 бита): младший бит = состояние «стоп» (1 = такт остановлен), старший = маска записи.
   включить  : записать в поле 10b (0x2 << n)   — im_disp.h: DISPAH_ON = 0x00020000
   выключить : записать в поле 11b (0x3 << n)   — im_disp.h: DISPAH_OFF = 0x00030000
Стоковая прошивка Z50 делает то же самое через read-modify-write младшего бита:
   helper 0x1020681a: reg = 0x04280078 + (id >> 5)*4; bit = 1 << (id & 0x1F); r2 == 0 -> очистить (такт идёт), r2 != 0 -> установить (стоп).

Значения «сток» и «Linux» взяты из линукс/usbtrace/runs/lcd-probe-20261123/52-diff.txt
(снимок стока с включённым ЖК против Linux после replay-9). Запуск: python -I -X utf8 decode_clkstop.py
"""
import sys

NAMES = {
    1: "DSPCK DSPAX SENCK SENAX SENAH SENAP GPIOAP AU0CK AU2CK AU3CK AU4CK AU5CK NETAUCK RSV28_1 TEMPCK RSV31".split(),
    2: "RCK UHS1CK0 UHS1CK1 UHS1CK2 UHS2CK NFCK EMMCCK NETSECCK NETRCK EXSAX SPICK SLIMB00CK SLIMB01CK SLIMB10CK SLIMB11CK PCISUPPCK".split(),
    3: "IIPCK IIPAP IIPAH IIPAX LCDCK HIFCK MIFCK DISPAP DISPAH DISPAX JPGCK JPGAX JPGAH JPGAP PDM0CK PDM1CK".split(),
    4: "GPUCK GPUAP GPUAH GPUAX FPT0CK FPT0AX FPT0AH FPT0AP FPT1CK FPT1AP FPT1AH FPT1AX APCK0 APCK1 APCK2 APCK3".split(),
    5: "MICAX0 MICAX1 MICAX2 MICAX3 MICAX4 MICAX5 MICAX6 MICAP0 MICAP1 MICAP2 MICAP3 MICAP4 MICAP5 MICAP6 RSV28 RSV30".split(),
}
for _n, _names in NAMES.items():
    assert len(_names) == 16, (_n, len(_names))

STOCK = {1: 0x00000000, 2: 0x00B1C1F8, 3: 0x00F0C1C0, 4: 0x11F7FFC3, 5: 0x000000EE}
LINUX = {1: 0x00000000, 2: 0xFFFFFFFF, 3: 0x01FFC1FF, 4: 0x11FFFFC3, 5: 0x000000EE}
# CLKSTOP1 и CLKSTOP5 в 52-diff.txt отсутствуют => значения совпадают (взяты из лога 38-clk-now.log).


def decode(n, word):
    """-> [(имя, стоп, маска), ...]"""
    return [(name, (word >> (2 * k)) & 1, (word >> (2 * k + 1)) & 1) for k, name in enumerate(NAMES[n])]


def show(n, only_diff=True):
    addr = 0x04280078 + (n - 1) * 4
    s, l = STOCK[n], LINUX[n]
    if only_diff and s == l:
        print(f"CLKSTOP{n} @0x{addr:08X}: сток = Linux = 0x{s:08X} (различий нет)")
        return
    print(f"CLKSTOP{n} @0x{addr:08X}: сток 0x{s:08X}  Linux 0x{l:08X}  xor 0x{s ^ l:08X}")
    ds, dl = decode(n, s), decode(n, l)
    for k, (name, fs, ms) in enumerate(ds):
        fl = dl[k][1]
        if only_diff and fs == fl:
            continue
        mark = "   <<< ИДЁТ В СТОКЕ, ОСТАНОВЛЕН В LINUX" if fl else "   <<< остановлен в стоке, идёт в Linux"
        print(f"    {name:9s} биты {2 * k:2d}/{2 * k + 1:2d}  сток: стоп={fs}  Linux: стоп={fl}{mark}")


def main():
    print("Поля: 0 = такт идёт, 1 = такт остановлен (CLKSTOP).\n")
    for n in (1, 2, 3, 4, 5):
        show(n)
    print("\nПолный разбор CLKSTOP3 (блок DISP):")
    ds, dl = decode(3, STOCK[3]), decode(3, LINUX[3])
    for k, (name, fs, ms) in enumerate(ds):
        fl, ml = dl[k][1], dl[k][2]
        print(f"    {name:9s} биты {2 * k:2d}/{2 * k + 1:2d}  сток: стоп={fs} маска={ms}   Linux: стоп={fl} маска={ml}")
    # Проверка протокола на слове SDK: DISPAH_ON = 0x00020000 -> поле [17:16] = 10b
    assert ((0x00020000 >> 16) & 3) == 2, "DISPAH_ON должен давать поле 10b"
    assert ((0x00030000 >> 16) & 3) == 3, "DISPAH_OFF должен давать поле 11b"
    assert ((0x00008000 >> 14) & 3) == 2 and ((0x0000C000 >> 14) & 3) == 3, "DISPAP_ON/OFF"
    # SDK-запись 0x00020000 в слово Linux 0x01FFC1FF по протоколу маски -> бит 17=1, бит 16=0
    new = (LINUX[3] & ~(1 << 16)) | (1 << 17)
    assert new == 0x01FFE1FF
    new2 = (new & ~(1 << 18)) | (1 << 19)
    assert new2 == 0x01FFE9FF
    rck = (LINUX[2] & ~1) | 2
    assert rck == 0xFFFFFFFD
    print("\nОжидаемые чтения ПОСЛЕ записей (если аппаратура поддерживает запись с маской, как в SDK):")
    print(f"  poke 0x04280080 0x00020000  (DISPAH on)  -> 0x{new:08X}")
    print(f"  poke 0x04280080 0x00080000  (DISPAX on)  -> 0x{new2:08X}")
    print(f"  poke 0x0428007c 0x00000002  (RCK on)     -> 0x{rck:08X}")
    print("Если читается совсем другое (например, 0x000a0000) — регистр без маски, и запись просто"
          " включила все такты этой группы; это тоже безопасное направление (ничего не останавливается).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
