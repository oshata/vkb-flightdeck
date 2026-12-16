/* btnSaveParamClick @ 0x4257f0 */

void btnSaveParamClick(undefined4 param_1,byte param_2,byte param_3,undefined1 param_4)

{
  char cVar1;
  undefined4 uVar2;
  uint uVar3;
  undefined4 *in_FS_OFFSET;
  undefined4 local_4c;
  undefined1 local_28 [4];
  undefined1 local_24 [4];
  undefined1 local_20 [4];
  undefined1 local_1c [4];
  undefined1 local_18 [4];
  undefined1 local_14 [4];
  undefined1 local_10 [4];
  undefined1 local_c [4];
  undefined1 local_8 [4];
  
  FUN_00bdea28(&DAT_00db531c);
  FUN_00bed178(&param_4,&param_4);
  FUN_00404b44(local_8,&DAT_00dad6b6);
  cVar1 = FUN_00bed424(&param_4,local_8);
  FUN_00404784(local_8,2);
  if (cVar1 != '\0') {
    uVar3 = (uint)param_2;
    if (uVar3 != 0xff) {
      uVar2 = FUN_004047d8(local_c);
      FUN_0040eed4(&DAT_00dad6b7,&param_4,uVar2);
      FUN_00bed368(&param_4,local_c);
      FUN_00404784(local_c,2);
      FUN_00bedf20(local_10,&DAT_00dad6b9);
      cVar1 = FUN_00bee200(&DAT_00f0ffc8 + uVar3 * 4,local_10);
      FUN_00bee120(local_10,2);
      if (cVar1 != '\0') {
        FUN_00404b00(local_14,&PTR_PTR_00dad6ba,0xffffffff);
        FUN_00bed380(&param_4,local_14);
        FUN_00404784(local_14,2);
      }
      FUN_004069fc(local_18,&param_4);
      FUN_00bee15c(&DAT_00f0ffc8 + (uint)param_2 * 4,local_18);
      FUN_00bee120(local_18,2);
      (&DAT_00f10048)[uVar3] = (&DAT_00f10048)[uVar3] + 1;
    }
    if ((param_2 != param_3) && (param_3 != 0xff)) {
      uVar2 = FUN_004047d8(local_1c);
      FUN_0040eed4(&DAT_00dad6c2,&param_4,uVar2);
      FUN_00bed368(&param_4,local_1c);
      FUN_00404784(local_1c,2);
      FUN_00bedf20(local_20,&DAT_00dad6c4);
      cVar1 = FUN_00bee200(&DAT_00f0ffc8 + (uint)param_3 * 4,local_20);
      FUN_00bee120(local_20,2);
      if (cVar1 != '\0') {
        FUN_00404b00(local_24,&PTR_PTR_00dad6c6,0xffffffff);
        FUN_00bed380(&param_4,local_24);
        FUN_00404784(local_24,2);
      }
      FUN_004069fc(local_28,&param_4);
      FUN_00bee15c(&DAT_00f0ffc8 + (uint)param_3 * 4,local_28);
      FUN_00bee120(local_28,2);
      (&DAT_00f10048)[param_3] = (&DAT_00f10048)[param_3] + 1;
    }
  }
  FUN_00404784(&param_4,2);
  *in_FS_OFFSET = local_4c;
  return;
}

