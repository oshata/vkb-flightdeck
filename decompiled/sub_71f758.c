/* sub_71f758 @ 0x71f4f8 */

void ShowSheetsButtons(int param_1,byte param_2,char param_3)

{
  int iVar1;
  undefined4 uVar2;
  int *piVar3;
  undefined4 uVar4;
  int *piVar5;
  int iVar6;
  undefined4 *puVar7;
  undefined4 extraout_EDX;
  uint uVar8;
  char cVar9;
  undefined4 *in_FS_OFFSET;
  float fVar10;
  undefined4 uVar11;
  undefined4 uVar12;
  undefined1 local_5d;
  undefined *local_5c;
  undefined1 local_55;
  undefined4 local_50;
  undefined4 local_4c;
  byte local_3e;
  undefined4 local_3c;
  undefined1 local_18 [4];
  int *local_14;
  int local_10;
  int *local_c;
  int local_8;
  
  FUN_00bdea28(&DAT_00ec3b30);
  local_4c = 5;
  local_50 = 3;
  if (param_3 == '\0') {
    uVar4 = 0;
    local_3e = 0;
  }
  else {
    local_3e = param_3 - 1;
    if (local_3e < 0x33) {
      uVar4 = 1;
    }
    else {
      uVar4 = 2;
    }
  }
  iVar1 = *(int *)(param_1 + 0x60c4 + (uint)param_2 * 4);
  if (iVar1 != 0) {
    FUN_00944fb4(iVar1,0);
    FUN_004e459c(iVar1,*(undefined4 *)(param_1 + 0x6dc));
    cVar9 = (char)uVar4;
    if (cVar9 == '\0') {
      if (*(char *)(param_1 + 0x60e4 + (uint)param_2) == '\0') {
        piVar3 = (int *)FUN_0041af08(PTR__Acimage_TsImage__00c326a0,1,param_1);
        uVar2 = FUN_008f0d0c(piVar3[0x6e]);
        FUN_00896d74(*(undefined4 *)(param_1 + 0x6ec),9,uVar2);
        piVar5 = (int *)FUN_008f0d0c(piVar3[0x6e]);
        (**(code **)(*piVar5 + 0x40))(piVar5,1);
        FUN_004e4664(iVar1,piVar3,0x9b,*(undefined4 *)(*(int *)(param_1 + 0x6ec) + 0x7c),
                     *(undefined4 *)(*(int *)(param_1 + 0x6ec) + 0x78),0x5f);
        local_c = piVar3;
        if (piVar3 != (int *)0x0) {
          local_8 = *piVar3;
          (**(code **)(*piVar3 + -4))(piVar3,3);
        }
      }
    }
    else {
      uVar12 = 0x14;
      uVar11 = 0x7d;
      fVar10 = (float)local_3e;
      uVar2 = _Acimage_TsCustomImage_GetCanvas_qqrv(iVar1);
      FUN_004e4c54(uVar2,0xaf,0x14,fVar10,uVar11,uVar12);
    }
    uVar11 = 0;
    uVar2 = _Acimage_TsCustomImage_GetCanvas_qqrv(iVar1);
    FUN_004e4750(uVar2,0x19,0x19,uVar11,uVar4,local_50,local_4c);
    if (*(char *)(param_1 + 0x60e4 + (uint)param_2) != '\0') {
      if (cVar9 == '\0') {
        local_55 = 2;
        local_5c = (undefined *)0x10101;
      }
      else {
        local_55 = 3;
        local_5c = &DAT_00fefefe;
      }
      piVar3 = (int *)FUN_0041af08(PTR__Acimage_TsImage__00c326a0,1,param_1);
      uVar4 = FUN_008f0d0c(piVar3[0x6e]);
      FUN_00896d74(*(undefined4 *)(param_1 + 0x8cc),local_55,uVar4);
      piVar5 = (int *)FUN_008f0d0c(piVar3[0x6e]);
      (**(code **)(*piVar5 + 0x40))(piVar5,1);
      FUN_004e4664(iVar1,piVar3,7,*(undefined4 *)(*(int *)(param_1 + 0x8cc) + 0x7c),
                   *(undefined4 *)(*(int *)(param_1 + 0x8cc) + 0x78),7);
      local_14 = piVar3;
      if (piVar3 != (int *)0x0) {
        local_10 = *piVar3;
        (**(code **)(*piVar3 + -4))(piVar3,3);
      }
      iVar6 = _Acimage_TsCustomImage_GetCanvas_qqrv(iVar1);
      FUN_008ed310(*(undefined4 *)(iVar6 + 0x48),1);
      iVar6 = _Acimage_TsCustomImage_GetCanvas_qqrv(iVar1);
      FUN_008ec990(*(undefined4 *)(iVar6 + 0x40),0xf);
      FUN_00bde42f();
      uVar8 = CONCAT31((int3)((uint)extraout_EDX >> 8),local_5d) | 1;
      iVar6 = _Acimage_TsCustomImage_GetCanvas_qqrv(iVar1);
      FUN_008ec9bc(*(undefined4 *)(iVar6 + 0x40),uVar8);
      iVar6 = _Acimage_TsCustomImage_GetCanvas_qqrv(iVar1);
      FUN_008ec5f0(*(undefined4 *)(iVar6 + 0x40),local_5c);
      piVar3 = (int *)_Acimage_TsCustomImage_GetCanvas_qqrv(iVar1);
      puVar7 = (undefined4 *)
               FUN_0040fd9c(local_18,*(undefined1 *)(param_1 + 0x60e4 + (uint)param_2));
      (**(code **)(*piVar3 + 0x90))(piVar3,0x13,0xb,*puVar7);
      FUN_00bee120(local_18,2);
    }
    FUN_00944fb4(iVar1,1);
  }
  *in_FS_OFFSET = local_3c;
  return;
}

