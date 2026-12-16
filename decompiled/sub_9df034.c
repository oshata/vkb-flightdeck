/* sub_9df034 @ 0x9df000 */

bool FUN_009df000(int param_1,LPVOID param_2,DWORD param_3,LPOVERLAPPED_COMPLETION_ROUTINE param_4)

{
  char cVar1;
  BOOL BVar2;
  bool bVar3;
  
  bVar3 = false;
  cVar1 = FUN_009ddd6c(param_1,0);
  if (cVar1 != '\0') {
    FUN_00801bb8(param_1 + 0x18,0x14,0);
    *(int *)(param_1 + 0x28) = param_1;
    BVar2 = ReadFileEx(*(HANDLE *)(param_1 + 0x10),param_2,param_3,(LPOVERLAPPED)(param_1 + 0x18),
                       param_4);
    bVar3 = BVar2 != 0;
  }
  return bVar3;
}

