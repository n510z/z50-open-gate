/*
 * Reconstruction project — Nikon Z50 C2.60 (decoded EG, base 0x10020000, sha256 57e834fa...)
 * Auto-imported from Ghidra decompilation; NOT Nikon source.
 * Address:   0x10428768 (size 0xc2)
 * Module:    modules/gen/0x1042
 * Name:      FUN_10428768 (auto)
 * Signature: undefined __stdcall FUN_10428768(int param_1)
 * Callees:   8   Callers: 0
 * Source:    z50-ghidra/export3l/c/1042/10428768_FUN_10428768.c
 */


undefined4 FUN_10428768(int param_1)

{
  ushort uVar1;
  byte bVar2;
  byte bVar3;
  byte bVar4;
  char cVar5;
  int iVar6;
  uint uVar7;
  undefined4 extraout_r1;
  undefined4 extraout_r1_00;
  undefined4 extraout_r1_01;
  undefined4 extraout_r2;
  undefined4 extraout_r2_00;
  undefined4 extraout_r2_01;
  uint extraout_r3;
  uint extraout_r3_00;
  uint extraout_r3_01;
  
  iVar6 = FUN_1042294c(0x4b,param_1);
  FUN_1041cc78(param_1,0x1859,iVar6);
  iVar6 = FUN_1042294c(0x4c,param_1);
  FUN_1041cc78(param_1,0x185a,iVar6);
  iVar6 = FUN_1042294c(0x4d,param_1);
  FUN_1041cc78(param_1,0x185b,iVar6);
  iVar6 = FUN_1042294c(0x49,param_1);
  FUN_1041cc78(param_1,0x187c,iVar6);
  iVar6 = FUN_1042294c(0x4a,param_1);
  FUN_1041cc78(param_1,0x187d,iVar6);
  bVar2 = SettingDataService_c_101eb674(0xb03,extraout_r1,extraout_r2,extraout_r3);
  bVar3 = SettingDataService_c_101eb674(0xb01,extraout_r1_00,extraout_r2_00,extraout_r3_00);
  bVar4 = SettingDataService_c_101eb674(0xb02,extraout_r1_01,extraout_r2_01,extraout_r3_01);
  iVar6 = movie_mode_index((uint)bVar4,(uint)bVar3,(uint)bVar2);
  uVar7 = FUN_1048f6f0(0x106751f8,0xd,iVar6,0);
  uVar1 = *(ushort *)(&DAT_106751fc + uVar7 * 8);
  cVar5 = FUN_1041dda8();
  if (cVar5 != '\x01') {
    FUN_1041aa18(param_1,(uint)uVar1);
  }
  FUN_1041cb70(param_1,(uint)uVar1,1);
  return;
}

