/* sub_9df190 @ 0x9df154 */

bool FUN_009df154(undefined4 param_1)

{
  char cVar1;
  int iVar2;
  bool bVar3;
  
  bVar3 = false;
  if (*(int *)PTR_DAT_00f077a8 != 0) {
    cVar1 = FUN_009ddcc4(param_1);
    if (cVar1 != '\0') {
      iVar2 = (**(code **)PTR_DAT_00f077a8)();
      bVar3 = iVar2 != 0;
    }
  }
  return bVar3;
}

