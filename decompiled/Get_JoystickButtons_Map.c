/* Get_JoystickButtons_Map @ 0x428478 */

void Get_JoystickButtons_Map(undefined4 param_1,undefined4 param_2)

{
  undefined4 uVar1;
  undefined4 uVar2;
  undefined4 *puVar3;
  int iVar4;
  undefined4 *in_FS_OFFSET;
  undefined4 uStack_2c;
  undefined1 auStack_8 [4];
  
  FUN_00bdea28(&DAT_00db5828);
  uVar1 = FUN_00bdf60c(param_2,PTR__Sspinedit_TsSpinEdit__00cca3a4);
  Set_ButtonsL_Active(param_1);
  uVar2 = _Sspinedit_TsSpinEdit_GetValue_qqrv(uVar1);
  puVar3 = (undefined4 *)FUN_0040eda4(auStack_8,&DAT_00fb6d54);
  iVar4 = GetCyclicSwitchN(param_1,&DAT_00f0fe48,*puVar3,param_2,uVar2);
  FUN_00404784(auStack_8,2);
  if (99 < iVar4) {
    _Sspinedit_TsSpinEdit_SetValue_qqrj(uVar1);
  }
  *in_FS_OFFSET = uStack_2c;
  return;
}

