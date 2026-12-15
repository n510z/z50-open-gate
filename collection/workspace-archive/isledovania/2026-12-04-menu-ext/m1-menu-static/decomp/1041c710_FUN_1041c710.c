/*
 * Reconstruction project — Nikon Z50 C2.60 (decoded EG, base 0x10020000, sha256 57e834fa...)
 * Auto-imported from Ghidra decompilation; NOT Nikon source.
 * Address:   0x1041c710 (size 0x3ca)
 * Module:    services/ptp
 * Name:      FUN_1041c710 (auto)
 * Signature: undefined4 __stdcall FUN_1041c710(uint param_1, uint param_2, undefined4 param_3, ushort * param_4)
 * Callees:   37   Callers: 14
 * Source:    z50-ghidra/export3l/c/1041/1041c710_FUN_1041c710.c
 */


undefined4 FUN_1041c710(uint param_1,uint param_2,undefined4 param_3,ushort *param_4)

{
  bool bVar1;
  bool bVar2;
  ushort uVar3;
  ushort *puVar4;
  int iVar5;
  int iVar6;
  ushort *puVar7;
  uint *extraout_r1;
  uint extraout_r1_00;
  uint uVar8;
  uint extraout_r1_01;
  undefined4 extraout_r2;
  undefined4 extraout_r2_00;
  undefined4 uVar9;
  undefined4 extraout_r2_01;
  undefined4 extraout_r2_02;
  short *extraout_r3;
  short *extraout_r3_00;
  short *psVar10;
  uint extraout_r3_01;
  uint extraout_r3_02;
  int iVar11;
  undefined8 uVar12;
  ushort *local_2c;
  
  bVar1 = false;
  local_2c = param_4;
  puVar4 = (ushort *)FUN_1041e094();
  local_2c = puVar4;
  if ((param_1 == 3) && (FUN_103f6d62(param_2,extraout_r1), param_2 == 0x46)) {
    bVar1 = true;
  }
  iVar5 = FUN_102f0ca4();
  if (iVar5 << 0x15 < 0) {
    FUN_102f0c3a(1,0x400);
  }
  if ((DAT_c181e7f0 == 0) && (DAT_c181e7ec == 0)) {
    FUN_102f0c3a(0,0x200);
  }
  iVar5 = 0;
  DAT_c181e7ec = 0;
  iVar6 = FUN_1040fe34();
  if (iVar6 != 0) {
    FUN_1040fe18();
  }
  if (local_2c != (ushort *)0x0) {
    if ((param_2 == 6) || (bVar1)) {
      if ((*local_2c != param_1) || (local_2c[1] != param_2)) {
        DAT_c181e7f8 = *(undefined4 *)
                        (*(int *)(*(int *)(local_2c + 0x14) + 0xc) +
                        ((uint)local_2c[0xb] + (uint)local_2c[0xc]) * 0x1c + 4);
        DAT_c181e7fc = *(undefined4 *)
                        (*(int *)(*(int *)(local_2c + 0x14) + 0xc) +
                        ((uint)local_2c[0xb] + (uint)local_2c[0xc]) * 0x1c + 8);
      }
      DAT_c181e800 = (uint)*(ushort *)
                            (*(int *)(*(int *)(local_2c + 0x14) + 0xc) +
                            ((uint)local_2c[0xb] + (uint)local_2c[0xc]) * 0x1c + 0x18);
    }
    FUN_103fa49c(param_2,(uint)local_2c[1]);
    FUN_10412e08(*(int *)(local_2c + 6),0);
    iVar6 = FUN_10413344(1,1,1);
    if (iVar6 != 0) {
      FUN_104903fa();
      FUN_1041287c(7);
    }
    iVar6 = FUN_1041a872((int)local_2c);
    if ((iVar6 == 0) && (iVar6 = FUN_1041a406((int)local_2c), iVar6 != 0)) {
      FUN_1041475c(*(int *)(local_2c + 4));
      puVar7 = *(ushort **)(local_2c + 4);
    }
    else {
      FUN_1041475c((int)local_2c);
      puVar7 = local_2c;
    }
    FUN_1041bdbc((int)puVar7);
  }
  local_2c = (ushort *)FUN_1041468a(param_1,param_2);
  if (local_2c == (ushort *)0x0) {
    return 0;
  }
  uVar8 = extraout_r1_00;
  uVar9 = extraout_r2;
  psVar10 = extraout_r3;
  if (((puVar4 != (ushort *)0x0) && (uVar8 = (uint)*puVar4, uVar8 == 2)) &&
     (uVar8 = (uint)*local_2c, uVar8 == 2)) {
    uVar8 = **(int **)(puVar4 + 0x14) << 10;
    if ((int)uVar8 < 0) {
      if (-1 < **(int **)(local_2c + 0x14) * 0x400) {
        iVar6 = FUN_1041e268();
        iVar11 = 1;
        FUN_10413cba(7,1,0,(uint)(iVar6 == 0),1);
        iVar6 = FUN_10418d36();
        if (iVar6 == 4) goto LAB_1041c898;
        goto LAB_1041c89c;
      }
    }
    else if (**(int **)(local_2c + 0x14) * 0x400 < 0) {
      iVar5 = FUN_1041e268();
      iVar11 = 0;
      FUN_10413cba(7,1,0,(uint)(iVar5 == 0),0);
      iVar6 = FUN_1041e268();
      iVar5 = 1;
      FUN_10413cba(4,1,0,(uint)(iVar6 == 0),1);
      iVar6 = FUN_10418d36();
      if (iVar6 != 4) {
LAB_1041c898:
        iVar5 = iVar11;
      }
LAB_1041c89c:
      FUN_10413cba(4,2,0,0,iVar5);
      uVar8 = extraout_r1_01;
      uVar9 = extraout_r2_00;
      psVar10 = extraout_r3_00;
    }
  }
  iVar5 = FUN_1041e042((uint *)&local_2c,uVar8,uVar9,psVar10);
  DAT_c181e7e0 = iVar5 < 0;
  if (**(int **)(local_2c + 0x14) << 0x17 < 0) {
    if ((((bool)DAT_c181e7e0) || (puVar4 == (ushort *)0x0)) ||
       ((**(int **)(puVar4 + 0x14) << 0x17 < 0 && (**(int **)(puVar4 + 0x14) << 0xb < 0)))) {
      if (param_1 == 2) {
        FUN_1041c624(2,DAT_c181e804 & 0xffff);
      }
    }
    else {
      DAT_c181e804 = (uint)puVar4[1];
    }
    FUN_1041bd50((short *)local_2c);
    FUN_10412e08(*(int *)(local_2c + 6),1);
    FUN_1048f86a((short *)local_2c);
LAB_1041c94a:
    FUN_1041c4b2((short *)local_2c);
LAB_1041c9a8:
    puVar4 = local_2c;
  }
  else {
    if (**(int **)(local_2c + 0x14) << 0x14 < 0) {
LAB_1041c936:
      FUN_1041bd50((short *)local_2c);
      FUN_10412e08(*(int *)(local_2c + 6),1);
      FUN_1041b9d8((int)local_2c);
      goto LAB_1041c94a;
    }
    iVar5 = FUN_1041a872((int)local_2c);
    if (iVar5 != 0) {
      if ((**(uint **)(local_2c + 0x14) & 0x3f000000) == 0) {
        FUN_1041290a(3,7,extraout_r2_01,extraout_r3_01);
      }
      FUN_1041bd50((short *)local_2c);
      FUN_10412e08(*(int *)(local_2c + 6),1);
      FUN_1041b9d8((int)local_2c);
      bVar2 = FUN_1041c616((short *)local_2c);
      if (!bVar2) {
        return 0;
      }
      FUN_1041c4b6(*(int *)(local_2c + 2));
      if (local_2c[1] != 0x318) {
        thunk_104129a2_FUN_102acbf4(*(int *)(*(int *)(local_2c + 2) + 0xc));
      }
      goto LAB_1041c9a8;
    }
    iVar5 = FUN_1041a406((int)local_2c);
    if (iVar5 == 0) goto LAB_1041c936;
    if ((**(uint **)(local_2c + 0x14) & 0x3f000000) == 0) {
      FUN_1041290a(3,7,extraout_r2_02,extraout_r3_02);
    }
    uVar3 = FUN_103f8068((uint)(byte)local_2c[0xb]);
    iVar5 = FUN_1041468a(2,(uint)uVar3);
    *(int *)(local_2c + 4) = iVar5;
    FUN_1041c4b6((int)local_2c);
    FUN_1041bd50(*(short **)(local_2c + 4));
    FUN_10412e08(*(int *)(*(int *)(local_2c + 4) + 0xc),0);
    FUN_10412e08(*(int *)(local_2c + 6),1);
    FUN_1041b9d8(*(int *)(local_2c + 4));
    FUN_1041c4b2(*(short **)(local_2c + 4));
    thunk_104129a2_FUN_102acbf4(*(int *)(local_2c + 6));
    puVar4 = *(ushort **)(local_2c + 4);
  }
  if (((param_2 == 6) || ((param_2 == 0x46 && (param_1 == 3)))) || (bVar1)) {
    iVar5 = 1;
  }
  else {
    iVar5 = 0;
  }
  FUN_1041a3b2((int)local_2c,iVar5);
  FUN_1041a36c((int)local_2c);
  if ((param_2 != 6) && (!bVar1)) {
    FUN_10419e8c((int)puVar4,0);
  }
  DAT_c181e7e0 = 0;
  uVar3 = puVar4[1];
  if (uVar3 != 0x367) {
    if ((*puVar4 == 3) &&
       ((((((((uVar3 == 1 || (uVar3 == 2)) || (uVar3 == 3)) || ((uVar3 == 4 || (uVar3 == 5)))) ||
           ((uVar3 == 6 || ((uVar3 == 7 || (uVar3 == 8)))))) || (uVar3 == 9)) ||
         ((((uVar3 == 10 || (uVar3 == 0xb)) || (uVar3 == 0xc)) ||
          (((uVar3 == 0xd || (uVar3 == 0xe)) || (uVar3 == 0xf)))))) &&
        (iVar5 = FUN_103f5ae0(), iVar5 != 0)))) {
      if (*local_2c == 3) goto LAB_1041cad2;
    }
    else if (((*local_2c == 3) && ((local_2c[1] == 4 || (local_2c[1] == 0xf)))) &&
            (uVar12 = thunk_103f5c54_FUN_103a418a(4), (int)uVar12 == 0)) {
      return 0;
    }
    FUN_10414700((int)puVar4);
  }
LAB_1041cad2:
  FUN_104163f0();
  return 1;
}

