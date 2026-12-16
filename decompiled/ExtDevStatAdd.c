/* ExtDevStatAdd @ 0x42bbec */

/* WARNING: Heritage AFTER dead removal. Example location: r0x00fba693 : 0x0042bd8e */
/* WARNING: Restarted to delay deadcode elimination for space: ram */

void ExtDevStatAdd(int param_1,int param_2,char param_3,ushort param_4,char *param_5)

{
  byte bVar1;
  char cVar2;
  ushort uVar3;
  uint uVar4;
  undefined4 *puVar5;
  undefined4 uVar6;
  int iVar7;
  int extraout_EDX;
  uint *puVar8;
  undefined2 extraout_var;
  byte bVar9;
  byte *pbVar10;
  int *piVar11;
  int iVar12;
  uint uVar13;
  undefined4 *in_FS_OFFSET;
  ushort local_108;
  uint *local_f8;
  undefined1 *local_f4;
  byte *local_f0;
  int *local_ec;
  uint local_e8;
  uint local_d8;
  ushort local_ce;
  LARGE_INTEGER local_a4 [2];
  int local_94;
  char local_8d;
  int local_8c;
  undefined4 local_88;
  undefined2 local_78;
  int local_6c;
  undefined1 local_64 [4];
  undefined1 local_60 [4];
  undefined1 local_5c [4];
  undefined1 local_58 [4];
  undefined1 local_54 [4];
  undefined1 local_50 [4];
  undefined1 local_4c [4];
  undefined1 local_48 [4];
  undefined4 local_44;
  undefined1 local_40 [4];
  undefined1 local_3c [4];
  undefined1 local_38 [4];
  undefined1 local_34 [4];
  undefined1 local_30 [4];
  undefined1 local_2c [4];
  undefined1 local_28 [4];
  undefined4 local_24;
  undefined4 local_20;
  undefined4 local_1c;
  undefined1 local_18 [4];
  undefined1 local_14 [4];
  undefined1 local_10 [4];
  undefined1 local_c [4];
  undefined4 local_8;
  
  local_8d = param_3;
  local_8c = param_2;
  FUN_00bdea28(&DAT_00db6774);
  local_78 = 0xc;
  FUN_004047d8(&local_8);
  local_6c = local_6c + 2;
  local_78 = 0x24;
  FUN_004047d8(local_c);
  local_6c = local_6c + 2;
  local_78 = 0x30;
  FUN_004047d8(local_10);
  local_6c = local_6c + 2;
  local_78 = 0x18;
  FUN_007e45b0();
  FUN_00bde264();
  if ((local_8c == DAT_00f08b84) && (DAT_00f08192 == '\x06')) {
    if ((local_8d == '\x01') && (DAT_00fba694 == -0x5b)) {
      bVar1 = DAT_00fba692 >> 2 | (DAT_00fba693 >> 7) << 6;
      uVar4 = (uint)DAT_00fba692;
      bVar9 = (byte)(uVar4 & 3);
      if ((DAT_00f081e8 != bVar1) || (bVar9 != DAT_00f081e7)) {
        DAT_00f081e7 = bVar9;
        DAT_00f081e8 = bVar1;
        ShowBooleanLEDs(param_1,bVar9 & 1,*(undefined4 *)(param_1 + 0x3578));
        ShowBooleanLEDs(param_1,(int)(uVar4 & 3) >> 1,*(undefined4 *)(param_1 + 0x357c));
        local_78 = 0x18;
        iVar12 = 0;
        puVar5 = (undefined4 *)(param_1 + 0x3584);
        do {
          ShowBooleanLEDs(param_1,(int)(uint)bVar1 >> ((byte)iVar12 & 0x1f) & 0xffffff01,*puVar5);
          iVar12 = iVar12 + 1;
          puVar5 = puVar5 + 1;
        } while (iVar12 < 7);
      }
      if (*(int *)(param_1 + 0x35a4) != 0) {
        if ((DAT_00fba693 & 0x10) == 0) {
          FUN_004e5d8c(*(undefined4 *)(param_1 + 0x35a4),0,0x808080);
        }
        else {
          FUN_004e5d8c(*(undefined4 *)(param_1 + 0x35a4),&DAT_00fba602,0xff);
        }
      }
    }
    if (local_8d == '\x01') {
      FUN_00bde264();
    }
  }
  cVar2 = (**(code **)(**(int **)(param_1 + 0xbe4) + 0xf8))();
  if (((cVar2 != '\0') && (DAT_00f0897d == '\0')) && (4 < DAT_00f086d0 >> 5)) {
    uVar4 = (**(code **)(**(int **)(param_1 + 0xbcc) + 0xf8))();
    (**(code **)(**(int **)(param_1 + 0xbcc) + 0xfc))(*(int **)(param_1 + 0xbcc),uVar4 ^ 1);
    DAT_00f0897d = '\x01';
    DAT_00f0897c = '\x01';
    cVar2 = (**(code **)(**(int **)(param_1 + 0xbcc) + 0xf8))();
    iVar12 = *(int *)(_MainForm + 0x478);
    local_78 = 0x6c;
    puVar5 = (undefined4 *)FUN_00bedf20(local_14,s_AutoPoll_ON_00dad82f);
    local_6c = local_6c + 1;
    piVar11 = *(int **)(iVar12 + 0x2a8);
    (**(code **)(*piVar11 + 0x38))(piVar11,*puVar5);
    local_6c = local_6c + -1;
    FUN_00bee120(local_14,2);
    DAT_00f08980 = cVar2 != '\0';
  }
  if ((DAT_00f0897c != '\0') && (local_8c == DAT_00f08b84)) {
    if (DAT_00f08192 == '\x06') {
      if (local_8d == '\x01') {
        InfoBtnClick(param_1,&DAT_00fba695,1);
        DAT_00f0897e = 0;
      }
      if (local_8d == '\f') {
        FUN_00bde264();
        InfoBtnClick(param_1,param_5,3);
        InfoBtnClick(param_1,param_5 + 0x10,2);
        FUN_00bde264();
        local_78 = 0x18;
        iVar12 = 0;
        pbVar10 = &DAT_00f081e9;
        do {
          bVar1 = (byte)local_108;
          local_108 = local_108 >> 4;
          *pbVar10 = bVar1 & 0xf;
          iVar12 = iVar12 + 1;
          pbVar10 = pbVar10 + 1;
        } while (iVar12 < 4);
        ShowSpeedButtonsLEDs(param_1,param_1 + 0x6f59);
      }
    }
    if (DAT_00f0897d != '\0') {
      cVar2 = _Sspinedit_TsSpinEdit_GetValue_qqrv(*(undefined4 *)(param_1 + 0x750));
      local_78 = 0x18;
      local_ce = param_4;
      if ((local_8d == cVar2) || (cVar2 == '\0')) {
        QueryPerformanceFrequency(local_a4);
        FUN_004111bc();
        uVar3 = _Sspinedit_TsSpinEdit_GetValue_qqrv(*(undefined4 *)(param_1 + 0x754));
        iVar12 = _Sspinedit_TsSpinEdit_GetValue_qqrv(*(undefined4 *)(param_1 + 0x758));
        if (extraout_EDX != 0 || iVar12 != 0) {
          local_ce = _Sspinedit_TsSpinEdit_GetValue_qqrv(*(undefined4 *)(param_1 + 0x758));
        }
        if ((uint)param_4 < (uint)uVar3 + (uint)local_ce) {
          local_ce = param_4 - uVar3;
        }
        local_78 = 0x18;
        iVar12 = 0;
        piVar11 = (int *)(param_1 + 0x5f64);
        do {
          if (*piVar11 != 0) {
            uVar4 = 0;
            local_78 = 0x18;
            if (piVar11[0x20] != 0) {
              uVar4 = _Sspinedit_TsSpinEdit_GetValue_qqrv(piVar11[0x20]);
            }
            puVar8 = (uint *)(param_5 + (uVar4 & 0xffff));
            uVar6 = (**(code **)(*(int *)*piVar11 + 0xf8))();
            switch(uVar6) {
            case 1:
              local_d8 = (uint)(byte)*puVar8;
              break;
            case 2:
              local_d8 = (uint)(ushort)*puVar8;
              break;
            case 3:
              local_d8 = *puVar8;
              break;
            case 4:
              local_d8 = (uint)(char)(byte)*puVar8;
              break;
            case 5:
              local_d8 = (uint)(short)(ushort)*puVar8;
              break;
            case 6:
              local_d8 = *puVar8;
            }
            iVar7 = (**(code **)(*(int *)*piVar11 + 0xf8))();
            if (((iVar7 != 0) && (piVar11[0x10] != 0)) && (piVar11[0x30] != 0)) {
              iVar7 = (**(code **)(*(int *)piVar11[0x10] + 0xf8))();
              if (iVar7 == 0) {
                local_78 = 0x78;
                puVar5 = (undefined4 *)FUN_0040fd9c(local_18,local_d8);
                local_6c = local_6c + 1;
                FUN_009450f4(piVar11[0x30],*puVar5);
                local_6c = local_6c + -1;
                FUN_00bee120(local_18,2);
              }
              else if (iVar7 == 1) {
                iVar7 = (**(code **)(*(int *)*piVar11 + 0xf8))();
                if (iVar7 == 1) {
                  local_78 = 0x84;
                  uVar6 = FUN_00404754(&local_1c);
                  local_6c = local_6c + 1;
                  FUN_007e0768(local_d8,1,uVar6);
                  FUN_009450f4(piVar11[0x30],local_1c);
                  local_6c = local_6c + -1;
                  FUN_00bee120(&local_1c,2);
                }
                else if (iVar7 == 2) {
                  local_78 = 0x90;
                  uVar6 = FUN_00404754(&local_20);
                  local_6c = local_6c + 1;
                  FUN_007e0768(local_d8,4,uVar6);
                  FUN_009450f4(piVar11[0x30],local_20);
                  local_6c = local_6c + -1;
                  FUN_00bee120(&local_20,2);
                }
                else if (iVar7 == 3) {
                  local_78 = 0x9c;
                  uVar6 = FUN_00404754(&local_24);
                  local_6c = local_6c + 1;
                  FUN_007e0784(8,uVar6);
                  FUN_009450f4(piVar11[0x30],local_24);
                  local_6c = local_6c + -1;
                  FUN_00bee120(&local_24,2);
                }
              }
              else if (iVar7 == 2) {
                local_78 = 0xa8;
                FUN_004047d8(local_28);
                local_6c = local_6c + 2;
                FUN_00404c00();
                puVar5 = (undefined4 *)FUN_004069fc(local_2c,local_28);
                local_6c = local_6c + 1;
                FUN_009450f4(piVar11[0x30],*puVar5);
                local_6c = local_6c + -1;
                FUN_00bee120(local_2c,2);
                local_6c = local_6c + -2;
                FUN_00404784(local_28,2);
              }
            }
          }
          iVar12 = iVar12 + 1;
          piVar11 = piVar11 + 1;
        } while (iVar12 < 0xc);
        cVar2 = (**(code **)(**(int **)(param_1 + 0x744) + 0xf8))();
        if (((cVar2 == '\0') || (iVar12 = FUN_00bde75c(), iVar12 != 0)) || (DAT_00f08980 != '\0')) {
          local_78 = 0xb4;
          uVar6 = FUN_004047d8(local_30);
          local_6c = local_6c + 2;
          FUN_00480120(param_5 + uVar3,CONCAT22(extraout_var,local_ce),uVar6);
          FUN_00bed380(local_c,local_30);
          local_6c = local_6c + -2;
          FUN_00404784(local_30,2);
          iVar12 = *(int *)(_MainForm + 0x478);
          local_78 = 0xc0;
          puVar5 = (undefined4 *)FUN_004069fc(local_34,local_c);
          local_6c = local_6c + 1;
          piVar11 = *(int **)(iVar12 + 0x2a8);
          (**(code **)(*piVar11 + 0x38))(piVar11,*puVar5);
          local_6c = local_6c + -1;
          FUN_00bee120(local_34,2);
          DAT_00f08980 = '\0';
        }
        FUN_00bde264();
      }
    }
  }
  if ((local_8d == '\b') && (local_8c == DAT_00f08b84)) {
    local_78 = 0xcc;
    FUN_00404b44(local_38,&DAT_00dad842);
    local_6c = local_6c + 2;
    FUN_00bed368(local_c,local_38);
    local_6c = local_6c + -2;
    FUN_00404784(local_38,2);
    if (*param_5 == '7') {
      FUN_00bde264();
    }
    if (*param_5 == '\x05') {
      DAT_00dab610 = DAT_00dab610 + 1;
      if (DAT_00f08985 != '\0') {
        iVar12 = 0;
        do {
          local_78 = 0x18;
          cVar2 = param_5[iVar12 + 1];
          FUN_00bde264();
          Set_LED_State(param_1,iVar12,cVar2);
          iVar12 = iVar12 + 1;
        } while (iVar12 < 8);
      }
      piVar11 = &DAT_00f10e9c;
      local_e8 = 0;
      local_f8 = &DAT_00dab618;
      local_f4 = &DAT_00dab440;
      local_f0 = &DAT_00f086d7;
      local_ec = &DAT_00dab638;
      do {
        local_94 = *piVar11;
        uVar13 = (uint)(byte)param_5[local_e8 + 0x11];
        local_78 = 0x18;
        *local_ec = *local_ec + uVar13;
        uVar4 = DAT_00dab610 & 0x8000000f;
        if ((int)uVar4 < 0) {
          uVar4 = (uVar4 - 1 | 0xfffffff0) + 1;
        }
        if (uVar4 == 0) {
          iVar12 = *local_ec;
          if (iVar12 < 0) {
            iVar12 = iVar12 + 0xf;
          }
          ShowSheetsButtons(param_1,CONCAT31((int3)((uint)local_ec >> 8),(byte)local_e8),iVar12 >> 4
                           );
          *local_ec = 0;
        }
        if ((local_94 != 0) && (*(char *)(local_94 + 0x3ac) == '\0')) {
          if (uVar13 == 0) {
            local_78 = 0xe4;
            puVar5 = (undefined4 *)FUN_00bedf20(local_48,s_No_polling_00dad846);
            local_6c = local_6c + 1;
            FUN_009450f4(*(undefined4 *)(local_94 + 0x3a4),*puVar5);
            local_6c = local_6c + -1;
            FUN_00bee120(local_48,2);
            *(undefined1 *)(local_94 + 0x3ad) = 1;
          }
          else {
            local_78 = 0xd8;
            uVar6 = FUN_00404754(local_3c);
            local_6c = local_6c + 1;
            FUN_007e05a8(uVar13 - 1,uVar6);
            uVar6 = FUN_00404754(&local_44);
            local_6c = local_6c + 1;
            FUN_00bedf20(local_40,&DAT_00dad843);
            local_6c = local_6c + 1;
            FUN_00bee170(local_3c,local_40,uVar6);
            FUN_009450f4(*(undefined4 *)(local_94 + 0x3a4),local_44);
            local_6c = local_6c + -1;
            FUN_00bee120(&local_44,2);
            local_6c = local_6c + -1;
            FUN_00bee120(local_40,2);
            local_6c = local_6c + -1;
            FUN_00bee120(local_3c,2);
            *(undefined1 *)(local_94 + 0x3ad) = 0;
          }
          if ((*(char *)(local_94 + 0x3ac) == '\0') && (*(char *)(local_94 + 0x3ad) == '\0')) {
            FUN_0047bcd0(local_94,uVar13 + 1);
          }
          if ((*local_f0 < uVar13) && (DAT_00dab614 < DAT_00f086df)) {
            DAT_00dab614 = DAT_00dab614 + 1;
            *local_f4 = 1;
            FUN_00921ae4(*(undefined4 *)(param_1 + 0x6cc),CONCAT31((int3)((uint)local_f0 >> 8),1));
            FUN_00944fb4(*(undefined4 *)(local_94 + 0x398),1);
          }
        }
        if (((DAT_00f086d4 != 0) && (DAT_00f086d4 <= uVar13)) && (uVar13 != *local_f8)) {
          *local_f8 = uVar13;
          if ((1 << ((byte)local_e8 & 0x1f) & (uint)DAT_00f086d5) != 0) {
            DAT_00f086d5 = DAT_00f086d5 & ~('\x01' << ((byte)local_e8 & 0x1f));
            local_78 = 0xf0;
            FUN_00404b44(local_4c,s__________________________________00dad851);
            local_6c = local_6c + 2;
            FUN_00bed368(&local_8,local_4c);
            local_6c = local_6c + -2;
            FUN_00404784(local_4c,2);
            btnExtDevStatClick(param_1,local_8,local_e8 & 0xff);
          }
          local_78 = 0xfc;
          FUN_007e45b0();
          FUN_00404754(local_50);
          local_6c = local_6c + 1;
          FUN_007e55c0();
          uVar6 = FUN_00404754(local_58);
          local_6c = local_6c + 1;
          FUN_00bedf20(local_54,&DAT_00dad874);
          local_6c = local_6c + 1;
          FUN_00bee170(local_50,local_54,uVar6);
          uVar6 = FUN_00404754(local_5c);
          local_6c = local_6c + 1;
          FUN_007e05a8(uVar13 - 1,uVar6);
          uVar6 = FUN_00404754(local_60);
          local_6c = local_6c + 1;
          FUN_00bee170(local_58,local_5c,uVar6);
          FUN_0040eda4(local_64,local_60);
          local_6c = local_6c + 2;
          FUN_00bed368(&local_8,local_64);
          local_6c = local_6c + -2;
          FUN_00404784(local_64,2);
          local_6c = local_6c + -1;
          FUN_00bee120(local_60,2);
          local_6c = local_6c + -1;
          FUN_00bee120(local_5c,2);
          local_6c = local_6c + -1;
          FUN_00bee120(local_58,2);
          local_6c = local_6c + -1;
          FUN_00bee120(local_54,2);
          local_6c = local_6c + -1;
          FUN_00bee120(local_50,2);
          btnExtDevStatClick(param_1,local_8,local_e8 & 0xff);
        }
        local_e8 = local_e8 + 1;
        local_f8 = local_f8 + 1;
        local_f4 = local_f4 + 1;
        local_f0 = local_f0 + 1;
        local_ec = local_ec + 1;
        piVar11 = piVar11 + 1;
      } while ((int)local_e8 < 8);
    }
  }
  local_6c = local_6c + -2;
  FUN_00404784(local_10,2);
  local_6c = local_6c + -2;
  FUN_00404784(local_c,2);
  local_6c = local_6c + -2;
  FUN_00404784(&local_8,2);
  *in_FS_OFFSET = local_88;
  return;
}

