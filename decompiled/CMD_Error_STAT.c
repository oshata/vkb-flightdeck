/* CMD_Error_STAT @ 0x42a968 */

void CMD_Error_STAT(int param_1,byte param_2)

{
  char cVar1;
  undefined4 uVar2;
  int iVar3;
  undefined4 *puVar4;
  int iVar5;
  uint uVar6;
  undefined4 *in_FS_OFFSET;
  undefined4 local_f4;
  undefined1 local_d0 [4];
  undefined1 local_cc [4];
  undefined1 local_c8 [4];
  undefined1 local_c4 [4];
  undefined1 local_c0 [4];
  undefined1 local_bc [4];
  undefined1 local_b8 [4];
  undefined1 local_b4 [4];
  undefined1 local_b0 [4];
  undefined1 local_ac [4];
  undefined1 local_a8 [4];
  undefined1 local_a4 [4];
  undefined1 local_a0 [4];
  undefined1 local_9c [4];
  undefined1 local_98 [4];
  undefined1 local_94 [4];
  undefined1 local_90 [4];
  undefined1 local_8c [4];
  undefined1 local_88 [4];
  undefined1 local_84 [4];
  undefined1 local_80 [4];
  undefined1 local_7c [4];
  undefined1 local_78 [4];
  undefined1 local_74 [4];
  undefined1 local_70 [4];
  undefined1 local_6c [4];
  undefined1 local_68 [4];
  undefined1 local_64 [4];
  undefined1 local_60 [4];
  undefined1 local_5c [4];
  undefined1 local_58 [4];
  undefined1 local_54 [4];
  undefined1 local_50 [4];
  undefined1 local_4c [4];
  undefined1 local_48 [4];
  undefined1 local_44 [4];
  undefined1 local_40 [4];
  undefined1 local_3c [4];
  undefined1 local_38 [4];
  undefined1 local_34 [4];
  undefined1 local_30 [4];
  undefined1 local_2c [4];
  undefined1 local_28 [4];
  undefined1 local_24 [4];
  undefined1 local_20 [4];
  undefined1 local_1c [4];
  undefined1 local_18 [4];
  undefined1 local_14 [4];
  undefined1 local_10 [4];
  undefined1 local_c [4];
  undefined1 local_8 [4];
  
  FUN_00bdea28(&DAT_00db63fc);
  FUN_004047d8(local_8);
  FUN_004047d8(local_c);
  if (DAT_00f081a3 == '\0') {
    iVar3 = (uint)param_2 * 0x10;
    if (((*(byte *)((int)&DAT_00f09118 + iVar3 + 2) & 0x1f) != 0) &&
       ((*(byte *)((int)&DAT_00f09118 + iVar3 + 3) & 3) != 0)) {
      uVar2 = FUN_00404754(local_5c);
      FUN_007e05a8(*(byte *)((int)&DAT_00f09118 + iVar3 + 3) & 3,uVar2);
      uVar2 = FUN_00404754(local_60);
      FUN_00bee540(&DAT_00dad7fe,local_5c,uVar2);
      uVar2 = FUN_00404754(local_68);
      FUN_00bedf20(local_64,&DAT_00dad800);
      FUN_00bee170(local_60,local_64,uVar2);
      FUN_0040eda4(local_6c,local_68);
      FUN_00bed368(local_8,local_6c);
      FUN_00404784(local_6c,2);
      FUN_00bee120(local_68,2);
      FUN_00bee120(local_64,2);
      FUN_00bee120(local_60,2);
      FUN_00bee120(local_5c,2);
    }
    uVar2 = FUN_004047d8(local_70);
    FUN_006d6258(param_1,*(byte *)((int)&DAT_00f09118 + iVar3 + 2) & 0x1f,uVar2);
    FUN_00bed380(local_8,local_70);
    FUN_00404784(local_70,2);
    uVar2 = FUN_00404754(local_90);
    FUN_007e05a8(*(undefined1 *)(&DAT_00f09118 + (uint)param_2 * 4),uVar2);
    uVar2 = FUN_00404754(local_80);
    FUN_007e05a8(*(undefined1 *)((int)&DAT_00f09118 + iVar3 + 1),uVar2);
    uVar2 = FUN_00404754(local_74);
    FUN_007e05a8(((*(byte *)((int)&DAT_00f09118 + iVar3 + 3) & 0x1c) >> 2) + 1,uVar2);
    uVar2 = FUN_00404754(local_7c);
    FUN_00bedf20(local_78,&DAT_00dad803);
    FUN_00bee170(local_74,local_78,uVar2);
    uVar2 = FUN_00404754(local_84);
    FUN_00bee170(local_7c,local_80,uVar2);
    uVar2 = FUN_00404754(local_8c);
    FUN_00bedf20(local_88,&DAT_00dad805);
    FUN_00bee170(local_84,local_88,uVar2);
    uVar2 = FUN_00404754(local_94);
    FUN_00bee170(local_8c,local_90,uVar2);
    uVar2 = FUN_00404754(local_9c);
    FUN_00bedf20(local_98,&DAT_00dad807);
    FUN_00bee170(local_94,local_98,uVar2);
    FUN_0040eda4(local_a0,local_9c);
    FUN_00bed368(local_c,local_a0);
    FUN_00404784(local_a0,2);
    FUN_00bee120(local_9c,2);
    FUN_00bee120(local_98,2);
    FUN_00bee120(local_94,2);
    FUN_00bee120(local_90,2);
    FUN_00bee120(local_8c,2);
    FUN_00bee120(local_88,2);
    FUN_00bee120(local_84,2);
    FUN_00bee120(local_80,2);
    FUN_00bee120(local_7c,2);
    FUN_00bee120(local_78,2);
    FUN_00bee120(local_74,2);
  }
  else {
    iVar3 = (uint)param_2 * 0x18;
    if (((*(byte *)((int)&DAT_00f09e36 + iVar3 + 2) & 0x1f) != 0) &&
       ((*(byte *)((int)&DAT_00f09e36 + iVar3 + 3) & 3) != 0)) {
      uVar2 = FUN_00404754(local_14);
      FUN_007e05a8(*(byte *)((int)&DAT_00f09e36 + iVar3 + 3) & 3,uVar2);
      uVar2 = FUN_00404754(local_18);
      FUN_00bee540(&DAT_00dad7f3,local_14,uVar2);
      uVar2 = FUN_00404754(local_20);
      FUN_00bedf20(local_1c,&DAT_00dad7f5);
      FUN_00bee170(local_18,local_1c,uVar2);
      FUN_0040eda4(local_24,local_20);
      FUN_00bed368(local_8,local_24);
      FUN_00404784(local_24,2);
      FUN_00bee120(local_20,2);
      FUN_00bee120(local_1c,2);
      FUN_00bee120(local_18,2);
      FUN_00bee120(local_14,2);
    }
    uVar2 = FUN_004047d8(local_28);
    FUN_006d6258(param_1,*(byte *)((int)&DAT_00f09e36 + iVar3 + 2) & 0x1f,uVar2);
    FUN_00bed380(local_8,local_28);
    FUN_00404784(local_28,2);
    uVar2 = FUN_00404754(local_48);
    FUN_007e05a8(*(undefined1 *)(&DAT_00f09e36 + (uint)param_2 * 6),uVar2);
    uVar2 = FUN_00404754(local_38);
    FUN_007e05a8(*(undefined1 *)((int)&DAT_00f09e36 + iVar3 + 1),uVar2);
    uVar2 = FUN_00404754(local_2c);
    FUN_007e05a8(((*(byte *)((int)&DAT_00f09e36 + iVar3 + 3) & 0x1c) >> 2) + 1,uVar2);
    uVar2 = FUN_00404754(local_34);
    FUN_00bedf20(local_30,&DAT_00dad7f8);
    FUN_00bee170(local_2c,local_30,uVar2);
    uVar2 = FUN_00404754(local_3c);
    FUN_00bee170(local_34,local_38,uVar2);
    uVar2 = FUN_00404754(local_44);
    FUN_00bedf20(local_40,&DAT_00dad7fa);
    FUN_00bee170(local_3c,local_40,uVar2);
    uVar2 = FUN_00404754(local_4c);
    FUN_00bee170(local_44,local_48,uVar2);
    uVar2 = FUN_00404754(local_54);
    FUN_00bedf20(local_50,&DAT_00dad7fc);
    FUN_00bee170(local_4c,local_50,uVar2);
    FUN_0040eda4(local_58,local_54);
    FUN_00bed368(local_c,local_58);
    FUN_00404784(local_58,2);
    FUN_00bee120(local_54,2);
    FUN_00bee120(local_50,2);
    FUN_00bee120(local_4c,2);
    FUN_00bee120(local_48,2);
    FUN_00bee120(local_44,2);
    FUN_00bee120(local_40,2);
    FUN_00bee120(local_3c,2);
    FUN_00bee120(local_38,2);
    FUN_00bee120(local_34,2);
    FUN_00bee120(local_30,2);
    FUN_00bee120(local_2c,2);
  }
  uVar2 = FUN_00404754(local_a4);
  uVar6 = (uint)param_2;
  FUN_007e05a8(uVar6 + 1,uVar2);
  uVar2 = FUN_00404754(local_a8);
  FUN_00bee540(&DAT_00dad809,local_a4,uVar2);
  uVar2 = FUN_00404754(local_b0);
  FUN_00bedf20(local_ac,&DAT_00dad80b);
  FUN_00bee170(local_a8,local_ac,uVar2);
  uVar2 = FUN_00404754(local_b8);
  FUN_004069fc(local_b4,local_8);
  FUN_00bee170(local_b0,local_b4,uVar2);
  uVar2 = FUN_00404754(local_c0);
  FUN_00bedf20(local_bc,&DAT_00dad80d);
  FUN_00bee170(local_b8,local_bc,uVar2);
  FUN_0040eda4(local_10,local_c0);
  FUN_00bee120(local_c0,2);
  FUN_00bee120(local_bc,2);
  FUN_00bee120(local_b8,2);
  FUN_00bee120(local_b4,2);
  FUN_00bee120(local_b0,2);
  FUN_00bee120(local_ac,2);
  FUN_00bee120(local_a8,2);
  FUN_00bee120(local_a4,2);
  FUN_00bed380(local_10,local_c);
  FUN_0040eda4(local_c4,&DAT_00fb62d4);
  FUN_00bed380(local_10,local_c4);
  FUN_00404784(local_c4,2);
  cVar1 = cb_Partial_CalibrClick(param_1);
  iVar3 = (&DAT_00f10e9c)[uVar6];
  if (cVar1 != '\0') {
    FUN_00891550(*(undefined4 *)(param_1 + 0x4c8),1);
    (**(code **)(**(int **)(param_1 + 0x4c8) + 0x80))(*(int **)(param_1 + 0x4c8),0);
    DAT_00f08985 = 1;
    if (iVar3 == 0) {
      iVar3 = FUN_0047bb9c(PTR_PTR_00dd0354,1,*(undefined4 *)PTR_DAT_00f0745c);
      (&DAT_00f10e9c)[uVar6] = iVar3;
      FUN_009064fc(iVar3,3);
      FUN_00905100(iVar3,1);
      puVar4 = (undefined4 *)FUN_004069fc(local_c8,local_10);
      FUN_009450f4(iVar3,*puVar4);
      FUN_00bee120(local_c8,2);
      iVar5 = FUN_00904c8c(iVar3);
      FUN_0090ac38(iVar3,iVar5 + uVar6 * 0xf);
      iVar5 = FUN_00904cac(iVar3);
      FUN_0090ac74(iVar3,iVar5 + uVar6 * 0xf);
      FUN_0090a080(iVar3);
      *(undefined1 *)(iVar3 + 0x3ac) = 0;
      puVar4 = (undefined4 *)FUN_00bedf20(local_cc,&DAT_00dad810);
      FUN_009450f4(*(undefined4 *)(iVar3 + 0x390),*puVar4);
      FUN_00bee120(local_cc,2);
      FUN_004e4c04(*(undefined4 *)(iVar3 + 0x3a0),0,0x808080);
    }
    else {
      FUN_0090a080(iVar3);
      *(undefined1 *)(iVar3 + 0x3ac) = 0;
      puVar4 = (undefined4 *)FUN_00bedf20(local_d0,&DAT_00dad815);
      FUN_009450f4(*(undefined4 *)(iVar3 + 0x390),*puVar4);
      FUN_00bee120(local_d0,2);
    }
  }
  FUN_00404784(local_10,2);
  FUN_00404784(local_c,2);
  FUN_00404784(local_8,2);
  *in_FS_OFFSET = local_f4;
  return;
}

