/* ReadBtnClick @ 0x413f04 */

void ReadBtnClick(int param_1)

{
  undefined1 uVar1;
  undefined4 uVar2;
  undefined4 *puVar3;
  undefined4 *puVar4;
  int iVar5;
  undefined2 extraout_var;
  undefined1 *puVar6;
  uint uVar7;
  undefined4 *in_FS_OFFSET;
  byte bVar8;
  undefined1 *puVar9;
  undefined1 local_d8 [6];
  ushort local_d2;
  undefined1 local_98 [68];
  uint local_54;
  undefined2 local_50 [2];
  undefined4 local_4c;
  undefined2 local_3c;
  int local_30;
  undefined1 local_28 [4];
  undefined1 local_24 [4];
  undefined4 local_20;
  undefined1 local_1c [4];
  undefined1 local_18 [4];
  undefined4 local_14;
  undefined1 local_10 [4];
  undefined1 local_c [4];
  undefined1 local_8 [4];
  
  bVar8 = 0;
  FUN_00bdea28(&DAT_00db0d30);
  local_3c = 0xc;
  FUN_004047d8(local_8);
  local_30 = local_30 + 2;
  local_3c = 0x24;
  FUN_004047d8(local_c);
  local_30 = local_30 + 2;
  local_3c = 0x18;
  if (DAT_00f08b84 != 0) {
    local_3c = 0x30;
    uVar2 = FUN_00404754(local_10);
    local_30 = local_30 + 1;
    FUN_00945098(*(undefined4 *)(param_1 + 0x3c0),uVar2);
    puVar6 = local_10;
    uVar2 = FUN_00404754(&local_14);
    local_30 = local_30 + 1;
    FUN_00bee540(&DAT_00dac944,puVar6,uVar2);
    local_98[0] = FUN_007e07e0(local_14,0);
    local_30 = local_30 + -1;
    FUN_00bee120(&local_14,2);
    local_30 = local_30 + -1;
    FUN_00bee120(local_10,2);
    local_3c = 0x3c;
    uVar2 = FUN_004111bc();
    puVar3 = (undefined4 *)FUN_004069fc(local_18,uVar2);
    local_30 = local_30 + 1;
    FUN_009450f4(*(undefined4 *)(param_1 + 0x3c0),*puVar3);
    local_30 = local_30 + -1;
    FUN_00bee120(local_18,2);
    puVar6 = local_d8;
    for (iVar5 = 0x40; iVar5 != 0; iVar5 = iVar5 + -1) {
      *puVar6 = 0;
      puVar6 = puVar6 + (uint)bVar8 * -2 + 1;
    }
    FUN_009de0ec(DAT_00f08b84,local_d8);
    uVar7 = 1;
    puVar3 = (undefined4 *)(param_1 + 0xccc);
    puVar6 = local_98;
    local_54 = (uint)local_d2;
    if (1 < local_54) {
      do {
        puVar6 = puVar6 + 1;
        local_3c = 0x48;
        uVar2 = FUN_00404754(local_1c);
        local_30 = local_30 + 1;
        FUN_00945098(*puVar3,uVar2);
        puVar9 = local_1c;
        uVar2 = FUN_00404754(&local_20);
        local_30 = local_30 + 1;
        FUN_00bee540(&DAT_00dac94b,puVar9,uVar2);
        uVar1 = FUN_007e07e0(local_20,0);
        *puVar6 = uVar1;
        local_30 = local_30 + -1;
        FUN_00bee120(&local_20,2);
        local_30 = local_30 + -1;
        FUN_00bee120(local_1c,2);
        local_3c = 0x54;
        uVar2 = FUN_004111bc();
        puVar4 = (undefined4 *)FUN_004069fc(local_24,uVar2);
        local_30 = local_30 + 1;
        FUN_009450f4(*puVar3,*puVar4);
        local_30 = local_30 + -1;
        FUN_00bee120(local_24,2);
        uVar7 = uVar7 + 1;
        puVar3 = puVar3 + 1;
      } while (uVar7 < local_54);
    }
    FUN_009defc0(DAT_00f08b84,local_98,local_54,local_50);
    FUN_004111bc();
    local_3c = 0x60;
    uVar2 = FUN_004047d8(local_28);
    local_30 = local_30 + 2;
    FUN_00480120(local_98 + uVar7,CONCAT22(extraout_var,local_50[0]),uVar2);
    FUN_00bed380(local_8,local_28);
    local_30 = local_30 + -2;
    FUN_00404784(local_28,2);
  }
  local_30 = local_30 + -2;
  FUN_00404784(local_c,2);
  local_30 = local_30 + -2;
  FUN_00404784(local_8,2);
  *in_FS_OFFSET = local_4c;
  return;
}

