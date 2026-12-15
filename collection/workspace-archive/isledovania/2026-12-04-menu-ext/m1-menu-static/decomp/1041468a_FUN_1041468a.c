/*
 * Reconstruction project — Nikon Z50 C2.60 (decoded EG, base 0x10020000, sha256 57e834fa...)
 * Auto-imported from Ghidra decompilation; NOT Nikon source.
 * Address:   0x1041468a (size 0x1e)
 * Module:    services/ptp
 * Name:      FUN_1041468a (auto)
 * Signature: int __stdcall FUN_1041468a(uint param_1, int param_2)
 * Callees:   0   Callers: 127
 * Source:    z50-ghidra/export3l/c/1041/1041468a_FUN_1041468a.c
 */


int FUN_1041468a(uint param_1,int param_2)

{
  int iVar1;
  
  iVar1 = 0;
  if (param_1 < 7) {
    iVar1 = *(int *)(param_1 * 4 + -0x3dfeeac8) + param_2 * 0x2c;
  }
  return iVar1;
}

