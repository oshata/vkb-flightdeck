/* Get_Dev_VIDPID @ 0x40f950 */

void Get_Dev_VIDPID(int param_1)

{
  int iVar1;
  undefined4 uVar2;
  
  FUN_00921ae4(*(undefined4 *)(param_1 + 0x444),0);
  iVar1 = FUN_0090cb70(*(undefined4 *)PTR_DAT_00f07460);
  if (iVar1 < *(int *)(_MainForm + 0x54)) {
    FUN_009446d0(_MainForm,0x3fa);
    FUN_0090308c(*(undefined4 *)(param_1 + 0x290),0x2ee);
    iVar1 = *(int *)(param_1 + 0x290);
    *(undefined2 *)(iVar1 + 8) = 0;
    FUN_009030b0(iVar1,1);
  }
  else {
    FUN_009030b0(*(undefined4 *)(param_1 + 0x290),0);
    FUN_009446d0(_MainForm,0x3fa);
  }
  uVar2 = _Sskinmanager_TsSkinManager_GetGlobalColor_qqrv(*(undefined4 *)(_MainForm + 0x39c));
  DAT_00f08959 = FUN_0040f8c0(param_1,uVar2);
  return;
}

