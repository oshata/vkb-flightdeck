/* btnReadParamClick @ 0x410814 */

void btnReadParamClick(int param_1)

{
  uint uVar1;
  bool bVar2;
  char cVar3;
  SHORT SVar4;
  ushort uVar5;
  undefined4 *puVar6;
  LPCWSTR lpText;
  int iVar7;
  int *piVar8;
  uint uVar9;
  undefined4 extraout_ECX;
  undefined3 uVar10;
  undefined3 extraout_var;
  undefined3 extraout_var_00;
  undefined2 extraout_var_01;
  undefined2 extraout_var_02;
  LPCWSTR lpCaption;
  undefined2 extraout_var_03;
  undefined2 extraout_var_04;
  undefined2 extraout_var_05;
  byte bVar11;
  undefined4 *in_FS_OFFSET;
  ushort local_44;
  byte local_3d;
  undefined4 local_3c;
  undefined1 local_18 [4];
  undefined1 local_14 [4];
  int *local_10;
  int local_c;
  undefined1 local_8 [4];
  
  FUN_00bdea28(&DAT_00db01e8);
  bVar11 = 1;
  local_3d = 0;
  if (DAT_00f08192 == '\x06') {
    bVar11 = DAT_00f081a2 & DAT_00f08987 == '\0';
    if (DAT_00f086d0 >> 5 < 4) {
      DAT_00f08988 = '\0';
    }
    if (4 < DAT_00f086d0 >> 5) {
      DAT_00f08988 = '\x01';
    }
    if ((DAT_00f08194 != DAT_00f08dea) && (DAT_00f08988 == '\0')) {
      bVar11 = 0;
      puVar6 = (undefined4 *)FUN_00bedf20(local_8,s_Attention__This_profile_is_not_c_00dac5d3);
      FUN_00933928(*puVar6);
      FUN_00bee120(local_8,2);
    }
    GetAsyncKeyState(0x11);
    uVar10 = (undefined3)((uint)extraout_ECX >> 8);
    local_3d = DAT_00f0895f;
    if ((DAT_00f081a3 != '\0') &&
       (((DAT_00f0819a != '\0' || (DAT_00f0895f != 0)) ||
        (SVar4 = GetAsyncKeyState(0x11), uVar10 = extraout_var, SVar4 != 0)))) {
      local_3d = Show_ProfileN(param_1,1,CONCAT31(uVar10,0xff));
    }
    if (((DAT_00f081a5 != '\0') && (bVar11 != 0)) && (SVar4 = GetAsyncKeyState(0x11), SVar4 != 0)) {
      local_3d = Show_ProfileN(param_1,3,CONCAT31(extraout_var_00,DAT_00f08199));
    }
    if ((bVar11 != 0) || (DAT_00f086d0 >> 5 == 5)) {
      ResetBootloader(param_1,(local_3d & 0xf) << 8 | 0x17);
      Sleep(10);
    }
    GetAsyncKeyState(0xa1);
    if (((DAT_00f081c1 != '\0') && (DAT_00f086d0 >> 5 == 5)) &&
       (SVar4 = GetAsyncKeyState(0xa1), SVar4 != 0)) {
      if (DAT_00f081a3 == '\0') {
        DAT_00f08deb = 0xa1;
      }
      else {
        DAT_00f09df1 = 0xa1;
      }
    }
    if (((DAT_00f086d0 >> 5 < 5) && (DAT_00f08192 == '\x06')) && (DAT_00f08988 != '\0')) {
      if (DAT_00fb6f34 == (LPCWSTR)0x0) {
        lpCaption = (LPCWSTR)&DAT_00dac634;
      }
      else {
        lpCaption = DAT_00fb6f34;
      }
      if (DAT_00fb6f48 == (LPCWSTR)0x0) {
        lpText = (LPCWSTR)&DAT_00dac632;
      }
      else {
        lpText = DAT_00fb6f48;
      }
      iVar7 = MessageBoxW((HWND)0x0,lpText,lpCaption,0x34);
      if (iVar7 != 6) {
        bVar11 = 0;
      }
    }
    if (bVar11 != 0) {
      SVar4 = GetAsyncKeyState(0xa4);
      if ((SVar4 == 0) && (SVar4 = GetAsyncKeyState(0xa5), SVar4 == 0)) {
        bVar2 = false;
      }
      else {
        bVar2 = true;
      }
      if (((DAT_00f08989 != '\0') || (bVar2)) && (local_3d == 0)) {
        uVar5 = (ushort)DAT_00f086e3;
        if (DAT_00f081a3 != '\0') {
          uVar5 = DAT_00f086e4;
        }
        piVar8 = (int *)FUN_0047aba8(PTR_PTR_00dcf980,1,uVar5,param_1,DAT_00f081a3);
        FUN_0090ac74(piVar8,DAT_00f087bb);
        FUN_0090ac38(piVar8,DAT_00f087bf);
        uVar9 = (**(code **)(*piVar8 + 0x120))();
        DAT_00f087bb = FUN_00904cac(piVar8);
        DAT_00f087bf = FUN_00904c8c(piVar8);
        if ((piVar8 != (int *)0x0) && (local_10 = piVar8, piVar8 != (int *)0x0)) {
          local_c = *piVar8;
          (**(code **)(*piVar8 + -4))(piVar8,3);
        }
        if ((uVar9 & 0x10000) == 0) {
          bVar11 = 0;
        }
        else {
          uVar1 = uVar9 & 0xffff;
          if (uVar1 != 0xffff) {
            puVar6 = (undefined4 *)FUN_00404b44(local_14,s_cmd_Partial_Write_00dac636);
            FUN_0040fa18(param_1,*puVar6,1);
            FUN_00404784(local_14,2);
            bVar2 = false;
            if (DAT_00f081a3 == '\0') {
              local_44._0_1_ = (byte)uVar1;
              DAT_00f086e3 = (byte)local_44;
              ResetBootloader(param_1,(uVar9 & 0xff) << 8 | 0x14);
              iVar7 = 0;
              do {
                Sleep(10);
                cVar3 = FUN_004e4de8(&DAT_00fbaa80,CONCAT22(extraout_var_04,DAT_00f0819e));
                if (((cVar3 != '\0') &&
                    (FUN_0040fae8(param_1,&DAT_00fbaa80,CONCAT22(extraout_var_02,DAT_00f0819e),3),
                    DAT_00fbaa81 == 'Z')) && (DAT_00fbaa82 == -0x5b)) {
                  bVar2 = true;
                  iVar7 = 1000;
                }
                iVar7 = iVar7 + 1;
              } while (iVar7 < 5);
            }
            else {
              local_44 = (ushort)uVar9;
              DAT_00f086e4 = local_44;
              ShortCMD(param_1,uVar1,CONCAT31((uint3)(byte)(uVar9 >> 8),0x55));
              bVar2 = false;
              iVar7 = 0;
              do {
                Sleep(10);
                cVar3 = FUN_004e4de8(&DAT_00fbaa80,CONCAT22(extraout_var_03,DAT_00f0819e));
                if (((cVar3 != '\0') &&
                    (FUN_0040fae8(param_1,&DAT_00fbaa80,CONCAT22(extraout_var_01,DAT_00f0819e),4),
                    DAT_00fbaa81 == 'U')) && (DAT_00fbaa82 == -0x5b)) {
                  bVar2 = true;
                  iVar7 = 1000;
                }
                iVar7 = iVar7 + 1;
              } while (iVar7 < 5);
            }
            if (!bVar2) {
              puVar6 = (undefined4 *)FUN_00404b44(local_18,s_cmd_Partial_Write_Fault_00dac648);
              FUN_0040fa18(param_1,*puVar6,1);
              FUN_00404784(local_18,2);
              FUN_00933928(DAT_00fb6e78);
              bVar11 = 0;
            }
          }
        }
      }
    }
  }
  if (bVar11 == 0) {
    if ((DAT_00f081a2 == 0) && (DAT_00f081bc == '\0')) {
      FUN_00933928(DAT_00fb6f04);
    }
  }
  else {
    FUN_0090bf58(*(undefined4 *)PTR_DAT_00f07460,0xfff5);
    FUN_00945310(*(undefined4 *)(param_1 + 0x3f8),CONCAT22(extraout_var_05,0xfff5));
    DAT_00f08987 = '\x01';
    FUN_0041015c(param_1,local_3d);
    if (((DAT_00f08984 != '\0') && (Sleep(10), DAT_00f08192 == '\x06')) &&
       ((DAT_00f081a3 != '\0' && (local_3d == 0)))) {
      btnDefaultClick(param_1,param_1);
    }
    FUN_0090bf58(*(undefined4 *)PTR_DAT_00f07460,0);
    (**(code **)(**(int **)(param_1 + 0x3f8) + 0x80))(*(int **)(param_1 + 0x3f8),0);
    _Sspeedbutton_TsSpeedButton_SetBoolean_qqrxixo(*(undefined4 *)(param_1 + 0x3f8),1,1);
    FUN_00921ae4(*(undefined4 *)(param_1 + 0x618),1);
  }
  *in_FS_OFFSET = local_3c;
  return;
}

