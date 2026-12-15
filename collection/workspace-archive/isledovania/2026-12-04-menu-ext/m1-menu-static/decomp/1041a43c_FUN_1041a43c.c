/*
 * Reconstruction project — Nikon Z50 C2.60 (decoded EG, base 0x10020000, sha256 57e834fa...)
 * Auto-imported from Ghidra decompilation; NOT Nikon source.
 * Address:   0x1041a43c (size 0xc8)
 * Module:    services/ptp
 * Name:      FUN_1041a43c (auto)
 * Signature: undefined __stdcall FUN_1041a43c(uint param_1, undefined4 param_2, undefined4 param_3, uint param_4)
 * Callees:   13   Callers: 227
 * Source:    z50-ghidra/export3l/c/1041/1041a43c_FUN_1041a43c.c
 */


undefined4 FUN_1041a43c(uint param_1,undefined4 param_2,undefined4 param_3,uint param_4)

{
  bool bVar1;
  short *psVar2;
  uint uVar3;
  int iVar4;
  uint uVar5;
  undefined *puVar6;
  undefined4 extraout_r1;
  undefined4 extraout_r1_00;
  undefined4 extraout_r2;
  undefined4 extraout_r2_00;
  undefined4 extraout_r2_01;
  undefined4 extraout_r2_02;
  uint extraout_r3;
  uint extraout_r3_00;
  uint extraout_r3_01;
  undefined4 extraout_r3_02;
  uint local_18;
  
  local_18 = param_4;
  psVar2 = (short *)FUN_1041e094();
  uVar3 = FUN_1041a416(psVar2);
  if (param_1 == uVar3) {
    return;
  }
  if (param_1 - 0x3a5 < 9) {
    FUN_1041e016(&local_18,param_1 - 0x3a4);
    iVar4 = FUN_104163de();
    if (iVar4 == 1) {
      uVar3 = FUN_104163c0();
      uVar3 = FUN_1041e0a6(uVar3 & 0xffff,extraout_r1,extraout_r2_00,extraout_r3_00);
      uVar5 = FUN_1041e0a6((uint)*(ushort *)(local_18 + 2),extraout_r1_00,extraout_r2_01,
                           extraout_r3_01);
      if ((int)uVar3 < (int)uVar5) {
        FUN_102899a0(0);
        puVar6 = FUN_10384004();
        FUN_1041620c((int)puVar6,0x1000a,extraout_r2_02,extraout_r3_02);
        return;
      }
    }
    bVar1 = FUN_102d246e();
    if (bVar1) {
      for (; 0x3a4 < param_1; param_1 = param_1 - 1) {
        FUN_1041e016(&local_18,param_1 - 0x3a4);
        iVar4 = FUN_1041a406(local_18);
        if (iVar4 == 0) break;
      }
    }
  }
  else if (param_1 == 0x3af) {
    uVar3 = FUN_1041e0a6(1,0,extraout_r2,extraout_r3);
    FUN_1041e016(&local_18,uVar3 - 1);
  }
  else if (param_1 != 0x3ae) {
    if (uVar3 <= param_1) {
      return;
    }
    iVar4 = FUN_104163de();
    if ((iVar4 == 1) && (param_1 == 1)) {
      FUN_104163d8(0);
    }
  }
  FUN_1041cada();
  return;
}

