/* sub_9defc0 @ 0x9defc0 */

bool FUN_009defc0(int param_1,LPCVOID param_2,DWORD param_3,LPDWORD param_4)

{
  char cVar1;
  BOOL BVar2;
  bool bVar3;
  
  bVar3 = false;
  cVar1 = FUN_009ddcc4(param_1);
  if (cVar1 != '\0') {
    BVar2 = WriteFile(*(HANDLE *)(param_1 + 0xc),param_2,param_3,param_4,(LPOVERLAPPED)0x0);
    bVar3 = BVar2 != 0;
  }
  return bVar3;
}

