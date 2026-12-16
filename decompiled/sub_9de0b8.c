/* sub_9de0b8 @ 0x9de0b8 */

undefined4 FUN_009de0b8(int param_1)

{
  char cVar1;
  undefined4 extraout_ECX;
  undefined4 extraout_EDX;
  undefined4 uVar2;
  int iVar3;
  
  if (*(int *)(param_1 + 0x60) == 0) {
    cVar1 = FUN_009ddcc4(param_1);
    if (cVar1 != '\0') {
      iVar3 = param_1 + 0x60;
      uVar2 = *(undefined4 *)(param_1 + 0xc);
      (**(code **)PTR_DAT_00f0776c)();
      FUN_009de724(param_1,extraout_EDX,extraout_ECX,uVar2,iVar3);
    }
  }
  return *(undefined4 *)(param_1 + 0x60);
}

