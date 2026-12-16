/* sub_4e4de8 @ 0x4e4de8 */

undefined4 FUN_004e4de8(undefined4 param_1,undefined2 param_2)

{
  undefined4 uVar1;
  
  if (DAT_00f08b84 == 0) {
    return 0;
  }
  if (*(char *)(DAT_00f08b84 + 8) == '\0') {
    return 0;
  }
  uVar1 = FUN_009de7ac(DAT_00f08b84,param_1,param_2);
  return uVar1;
}

