/* cbAutoConnectClick @ 0x440030 */

void cbAutoConnectClick(int param_1,undefined4 param_2,undefined4 param_3)

{
  int *piVar1;
  
  if (((DAT_00f081aa != '\0' || DAT_00f081ad != '\0') || DAT_00f081af != '\0') ||
      DAT_00f081b9 != '\0') {
    piVar1 = (int *)FUN_008f40ec(param_3);
    (**(code **)(*piVar1 + 0x44))
              (piVar1,8,3,*(undefined4 *)(*(int *)(*(int *)(param_1 + 0xb90) + 0x1b8) + 0xc));
    FUN_00944fb4(*(undefined4 *)(param_1 + 0xbdc),1);
  }
  return;
}

