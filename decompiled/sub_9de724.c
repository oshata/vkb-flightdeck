/* sub_9de724 @ 0x9de724 */

void FUN_009de724(int param_1)

{
  if (*(HANDLE *)(param_1 + 0xc) != (HANDLE)0xffffffff) {
    CloseHandle(*(HANDLE *)(param_1 + 0xc));
  }
  *(undefined4 *)(param_1 + 0x68) = 0;
  *(undefined4 *)(param_1 + 0xc) = 0xffffffff;
  return;
}

