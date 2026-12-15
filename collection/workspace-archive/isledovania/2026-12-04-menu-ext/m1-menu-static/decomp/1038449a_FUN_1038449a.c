/*
 * Reconstruction project — Nikon Z50 C2.60 (decoded EG, base 0x10020000, sha256 57e834fa...)
 * Auto-imported from Ghidra decompilation; NOT Nikon source.
 * Address:   0x1038449a (size 0x8c)
 * Module:    services/playback
 * Name:      FUN_1038449a (auto)
 * Signature: undefined __stdcall FUN_1038449a(uint param_1)
 * Callees:   8   Callers: 4
 * Source:    z50-ghidra/export3l/c/1038/1038449a_FUN_1038449a.c
 */


undefined4 FUN_1038449a(uint param_1)

{
  ushort uVar1;
  byte *pbVar2;
  byte *pbVar3;
  int iVar4;
  undefined4 extraout_r1;
  undefined4 extraout_r1_00;
  undefined4 extraout_r1_01;
  undefined4 extraout_r1_02;
  undefined4 uVar5;
  undefined4 extraout_r1_03;
  undefined4 extraout_r2;
  undefined4 extraout_r2_00;
  undefined4 extraout_r2_01;
  undefined4 extraout_r2_02;
  undefined4 uVar6;
  undefined4 extraout_r2_03;
  uint extraout_r3;
  uint extraout_r3_00;
  uint extraout_r3_01;
  uint extraout_r3_02;
  uint uVar7;
  uint extraout_r3_03;
  uint uVar8;
  
  pbVar2 = (byte *)FUN_1041e094();
  uVar8 = 0x3a4;
  if (param_1 == 0x288) {
    iVar4 = FUN_1041d3bc();
    if (iVar4 != 0) {
      return;
    }
    FUN_103fa3ba();
    FUN_103fa06c(0);
    uVar5 = extraout_r1_00;
    uVar6 = extraout_r2_00;
    uVar7 = extraout_r3_00;
  }
  else {
    if ((param_1 == 0x266) || (param_1 == 0x265)) {
      return;
    }
    if (param_1 == 0x304) {
      FUN_103fa1ce();
      uVar5 = extraout_r1_01;
      uVar6 = extraout_r2_01;
      uVar7 = extraout_r3_01;
    }
    else if (param_1 < 0x23c) {
      pbVar3 = (byte *)FUN_104146c8((int)pbVar2);
      uVar5 = extraout_r1;
      uVar6 = extraout_r2;
      uVar7 = extraout_r3;
      for (; pbVar3 != (byte *)0x0; pbVar3 = *(byte **)(pbVar3 + 4)) {
        uVar1 = FUN_10384326(pbVar3,param_1);
        if (pbVar3 == pbVar2) {
          uVar8 = (uint)uVar1;
        }
        uVar5 = extraout_r1_02;
        uVar6 = extraout_r2_02;
        uVar7 = extraout_r3_02;
      }
    }
    else {
      uVar1 = FUN_10384326(pbVar2,param_1);
      uVar8 = (uint)uVar1;
      uVar5 = extraout_r1_03;
      uVar6 = extraout_r2_03;
      uVar7 = extraout_r3_03;
    }
  }
  FUN_1041a43c(uVar8,uVar5,uVar6,uVar7);
  return;
}

