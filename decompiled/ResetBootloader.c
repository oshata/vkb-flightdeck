/* ResetBootloader @ 0x412354 */

/* WARNING: Globals starting with '_' overlap smaller symbols at the same address */

void ResetBootloader(int param_1,undefined4 param_2)

{
  char cVar1;
  undefined4 uVar2;
  undefined4 *puVar3;
  int iVar4;
  undefined2 extraout_var;
  undefined4 *in_FS_OFFSET;
  undefined1 local_34;
  undefined4 local_30;
  undefined1 local_c [4];
  undefined1 local_8 [4];
  
  FUN_00bdea28(&DAT_00db0690);
  uVar2 = FUN_00404754(local_8);
  FUN_00945098(*(undefined4 *)(param_1 + 0x3cc),uVar2);
  puVar3 = (undefined4 *)FUN_0040eda4(local_c,local_8);
  uVar2 = *puVar3;
  iVar4 = FUN_004e958c();
  FUN_00404784(local_c,2,uVar2);
  FUN_00bee120(local_8,2);
  FUN_00bde42f();
  if (iVar4 != 0) {
    DAT_00fbaa80 = (undefined1)iVar4;
    DAT_00fbaa81 = 0xa5;
    DAT_00fbaa82 = 0x5a;
    local_34 = (undefined1)param_2;
    DAT_00fbaa83 = local_34;
    DAT_00fbaa84 = (undefined1)((uint)param_2 >> 8);
    if ((DAT_00f08192 == '\x06') && (DAT_00f0897b != '\0')) {
      FUN_00bde264();
      FUN_004e9a58();
    }
  }
  if ((DAT_00f08b84 != 0) && (*(char *)(DAT_00f08b84 + 8) != '\0')) {
    cVar1 = FUN_009de7e0(DAT_00f08b84,&DAT_00fbaa80,_DAT_00f0819e);
    if (cVar1 != '\0') {
      FUN_0040fae8(param_1,&DAT_00fbaa80,CONCAT22(extraout_var,DAT_00f0819e),1);
    }
  }
  *in_FS_OFFSET = local_30;
  return;
}

