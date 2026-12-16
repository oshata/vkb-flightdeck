/* sub_42a464 @ 0x42a110 */

/* WARNING: Globals starting with '_' overlap smaller symbols at the same address */

void __stdcall btnReportClick(void)

{
  char cVar1;
  char cVar2;
  int iVar3;
  undefined4 uVar4;
  undefined4 *puVar5;
  uint uVar6;
  int iVar7;
  undefined2 uVar8;
  undefined2 extraout_var;
  undefined2 extraout_var_00;
  undefined2 extraout_var_01;
  int iVar9;
  undefined4 *in_FS_OFFSET;
  char cStackY_10094;
  undefined2 uStackY_10093;
  undefined2 uStackY_10091;
  int iStackY_1008f;
  undefined2 uStackY_1008b;
  undefined1 auStackY_10074 [61380];
  undefined4 uStackY_10b0;
  undefined *puStackY_10ac;
  char *pcStackY_10a8;
  int local_70;
  undefined4 local_68;
  undefined4 local_64;
  undefined1 local_60;
  undefined4 local_5c;
  undefined2 local_4c;
  int local_40;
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
  undefined4 local_c;
  int local_8;
  
  iVar7 = 0x10;
  do {
    iVar3 = iVar7;
    iVar7 = iVar3 + -1;
  } while (iVar3 + -1 != 0);
  local_8 = iVar3;
  FUN_00bdea28(&DAT_00db5ff8);
  local_68 = DAT_00dab604;
  local_64 = DAT_00dab608;
  local_60 = DAT_00dab60c;
  local_4c = 0x24;
  uVar4 = FUN_00404754(&local_c);
  local_40 = local_40 + 1;
  FUN_00945098(*(undefined4 *)(iVar3 + 0x3cc),uVar4);
  FUN_007e07a4(local_c);
  local_40 = local_40 + -1;
  FUN_00bee120(&local_c,2);
  local_4c = 0x30;
  FUN_004047d8(&local_8);
  local_40 = local_40 + 2;
  cVar1 = (char)DAT_00f086a0;
  if (DAT_00f08192 == '\x06') {
    local_4c = 0x3c;
    FUN_004047d8(local_10);
    local_40 = local_40 + 2;
    if (DAT_00f081a3 == '\0') {
      local_4c = 0x60;
      iVar9 = DAT_00f086a0 * 0x10;
      iVar7 = DAT_00f086a0 * 4;
      uVar4 = FUN_004047d8(local_18);
      local_40 = local_40 + 2;
      FUN_006d6258(iVar3,*(byte *)((int)&DAT_00f09118 + iVar9 + 2) & 0x1f,uVar4);
      FUN_00bed368(local_10,local_18);
      local_40 = local_40 + -2;
      FUN_00404784(local_18,2);
      uVar8 = *(undefined2 *)(&DAT_00f09118 + iVar7);
    }
    else {
      local_4c = 0x54;
      iVar7 = DAT_00f086a0 * 0x18;
      iVar9 = DAT_00f086a0 * 6;
      uVar4 = FUN_004047d8(local_14);
      local_40 = local_40 + 2;
      FUN_006d6258(iVar3,*(byte *)((int)&DAT_00f09e36 + iVar7 + 2) & 0x1f,uVar4);
      FUN_00bed368(local_10,local_14);
      local_40 = local_40 + -2;
      FUN_00404784(local_14,2);
      uVar8 = *(undefined2 *)(&DAT_00f09e36 + iVar9);
    }
    if (DAT_00f08b84 != 0) {
      ShowForm(iVar3,DAT_00fb6e2c,0);
      local_4c = 0x6c;
      puVar5 = (undefined4 *)FUN_00404b44(local_1c,s_ExtDev_Firmware_Load___Start_00dad786);
      local_40 = local_40 + 2;
      FUN_0040fa18(iVar3,*puVar5,1);
      local_40 = local_40 + -2;
      FUN_00404784(local_1c,2);
      cStackY_10094 = cVar1;
      uStackY_10093 = uVar8;
      uVar6 = (**(code **)(**(int **)(iVar3 + 0xa60) + 0xf8))();
      if (uVar6 < 5) {
        iVar7 = (**(code **)(**(int **)(iVar3 + 0xa60) + 0xf8))();
        uStackY_10091 = CONCAT11(uStackY_10091._1_1_,local_38[iVar7 + -0x30]);
      }
      else if (uVar6 == 5) {
        pcStackY_10a8 = auStackY_10074;
        puStackY_10ac = (undefined *)0x42a353;
        iStackY_1008f = FUN_004e9468();
        uStackY_10091 = 5;
        uStackY_1008b = 0x400;
        local_70 = iStackY_1008f;
      }
      pcStackY_10a8 = &cStackY_10094;
      puStackY_10ac = &DAT_00fbae9a;
      uStackY_10b0 = 0x42a38f;
      FUN_00bde264();
      pcStackY_10a8 = (char *)0x42a3a4;
      cVar2 = FUN_004e525c(0x28,0,0x10);
      if (cVar2 != '\0') {
        pcStackY_10a8 = (char *)0x42a3be;
        FUN_0040fae8(iVar3,&DAT_00fbae9a,CONCAT22(extraout_var,0x10));
        cVar2 = FUN_004e4de8(&DAT_00fbaa80,CONCAT22(extraout_var_01,DAT_00f0819e));
        if (cVar2 != '\0') {
          pcStackY_10a8 = (char *)0x42a3e9;
          FUN_0040fae8(iVar3,&DAT_00fbaa80,CONCAT22(extraout_var_00,0x10));
          if (_DAT_00fbaa81 == &PTR_PTR_0088a55a) {
            if (DAT_00fbaa85 == cVar1) {
              iVar7 = (**(code **)(**(int **)(iVar3 + 0xa60) + 0xf8))();
              if (iVar7 == 0) {
                local_4c = 0x78;
                FUN_0040eda4(local_20,&DAT_00fb6e64);
                local_40 = local_40 + 2;
                FUN_00bed368(&local_8,local_20);
                local_40 = local_40 + -2;
                FUN_00404784(local_20,2);
              }
              else if (iVar7 == 1) {
                local_4c = 0x84;
                FUN_0040eda4(local_24,&DAT_00fb6e1c);
                local_40 = local_40 + 2;
                FUN_00bed368(&local_8,local_24);
                local_40 = local_40 + -2;
                FUN_00404784(local_24,2);
              }
              else if ((((2 < iVar7 - 2U) && (iVar7 - 2U == 3)) && (DAT_00fbaa88 == local_70)) &&
                      (DAT_00fbaa8c == 0x400)) {
                pcStackY_10a8 = (char *)0x55;
                puStackY_10ac = &DAT_00fbae9a;
                uStackY_10b0 = 0x42a4c6;
                FUN_00bde42f();
                pcStackY_10a8 = (char *)0x42a4d0;
                Sleep(0xf);
                local_4c = 0x90;
                FUN_00404b44(local_28,s_Command_5_Done_00dad7a3);
                local_40 = local_40 + 2;
                FUN_00bed368(&local_8,local_28);
                local_40 = local_40 + -2;
                FUN_00404784(local_28,2);
              }
              local_4c = 0x9c;
              puVar5 = (undefined4 *)FUN_004069fc(local_2c,&local_8);
              local_40 = local_40 + 1;
              ShowForm(iVar3,*puVar5,0);
              local_40 = local_40 + -1;
              FUN_00bee120(local_2c,2);
            }
            else {
              FUN_00933928(DAT_00fb6e14);
            }
          }
          else {
            local_4c = 0xa8;
            FUN_0040eda4(local_30,&DAT_00fb6e60);
            local_40 = local_40 + 2;
            FUN_00bed368(&local_8,local_30);
            local_40 = local_40 + -2;
            FUN_00404784(local_30,2);
            local_4c = 0xb4;
            puVar5 = (undefined4 *)FUN_004069fc(local_34,&local_8);
            local_40 = local_40 + 1;
            ShowForm(iVar3,*puVar5,0);
            local_40 = local_40 + -1;
            FUN_00bee120(local_34,2);
            local_4c = 0xc0;
            puVar5 = (undefined4 *)FUN_004069fc(local_38,&local_8);
            local_40 = local_40 + 1;
            FUN_00933928(*puVar5);
            local_40 = local_40 + -1;
            FUN_00bee120(local_38,2);
          }
        }
      }
    }
    local_40 = local_40 + -2;
    FUN_00404784(local_10,2);
  }
  local_4c = 0x18;
  local_40 = local_40 + -2;
  FUN_00404784(&local_8,2);
  *in_FS_OFFSET = local_5c;
  return;
}

