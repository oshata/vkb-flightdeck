/* sub_40fae8 @ 0x40fae8 */

void FUN_0040fae8(undefined4 param_1,undefined4 param_2,undefined4 param_3,char param_4)

{
  int iVar1;
  int *piVar2;
  undefined4 uVar3;
  undefined4 *puVar4;
  undefined4 *in_FS_OFFSET;
  undefined4 local_3c;
  undefined1 local_18 [4];
  undefined1 local_14 [4];
  undefined1 local_10 [4];
  undefined1 local_c [4];
  undefined1 local_8 [4];
  
  FUN_00bdea28(&DAT_00dafd84);
  FUN_004047d8(local_8);
  if (param_4 == '\x01') {
    FUN_00404b44(local_c,&DAT_00dac502);
    FUN_00bed368(local_8,local_c);
    FUN_00404784(local_c,2);
  }
  else if (param_4 == '\x02') {
    FUN_00404b44(local_10,&DAT_00dac506);
    FUN_00bed368(local_8,local_10);
    FUN_00404784(local_10,2);
  }
  uVar3 = FUN_004047d8(local_14);
  FUN_00480120(param_2,param_3,uVar3);
  FUN_00bed380(local_8,local_14);
  FUN_00404784(local_14,2);
  if (param_4 == '\x03') {
    iVar1 = *(int *)(_MainForm + 0x478);
    puVar4 = (undefined4 *)FUN_004069fc(local_18,local_8);
    piVar2 = *(int **)(iVar1 + 0x2a8);
    (**(code **)(*piVar2 + 0x38))(piVar2,*puVar4);
    FUN_00bee120(local_18,2);
  }
  FUN_00404784(local_8,2);
  *in_FS_OFFSET = local_3c;
  return;
}

