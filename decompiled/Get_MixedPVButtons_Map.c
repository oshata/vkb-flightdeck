/* Get_MixedPVButtons_Map @ 0x428230 */

void Get_MixedPVButtons_Map(int param_1)

{
  int *piVar1;
  int iVar2;
  char *pcVar3;
  
  if (DAT_00f08192 == '\x06') {
    FUN_00bde42f();
    Set_ButtonsP_Active(param_1);
    Get_Regs_Active(param_1);
    iVar2 = 0;
    pcVar3 = &DAT_00f0fd48;
    piVar1 = (int *)(param_1 + 0x30b8);
    do {
      if ((*piVar1 != 0) && (*(char *)(*piVar1 + 0x37a) != '\0')) {
        *pcVar3 = *pcVar3 + '\x01';
      }
      iVar2 = iVar2 + 1;
      pcVar3 = pcVar3 + 1;
      piVar1 = piVar1 + 1;
    } while (iVar2 < 0x80);
  }
  return;
}

