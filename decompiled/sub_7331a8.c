/* sub_7331a8 @ 0x732ecc */

void FUN_00732ecc(int *param_1,char param_2,undefined4 param_3,undefined4 param_4,int param_5,
                 int param_6,undefined1 param_7,int param_8,undefined4 param_9,undefined4 param_10)

{
  undefined4 uVar1;
  undefined4 extraout_ECX;
  int iVar2;
  char extraout_DL;
  uint uVar3;
  undefined4 *puVar4;
  undefined4 *puVar5;
  undefined4 *in_FS_OFFSET;
  byte bVar6;
  undefined4 local_90 [4];
  undefined4 local_80 [4];
  undefined4 local_70 [4];
  undefined4 local_60 [4];
  undefined4 local_50 [4];
  undefined4 local_40 [4];
  char local_2d;
  undefined4 local_2c;
  undefined2 local_1c;
  int local_10;
  char local_c;
  int *local_8;
  
  bVar6 = 0;
  local_c = param_2;
  local_2d = param_2;
  if ('\0' < param_2) {
    param_1 = (int *)FUN_00bee680();
    param_3 = extraout_ECX;
    local_2d = extraout_DL;
  }
  local_8 = param_1;
  FUN_00bdea28(&DAT_00ec99ec);
  local_1c = 0xc;
  _Sbitbtn_TsBitBtn__bctr_qqrp25System_Classes_TComponent(local_8,0,param_3);
  local_10 = local_10 + 0xf;
  *(undefined4 *)((int)local_8 + 0x397) = 0;
  *(undefined4 *)((int)local_8 + 0x39b) = 0;
  *(undefined4 *)((int)local_8 + 0x39f) = 0;
  *(undefined4 *)((int)local_8 + 0x3a3) = 0;
  *(undefined4 *)((int)local_8 + 0x3a7) = 0;
  *(undefined4 *)((int)local_8 + 0x3ab) = 0;
  *(undefined4 *)((int)local_8 + 0x3af) = 0;
  *(undefined4 *)((int)local_8 + 0x3b3) = 0;
  *(undefined4 *)((int)local_8 + 0x3b7) = 0;
  *(undefined4 *)((int)local_8 + 0x3bb) = 0;
  *(undefined4 *)((int)local_8 + 0x3bf) = 0;
  *(undefined4 *)((int)local_8 + 0x3c3) = 0;
  *(undefined4 *)((int)local_8 + 0x3c7) = 0;
  *(undefined4 *)((int)local_8 + 0x3cb) = 0;
  *(undefined4 *)((int)local_8 + 0x3cf) = 0;
  *(undefined4 *)((int)local_8 + 0x3d3) = 0;
  *(undefined4 *)((int)local_8 + 0x3ea) = 0;
  *(undefined4 *)((int)local_8 + 0x3ee) = 0;
  *(undefined4 *)((int)local_8 + 0x3f2) = 0;
  *(undefined4 *)((int)local_8 + 0x3f6) = 0;
  *(undefined4 *)((int)local_8 + 0x3fa) = 0;
  *(undefined4 *)((int)local_8 + 0x3fe) = 0;
  *(undefined4 *)((int)local_8 + 0x402) = 0;
  *(undefined4 *)((int)local_8 + 0x406) = 0;
  FUN_00404754((int)local_8 + 0x513);
  local_10 = local_10 + 1;
  FUN_00404754((int)local_8 + 0x517);
  local_10 = local_10 + 1;
  FUN_00404754((int)local_8 + 0x51b);
  local_10 = local_10 + 1;
  FUN_00404754((int)local_8 + 0x51f);
  local_10 = local_10 + 1;
  FUN_00404754((int)local_8 + 0x523);
  local_10 = local_10 + 1;
  FUN_00944704(local_8,0x16);
  FUN_009446d0(local_8,0x73);
  FUN_00944668(local_8,param_10);
  FUN_0094469c(local_8,param_9);
  *(undefined1 *)(local_8 + 0xdb) = param_7;
  local_8[3] = param_8;
  (**(code **)(*local_8 + 0x84))(local_8,param_4);
  local_8[0xe2] = param_6;
  local_8[0xe3] = param_5;
  FUN_0079c4dc(0x41,3,0x56,local_40,0x13);
  puVar4 = local_40;
  puVar5 = (undefined4 *)((int)local_8 + 0x397);
  for (iVar2 = 4; iVar2 != 0; iVar2 = iVar2 + -1) {
    *puVar5 = *puVar4;
    puVar4 = puVar4 + (uint)bVar6 * -2 + 1;
    puVar5 = puVar5 + (uint)bVar6 * -2 + 1;
  }
  FUN_0079c4dc(0x58,3,0x6d,local_50,0x13);
  puVar4 = local_50;
  puVar5 = (undefined4 *)((int)local_8 + 0x3a7);
  for (iVar2 = 4; iVar2 != 0; iVar2 = iVar2 + -1) {
    *puVar5 = *puVar4;
    puVar4 = puVar4 + (uint)bVar6 * -2 + 1;
    puVar5 = puVar5 + (uint)bVar6 * -2 + 1;
  }
  FUN_0079c4dc(0xab,3,0xc0,local_60,0x13);
  puVar4 = local_60;
  puVar5 = (undefined4 *)((int)local_8 + 0x3b7);
  for (iVar2 = 4; iVar2 != 0; iVar2 = iVar2 + -1) {
    *puVar5 = *puVar4;
    puVar4 = puVar4 + (uint)bVar6 * -2 + 1;
    puVar5 = puVar5 + (uint)bVar6 * -2 + 1;
  }
  FUN_0079c4dc(0xc2,3,0xd7,local_70,0x13);
  puVar4 = local_70;
  puVar5 = (undefined4 *)((int)local_8 + 0x3c7);
  for (iVar2 = 4; iVar2 != 0; iVar2 = iVar2 + -1) {
    *puVar5 = *puVar4;
    puVar4 = puVar4 + (uint)bVar6 * -2 + 1;
    puVar5 = puVar5 + (uint)bVar6 * -2 + 1;
  }
  *(undefined1 *)((int)local_8 + 0x3d7) = 0;
  *(undefined1 *)(local_8 + 0xf6) = 5;
  *(undefined1 *)((int)local_8 + 0x3d9) = 1;
  *(undefined4 *)((int)local_8 + 0x3da) = 0xb;
  *(undefined4 *)((int)local_8 + 0x3de) = 0xb;
  *(undefined4 *)((int)local_8 + 0x3e2) = 0x7e;
  *(undefined4 *)((int)local_8 + 0x3e6) = 0xb;
  uVar3 = (uint)*(byte *)(local_8 + 0xf6);
  FUN_0079c4dc(*(int *)((int)local_8 + 0x3da) - uVar3,*(int *)((int)local_8 + 0x3de) - uVar3,
               *(int *)((int)local_8 + 0x3da) + uVar3,local_80,
               *(int *)((int)local_8 + 0x3de) + uVar3);
  puVar4 = local_80;
  puVar5 = (undefined4 *)((int)local_8 + 0x3ea);
  for (iVar2 = 4; iVar2 != 0; iVar2 = iVar2 + -1) {
    *puVar5 = *puVar4;
    puVar4 = puVar4 + (uint)bVar6 * -2 + 1;
    puVar5 = puVar5 + (uint)bVar6 * -2 + 1;
  }
  uVar3 = (uint)*(byte *)(local_8 + 0xf6);
  FUN_0079c4dc(*(int *)((int)local_8 + 0x3e2) - uVar3,*(int *)((int)local_8 + 0x3e6) - uVar3,
               *(int *)((int)local_8 + 0x3e2) + uVar3,local_90,
               *(int *)((int)local_8 + 0x3e6) + uVar3);
  puVar4 = local_90;
  puVar5 = (undefined4 *)((int)local_8 + 0x3fa);
  for (iVar2 = 4; iVar2 != 0; iVar2 = iVar2 + -1) {
    *puVar5 = *puVar4;
    puVar4 = puVar4 + (uint)bVar6 * -2 + 1;
    puVar5 = puVar5 + (uint)bVar6 * -2 + 1;
  }
  FUN_0094ca80(local_8,1);
  *(undefined1 *)((int)local_8 + 0x37a) = 1;
  *(undefined1 *)((int)local_8 + 0x37b) = 0;
  *(undefined2 *)((int)local_8 + 0x37e) = 0;
  *(undefined1 *)((int)local_8 + 0x50a) = 0xff;
  *(undefined1 *)((int)local_8 + 0x50b) = 0xff;
  *(char *)(local_8 + 0xe5) = (char)(((uint)DAT_00dab418 * (uint)DAT_00dab41b) / 100);
  *(char *)((int)local_8 + 0x395) = (char)(((uint)DAT_00dab419 * (uint)DAT_00dab41b) / 100);
  *(char *)((int)local_8 + 0x396) = (char)(((uint)DAT_00dab41a * (uint)DAT_00dab41b) / 100);
  local_8[0xe0] = (int)&DAT_00c0c0c0;
  local_8[0xe1] = 0x808080;
  uVar1 = TStringList(PTR_PTR_00793c3c,1);
  *(undefined4 *)((int)local_8 + 0x527) = uVar1;
  local_8[0xda] = 0;
  *in_FS_OFFSET = local_2c;
  if (local_2d != '\0') {
    FUN_00bee68d(local_8);
  }
  return;
}

