/* sub_428060 @ 0x427e34 */

void Get_ButtonsP_Active(int param_1)

{
  byte bVar1;
  undefined2 *puVar2;
  byte *pbVar3;
  int iVar4;
  int iVar5;
  int *piVar6;
  int iVar7;
  int iVar8;
  
  if (DAT_00f08192 == '\x06') {
    iVar5 = 0;
    puVar2 = &DAT_00f0fa48;
    do {
      *puVar2 = 0;
      iVar5 = iVar5 + 1;
      puVar2 = puVar2 + 1;
    } while (iVar5 < 0x80);
    if (DAT_00f081a3 == '\0') {
      if ((char)((DAT_00f08df3 & 8) >> 3) != '\0') {
        iVar5 = 0;
        piVar6 = (int *)(param_1 + 0x30b8);
        do {
          iVar7 = *piVar6;
          if (iVar7 != 0) {
            if ((*(char *)(iVar7 + 0x509) != '\0') && (*(char *)(iVar7 + 0x37a) != '\0')) {
              iVar8 = 0;
              pbVar3 = (byte *)(iVar7 + 0x40a);
              do {
                if (*pbVar3 != 0xff) {
                  bVar1 = *pbVar3;
                  (&DAT_00f0fa48)[*pbVar3] = 1;
                  if (*(int *)(param_1 + 0x37ac + (uint)bVar1 * 4) != 0) {
                    *(char *)(*(int *)(param_1 + 0x37ac + (uint)bVar1 * 4) + 0x50a) = (char)iVar5;
                    *(char *)(*(int *)(param_1 + 0x37ac + (uint)bVar1 * 4) + 0x50b) = (char)iVar8;
                  }
                }
                iVar8 = iVar8 + 1;
                pbVar3 = pbVar3 + 1;
              } while (iVar8 < 0x10);
            }
            if (*(char *)(iVar7 + 0x37c) != '\0') {
              iVar5 = iVar5 + 1;
              piVar6 = piVar6 + 1;
            }
          }
          iVar5 = iVar5 + 1;
          piVar6 = piVar6 + 1;
        } while (iVar5 < 0x80);
      }
    }
    else if ((char)((DAT_00f09df3 & 8) >> 3) != '\0') {
      iVar5 = 0;
      piVar6 = (int *)(param_1 + 0x32b8);
      do {
        iVar7 = *piVar6;
        if (iVar7 != 0) {
          if (*(char *)(iVar7 + 0x456) != '\0') {
            iVar8 = 0;
            pbVar3 = (byte *)(iVar7 + 0x446);
            do {
              if ((*pbVar3 != 0xff) && (bVar1 = *pbVar3, *(char *)(iVar7 + 0x3b6) != '\0')) {
                if (*(int *)(param_1 + 0x35ac + (uint)bVar1 * 4) != 0) {
                  *(char *)(*(int *)(param_1 + 0x35ac + (uint)bVar1 * 4) + 0x457) = (char)iVar5;
                  *(char *)(*(int *)(param_1 + 0x35ac + (uint)bVar1 * 4) + 0x458) = (char)iVar8;
                }
                if (*(int *)(param_1 + 0x37ac + (uint)bVar1 * 4) != 0) {
                  *(char *)(*(int *)(param_1 + 0x37ac + (uint)bVar1 * 4) + 0x50a) = (char)iVar5;
                  *(char *)(*(int *)(param_1 + 0x37ac + (uint)bVar1 * 4) + 0x50b) = (char)iVar8;
                }
                (&DAT_00f0fa48)[bVar1] = 1;
              }
              iVar8 = iVar8 + 1;
              pbVar3 = pbVar3 + 1;
            } while (iVar8 < 0x10);
          }
          if (*(char *)(iVar7 + 0x3b8) != '\0') {
            iVar5 = iVar5 + 1;
            piVar6 = piVar6 + 1;
          }
        }
        iVar5 = iVar5 + 1;
        piVar6 = piVar6 + 1;
      } while (iVar5 < 0x80);
    }
    if (DAT_00f081c5 != '\0') {
      for (iVar5 = 0; iVar5 < (int)(uint)DAT_00f08184; iVar5 = iVar5 + 1) {
        if (DAT_00f081a3 == '\0') {
          iVar7 = iVar5 * 4;
          if ((byte)(((byte)(&DAT_00f08e1d)[iVar7] >> 6) +
                    (char)((((byte)(&DAT_00f08e1e)[iVar7] & 0x20) >> 5) << 2)) == '\x02') {
            if (((&DAT_00f08e1c)[iVar7] & 7) == 1) {
              iVar8 = 4;
            }
            else {
              iVar8 = 8;
            }
            for (iVar4 = 0; iVar4 < iVar8; iVar4 = iVar4 + 1) {
              (&DAT_00f0fa48)[((byte)(&DAT_00f08e1f)[iVar7] & 0x7f) + iVar4] =
                   (&DAT_00f0fa48)[((byte)(&DAT_00f08e1f)[iVar7] & 0x7f) + iVar4] + 1;
            }
          }
        }
        else {
          iVar7 = iVar5 * 6;
          if ((byte)((char)(((byte)(&DAT_00f0c85a)[iVar7] & 0xc) >> 2) +
                    ((byte)(&DAT_00f0c85b)[iVar7] >> 1 & 1) * '\x04') == '\x02') {
            if (((&DAT_00f0c858)[iVar7] & 7) == 1) {
              iVar8 = 4;
            }
            else {
              iVar8 = 8;
            }
            for (iVar4 = 0; iVar4 < iVar8; iVar4 = iVar4 + 1) {
              (&DAT_00f0fa48)[((byte)(&DAT_00f0c85c)[iVar7] & 0x7f) + iVar4] =
                   (&DAT_00f0fa48)[((byte)(&DAT_00f0c85c)[iVar7] & 0x7f) + iVar4] + 1;
            }
          }
        }
      }
    }
  }
  return;
}

