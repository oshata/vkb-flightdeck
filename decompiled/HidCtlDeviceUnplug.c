/* HidCtlDeviceUnplug @ 0x429a78 */

void HidCtlDeviceUnplug(int param_1,undefined4 param_2,undefined2 param_3,undefined4 param_4,
                       undefined4 param_5)

{
  undefined4 uVar1;
  int *piVar2;
  int iVar3;
  int iVar4;
  undefined4 *in_FS_OFFSET;
  undefined1 local_a4 [4];
  int local_a0;
  int local_9c;
  undefined1 local_98 [8];
  int local_90;
  undefined2 local_8a;
  int local_88;
  undefined4 local_84;
  undefined2 local_74;
  int local_68;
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
  
  local_8a = param_3;
  local_88 = param_1;
  FUN_00bdea28(&DAT_00db5e20);
  local_74 = 0x18;
  FUN_004047d8(local_8);
  local_68 = local_68 + 2;
  local_74 = 0x30;
  FUN_004047d8(local_c);
  local_68 = local_68 + 2;
  local_74 = 0x24;
  FUN_0079c4d4(param_5,param_4,local_98);
  local_90 = FUN_008b5b4c(*(undefined4 *)(local_88 + 0x3c8),local_98,1);
  if ((local_90 < 0) || (local_90 == DAT_00dab600)) {
    if (local_90 == -1) {
      local_74 = 0xb4;
      uVar1 = FUN_00bedf20(local_60,&DAT_00dad746);
      local_68 = local_68 + 1;
      FUN_00bee148(*(int *)(local_88 + 0x3c8) + 0x88,uVar1);
      local_68 = local_68 + -1;
      FUN_00bee120(local_60,2);
      DAT_00dab600 = -1;
      FUN_0090fdd4(*(undefined4 *)PTR_DAT_00f0745c);
    }
  }
  else {
    local_74 = 0x3c;
    iVar3 = *(int *)(local_88 + 0x3c8);
    uVar1 = FUN_00404754(local_10);
    local_68 = local_68 + 1;
    piVar2 = *(int **)(iVar3 + 0x288);
    (**(code **)(*piVar2 + 0xc))(piVar2,local_90,uVar1);
    FUN_0040eda4(local_14,local_10);
    local_68 = local_68 + 2;
    FUN_00bed368(local_8,local_14);
    local_68 = local_68 + -2;
    FUN_00404784(local_14,2);
    local_68 = local_68 + -1;
    FUN_00bee120(local_10,2);
    FUN_00bed50c(local_8,0x32,0);
    local_74 = 0x48;
    uVar1 = FUN_004047d8(local_18);
    local_68 = local_68 + 2;
    FUN_0040eed4(&DAT_00dad725,local_8,uVar1);
    uVar1 = FUN_004047d8(local_20);
    local_68 = local_68 + 2;
    FUN_00404b44(local_1c,&DAT_00dad729);
    local_68 = local_68 + 2;
    FUN_0040ef78(local_18,local_1c,uVar1);
    uVar1 = FUN_004047d8(local_28);
    local_68 = local_68 + 2;
    FUN_00404b44(local_24,&DAT_00dad72e);
    local_68 = local_68 + 2;
    FUN_0040ef78(local_20,local_24,uVar1);
    FUN_00bed368(local_c,local_28);
    local_68 = local_68 + -2;
    FUN_00404784(local_28,2);
    local_68 = local_68 + -2;
    FUN_00404784(local_24,2);
    local_68 = local_68 + -2;
    FUN_00404784(local_20,2);
    local_68 = local_68 + -2;
    FUN_00404784(local_1c,2);
    local_68 = local_68 + -2;
    FUN_00404784(local_18,2);
    piVar2 = *(int **)(*(int *)(local_88 + 0x3c8) + 0x288);
    piVar2 = (int *)(**(code **)(*piVar2 + 0x18))(piVar2,local_90);
    local_74 = 0x24;
    if (piVar2 != (int *)0x0) {
      iVar3 = (**(code **)(*piVar2 + 0x14))();
      if (iVar3 < 2) {
        local_74 = 0xa8;
        FUN_00404b44(local_5c,&DAT_00dad745);
        local_68 = local_68 + 2;
        FUN_00bed368(local_c,local_5c);
        local_68 = local_68 + -2;
        FUN_00404784(local_5c,2);
        FUN_0090fdd4(*(undefined4 *)PTR_DAT_00f0745c);
      }
      else {
        local_74 = 0x54;
        FUN_0040eda4(local_2c,&DAT_00fb63f0);
        local_68 = local_68 + 2;
        FUN_00bed368(local_8,local_2c);
        local_68 = local_68 + -2;
        FUN_00404784(local_2c,2);
        local_74 = 0x60;
        uVar1 = FUN_004047d8(local_34);
        local_68 = local_68 + 2;
        FUN_00404b44(local_30,&DAT_00dad733);
        local_68 = local_68 + 2;
        FUN_0040ef78(local_8,local_30,uVar1);
        FUN_00bed380(local_c,local_34);
        local_68 = local_68 + -2;
        FUN_00404784(local_34,2);
        local_68 = local_68 + -2;
        FUN_00404784(local_30,2);
        local_74 = 0x24;
        iVar3 = 0;
        while( true ) {
          iVar4 = (**(code **)(*piVar2 + 0x14))();
          if (iVar4 <= iVar3) break;
          iVar4 = (**(code **)(*piVar2 + 0x18))(piVar2,iVar3);
          local_9c = *(int *)(iVar4 + 0x4c);
          local_74 = 0x6c;
          FUN_00404b44(local_38,&DAT_00dad738);
          local_68 = local_68 + 2;
          FUN_00bed368(local_8,local_38);
          local_68 = local_68 + -2;
          FUN_00404784(local_38,2);
          iVar4 = (**(code **)(*piVar2 + 0x14))();
          if (1 < iVar4) {
            local_74 = 0x78;
            uVar1 = FUN_00404754(local_3c);
            local_68 = local_68 + 1;
            FUN_007e05a8(iVar3 + 1,uVar1);
            uVar1 = FUN_00404754(local_40);
            local_68 = local_68 + 1;
            FUN_00bee540(&DAT_00dad739,local_3c,uVar1);
            uVar1 = FUN_00404754(local_48);
            local_68 = local_68 + 1;
            FUN_00bedf20(local_44,&DAT_00dad73b);
            local_68 = local_68 + 1;
            FUN_00bee170(local_40,local_44,uVar1);
            FUN_0040eda4(local_4c,local_48);
            local_68 = local_68 + 2;
            FUN_00bed368(local_8,local_4c);
            local_68 = local_68 + -2;
            FUN_00404784(local_4c,2);
            local_68 = local_68 + -1;
            FUN_00bee120(local_48,2);
            local_68 = local_68 + -1;
            FUN_00bee120(local_44,2);
            local_68 = local_68 + -1;
            FUN_00bee120(local_40,2);
            local_68 = local_68 + -1;
            FUN_00bee120(local_3c,2);
          }
          local_74 = 0x84;
          FUN_0040eda4(local_50,local_9c + 0x20);
          local_68 = local_68 + 2;
          FUN_00bed380(local_8,local_50);
          local_68 = local_68 + -2;
          FUN_00404784(local_50,2);
          FUN_00bed380(local_c,local_8);
          iVar4 = (**(code **)(*piVar2 + 0x14))();
          if (iVar3 < iVar4 + -1) {
            local_74 = 0x90;
            FUN_00404b44(local_54,&DAT_00dad740);
            local_68 = local_68 + 2;
            FUN_00bed380(local_c,local_54);
            local_68 = local_68 + -2;
            FUN_00404784(local_54,2);
          }
          iVar3 = iVar3 + 1;
        }
        local_74 = 0x9c;
        uVar1 = FUN_004069fc(local_58,local_c);
        local_68 = local_68 + 1;
        FUN_00bee148(*(int *)(local_88 + 0x3c8) + 0x88,uVar1);
        local_68 = local_68 + -1;
        FUN_00bee120(local_58,2);
        FUN_00954258(*(undefined4 *)PTR_DAT_00f07538,local_a4);
        local_74 = 0x24;
        local_a0 = local_a0 + -100;
        FUN_00910114(*(undefined4 *)PTR_DAT_00f0745c,local_a4);
      }
    }
    DAT_00dab600 = local_90;
  }
  local_68 = local_68 + -2;
  FUN_00404784(local_c,2);
  local_68 = local_68 + -2;
  FUN_00404784(local_8,2);
  *in_FS_OFFSET = local_84;
  return;
}

