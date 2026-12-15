/*
 * Reconstruction project — Nikon Z50 C2.60 (decoded EG, base 0x10020000, sha256 57e834fa...)
 * Auto-imported from Ghidra decompilation; NOT Nikon source.
 * Address:   0x10414674 (size 0x16)
 * Module:    services/ptp
 * Name:      FUN_10414674 (auto)
 * Signature: undefined4 __stdcall FUN_10414674(uint param_1, undefined4 param_2)
 * Callees:   0   Callers: 3
 * Source:    z50-ghidra/export3l/c/1041/10414674_FUN_10414674.c
 */


undefined4 FUN_10414674(uint param_1,undefined4 param_2)

{
  undefined4 uVar1;
  
  uVar1 = 0;
  if (param_1 < 7) {
    uVar1 = *(undefined4 *)(param_1 * 4 + -0x3dfeeac8);
    *(undefined4 *)(param_1 * 4 + -0x3dfeeac8) = param_2;
  }
  return uVar1;
}

