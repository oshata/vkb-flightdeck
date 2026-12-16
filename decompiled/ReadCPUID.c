/* ReadCPUID @ 0x4111dc */

void ReadCPUID(int param_1,byte param_2)

{
  param_2 = param_2 & 0xf;
  _Acimage_TsCustomImage_SetImageIndex_qqrxi(*(undefined4 *)(param_1 + 0x8e0),param_2);
  if (((param_2 == 0) || (param_2 == 0xff)) && ((DAT_00f0819a == '\0' || (DAT_00f08199 < 2)))) {
    FUN_00944fb4(*(undefined4 *)(param_1 + 0x8e0),0);
    FUN_00944fb4(*(undefined4 *)(param_1 + 0x8dc),0);
    return;
  }
  FUN_00944fb4(*(undefined4 *)(param_1 + 0x8e0),1);
  FUN_00944fb4(*(undefined4 *)(param_1 + 0x8dc),1);
  return;
}

