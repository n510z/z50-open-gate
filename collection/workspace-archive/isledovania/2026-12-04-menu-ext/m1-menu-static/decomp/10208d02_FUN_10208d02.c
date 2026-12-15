/*
 * Reconstruction project — Nikon Z50 C2.60 (decoded EG, base 0x10020000, sha256 57e834fa...)
 * Auto-imported from Ghidra decompilation; NOT Nikon source.
 * Address:   0x10208d02 (size 0xa)
 * Module:    services/capture
 * Name:      FUN_10208d02 (auto)
 * Signature: undefined __stdcall FUN_10208d02(int param_1, undefined4 param_2)
 * Callees:   1   Callers: 0
 * Source:    z50-ghidra/export3l/c/1020/10208d02_FUN_10208d02.c
 */


undefined4 FUN_10208d02(int param_1,undefined4 param_2)

{
  *(undefined4 *)(param_1 + 0x30) = param_2;
  nk_evf_set((uint *)(param_1 + 0x20),1);
  return;
}

