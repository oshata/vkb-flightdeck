/* HidCtlDeviceChange @ 0x414b90 */

undefined4 HidCtlDeviceChange(int param_1,int param_2,undefined4 param_3)

{
  int iVar1;
  int *piVar2;
  char cVar3;
  undefined4 uVar4;
  undefined4 *puVar5;
  undefined4 *in_FS_OFFSET;
  undefined1 *puVar6;
  ushort local_88;
  short local_86;
  undefined4 local_84;
  int local_80;
  undefined4 local_7c;
  undefined2 local_6c;
  int local_60;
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
  
  local_84 = param_3;
  local_80 = param_2;
  FUN_00bdea28(&DAT_00db115c);
  FUN_00921af4(*(undefined4 *)(param_1 + 0xa8c),100);
  DAT_00f0894f = DAT_00f0894f + 1;
  local_6c = 0x18;
  uVar4 = FUN_00404754(local_48);
  local_60 = local_60 + 1;
  FUN_007e0768(*(undefined2 *)(local_80 + 0x46),4,uVar4);
  puVar6 = local_48;
  uVar4 = FUN_00404754(local_38);
  local_60 = local_60 + 1;
  FUN_007e0768(*(undefined2 *)(local_80 + 0x44),4,uVar4);
  uVar4 = FUN_00404754(local_28);
  local_60 = local_60 + 1;
  FUN_009de188(local_80,uVar4);
  uVar4 = FUN_00404754(local_18);
  local_60 = local_60 + 1;
  FUN_007e05a8(local_84,uVar4);
  uVar4 = FUN_00404754(local_c);
  local_60 = local_60 + 1;
  FUN_007e05a8(DAT_00f0894f,uVar4);
  uVar4 = FUN_00404754(local_14);
  local_60 = local_60 + 1;
  FUN_00bedf20(local_10,&DAT_00dac9bf);
  local_60 = local_60 + 1;
  FUN_00bee170(local_c,local_10,uVar4);
  uVar4 = FUN_00404754(local_1c);
  local_60 = local_60 + 1;
  FUN_00bee170(local_14,local_18,uVar4);
  uVar4 = FUN_00404754(local_24);
  local_60 = local_60 + 1;
  FUN_00bedf20(local_20,&DAT_00dac9c3);
  local_60 = local_60 + 1;
  FUN_00bee170(local_1c,local_20,uVar4);
  uVar4 = FUN_00404754(local_2c);
  local_60 = local_60 + 1;
  FUN_00bee170(local_24,local_28,uVar4);
  uVar4 = FUN_00404754(local_34);
  local_60 = local_60 + 1;
  FUN_00bedf20(local_30,&DAT_00dac9c7);
  local_60 = local_60 + 1;
  FUN_00bee170(local_2c,local_30,uVar4);
  uVar4 = FUN_00404754(local_3c);
  local_60 = local_60 + 1;
  FUN_00bee170(local_34,local_38,uVar4);
  uVar4 = FUN_00404754(local_44);
  local_60 = local_60 + 1;
  FUN_00bedf20(local_40,&DAT_00dac9ca);
  local_60 = local_60 + 1;
  FUN_00bee170(local_3c,local_40,uVar4);
  uVar4 = FUN_00404754(local_4c);
  local_60 = local_60 + 1;
  FUN_00bee170(local_44,puVar6,uVar4);
  FUN_0040eda4(local_8,local_4c);
  local_60 = local_60 + 1;
  FUN_00bee120(local_4c,2);
  local_60 = local_60 + -1;
  FUN_00bee120(local_48,2);
  local_60 = local_60 + -1;
  FUN_00bee120(local_44,2);
  local_60 = local_60 + -1;
  FUN_00bee120(local_40,2);
  local_60 = local_60 + -1;
  FUN_00bee120(local_3c,2);
  local_60 = local_60 + -1;
  FUN_00bee120(local_38,2);
  local_60 = local_60 + -1;
  FUN_00bee120(local_34,2);
  local_60 = local_60 + -1;
  FUN_00bee120(local_30,2);
  local_60 = local_60 + -1;
  FUN_00bee120(local_2c,2);
  local_60 = local_60 + -1;
  FUN_00bee120(local_28,2);
  local_60 = local_60 + -1;
  FUN_00bee120(local_24,2);
  local_60 = local_60 + -1;
  FUN_00bee120(local_20,2);
  local_60 = local_60 + -1;
  FUN_00bee120(local_1c,2);
  local_60 = local_60 + -1;
  FUN_00bee120(local_18,2);
  local_60 = local_60 + -1;
  FUN_00bee120(local_14,2);
  local_60 = local_60 + -1;
  FUN_00bee120(local_10,2);
  local_60 = local_60 + -1;
  FUN_00bee120(local_c,2);
  local_6c = 0x24;
  puVar5 = (undefined4 *)FUN_004069fc(local_50,local_8);
  local_60 = local_60 + 1;
  (**(code **)(**(int **)(param_1 + 0x6ef3) + 0x38))(*(int **)(param_1 + 0x6ef3),*puVar5);
  local_60 = local_60 + -1;
  FUN_00bee120(local_50,2);
  GetUserProfileName(param_1,local_80,&local_88,&local_86);
  if ((local_86 == -0x791e) &&
     ((((0xff < (local_88 ^ 0x5aff) && ((local_88 ^ 0x5aff) < 0x140)) ||
       ((0x21ff < (local_88 ^ 0x5aff) && ((local_88 ^ 0x5aff) < 0x3200)))) ||
      ((((0x1ff < (local_88 ^ 0x5aff) && ((local_88 ^ 0x5aff) < 0x2200)) ||
        ((0x31ff < (local_88 ^ 0x5aff) && ((local_88 ^ 0x5aff) < 0x4200)))) ||
       ((((local_88 == 0x53ed || (local_88 == 0x53ec)) || (local_88 == 0x53ea)) ||
        ((local_88 == 0x53e9 || (local_88 == 0x5aff)))))))))) {
    iVar1 = *(int *)(param_1 + 0xa94);
    local_6c = 0x30;
    puVar5 = (undefined4 *)FUN_0040fd9c(local_54,local_84);
    local_60 = local_60 + 1;
    piVar2 = *(int **)(iVar1 + 0x2a8);
    (**(code **)(*piVar2 + 0x38))(piVar2,*puVar5);
    local_60 = local_60 + -1;
    FUN_00bee120(local_54,2);
    cVar3 = FUN_009e0118(*(undefined4 *)(param_1 + 0x390),&local_80,local_84);
    if (cVar3 != '\0') {
      local_6c = 0x3c;
      puVar5 = (undefined4 *)FUN_0040fd9c(local_58,local_84);
      local_60 = local_60 + 1;
      (**(code **)(**(int **)(param_1 + 0xcc4) + 0x3c))(*(int **)(param_1 + 0xcc4),*puVar5,local_80)
      ;
      local_60 = local_60 + -1;
      FUN_00bee120(local_58,2);
    }
  }
  uVar4 = 1;
  local_60 = local_60 + -2;
  FUN_00404784(local_8,2);
  *in_FS_OFFSET = local_7c;
  return uVar4;
}

