/* Load_firmware @ 0x47aaac */

void Load_firmware(int param_1,undefined4 param_2,undefined1 *param_3)

{
  DAT_00f087af = FUN_00904cac(param_1);
  DAT_00f087b3 = FUN_00904c8c(param_1);
  *(undefined1 *)(param_1 + 0x3bc) = 0;
  *param_3 = 2;
  return;
}

