/* sub_41015c @ 0x41015c */

void FUN_0041015c(undefined4 param_1,byte param_2)

{
  int *piVar1;
  bool bVar2;
  bool bVar3;
  char cVar4;
  int iVar5;
  undefined4 uVar6;
  undefined4 *puVar7;
  int iVar8;
  undefined4 *in_FS_OFFSET;
  bool bVar9;
  undefined1 local_4e9c [10000];
  undefined local_278c [2256];
  undefined4 uStackY_1ebc;
  undefined *puStackY_1eb8;
  undefined *puStackY_1eb4;
  undefined4 *puStackY_1eb0;
  undefined1 *puVar10;
  char local_77;
  ushort local_76;
  byte local_71;
  undefined4 local_70;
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
  undefined4 local_c;
  int local_8;
  
  iVar8 = 4;
  do {
    iVar5 = iVar8;
    iVar8 = iVar5 + -1;
  } while (iVar5 + -1 != 0);
  local_8 = iVar5;
  FUN_00bdea28(&DAT_00db0100);
  local_77 = '\0';
  FUN_004047d8(&local_8);
  local_71 = param_2 & 0xf;
  uVar6 = FUN_00404754(&local_c);
  FUN_00945098(*(undefined4 *)(iVar5 + 0x3cc),uVar6);
  FUN_007e07a4(local_c);
  FUN_00bee120(&local_c,2);
  if (DAT_00f08b84 != 0) {
    ShowForm(iVar5,DAT_00fb6f38,0);
    puVar7 = (undefined4 *)FUN_00404b44(local_10,s_WriteParam___Start_00dac577);
    FUN_0040fa18(iVar5,*puVar7,1);
    FUN_00404784(local_10,2);
    FUN_0040fc38(iVar5);
    uVar6 = FUN_00404754(local_14);
    FUN_00945098(*(undefined4 *)(iVar5 + 0x400),uVar6);
    puVar7 = (undefined4 *)FUN_0040eda4(local_18,local_14);
    uVar6 = *puVar7;
    puStackY_1eb0 = (undefined4 *)0x410297;
    FUN_004e958c();
    FUN_00404784(local_18,2,uVar6);
    FUN_00bee120(local_14,2);
    uVar6 = FUN_00404754(local_1c);
    FUN_00945098(*(undefined4 *)(iVar5 + 0x404),uVar6);
    puVar7 = (undefined4 *)FUN_0040eda4(local_20,local_1c);
    uVar6 = *puVar7;
    puStackY_1eb0 = (undefined4 *)0x4102ee;
    local_76 = FUN_004e958c();
    FUN_00404784(local_20,2,uVar6);
    FUN_00bee120(local_1c,2);
    RefreshParamAxes(iVar5,0);
    if (DAT_00f08192 == '\x06') {
      local_76 = DAT_00f08dd4;
      local_77 = ' ';
    }
    else {
      puStackY_1eb0 = (undefined4 *)DAT_00f08db8;
      puStackY_1eb4 = local_278c;
      puStackY_1eb8 = (undefined *)0x410351;
      FUN_00bde264();
    }
    iVar8 = (**(code **)(**(int **)(iVar5 + 0x770) + 0xf8))();
    bVar9 = iVar8 != 1;
    cVar4 = DAT_00f0f74f;
    if (!bVar9) {
      cVar4 = DAT_00f0f750;
    }
    local_77 = local_77 + cVar4;
    if (DAT_00f08192 == '\x06') {
      puStackY_1eb0 = (undefined4 *)DAT_00f08db8;
      puStackY_1eb4 = local_278c;
      puStackY_1eb8 = (undefined *)0x4103a5;
      FUN_00bde264();
      if (DAT_00f081a3 == '\0') {
        DAT_00f0897b = '\x01';
      }
      else {
        puStackY_1eb4 = local_4e9c;
        local_76 = DAT_00f08dd4;
        puStackY_1eb0 = (undefined4 *)&DAT_00f0c5e8;
        DAT_00f0897b = '\0';
        puStackY_1eb8 = (undefined *)0x4103d8;
        FUN_00bde264();
      }
      if (DAT_00f0897b != '\0') {
        puStackY_1eb0 = &DAT_00f08b5e;
        puStackY_1eb4 = (undefined *)(uint)DAT_00f08dd4;
        puStackY_1eb8 = local_278c;
        uStackY_1ebc = 0x410408;
        FUN_004e9a58();
        puStackY_1eb0 = &DAT_00f08b5e;
        puStackY_1eb4 = (undefined *)0xc00;
        puStackY_1eb8 = local_4e9c;
        uStackY_1ebc = 0x410423;
        FUN_004e9a58();
      }
    }
    bVar2 = true;
    bVar3 = false;
    puStackY_1eb0 = (undefined4 *)local_278c;
    puStackY_1eb4 = &DAT_00fbae9a;
    DAT_00f08984 = '\0';
    puStackY_1eb8 = (undefined *)0x410458;
    FUN_00bde264();
    uVar6 = FUN_00404754(local_24);
    FUN_007e05a8(DAT_00f08dd4,uVar6);
    puVar10 = local_24;
    puStackY_1eb0 = (undefined4 *)0x410486;
    uVar6 = FUN_00404754(local_28);
    FUN_00bee540(s_SIZE_OF_PAR__00dac58a,puVar10,uVar6);
    puVar7 = (undefined4 *)FUN_0040eda4(local_2c,local_28);
    FUN_0040fa18(iVar5,*puVar7,1);
    FUN_00404784(local_2c,2);
    FUN_00bee120(local_28,2);
    FUN_00bee120(local_24,2);
    iVar8 = 0;
    if ((param_2 & 0x20) == 0) {
      puStackY_1eb0 = (undefined4 *)0x4104fb;
      FUN_004e525c(local_77,0,local_76);
      DAT_00f08984 = '\x01';
      puStackY_1eb0 = (undefined4 *)0x410509;
      Sleep(0x3c);
      iVar8 = FUN_0040fde4(iVar5);
      if (iVar8 == -1) {
        bVar2 = false;
        bVar3 = true;
        local_71 = 0;
      }
    }
    if ((-1 < iVar8) || (local_71 != 0)) {
      if (iVar8 == 1) {
        bVar2 = false;
      }
      if (((DAT_00f08192 == '\x06') && (DAT_00f081a3 != '\0')) && ((param_2 & 0x10) == 0)) {
        puStackY_1eb0 = (undefined4 *)local_4e9c;
        puStackY_1eb4 = &DAT_00fbae9a;
        puStackY_1eb8 = (undefined *)0x410573;
        FUN_00bde264();
        uVar6 = FUN_00404754(local_30);
        FUN_007e05a8(0xc00,uVar6);
        puVar10 = local_30;
        puStackY_1eb0 = (undefined4 *)0x41059f;
        uVar6 = FUN_00404754(local_34);
        FUN_00bee540(s_sizeof_PROFILE___00dac598,puVar10,uVar6);
        puVar7 = (undefined4 *)FUN_0040eda4(local_38,local_34);
        FUN_0040fa18(iVar5,*puVar7,1);
        FUN_00404784(local_38,2);
        FUN_00bee120(local_34,2);
        FUN_00bee120(local_30,2);
        puStackY_1eb0 = (undefined4 *)0x410627;
        cVar4 = FUN_004e525c(local_77,(ushort)local_71 * 0xc00 + DAT_00f08dd4,0xc00);
        if (cVar4 != '\0') {
          puStackY_1eb0 = (undefined4 *)0x410632;
          Sleep(0x14);
          puVar7 = (undefined4 *)FUN_00404b44(local_3c,s_LongTransferWrite___OK_00dac5aa);
          FUN_0040fa18(iVar5,*puVar7,1);
          FUN_00404784(local_3c,2);
          iVar8 = FUN_0040fde4(iVar5);
          if (iVar8 == 1) {
            bVar2 = false;
          }
          else if (iVar8 < 0) {
            bVar3 = true;
            bVar2 = false;
          }
        }
        if (local_71 != 0) {
          bVar9 = false;
          bVar2 = false;
        }
      }
    }
    if (DAT_00f08192 == '\x06') {
      if ((bVar2) || (bVar3)) {
        if (bVar2) {
          FUN_0040eda4(local_40,&DAT_00fb6ebc);
          FUN_00bed380(&local_8,local_40);
          FUN_00404784(local_40,2);
        }
        iVar8 = *(int *)(_MainForm + 0x478);
        puVar7 = (undefined4 *)FUN_004069fc(local_44,&local_8);
        piVar1 = *(int **)(iVar8 + 0x2a8);
        (**(code **)(*piVar1 + 0x38))(piVar1,*puVar7);
        FUN_00bee120(local_44,2);
        puVar7 = (undefined4 *)FUN_0040eda4(local_48,&DAT_00fb670c);
        FUN_004ab7cc(*(undefined4 *)PTR__Form6_00f06ea4,*puVar7,local_8);
        FUN_00404784(local_48,2);
        DAT_00f08984 = '\0';
      }
      if (DAT_00f08984 != '\0') {
        ShowForm(iVar5,DAT_00fb6f44,1000);
      }
      bVar9 = true;
    }
    if (bVar9) {
      DAT_00f08967 = 1;
      FUN_00921ae4(*(undefined4 *)(iVar5 + 0x634),0);
      FUN_00921af4(*(undefined4 *)(iVar5 + 0x634),5000);
      FUN_00921ae4(*(undefined4 *)(iVar5 + 0x634),1);
    }
    puVar7 = (undefined4 *)FUN_00404b44(local_4c,s_WriteParam___End_00dac5c2);
    FUN_0040fa18(iVar5,*puVar7,0);
    FUN_00404784(local_4c,2);
  }
  FUN_00404784(&local_8,2);
  *in_FS_OFFSET = local_70;
  return;
}

