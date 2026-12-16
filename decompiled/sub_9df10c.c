/* sub_9df10c @ 0x9df0ec */

undefined4 __stdcall FUN_009df0ec(void)

{
  undefined4 uVar1;
  
  if (*(int *)PTR_DAT_00f0780c == 0) {
    uVar1 = 0xc0110020;
  }
  else {
    uVar1 = (**(code **)PTR_DAT_00f0780c)();
  }
  return uVar1;
}

