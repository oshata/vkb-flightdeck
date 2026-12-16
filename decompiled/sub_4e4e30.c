/* sub_4e4e30 @ 0x4e4e30 */

/* WARNING: Globals starting with '_' overlap smaller symbols at the same address */

uint FUN_004e4e30(undefined4 param_1,char param_2)

{
  char cVar1;
  undefined4 uVar2;
  undefined4 *puVar3;
  undefined2 extraout_var;
  short unaff_BX;
  ushort uVar4;
  undefined4 *in_FS_OFFSET;
  undefined1 *puVar5;
  uint uVar6;
  uint local_54;
  undefined4 local_50;
  undefined1 local_2c [4];
  undefined1 local_28 [4];
  undefined1 local_24 [4];
  undefined1 local_20 [4];
  undefined1 local_1c [4];
  undefined1 local_18 [4];
  undefined1 local_14 [4];
  undefined4 local_10 [2];
  uint local_8;
  
  uVar6 = 3;
  do {
    local_54 = uVar6;
    uVar6 = local_54 - 1;
  } while (local_54 - 1 != 0);
  local_8 = local_54;
  FUN_00bdea28(&DAT_00dfc8c0);
  FUN_004047d8(local_10);
  FUN_004047d8(local_14);
  DAT_00fbbea4 = 0;
  if (DAT_00f08b84 != 0) {
    while (DAT_00fbbea4 < (int)local_54) {
      if (((DAT_00f08b84 != 0) && (*(char *)(DAT_00f08b84 + 8) != '\0')) &&
         (cVar1 = FUN_009de7ac(DAT_00f08b84,&DAT_00fbaa80,_DAT_00f0819e), cVar1 == '\0')) {
        FUN_00bec8fc();
        break;
      }
      if (DAT_00fbbea4 == 0) {
        uVar4 = (DAT_00f0819e + -8) - (ushort)(param_2 != '\0');
        if (DAT_00fbaa81 != 'Z') {
          uVar2 = FUN_00404754(local_18);
          FUN_007e0768(DAT_00fbaa81,2,uVar2);
          puVar5 = local_18;
          uVar2 = FUN_00404754(local_1c);
          FUN_00bee540(s_Read_fault___prefix_0x5A_error_00dfc70e,puVar5,uVar2);
          puVar3 = (undefined4 *)FUN_0040eda4(local_20,local_1c);
          FUN_0040fa18(*(undefined4 *)PTR__MainForm_00f06e7c,*puVar3,0);
          FUN_00404784(local_20,2);
          FUN_00bee120(local_1c,2);
          FUN_00bee120(local_18,2);
          FUN_0040fae8(*(undefined4 *)PTR__MainForm_00f06e7c,&DAT_00fbaa80,
                       CONCAT22(extraout_var,DAT_00f0819e),1);
          uVar6 = 0;
          DAT_00fbbeae = 0;
          FUN_00404784(local_14,2);
          FUN_00404784(local_10,2);
          *in_FS_OFFSET = local_50;
          return uVar6;
        }
        FUN_00bde264();
        if ((int)(uint)DAT_00fbbeae < (int)local_54) {
          local_54 = (uint)DAT_00fbbeae;
        }
      }
      else {
        uVar4 = DAT_00f0819e - (ushort)(param_2 != '\0');
      }
      if ((int)local_54 < (int)((uint)uVar4 + DAT_00fbbea4)) {
        uVar4 = (short)local_54 - (short)DAT_00fbbea4;
      }
      FUN_00bde264();
      DAT_00fbbea4 = DAT_00fbbea4 + (uint)uVar4;
      Sleep((uint)DAT_00f086ce);
      FUN_0040fae8(*(undefined4 *)PTR__MainForm_00f06e7c,&DAT_00fbaa80,_DAT_00f0819e & 0xffff,1);
    }
    unaff_BX = FUN_004e955c();
    uVar2 = FUN_00404754(local_24);
    FUN_007e05a8(local_54,uVar2);
    puVar5 = local_24;
    uVar2 = FUN_00404754(local_28);
    FUN_00bee540(s_DataSize__00dfc72d,puVar5,uVar2);
    puVar3 = (undefined4 *)FUN_0040eda4(local_2c,local_28);
    FUN_0040fa18(*(undefined4 *)PTR__MainForm_00f06e7c,*puVar3,0);
    FUN_00404784(local_2c,2);
    FUN_00bee120(local_28,2);
    FUN_00bee120(local_24,2);
  }
  if (unaff_BX != DAT_00fbbeb2) {
    FUN_004111bc();
    FUN_0040fa18(*(undefined4 *)PTR__MainForm_00f06e7c,local_10[0],0);
  }
  uVar6 = (uint)(unaff_BX == DAT_00fbbeb2);
  FUN_00404784(local_14,2);
  FUN_00404784(local_10,2);
  *in_FS_OFFSET = local_50;
  return uVar6;
}

