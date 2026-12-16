/* LoadParamExecute @ 0x413acc */

void LoadParamExecute(undefined4 param_1)

{
  undefined4 *puVar1;
  undefined4 *in_FS_OFFSET;
  undefined4 local_2c;
  undefined1 local_8 [4];
  
  FUN_00bdea28(&DAT_00db0ba8);
  puVar1 = (undefined4 *)FUN_00bedf20(local_8,&DAT_00dac943);
  btnWriteParamClick(param_1,*puVar1);
  FUN_00bee120(local_8,2);
  *in_FS_OFFSET = local_2c;
  return;
}

