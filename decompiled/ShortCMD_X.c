/* ShortCMD_X @ 0x41133c */

undefined4 __stdcall ShortCMD_X(void)

{
  byte bVar1;
  char cVar2;
  SHORT SVar3;
  LPCWSTR pWVar4;
  undefined4 uVar5;
  undefined4 *puVar6;
  undefined4 uVar7;
  int iVar8;
  LPCWSTR lpText;
  undefined4 extraout_ECX;
  undefined3 uVar9;
  undefined3 extraout_var;
  undefined *puVar10;
  LPCWSTR pWVar11;
  undefined2 uVar12;
  undefined4 *in_FS_OFFSET;
  bool bVar13;
  bool bVar14;
  undefined1 local_4e80 [10000];
  undefined1 local_2770 [4];
  int local_276c;
  undefined4 uStackY_1ea0;
  undefined1 local_58;
  byte local_57;
  char local_55;
  undefined4 local_50;
  undefined1 local_2c [4];
  undefined1 local_28 [4];
  undefined1 local_24 [4];
  undefined1 local_20 [4];
  undefined1 local_1c [4];
  undefined1 local_18 [4];
  undefined1 local_14 [4];
  undefined1 local_10 [4];
  undefined1 local_c [4];
  LPCWSTR local_8;
  
  pWVar11 = (LPCWSTR)&DAT_00000004;
  do {
    pWVar4 = pWVar11;
    pWVar11 = (LPCWSTR)((int)pWVar4 + -1);
  } while ((LPCWSTR)((int)pWVar4 + -1) != (LPCWSTR)0x0);
  local_8 = pWVar4;
  FUN_00bdea28(&DAT_00db0468);
  local_57 = 0;
  FUN_0040fc38(pWVar4);
  (**(code **)(*(int *)pWVar4[0xfd] + 0x80))((int *)pWVar4[0xfd],0);
  FUN_00921ae4(pWVar4[0x186],1);
  FUN_0090bf58(*(undefined4 *)PTR_DAT_00f07460,0xfff5);
  if (DAT_00f08b84 != 0) {
    if (DAT_00f08192 == '\x06') {
      if (DAT_00f08b5d == '\0') {
        ParamExtChange(pWVar4,2);
      }
    }
    else {
      DAT_00f08b5d = '\x01';
    }
    if (DAT_00f08b5d == '\0') {
      DeviceSetupForm(pWVar4);
      InitFormPageControl_000(pWVar4);
      DAT_00f08192 = 0xff;
      Form_Activate_Current_Page(pWVar4,1);
      *in_FS_OFFSET = local_50;
      return local_50;
    }
    if (DAT_00f08192 == '\x06') {
      GetAsyncKeyState(0x11);
      uVar9 = (undefined3)((uint)extraout_ECX >> 8);
      local_57 = DAT_00f0895f;
      if (DAT_00f081a3 != '\0') {
        if ((DAT_00f089b9 == '\0') &&
           (((DAT_00f0819a != '\0' || (DAT_00f0895f != 0)) ||
            (SVar3 = GetAsyncKeyState(0x11), uVar9 = extraout_var, SVar3 != 0)))) {
          local_57 = Show_ProfileN(pWVar4,0,CONCAT31(uVar9,0xff));
        }
        ReadCPUID(pWVar4,local_57);
      }
      if ((DAT_00f081a5 != '\0') && (0x219e < DAT_00f08190)) {
        SVar3 = GetAsyncKeyState(0x11);
        if (SVar3 != 0) {
          local_57 = Show_ProfileN(pWVar4,2,DAT_00f08199);
        }
        ReadCPUID(pWVar4,local_57);
      }
      Sleep(800);
      DAT_00f0895f = local_57;
      if (local_57 == 0) {
        (**(code **)(*(int *)pWVar4[0x1ba] + 0x80))((int *)pWVar4[0x1ba],1);
      }
      else {
        (**(code **)(*(int *)pWVar4[0x1ba] + 0x80))((int *)pWVar4[0x1ba],0);
      }
      DAT_00f089b9 = '\0';
      ResetBootloader(pWVar4,(local_57 & 7) << 8 | 0x17);
      Sleep(0x32);
    }
    if (DAT_00f08b5d == '\0') {
      puVar6 = (undefined4 *)FUN_00404b44(local_2c,s_____btnReadParamClick___Error_CP_00dac6f5);
      FUN_0040fa18(pWVar4,*puVar6,0);
      FUN_00404784(local_2c,2);
      ShowForm(pWVar4,DAT_00fb6e58,0);
    }
    else {
      uVar5 = FUN_00404754(local_c);
      FUN_00945098(pWVar4[0x101],uVar5);
      puVar6 = (undefined4 *)FUN_0040eda4(local_10,local_c);
      uVar5 = *puVar6;
      uVar7 = FUN_004e958c();
      FUN_00404784(local_10,2,uVar5);
      FUN_00bee120(local_c,2);
      uVar5 = FUN_00404754(local_14);
      FUN_00945098(pWVar4[0x100],uVar5);
      puVar6 = (undefined4 *)FUN_0040eda4(local_18,local_14);
      uVar5 = *puVar6;
      FUN_004e958c();
      FUN_00404784(local_18,2,uVar5);
      FUN_00bee120(local_14,2);
      bVar13 = false;
      bVar14 = false;
      FUN_00404754(&local_8);
      iVar8 = (**(code **)(*(int *)pWVar4[0x1dc] + 0xf8))();
      if (iVar8 == 1) {
        local_58 = DAT_00f0f74e;
      }
      else {
        local_58 = DAT_00f0f74d;
      }
      if (DAT_00f08192 == '\x06') {
        if (DAT_00f081a3 == '\0') {
          if (DAT_00f081a4 == '\0') {
            uVar12 = 0x400;
          }
          else {
            uVar12 = DAT_00f08dd4;
          }
          local_55 = FUN_00411e40(pWVar4,local_58,uVar12);
          if ((DAT_00f081a5 != '\0') && (iVar8 = FUN_004e9468(), iVar8 != local_276c)) {
            if (DAT_00fb6ed0 == (undefined *)0x0) {
              puVar10 = &DAT_00dac6b4;
            }
            else {
              puVar10 = DAT_00fb6ed0;
            }
            FUN_00bee04c(local_1c,puVar10);
            FUN_00bee148(&local_8,local_1c);
            FUN_00bee120(local_1c,2);
            if (pWVar4[0x1853] == L'\0') {
              pWVar11 = (LPCWSTR)&DAT_00dac6b8;
            }
            else {
              pWVar11 = (LPCWSTR)pWVar4[0x1853];
            }
            if (local_8 == (LPCWSTR)0x0) {
              lpText = (LPCWSTR)&DAT_00dac6b6;
            }
            else {
              lpText = local_8;
            }
            uStackY_1ea0 = 0x4117be;
            MessageBoxW((HWND)0x0,lpText,pWVar11,0x10);
            local_55 = '\0';
            local_57 = DAT_00f0895f;
            ReadCPUID(pWVar4,DAT_00f0895f);
          }
          bVar13 = local_55 != '\0';
        }
        else {
          local_55 = '\x01';
          RefreshParamAxes(pWVar4,0);
          if ((local_57 & 0x20) == 0) {
            local_55 = FUN_00411e40(pWVar4,local_58,
                                    CONCAT22((short)((uint)local_2770 >> 0x10),0xc00));
            bVar13 = local_55 != '\0';
          }
          if ((local_55 != '\0') && ((local_57 & 0x10) == 0)) {
            local_55 = FUN_00411e40(pWVar4,CONCAT31((int3)((uint)local_4e80 >> 8),DAT_00f0f74d),
                                    0xc00);
            bVar14 = local_55 != '\0';
          }
        }
      }
      else {
        local_55 = FUN_00411e40(pWVar4,local_58,uVar7);
        bVar13 = local_55 != '\0';
      }
      if (local_55 == '\0') {
        puVar6 = (undefined4 *)FUN_00404b44(local_28,s_____ReadParam_Failed_____00dac6da);
        FUN_0040fa18(pWVar4,*puVar6,0);
        FUN_00404784(local_28,2);
        ShowForm(pWVar4,DAT_00fb6eec,0);
      }
      else {
        puVar6 = (undefined4 *)FUN_00404b44(local_20,s_Read_Param___OK_00dac6ba);
        FUN_0040fa18(pWVar4,*puVar6,0);
        FUN_00404784(local_20,2);
        (**(code **)(*(int *)pWVar4[0x104] + 0x80))((int *)pWVar4[0x104],1);
        (**(code **)(*(int *)pWVar4[0xfe] + 0x80))((int *)pWVar4[0xfe],1);
        if (bVar13) {
          if (DAT_00f08db8 != 0) {
            FUN_00bde264();
          }
          if (DAT_00f08dbc != 0) {
            FUN_00bde264();
          }
        }
        (**(code **)(*(int *)pWVar4[0xfe] + 0x80))((int *)pWVar4[0xfe],1);
        FUN_00945310(pWVar4[0xfe],0);
        (**(code **)(*(int *)pWVar4[0x19c] + 0x80))((int *)pWVar4[0x19c],1);
        DAT_00f086d2 = 0;
        DAT_00f086d3 = 0;
        if (DAT_00f08192 == '\x06') {
          if (DAT_00f081a3 == '\0') {
            DAT_00dab43c = (uint)DAT_00f08e05;
            if ((DAT_00f081c7 == '\0') || ((DAT_00f08df8 & 0x80) == 0)) {
              DAT_00f081de = 0x67;
            }
            else {
              DAT_00f081de = 0x74;
            }
            DAT_00f08194 = DAT_00f08dea;
            DAT_00f08dd6 = 0x100;
            DAT_00f08dd8 = 0x100;
            DAT_00f08ddc = 0x100;
            DAT_00f08dda = 0;
            FUN_00bde264();
            FUN_00bde264();
            if ((DAT_00f081a5 != '\0') && (FUN_00bde264(), DAT_00f081d9 != '\0')) {
              FUN_00bde264();
              FUN_00bde264();
              DAT_00f08998 = (DAT_00f08df6 & 0xc0) != 0;
            }
            Set_ButtonsP_Active(pWVar4);
            iVar8 = 0;
            do {
              bVar1 = *(byte *)((int)&DAT_00f09118 + iVar8 * 0x10 + 2) & 0x1f;
              if ((bVar1 == 7) || (bVar1 == 0xc)) break;
              iVar8 = iVar8 + 1;
            } while (iVar8 < 8);
          }
          else {
            DAT_00dab43c = (uint)DAT_00f09e05;
            if ((DAT_00f09df6 & 4) == 0) {
              DAT_00f081de = 0x67;
            }
            else {
              DAT_00f081de = 0x74;
            }
            if (bVar14) {
              FUN_00bde264();
              FUN_00bde264();
              DAT_00f08dd6 = 0x180;
              DAT_00f08dda = 0x1e0;
              DAT_00f08ddc = 0x100;
              DAT_00f08dc0 = &DAT_00f0cde8;
              DAT_00f08dc8 = &DAT_00f0cfc8;
              DAT_00f08dd0 = &DAT_00f0cca8;
              FUN_00bde264();
              FUN_00bde264();
              FUN_00bde264();
              DAT_00f08998 = (DAT_00f0c5f4 & 1) != 0;
              Set_ButtonsP_Active(pWVar4);
            }
            puVar6 = (undefined4 *)FUN_00404b44(local_24,s_Read_Param___OK_00dac6ca);
            FUN_0040fa18(pWVar4,*puVar6,0);
            FUN_00404784(local_24,2);
          }
          HideForm(pWVar4);
          DAT_00f089a2 = 1;
          DAT_00f089ab = 0;
          bVar13 = false;
          if (DAT_00f081a3 == '\0') {
            if ((((DAT_00f081a6 != '\0') && ((DAT_00f0818e == 0x11f) != 0xa5ff)) &&
                ((DAT_00f09118._2_1_ & 0x1f) == 2)) && (DAT_00f081a9 == '\0')) {
              DAT_00f081a9 = '\x01';
              _Sspeedbutton_TsSpeedButton_SetInteger_qqrxixi(pWVar4[0x10e],1,0x27);
            }
            if (((DAT_00f081a6 != '\0') && ((DAT_00f0818e == 0x11f) != 0xa5ff)) &&
               (((DAT_00f09118._2_1_ & 0x1f) == 0x17 && (DAT_00f081a9 == '\0')))) {
              DAT_00f081a9 = '\x01';
              _Sspeedbutton_TsSpeedButton_SetInteger_qqrxixi(pWVar4[0x10e],1,0x27);
            }
            if (((DAT_00f08df3 & 1) == 0) &&
               (((bVar13 = true, DAT_00f081ad != '\0' || (DAT_00f081b2 != '\0')) ||
                ((DAT_00f081af != '\0' || (DAT_00f081a6 != '\0')))))) {
              bVar13 = false;
              if (DAT_00f08deb == -0x60) {
                cVar2 = (**(code **)(*(int *)pWVar4[0x196] + 0xf8))();
                if (cVar2 == '\0') {
                  DAT_00f089ab = 1;
                }
                else {
                  Make_AUTO_CFG(pWVar4,pWVar4);
                }
              }
              else {
                iVar8 = 0;
                do {
                  if ((*(byte *)((int)&DAT_00f09118 + iVar8 * 0x10 + 3) & 0xe0) != 0) {
                    bVar13 = true;
                    break;
                  }
                  iVar8 = iVar8 + 1;
                } while (iVar8 < 8);
              }
            }
          }
          else if ((DAT_00f09df3 & 1) == 0) {
            bVar13 = true;
          }
          if ((DAT_00f086d0 >> 5 < 5) && (bVar13)) {
            DAT_00f089aa = 1;
          }
          if (local_57 != 0) {
            ResetBootloader(pWVar4,0x17);
          }
        }
        else {
          HideForm(pWVar4);
          DAT_00f089a2 = 1;
        }
      }
      FUN_00bee120(&local_8,2);
    }
  }
  uVar5 = FUN_0090bf58(*(undefined4 *)PTR_DAT_00f07460,0);
  *in_FS_OFFSET = local_50;
  return uVar5;
}

