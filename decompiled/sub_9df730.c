/* sub_9df730 @ 0x9df710 */

void FUN_009df710(int param_1)

{
  int iVar1;
  int iVar2;
  int iVar3;
  int iVar4;
  undefined4 uVar5;
  int iVar6;
  int iVar7;
  bool bVar8;
  int local_14;
  
  bVar8 = *(int *)(param_1 + 0xb4) == -1;
  iVar1 = TObject(PTR_PTR_007904c8,1);
  FUN_009df4a8();
  iVar7 = *(int *)(*(int *)(param_1 + 0xa0) + 8) + -1;
  if (-1 < iVar7) {
    do {
      iVar2 = FUN_0079ea10(*(undefined4 *)(param_1 + 0xa0),iVar7);
      iVar6 = *(int *)(iVar1 + 8) + -1;
      if (-1 < iVar6) {
        do {
          iVar3 = FUN_0079ea10(iVar1,iVar6);
          if ((*(int *)(*(int *)(iVar3 + 0x4c) + 4) == *(int *)(*(int *)(iVar2 + 0x4c) + 4)) &&
             (*(char *)(iVar2 + 8) != '\0')) {
            iVar2 = 0;
            break;
          }
          iVar6 = iVar6 + -1;
        } while (iVar6 != -1);
      }
      if (iVar2 != 0) {
        FUN_009dde24(iVar2);
        FUN_009df408(param_1,iVar2);
        if (*(char *)(iVar2 + 9) == '\0') {
          FUN_0079e884(*(undefined4 *)(param_1 + 0xa0),iVar7);
          FUN_0080210c(iVar2);
        }
        bVar8 = true;
      }
      iVar7 = iVar7 + -1;
    } while (iVar7 != -1);
  }
  local_14 = *(int *)(iVar1 + 8);
  if (-1 < local_14 + -1) {
    iVar7 = 0;
    do {
      iVar2 = *(int *)(*(int *)(param_1 + 0xa0) + 8);
      if (-1 < iVar2 + -1) {
        iVar6 = 0;
        do {
          iVar3 = FUN_0079ea10(iVar1,iVar7);
          iVar3 = *(int *)(*(int *)(iVar3 + 0x4c) + 4);
          iVar4 = FUN_0079ea10(*(undefined4 *)(param_1 + 0xa0),iVar6);
          if (iVar3 == *(int *)(*(int *)(iVar4 + 0x4c) + 4)) {
            iVar3 = FUN_0079ea10(*(undefined4 *)(param_1 + 0xa0),iVar6);
            if (*(char *)(iVar3 + 8) != '\0') {
              iVar2 = FUN_0079ea10(iVar1,iVar7);
              *(undefined4 *)(iVar2 + 4) = 0;
              FUN_0079ea10(iVar1,iVar7);
              FUN_0080210c();
              FUN_0079ebc4(iVar1,iVar7,0);
              break;
            }
          }
          iVar6 = iVar6 + 1;
          iVar2 = iVar2 + -1;
        } while (iVar2 != 0);
      }
      iVar7 = iVar7 + 1;
      local_14 = local_14 + -1;
    } while (local_14 != 0);
  }
  local_14 = *(int *)(iVar1 + 8);
  if (-1 < local_14 + -1) {
    iVar7 = 0;
    do {
      iVar2 = FUN_0079ea10(iVar1,iVar7);
      if (iVar2 != 0) {
        uVar5 = FUN_0079ea10(iVar1,iVar7);
        FUN_0079e82c(*(undefined4 *)(param_1 + 0xa0),uVar5);
        bVar8 = true;
        uVar5 = FUN_0079ea10(iVar1,iVar7);
        FUN_009df3e8(param_1,uVar5);
      }
      iVar7 = iVar7 + 1;
      local_14 = local_14 + -1;
    } while (local_14 != 0);
  }
  FUN_0080210c(iVar1);
  *(undefined4 *)(param_1 + 0xa4) = 0;
  *(undefined4 *)(param_1 + 0xa8) = 0;
  *(undefined4 *)(param_1 + 0xac) = 0;
  local_14 = *(int *)(*(int *)(param_1 + 0xa0) + 8);
  if (-1 < local_14 + -1) {
    iVar1 = 0;
    do {
      iVar7 = FUN_0079ea10(*(undefined4 *)(param_1 + 0xa0),iVar1);
      *(int *)(param_1 + 0xa4) = *(int *)(param_1 + 0xa4) + ((*(byte *)(iVar7 + 9) ^ 1) & 0x7f);
      *(int *)(param_1 + 0xa8) = *(int *)(param_1 + 0xa8) + (uint)*(byte *)(iVar7 + 9);
      *(int *)(param_1 + 0xac) = *(int *)(param_1 + 0xac) + ((*(byte *)(iVar7 + 8) ^ 1) & 0x7f);
      iVar1 = iVar1 + 1;
      local_14 = local_14 + -1;
    } while (local_14 != 0);
  }
  *(int *)(param_1 + 0xa8) = *(int *)(param_1 + 0xa8) - *(int *)(param_1 + 0xac);
  if (bVar8) {
    FUN_009df434(param_1);
  }
  return;
}

