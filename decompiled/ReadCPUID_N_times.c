/* ReadCPUID_N_times @ 0x410e90 */

void ReadCPUID_N_times(int param_1)

{
  undefined4 uVar1;
  undefined4 uVar2;
  undefined4 *puVar3;
  int iVar4;
  undefined2 extraout_var;
  undefined2 extraout_var_00;
  ushort uVar5;
  undefined4 *puVar6;
  undefined4 *in_FS_OFFSET;
  byte bVar7;
  longdouble in_ST0;
  undefined1 *puVar8;
  undefined1 local_e8 [128];
  undefined4 local_68;
  undefined4 local_64;
  undefined4 local_60;
  undefined4 local_5c;
  uint local_54;
  double local_50;
  undefined4 local_48;
  undefined2 local_38;
  int local_2c;
  undefined1 local_24 [4];
  undefined1 local_20 [4];
  undefined1 local_1c [4];
  undefined1 local_18 [4];
  undefined1 local_14 [4];
  undefined4 local_10;
  undefined1 local_c [4];
  undefined4 local_8;
  
  bVar7 = 0;
  FUN_00bdea28(&DAT_00db0314);
  local_38 = 0x18;
  FUN_00404b44(&local_8,s_CPU_ID__00dac680);
  local_2c = local_2c + 2;
  local_38 = 0x24;
  FUN_004047d8(local_c);
  local_2c = local_2c + 2;
  local_50 = 0.0;
  puVar3 = &DAT_00dab588;
  puVar6 = &local_60;
  for (iVar4 = 4; iVar4 != 0; iVar4 = iVar4 + -1) {
    *puVar6 = *puVar3;
    puVar3 = puVar3 + (uint)bVar7 * -2 + 1;
    puVar6 = puVar6 + (uint)bVar7 * -2 + 1;
  }
  local_38 = 0x3c;
  uVar1 = FUN_00404754(&local_10);
  local_2c = local_2c + 1;
  FUN_00945098(*(undefined4 *)(param_1 + 0x3cc),uVar1);
  uVar1 = FUN_007e07a4(local_10);
  local_2c = local_2c + -1;
  FUN_00bee120(&local_10,2);
  local_38 = 0xc;
  FUN_007e45b0();
  local_50 = (double)in_ST0;
  local_68 = 0x3d46cb47;
  local_64 = 0x40e5cfd3;
  FUN_00bde264();
  local_38 = 0x48;
  FUN_0041116c(local_14);
  local_2c = local_2c + 2;
  FUN_00bed368(local_c,local_14);
  local_2c = local_2c + -2;
  FUN_00404784(local_14,2);
  if (DAT_00f08b84 != 0) {
    local_38 = 0x54;
    uVar2 = FUN_00404754(local_18);
    local_2c = local_2c + 1;
    FUN_007e05a8(DAT_00f0f752,uVar2);
    puVar8 = local_18;
    uVar2 = FUN_00404754(local_1c);
    local_2c = local_2c + 1;
    FUN_00bee540(s____CMD_cmd_READ_CPUID____00dac689,puVar8,uVar2);
    puVar3 = (undefined4 *)FUN_0040eda4(local_20,local_1c);
    local_2c = local_2c + 2;
    FUN_0040fa18(param_1,*puVar3,0);
    local_2c = local_2c + -2;
    FUN_00404784(local_20,2);
    local_2c = local_2c + -1;
    FUN_00bee120(local_1c,2);
    local_2c = local_2c + -1;
    FUN_00bee120(local_18,2);
    iVar4 = FUN_004e5514(DAT_00f0f752,CONCAT22(extraout_var_00,0x78),0,uVar1,local_e8);
    if (iVar4 == 1) {
      local_54 = local_54 >> 3;
      FUN_00bde264();
      FUN_0040fae8(param_1,&DAT_00f08b5e,CONCAT22(extraout_var,0x10),0);
      local_5c = 0x4e8d6cd2;
      FUN_004e9a58();
      FUN_004e9a58();
      DAT_00f08b5d = 1;
      for (uVar5 = 0; uVar5 < 4; uVar5 = uVar5 + 1) {
        uVar1 = FUN_004111bc();
        FUN_00bed380(&local_8,uVar1);
      }
    }
    else {
      local_38 = 0x60;
      DAT_00f08b5d = 0;
      FUN_00404b44(local_24,s_error_00dac6ac);
      local_2c = local_2c + 2;
      FUN_00bed380(&local_8,local_24);
      local_2c = local_2c + -2;
      FUN_00404784(local_24,2);
    }
    FUN_0040fa18(param_1,local_8,0);
  }
  local_2c = local_2c + -2;
  FUN_00404784(local_c,2);
  local_2c = local_2c + -2;
  FUN_00404784(&local_8,2);
  *in_FS_OFFSET = local_48;
  return;
}

