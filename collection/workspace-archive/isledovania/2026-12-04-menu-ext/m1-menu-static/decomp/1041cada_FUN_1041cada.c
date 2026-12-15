/*
 * Reconstruction project — Nikon Z50 C2.60 (decoded EG, base 0x10020000, sha256 57e834fa...)
 * Auto-imported from Ghidra decompilation; NOT Nikon source.
 * Address:   0x1041cada (size 0x1a)
 * Module:    services/ptp
 * Name:      FUN_1041cada (auto)
 * Signature: undefined __stdcall FUN_1041cada(void)
 * Callees:   2   Callers: 213
 * Source:    z50-ghidra/export3l/c/1041/1041cada_FUN_1041cada.c
 */


undefined4 FUN_1041cada(void)

{
  uint in_r0;
  int iVar1;
  uint in_r1;
  undefined4 in_r2;
  ushort *in_r3;
  
  iVar1 = FUN_1041c710(in_r0,in_r1,in_r2,in_r3);
  if (iVar1 == 0) {
    return;
  }
  FUN_10412728(FUN_1041223e + 1,3,7);
  return;
}

