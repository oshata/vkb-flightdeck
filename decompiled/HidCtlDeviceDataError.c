/* HidCtlDeviceDataError @ 0x412798 */

void HidCtlDeviceDataError(undefined4 param_1)

{
  bool bVar1;
  SHORT SVar2;
  undefined2 extraout_AX;
  LPCWSTR lpText;
  int iVar3;
  int *piVar4;
  undefined2 extraout_var;
  undefined4 uVar5;
  undefined4 *puVar6;
  LPCWSTR lpCaption;
  ushort uVar7;
  uint uVar8;
  undefined4 *in_FS_OFFSET;
  undefined1 *puVar9;
  uint local_50;
  undefined4 local_4c;
  undefined1 local_28 [4];
  undefined1 local_24 [4];
  undefined1 local_20 [4];
  undefined4 local_1c;
  undefined1 local_18 [4];
  undefined1 local_14 [4];
  undefined1 local_10 [4];
  int *local_c;
  int local_8;
  
  FUN_00bdea28(&DAT_00db07a8);
  bVar1 = false;
  if ((DAT_00f08192 == '\x06') && ((DAT_00f081a2 != '\0' || (DAT_00f081bc != '\0')))) {
    if (DAT_00f086d0 >> 5 < 4) {
      if (DAT_00fb6f34 == (LPCWSTR)0x0) {
        lpCaption = (LPCWSTR)&DAT_00dac7c8;
      }
      else {
        lpCaption = DAT_00fb6f34;
      }
      if (DAT_00fb6e0c == (LPCWSTR)0x0) {
        lpText = (LPCWSTR)&DAT_00dac7c6;
      }
      else {
        lpText = DAT_00fb6e0c;
      }
      iVar3 = MessageBoxW((HWND)0x0,lpText,lpCaption,0x34);
      if (iVar3 == 6) {
        bVar1 = true;
      }
    }
    else {
      bVar1 = true;
    }
    if (bVar1) {
      if ((DAT_00f081a3 == '\0') && (DAT_00f081a5 == '\0')) {
        puVar6 = (undefined4 *)FUN_00bedf20(local_20,s_Default_PAR_00dac7db);
        ShowForm(param_1,*puVar6,1000);
        FUN_00bee120(local_20,2);
        ResetBootloader(param_1,DAT_00f0f749);
      }
      else {
        local_50 = 0;
        uVar8 = 0;
        GetAsyncKeyState(0x11);
        SVar2 = GetAsyncKeyState(0x11);
        if (SVar2 != 0) {
          piVar4 = (int *)FUN_0047b2e0(PTR_PTR_00dd0048,1,2,param_1,DAT_00f087cb,DAT_00f087c7);
          uVar8 = (**(code **)(*piVar4 + 0x120))();
          DAT_00f087c7 = FUN_00904cac(piVar4);
          FUN_00904c8c(piVar4);
          DAT_00f087cb = CONCAT22(extraout_var,extraout_AX);
          if ((piVar4 != (int *)0x0) && (local_c = piVar4, piVar4 != (int *)0x0)) {
            local_8 = *piVar4;
            (**(code **)(*piVar4 + -4))(piVar4,3);
          }
          if (0x100 < (int)uVar8) {
            local_50 = uVar8 & 0xff;
          }
        }
        if (uVar8 != 2) {
          uVar7 = (ushort)DAT_00f0f749;
          uVar5 = FUN_00404754(local_10);
          FUN_007e0768(local_50,1,uVar5);
          puVar9 = local_10;
          uVar5 = FUN_00404754(local_14);
          FUN_00bee540(s_Default__Mask_00dac7ca,puVar9,uVar5);
          puVar9 = local_14;
          uVar5 = FUN_00404754(&local_1c);
          FUN_00bedf20(local_18,&DAT_00dac7d9);
          FUN_00bee170(puVar9,local_18,uVar5);
          ShowForm(param_1,local_1c,2000);
          FUN_00bee120(&local_1c,2);
          FUN_00bee120(local_18,2);
          FUN_00bee120(local_14,2);
          FUN_00bee120(local_10,2);
          ResetBootloader(param_1,uVar7 | (short)local_50 << 8);
        }
      }
    }
  }
  else {
    puVar6 = (undefined4 *)FUN_0040eda4(local_28,&DAT_00fb6ec8);
    uVar5 = *puVar6;
    puVar6 = (undefined4 *)FUN_0040eda4(local_24,&DAT_00fb6f34);
    FUN_004ab7cc(*(undefined4 *)PTR__Form6_00f06ea4,*puVar6,uVar5);
    FUN_00404784(local_28,2);
    FUN_00404784(local_24,2);
  }
  *in_FS_OFFSET = local_4c;
  return;
}

