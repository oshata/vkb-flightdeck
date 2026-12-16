/* Get_PhysicalButtons_Map @ 0x428290 */

void Get_PhysicalButtons_Map(int param_1)

{
  int iVar1;
  int *piVar2;
  int iVar3;
  byte *pbVar4;
  int iVar5;
  
  if (DAT_00f08192 == '\x06') {
    FUN_00bde42f();
  }
  if (DAT_00f081a3 == '\0') {
    iVar3 = 0;
    piVar2 = (int *)(param_1 + 0x30b8);
    do {
      iVar1 = *piVar2;
      if (iVar1 != 0) {
        if ((*(char *)(iVar1 + 0x509) != '\0') && (*(char *)(iVar1 + 0x37a) != '\0')) {
          iVar5 = 0;
          pbVar4 = (byte *)(iVar1 + 0x40a);
          do {
            if (*pbVar4 != 0xff) {
              (&DAT_00f0fdc8)[*pbVar4] = (&DAT_00f0fdc8)[*pbVar4] + '\x01';
            }
            iVar5 = iVar5 + 1;
            pbVar4 = pbVar4 + 1;
          } while (iVar5 < 0x10);
        }
        if (*(char *)(iVar1 + 0x37c) != '\0') {
          iVar3 = iVar3 + 1;
          piVar2 = piVar2 + 1;
        }
      }
      iVar3 = iVar3 + 1;
      piVar2 = piVar2 + 1;
    } while (iVar3 < 0x80);
  }
  else {
    iVar3 = 0;
    piVar2 = (int *)(param_1 + 0x32b8);
    do {
      iVar1 = *piVar2;
      if (iVar1 != 0) {
        if ((*(char *)(iVar1 + 0x456) != '\0') && (*(char *)(iVar1 + 0x3b6) != '\0')) {
          iVar5 = 0;
          pbVar4 = (byte *)(iVar1 + 0x446);
          do {
            if (*pbVar4 != 0xff) {
              (&DAT_00f0fdc8)[*pbVar4] = (&DAT_00f0fdc8)[*pbVar4] + '\x01';
            }
            iVar5 = iVar5 + 1;
            pbVar4 = pbVar4 + 1;
          } while (iVar5 < 0x10);
        }
        if (*(char *)(iVar1 + 0x3b8) != '\0') {
          iVar3 = iVar3 + 1;
          piVar2 = piVar2 + 1;
        }
      }
      iVar3 = iVar3 + 1;
      piVar2 = piVar2 + 1;
    } while (iVar3 < 0x80);
  }
  return;
}

