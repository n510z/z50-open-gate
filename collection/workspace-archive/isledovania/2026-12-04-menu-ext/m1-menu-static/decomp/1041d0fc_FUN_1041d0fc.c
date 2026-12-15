/*
 * Reconstruction project — Nikon Z50 C2.60 (decoded EG, base 0x10020000, sha256 57e834fa...)
 * Auto-imported from Ghidra decompilation; NOT Nikon source.
 * Address:   0x1041d0fc (size 0x4a)
 * Module:    services/ptp
 * Name:      FUN_1041d0fc (auto)
 * Signature: undefined __stdcall FUN_1041d0fc(short * param_1, undefined4 param_2, undefined4 param_3, uint param_4)
 * Callees:   4   Callers: 4
 * Source:    z50-ghidra/export3l/c/1041/1041d0fc_FUN_1041d0fc.c
 */


undefined4 FUN_1041d0fc(short *param_1,undefined4 param_2,undefined4 param_3,uint param_4)

{
  undefined1 uVar1;
  int iVar2;
  undefined *puVar3;
  uint uVar4;
  
  if (param_1 == (short *)0x0) {
    return;
  }
  iVar2 = SettingDataService_c_101eb674(0x2200,param_2,param_3,param_4);
  if (iVar2 == 1) {
    uVar1 = 0xc;
    goto LAB_1041d13c;
  }
  if (*param_1 != 2) {
    return;
  }
  puVar3 = FUN_10384004();
  if (puVar3 != (undefined *)0x0) {
    uVar4 = FUN_10464e7c((int)puVar3);
    if ((uVar4 | 0x20000) == 0x2000a) {
      uVar1 = 0x16;
      goto LAB_1041d13c;
    }
    if ((uVar4 | 0x20000) == 0x20005) {
      uVar1 = 0x15;
      goto LAB_1041d13c;
    }
  }
  uVar1 = 1;
LAB_1041d13c:
  FUN_102ec9da(uVar1);
  return;
}

