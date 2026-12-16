/* HidCtlDeviceData @ 0x437c08 */

undefined4 HidCtlDeviceData(undefined4 param_1,char param_2)

{
  undefined4 uVar1;
  
  if (DAT_00f081a3 == '\0') {
    if (param_2 == '\x01') {
      if (DAT_00f081a4 == '\0') {
        return 0xc;
      }
      if (DAT_00f081cf == '\0') {
        return 0x20;
      }
      uVar1 = 0x34;
    }
    else {
      uVar1 = 0;
    }
    return uVar1;
  }
  if (param_2 == '\x01') {
    return 0x20;
  }
  if (param_2 == '\x02') {
    return 0x14;
  }
  return 0;
}

