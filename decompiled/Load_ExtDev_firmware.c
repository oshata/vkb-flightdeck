/* Load_ExtDev_firmware @ 0x47a37c */

undefined4 __stdcall Load_ExtDev_firmware(void)

{
  int *piVar1;
  int iVar2;
  char cVar3;
  int iVar4;
  undefined4 *puVar5;
  undefined4 uVar6;
  int *piVar7;
  undefined4 uVar8;
  undefined4 *in_FS_OFFSET;
  undefined1 auStack_20074 [126964];
  undefined4 local_6c;
  undefined1 local_48 [4];
  undefined1 local_44 [4];
  undefined1 local_40 [4];
  undefined1 local_3c [4];
  undefined1 local_38 [4];
  undefined1 local_34 [4];
  undefined1 local_30 [4];
  undefined1 local_2c [4];
  undefined4 local_28;
  undefined1 local_24 [4];
  undefined1 local_20 [4];
  undefined4 local_1c;
  undefined1 local_18 [4];
  undefined1 local_14 [4];
  undefined1 local_10 [4];
  undefined1 local_c [4];
  int local_8;
  
  iVar2 = 0x20;
  do {
    iVar4 = iVar2;
    iVar2 = iVar4 + -1;
  } while (iVar4 + -1 != 0);
  local_8 = iVar4;
  FUN_00bdea28(&DAT_00dcf25c);
  FUN_004047d8(&local_8);
  piVar1 = *(int **)(*(int *)PTR__MainForm_00f06e7c + 0x3d0);
  puVar5 = (undefined4 *)FUN_00bedf20(local_c,&DAT_00dcec78);
  FUN_0092e090(piVar1,*puVar5);
  FUN_00bee120(local_c,2);
  uVar8 = 0xffffffff;
  *PTR_DAT_00f074bc = 1;
  uVar6 = FUN_00bedf20(local_10,s_VKB_firmware_files___vkb_00dcec79);
  FUN_00bee148(piVar1 + 0x1e,uVar6);
  FUN_00bee120(local_10,2);
  cVar3 = (**(code **)(*piVar1 + 0x50))();
  if (cVar3 != '\0') {
    uVar6 = FUN_00404754(local_14);
    FUN_0092dfdc(piVar1,uVar6);
    FUN_0040eda4(local_18,local_14);
    FUN_00bed368(&local_8,local_18);
    FUN_00404784(local_18,2);
    FUN_00bee120(local_14,2);
    uVar6 = FUN_00404754(&local_1c);
    FUN_0092dfdc(piVar1,uVar6);
    uVar6 = FUN_00404754(local_20);
    FUN_007e14b0(local_1c,uVar6);
    FUN_0040eda4(local_24,local_20);
    FUN_00bed3a4(&DAT_00f31c90,local_24);
    FUN_00404784(local_24,2);
    FUN_00bee120(local_20,2);
    FUN_00bee120(&local_1c,2);
    uVar6 = FUN_00404754(&local_28);
    FUN_0092dfdc(piVar1,uVar6);
    piVar7 = (int *)FUN_007a3b50(PTR_PTR_00794b88,1,local_28);
    FUN_00bee120(&local_28,2);
    uVar8 = (**(code **)*piVar7)();
    iVar2 = *(int *)(iVar4 + 0x39c);
    uVar6 = FUN_00404754(local_34);
    FUN_007e05a8(uVar8,uVar6);
    FUN_0040eda4(local_38,local_34);
    uVar6 = FUN_004047d8(local_30);
    FUN_00404b44(local_2c,&DAT_00dcec92);
    FUN_0040ef78(&local_8,local_2c,uVar6);
    uVar6 = FUN_004047d8(local_3c);
    FUN_0040ef78(local_30,local_38,uVar6);
    uVar6 = FUN_004047d8(local_44);
    FUN_00404b44(local_40,&DAT_00dcec95);
    FUN_0040ef78(local_3c,local_40,uVar6);
    puVar5 = (undefined4 *)FUN_004069fc(local_48,local_44);
    piVar1 = *(int **)(iVar2 + 0x2a8);
    (**(code **)(*piVar1 + 0x38))(piVar1,*puVar5);
    FUN_00bee120(local_48,2);
    FUN_00404784(local_44,2);
    FUN_00404784(local_40,2);
    FUN_00404784(local_3c,2);
    FUN_00404784(local_38,2);
    FUN_00bee120(local_34,2);
    FUN_00404784(local_30,2);
    FUN_00404784(local_2c,2);
    (**(code **)(*piVar7 + 0xc))(piVar7,auStack_20074,uVar8);
    FUN_0080210c(piVar7);
    FUN_00944fb4(*(undefined4 *)(iVar4 + 0x390),0);
  }
  FUN_00404784(&local_8,2);
  *in_FS_OFFSET = local_6c;
  return uVar8;
}

