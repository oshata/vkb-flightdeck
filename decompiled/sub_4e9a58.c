/* sub_4e9a58 @ 0x4e9a58 */

/* WARNING: Removing unreachable block (ram,0x004e9aee) */

void __stdcall FUN_004e9a58(byte *param_1,int param_2)

{
  byte bVar1;
  uint uVar2;
  uint uVar3;
  byte local_108 [256];
  int local_8;
  
  uVar2 = 0;
  uVar3 = 0;
  FUN_004e99e8();
  local_8 = 0;
  if (0 < param_2) {
    do {
      uVar2 = uVar2 + 1 & 0x800000ff;
      if ((int)uVar2 < 0) {
        uVar2 = (uVar2 - 1 | 0xffffff00) + 1;
      }
      bVar1 = local_108[uVar2];
      uVar3 = uVar3 + bVar1 & 0x800000ff;
      if ((int)uVar3 < 0) {
        uVar3 = (uVar3 - 1 | 0xffffff00) + 1;
      }
      local_108[uVar2] = local_108[uVar3];
      local_108[uVar3] = bVar1;
      *param_1 = *param_1 ^ local_108[(uint)local_108[uVar2] + (uint)local_108[uVar3] & 0xff];
      local_8 = local_8 + 1;
      param_1 = param_1 + 1;
    } while (local_8 < param_2);
  }
  return;
}

