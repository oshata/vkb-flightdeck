/* sub_4e4d98 @ 0x4e4c54 */

/* WARNING: Removing unreachable block (ram,0x004e4c8f) */
/* WARNING: Removing unreachable block (ram,0x004e4d01) */
/* WARNING: Removing unreachable block (ram,0x004e4d1a) */
/* WARNING: Removing unreachable block (ram,0x004e4d22) */
/* WARNING: Globals starting with '_' overlap smaller symbols at the same address */

void FUN_004e4c54(undefined4 param_1,int param_2,int param_3,float param_4,int param_5,int param_6)

{
  int iVar1;
  undefined4 uVar2;
  int iVar3;
  int iVar4;
  int local_1c;
  undefined4 local_14;
  
  local_1c = param_5 / 5;
  iVar1 = FUN_00be61e4(local_1c,param_5 % 5);
  iVar4 = 0;
  if (0 < local_1c) {
    do {
      if (iVar1 < iVar4) {
        uVar2 = 0x122812;
        local_14 = 0x122812;
      }
      else if (param_4 <= _DAT_004e4de4) {
        local_14 = 0x50c050;
        uVar2 = 0x50ff50;
      }
      else {
        local_14 = 0x3030a0;
        uVar2 = 0x3030ff;
      }
      iVar3 = (param_5 - (iVar4 * 5 + 1)) + -3 + param_3;
      FUN_004e4704(param_1,param_2 + 2,iVar3,0,uVar2,3,iVar3,param_2 + param_6 + -3);
      FUN_004e4704(param_1,param_2 + 4,iVar3,0,local_14,1,iVar3,param_2 + param_6 + -4);
      iVar4 = iVar4 + 1;
    } while (iVar4 < local_1c);
  }
  return;
}

