/* sub_9de910 @ 0x9de900 */

undefined4 FUN_009de900(int param_1,undefined4 param_2,undefined4 param_3)

{
  char cVar1;
  undefined4 uVar2;
  
  uVar2 = 0x80110001;
  cVar1 = FUN_009ddcac(param_1);
  if (cVar1 != '\0') {
    uVar2 = FUN_009de0b8(param_1);
    uVar2 = FUN_009e7f80(*(undefined4 *)(param_1 + 0x88),param_2,param_3,uVar2);
  }
  return uVar2;
}

