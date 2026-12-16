/* sub_9df454 @ 0x9df448 */

void FUN_009df448(int param_1,UINT *param_2)

{
  UINT UVar1;
  
  if (((((*(byte *)(param_1 + 0x1c) & 8) == 0) && (*param_2 == 0x219)) && (param_2[1] == 7)) &&
     (*(char *)(param_1 + 0xb0) == '\0')) {
    *(UINT *)(param_1 + 0xb4) = param_2[2];
    *(undefined1 *)(param_1 + 0xb0) = 1;
    FUN_009df710(param_1);
    *(undefined1 *)(param_1 + 0xb0) = 0;
  }
  UVar1 = DefWindowProcW(*(HWND *)(param_1 + 0xb8),*param_2,param_2[1],param_2[2]);
  param_2[3] = UVar1;
  return;
}

