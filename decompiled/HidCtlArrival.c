/* HidCtlArrival @ 0x43c17c */

void HidCtlArrival(int param_1)

{
  if ((DAT_00f08968 == '\0') || (DAT_00f0896d == '\0')) {
    FUN_00921af4(*(undefined4 *)(param_1 + 0xa8c),100);
    FUN_00921ae4(*(undefined4 *)(param_1 + 0xa8c),1);
  }
  else if (DAT_00f08b84 != 0) {
    DAT_00f08968 = 0;
    btnBootloaderClick(param_1);
    return;
  }
  return;
}

