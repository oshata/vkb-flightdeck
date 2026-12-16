/* WriteBtnClick @ 0x4141b4 */

void WriteBtnClick(int param_1)

{
  int iVar1;
  int *piVar2;
  undefined4 uVar3;
  int *piVar4;
  undefined4 *in_FS_OFFSET;
  undefined4 local_30;
  
  FUN_00bdea28(&DAT_00db0dac);
  iVar1 = (**(code **)(**(int **)(*(int *)(param_1 + 0x3c8) + 0x288) + 0x14))();
  if (0 < iVar1) {
    iVar1 = (**(code **)(**(int **)(param_1 + 0x3c8) + 0xf8))();
    if (-1 < iVar1) {
      piVar2 = (int *)FUN_0044e348(PTR_PTR_00dc0790,1,param_1);
      iVar1 = *(int *)(param_1 + 0x3c8);
      uVar3 = (**(code **)(**(int **)(param_1 + 0x3c8) + 0xf8))();
      piVar4 = *(int **)(iVar1 + 0x288);
      piVar4 = (int *)(**(code **)(*piVar4 + 0x18))(piVar4,uVar3);
      if (piVar4 != (int *)0x0) {
        iVar1 = (**(code **)(*piVar4 + 0x18))(piVar4,0);
        piVar2[0xfc] = iVar1;
      }
      (**(code **)(*piVar2 + 0x120))();
      if (piVar2 != (int *)0x0) {
        (**(code **)(*piVar2 + -4))(piVar2,3);
      }
    }
  }
  *in_FS_OFFSET = local_30;
  return;
}

