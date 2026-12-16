/* btnWriteParamClick @ 0x4134f8 */

void btnWriteParamClick(undefined4 param_1,undefined4 param_2)

{
  undefined1 *puVar1;
  int iVar2;
  char cVar3;
  int iVar4;
  undefined4 *puVar5;
  undefined4 uVar6;
  undefined2 extraout_var;
  undefined4 *in_FS_OFFSET;
  undefined1 local_2780 [3072];
  undefined1 local_1b80 [984];
  undefined4 uStackY_17a8;
  undefined2 *puStackY_17a4;
  undefined1 *puStackY_17a0;
  undefined1 *puVar7;
  uint local_70;
  char local_6a;
  undefined1 local_69;
  undefined4 local_68;
  undefined2 local_58;
  int local_4c;
  undefined4 local_44;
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
  undefined4 local_8;
  
  iVar2 = 2;
  do {
    iVar4 = iVar2;
    iVar2 = iVar4 + -1;
  } while (iVar4 + -1 != 0);
  local_8 = param_2;
  FUN_00bdea28(&DAT_00db0b2c);
  local_4c = 1;
  FUN_00bedf60(&local_8,&local_8);
  local_4c = local_4c + 1;
  local_69 = (DAT_00f08192 == '\x06' & DAT_00f0897b) != 0;
  local_58 = 0x18;
  FUN_00404754(&local_c);
  local_4c = local_4c + 1;
  local_6a = '\x01';
  local_58 = 0x24;
  FUN_00bedf20(local_10,&DAT_00dac8d3);
  local_4c = local_4c + 1;
  FUN_00bee200(&local_8,local_10);
  local_4c = local_4c + -1;
  FUN_00bee120(local_10,2);
  local_70 = (uint)DAT_00f08dd4;
  local_58 = 0xc;
  if ((DAT_00f08192 == '\x06') && (DAT_00f081a3 != '\0')) {
    local_70 = DAT_00f08dd4 + 0xc00;
  }
  cVar3 = FUN_00724868(local_2780,&local_70,local_69);
  if (cVar3 == '\0') {
    local_58 = 0x60;
    uVar6 = FUN_00404754(local_40);
    local_4c = local_4c + 1;
    FUN_007e05a8(local_70,uVar6);
    puVar7 = local_40;
    puStackY_17a0 = (undefined1 *)0x413a12;
    puStackY_17a0 = (undefined1 *)FUN_00404754(local_3c);
    local_4c = local_4c + 1;
    puStackY_17a4 = (undefined2 *)0x413a23;
    FUN_00bedf20(local_38,&DAT_00dac941);
    puVar1 = puStackY_17a0;
    local_4c = local_4c + 1;
    puStackY_17a0 = (undefined1 *)0x413a34;
    FUN_00bee170(&DAT_00fb6e98,local_38,puVar1);
    puStackY_17a0 = local_3c;
    puStackY_17a4 = (undefined2 *)0x413a40;
    uVar6 = FUN_00404754(&local_44);
    local_4c = local_4c + 1;
    FUN_00bee170(puStackY_17a0,puVar7,uVar6);
    ShowForm(iVar4,local_44,0);
    local_4c = local_4c + -1;
    FUN_00bee120(&local_44,2);
    local_4c = local_4c + -1;
    FUN_00bee120(local_40,2);
    local_4c = local_4c + -1;
    FUN_00bee120(local_3c,2);
    local_4c = local_4c + -1;
    FUN_00bee120(local_38,2);
  }
  else {
    if (DAT_00f081a3 == '\0') {
      puStackY_17a0 = local_2780;
      puStackY_17a4 = (undefined2 *)DAT_00f08db8;
      uStackY_17a8 = 0x4136a1;
      FUN_00bde264();
      puStackY_17a0 = local_2780;
      puStackY_17a4 = (undefined2 *)DAT_00f08dbc;
      uStackY_17a8 = 0x4136bf;
      FUN_00bde264();
    }
    else {
      puStackY_17a0 = local_2780;
      puStackY_17a4 = (undefined2 *)DAT_00f08db8;
      uStackY_17a8 = 0x413634;
      FUN_00bde264();
      puStackY_17a0 = local_2780;
      puStackY_17a4 = (undefined2 *)DAT_00f08dbc;
      uStackY_17a8 = 0x41364f;
      FUN_00bde264();
      puStackY_17a0 = local_1b80;
      puStackY_17a4 = (undefined2 *)&DAT_00f0c5e8;
      uStackY_17a8 = 0x413668;
      FUN_00bde264();
      puStackY_17a0 = local_1b80;
      puStackY_17a4 = (undefined2 *)&DAT_00f0d1e8;
      uStackY_17a8 = 0x413681;
      FUN_00bde264();
    }
    local_58 = 0x30;
    FUN_00bedf20(local_14,s_Load_profile_00dac8d4);
    local_4c = local_4c + 1;
    FUN_00bee148(&local_c,local_14);
    local_4c = local_4c + -1;
    FUN_00bee120(local_14,2);
    ShowForm(iVar4,local_c,0);
    if (DAT_00f08192 == '\x06') {
      if (DAT_00f081a3 == '\0') {
        local_58 = 0x3c;
        uVar6 = FUN_004047d8(local_1c);
        local_4c = local_4c + 2;
        puStackY_17a0 = (undefined1 *)CONCAT22(extraout_var,DAT_00f08df0);
        puStackY_17a4 = (undefined2 *)0x413797;
        puStackY_17a4 = (undefined2 *)FUN_004047d8(local_18);
        local_4c = local_4c + 2;
        uStackY_17a8 = 0x4137a1;
        FUN_004e96c4();
        FUN_0040eed4(&DAT_00dac8e1,local_18,uVar6);
        FUN_004069fc(local_20,local_1c);
        local_4c = local_4c + 1;
        FUN_00bee15c(&local_c,local_20);
        local_4c = local_4c + -1;
        FUN_00bee120(local_20,2);
        local_4c = local_4c + -2;
        FUN_00404784(local_1c,2);
        local_4c = local_4c + -2;
        FUN_00404784(local_18,2);
        puStackY_17a0 = (undefined1 *)DAT_00f08dc0;
        puStackY_17a4 = &DAT_00f0ede8;
        uStackY_17a8 = 0x413813;
        FUN_00bde264();
        puStackY_17a0 = DAT_00f08dd0;
        puStackY_17a4 = (undefined2 *)&DAT_00f0f1e8;
        uStackY_17a8 = 0x41382b;
        FUN_00bde264();
        if (DAT_00f081a5 != '\0') {
          puStackY_17a0 = (undefined1 *)DAT_00f08dc4;
          puStackY_17a4 = (undefined2 *)&DAT_00f0eee8;
          uStackY_17a8 = 0x41384d;
          FUN_00bde264();
          puStackY_17a0 = (undefined1 *)DAT_00f08dc8;
          puStackY_17a4 = (undefined2 *)&DAT_00f0efe8;
          uStackY_17a8 = 0x413866;
          FUN_00bde264();
          puStackY_17a0 = DAT_00f08dcc;
          puStackY_17a4 = (undefined2 *)&DAT_00f0f0e8;
          uStackY_17a8 = 0x41387e;
          FUN_00bde264();
        }
        if (DAT_00f08194 != DAT_00f08dea) {
          local_6a = '\0';
          local_58 = 0x48;
          puVar5 = (undefined4 *)FUN_00bedf20(local_24,s_Attention__You_have_loaded_a_pro_00dac8e3);
          local_4c = local_4c + 1;
          FUN_00933928(*puVar5);
          local_4c = local_4c + -1;
          FUN_00bee120(local_24,2);
        }
      }
      else {
        local_58 = 0xc;
        puStackY_17a0 = &DAT_00f0cde8;
        puStackY_17a4 = (undefined2 *)&DAT_00f0f2e8;
        uStackY_17a8 = 0x41372f;
        FUN_00bde264();
        puStackY_17a0 = &DAT_00f0cfc8;
        puStackY_17a4 = (undefined2 *)&DAT_00f0f468;
        uStackY_17a8 = 0x413746;
        FUN_00bde264();
        puStackY_17a0 = &DAT_00f0cca8;
        puStackY_17a4 = (undefined2 *)&DAT_00f0f648;
        uStackY_17a8 = 0x41375d;
        FUN_00bde264();
        HideForm(iVar4);
      }
      local_58 = 0x54;
      uVar6 = FUN_00404754(local_28);
      local_4c = local_4c + 1;
      FUN_007e05a8(local_70,uVar6);
      puVar7 = local_28;
      puStackY_17a0 = (undefined1 *)0x4138e7;
      uVar6 = FUN_00404754(local_2c);
      local_4c = local_4c + 1;
      FUN_00bee540(&DAT_00dac93c,puVar7,uVar6);
      puVar7 = local_2c;
      puStackY_17a0 = (undefined1 *)0x413903;
      puStackY_17a0 = (undefined1 *)FUN_00404754(local_34);
      local_4c = local_4c + 1;
      puStackY_17a4 = (undefined2 *)0x413914;
      FUN_00bedf20(local_30,&DAT_00dac93f);
      local_4c = local_4c + 1;
      FUN_00bee170(puVar7,local_30,puStackY_17a0);
      FUN_00bee15c(&local_c,local_34);
      local_4c = local_4c + -1;
      FUN_00bee120(local_34,2);
      local_4c = local_4c + -1;
      FUN_00bee120(local_30,2);
      local_4c = local_4c + -1;
      FUN_00bee120(local_2c,2);
      local_4c = local_4c + -1;
      FUN_00bee120(local_28,2);
      ShowForm(iVar4,local_c,0);
      Set_ButtonsP_Active(iVar4);
    }
    (**(code **)(**(int **)(iVar4 + 0x410) + 0x80))(*(int **)(iVar4 + 0x410),1);
    (**(code **)(**(int **)(iVar4 + 0x3f8) + 0x80))(*(int **)(iVar4 + 0x3f8),1);
    FUN_00945310(*(undefined4 *)(iVar4 + 0x3f8),0);
    if (DAT_00f0898e != '\0') {
      HideForm(iVar4);
    }
    if ((DAT_00f0898d != '\0') && (local_6a != '\0')) {
      puStackY_17a0 = (undefined1 *)0x4139dd;
      Sleep(300);
      btnReadParamClick(iVar4,iVar4);
    }
  }
  local_4c = local_4c + -1;
  FUN_00bee120(&local_c,2);
  local_4c = local_4c + -1;
  FUN_00bee120(&local_8,2);
  *in_FS_OFFSET = local_68;
  return;
}

