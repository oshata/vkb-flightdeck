/* Get_Regs_Active @ 0x427d70 */

void Get_Regs_Active(int param_1)

{
  int iVar1;
  int *piVar2;
  int iVar3;
  int *piVar4;
  
  if (DAT_00f08192 == '\x06') {
    iVar3 = 0;
    piVar4 = &DAT_00f0f848;
    piVar2 = (int *)(param_1 + 0x32b8);
    do {
      if (DAT_00f081a3 == '\0') {
        iVar1 = piVar2[-0x80];
        if (iVar1 != 0) {
          *(bool *)(iVar1 + 0x37a) = *piVar4 != 0;
          *(short *)(iVar1 + 0x37e) = (short)*piVar4;
        }
      }
      else {
        iVar1 = *piVar2;
        if (iVar1 != 0) {
          *(bool *)(iVar1 + 0x3b6) = *piVar4 != 0;
          *(short *)(iVar1 + 0x3ba) = (short)*piVar4;
        }
      }
      iVar3 = iVar3 + 1;
      piVar4 = piVar4 + 1;
      piVar2 = piVar2 + 1;
    } while (iVar3 < 0x80);
  }
  return;
}

