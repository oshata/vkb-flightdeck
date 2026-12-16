/* sub_9de7ac @ 0x9de7ac */

bool FUN_009de7ac(undefined4 param_1)

{
  char cVar1;
  int iVar2;
  bool bVar3;
  
  bVar3 = false;
  cVar1 = FUN_009ddcc4(param_1);
  if (cVar1 != '\0') {
    iVar2 = (**(code **)PTR_DAT_00f07780)();
    bVar3 = iVar2 != 0;
  }
  return bVar3;
}

