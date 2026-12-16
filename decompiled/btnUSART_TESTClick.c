/* btnUSART_TESTClick @ 0x423d14 */

void __stdcall btnUSART_TESTClick(void)

{
  int *piVar1;
  int iVar2;
  char cVar3;
  SHORT SVar4;
  int iVar5;
  undefined4 uVar6;
  undefined4 *puVar7;
  uint uVar8;
  undefined4 *in_FS_OFFSET;
  undefined1 *puVar9;
  undefined4 local_4c;
  undefined1 local_28 [4];
  undefined4 local_24;
  undefined1 local_20 [4];
  undefined1 local_1c [4];
  undefined1 local_18 [4];
  undefined1 local_14 [4];
  undefined1 local_10 [4];
  undefined1 local_c [4];
  int local_8;
  
  iVar2 = 0x18;
  do {
    iVar5 = iVar2;
    iVar2 = iVar5 + -1;
  } while (iVar5 + -1 != 0);
  local_8 = iVar5;
  FUN_00bdea28(&DAT_00db4c38);
  if (*(int *)(iVar5 + 0x6ef3) != 0) {
    uVar6 = FUN_00404754(local_c);
    FUN_00945098(*(undefined4 *)(iVar5 + 0x47c),uVar6);
    puVar9 = local_c;
    FUN_00bedf20(local_10,&PTR_PTR_00dad52e);
    cVar3 = FUN_00bee1f4(puVar9,local_10);
    uVar8 = (uint)(cVar3 != '\0');
    FUN_00bee120(local_10,2);
    FUN_00bee120(local_c,2);
    if (uVar8 != 0) {
      puVar7 = (undefined4 *)FUN_00bedf20(local_14,s_HID_Controllers__00dad532);
      (**(code **)(**(int **)(iVar5 + 0x6ef3) + 0x60))(*(int **)(iVar5 + 0x6ef3),0,*puVar7);
      FUN_00bee120(local_14,2);
      puVar7 = (undefined4 *)FUN_00bedf20(local_18,&DAT_00dad543);
      (**(code **)(**(int **)(iVar5 + 0x6ef3) + 0x38))(*(int **)(iVar5 + 0x6ef3),*puVar7);
      FUN_00bee120(local_18,2);
      piVar1 = *(int **)(*(int *)(iVar5 + 0x478) + 0x2a8);
      (**(code **)(*piVar1 + 8))(piVar1,*(undefined4 *)(iVar5 + 0x6ef3));
      puVar7 = (undefined4 *)FUN_00bedf20(local_1c,s_HID_JOYSTICKS_List_txt_00dad544);
      (**(code **)(**(int **)(iVar5 + 0x6ef3) + 0x7c))(*(int **)(iVar5 + 0x6ef3),*puVar7);
      FUN_00bee120(local_1c,2);
    }
  }
  SVar4 = GetAsyncKeyState(0x11);
  if ((SVar4 != 0) && (4 < DAT_00f086d0 >> 5)) {
    FUN_009446d0(*(undefined4 *)(iVar5 + 0x47c),0x15e);
    piVar1 = *(int **)(iVar5 + 0xbcc);
    uVar8 = (**(code **)(*piVar1 + 0xf8))();
    (**(code **)(*piVar1 + 0xfc))(piVar1,uVar8 ^ 1);
    DAT_00f0897d = 1;
    cVar3 = (**(code **)(**(int **)(iVar5 + 0xbcc) + 0xf8))();
    iVar2 = *(int *)(_MainForm + 0x478);
    uVar6 = FUN_00404754(local_20);
    FUN_007e05a8(cVar3,uVar6);
    puVar9 = local_20;
    uVar6 = FUN_00404754(&local_24);
    FUN_00bee540(s_Poll___00dad55b,puVar9,uVar6);
    piVar1 = *(int **)(iVar2 + 0x2a8);
    (**(code **)(*piVar1 + 0x38))(piVar1,local_24);
    FUN_00bee120(&local_24,2);
    FUN_00bee120(local_20,2);
    DAT_00f08980 = cVar3 != '\0';
  }
  uVar6 = FUN_00404754(local_28);
  FUN_00945098(*(undefined4 *)(iVar5 + 0x47c),uVar6);
  FUN_0040eda4(&local_8,local_28);
  FUN_00bee120(local_28,2);
  FUN_00404784(&local_8,2);
  *in_FS_OFFSET = local_4c;
  return;
}

