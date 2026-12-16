/* sub_4e94a8 @ 0x4e9468 */

undefined4 __stdcall FUN_004e9468(undefined4 param_1,uint param_2)

{
  uint uVar1;
  undefined4 uVar2;
  uint *puVar3;
  uint uVar4;
  uint uVar5;
  
  puVar3 = &DAT_00e01e58;
  param_2 = param_2 >> 2;
  uVar1 = 0;
  do {
    uVar4 = 0;
    uVar5 = uVar1;
    do {
      if ((uVar5 & 1) == 0) {
        uVar5 = uVar5 >> 1;
      }
      else {
        uVar5 = uVar5 >> 1 ^ 0xedb88320;
      }
      uVar4 = uVar4 + 1;
    } while (uVar4 < 8);
    *puVar3 = uVar5;
    uVar1 = uVar1 + 1;
    puVar3 = puVar3 + 1;
  } while (uVar1 < 0x100);
  while (uVar1 = param_2 - 1, param_2 != 0) {
    FUN_00bde264();
    FUN_004e942c();
    FUN_00bde264();
    uVar5 = 0;
    do {
      uVar5 = uVar5 + 1;
      param_2 = uVar1;
    } while (uVar5 < 4);
  }
  uVar2 = FUN_004e942c();
  return uVar2;
}

