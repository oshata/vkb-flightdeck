/* sub_9de7e0 @ 0x9de7e0 */

bool FUN_009de7e0(undefined4 param_1)

{
  char cVar1;
  int iVar2;
  bool bVar3;
  
  bVar3 = false;
  cVar1 = FUN_009ddcc4(param_1);
  if (cVar1 != '\0') {
    iVar2 = (**(code **)PTR_DAT_00f07784)();
    bVar3 = iVar2 != 0;
  }
  return bVar3;
}

