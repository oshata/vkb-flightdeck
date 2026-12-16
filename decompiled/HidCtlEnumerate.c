/* HidCtlEnumerate @ 0x4133f0 */

void HidCtlEnumerate(int param_1)

{
  int iVar1;
  undefined4 uVar2;
  int *piVar3;
  code *pcStack_20;
  int iStack_1c;
  undefined4 uStack_18;
  undefined4 uStack_14;
  
  if (DAT_00f08b84 != 0) {
    FUN_009de5c8();
    DAT_00f08b84 = 0;
    iVar1 = (**(code **)(**(int **)(*(int *)(param_1 + 0x3c8) + 0x288) + 0x14))();
    if (0 < iVar1) {
      iVar1 = (**(code **)(**(int **)(param_1 + 0x3c8) + 0xf8))();
      if (-1 < iVar1) {
        piVar3 = *(int **)(param_1 + 0x3c8);
        uVar2 = (**(code **)(*piVar3 + 0xf8))();
        piVar3 = (int *)piVar3[0xa2];
        piVar3 = (int *)(**(code **)(*piVar3 + 0x18))(piVar3,uVar2);
        if (piVar3 != (int *)0x0) {
          DAT_00f08b84 = (**(code **)(*piVar3 + 0x18))(piVar3,0);
        }
        if ((*(char *)(*(int *)(param_1 + 0x3b4) + 0x1c0) == '\0') ||
           (*(char *)(DAT_00f08b84 + 0xb0) == '\0')) {
          uStack_18 = 0;
          uStack_14 = 0;
          FUN_009de5c8(DAT_00f08b84,0,&uStack_18,0,0);
          FUN_00891550(*(undefined4 *)(param_1 + 0x3b4),0);
        }
        else {
          pcStack_20 = FUN_00413350;
          iStack_1c = param_1;
          FUN_009de5c8(DAT_00f08b84,&pcStack_20,*(int *)(param_1 + 0x3b4),FUN_00413350,param_1);
        }
      }
    }
  }
  return;
}

