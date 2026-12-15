/*
 * Reconstruction project — Nikon Z50 C2.60 (decoded EG, base 0x10020000, sha256 57e834fa...)
 * Auto-imported from Ghidra decompilation; NOT Nikon source.
 * Address:   0x104288c4 (size 0x36)
 * Module:    modules/gen/0x1042
 * Name:      FUN_104288c4 (auto)
 * Signature: undefined __stdcall FUN_104288c4(int param_1, undefined4 param_2, undefined4 param_3, uint param_4)
 * Callees:   4   Callers: 0
 * Source:    z50-ghidra/export3l/c/1042/104288c4_FUN_104288c4.c
 */


undefined4 FUN_104288c4(int param_1,undefined4 param_2,undefined4 param_3,uint param_4)

{
  char cVar1;
  int iVar2;
  uint uVar3;
  
  iVar2 = SettingDataService_c_101eb674(0xb04,param_2,param_3,param_4);
  if (iVar2 == 0) {
    uVar3 = 0x16c7;
  }
  else {
    uVar3 = 0x16c6;
  }
  cVar1 = FUN_1041dda8();
  if (cVar1 != '\x01') {
    FUN_1041aa18(param_1,uVar3);
  }
  FUN_1041cb70(param_1,uVar3,1);
  return;
}

