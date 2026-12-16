/* sub_42a684 @ 0x42a60c */

void FUN_0042a60c(int param_1)

{
  undefined4 uVar1;
  undefined4 uVar2;
  undefined4 *in_FS_OFFSET;
  undefined4 local_34;
  undefined1 local_10 [4];
  undefined1 local_c [4];
  undefined1 local_8 [4];
  
  FUN_00bdea28(&DAT_00db60f4);
  FUN_00921af4(*(undefined4 *)(param_1 + 0x634),0xfa);
  uVar2 = 0x808080;
  DAT_00f08986 = (DAT_00f08174 & *(byte *)(*(int *)(param_1 + 0x440) + 0x48) & DAT_00f0815c != 0 &
                 DAT_00f08178 != DAT_00f0817c) != 0;
  uVar1 = 0;
  if ((bool)DAT_00f08986) {
    uVar1 = 1;
    uVar2 = 0xff;
  }
  else if (*(char *)(*(int *)(param_1 + 0x440) + 0x48) != '\0') {
    uVar1 = 2;
    uVar2 = 0x8000;
  }
  if (*(int *)(param_1 + 0x5cfc) != 0) {
    FUN_004e5d8c(*(int *)(param_1 + 0x5cfc),uVar1,uVar2);
    if (DAT_00f08986 == '\0') {
      if (DAT_00f08174 == 0) {
        FUN_00bee148(*(int *)(param_1 + 0x5cfc) + 0x88,&DAT_00fb6be4);
      }
      if (*(char *)(*(int *)(param_1 + 0x440) + 0x48) == '\0') {
        FUN_00bedf20(local_8,s___Timer4_disabled_00dad7b2);
        FUN_00bee15c(*(int *)(param_1 + 0x5cfc) + 0x88,local_8);
        FUN_00bee120(local_8,2);
      }
      if (DAT_00f0815c == 0) {
        FUN_00bedf20(local_c,s___hThread1_NULL_00dad7c7);
        FUN_00bee15c(*(int *)(param_1 + 0x5cfc) + 0x88,local_c);
        FUN_00bee120(local_c,2);
      }
      if (DAT_00f08178 == DAT_00f0817c) {
        FUN_00bedf20(local_10,s___Thread_timer_failed_00dad7da);
        FUN_00bee15c(*(int *)(param_1 + 0x5cfc) + 0x88,local_10);
        FUN_00bee120(local_10,2);
      }
    }
    else {
      FUN_00bee148(*(int *)(param_1 + 0x5cfc) + 0x88,&DAT_00fb6a64);
    }
  }
  if ((DAT_00f08b84 != 0) && (DAT_00f08967 != '\0')) {
    DI_Release(param_1,DAT_00f08b84);
  }
  *in_FS_OFFSET = local_34;
  return;
}

