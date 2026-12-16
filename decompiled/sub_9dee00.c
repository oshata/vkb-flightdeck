/* sub_9dee00 @ 0x9dee00 */

undefined4 FUN_009dee00(undefined4 param_1)

{
  char cVar1;
  undefined4 uVar2;
  
  uVar2 = 0x80110001;
  cVar1 = FUN_009ddcac(param_1);
  if (cVar1 != '\0') {
    FUN_009de0b8(param_1);
    uVar2 = (**(code **)PTR_DAT_00f07800)();
  }
  return uVar2;
}

