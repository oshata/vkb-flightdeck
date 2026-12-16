/* sub_4e958c @ 0x4e958c */

undefined4 __stdcall FUN_004e958c(undefined1 param_1)

{
  char cVar1;
  undefined4 *puVar2;
  undefined4 uVar3;
  undefined4 *in_FS_OFFSET;
  undefined4 local_30;
  undefined1 local_c [4];
  undefined1 local_8 [4];
  
  FUN_00bdea28(&DAT_00e024b4);
  FUN_00bed178(&param_1,&param_1);
  uVar3 = 0;
  FUN_00404b44(local_8,&DAT_00e02356);
  cVar1 = FUN_00bed424(&param_1,local_8);
  FUN_00404784(local_8,2);
  if (cVar1 != '\0') {
    puVar2 = (undefined4 *)FUN_004069fc(local_c,&param_1);
    uVar3 = FUN_007e07a4(*puVar2);
    FUN_00bee120(local_c,2);
  }
  FUN_00404784(&param_1,2);
  *in_FS_OFFSET = local_30;
  return uVar3;
}

