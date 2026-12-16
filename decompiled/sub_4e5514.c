/* sub_4e5514 @ 0x4e5514 */

/* WARNING: Globals starting with '_' overlap smaller symbols at the same address */

undefined4 FUN_004e5514(byte param_1,ushort param_2,undefined2 param_3,undefined1 param_4)

{
  bool bVar1;
  char cVar2;
  undefined4 uVar3;
  undefined4 *puVar4;
  undefined2 extraout_var;
  char cVar5;
  ushort uVar6;
  undefined4 *in_FS_OFFSET;
  undefined1 *puVar7;
  char local_7f;
  undefined4 local_74;
  undefined1 local_50 [4];
  undefined1 local_4c [4];
  undefined1 local_48 [4];
  undefined1 local_44 [4];
  undefined1 local_40 [4];
  undefined1 local_3c [4];
  undefined1 local_38 [4];
  undefined1 local_34 [4];
  undefined1 local_30 [4];
  undefined1 local_2c [4];
  undefined1 local_28 [4];
  undefined1 local_24 [4];
  undefined1 local_20 [4];
  undefined1 local_1c [4];
  undefined1 local_18 [4];
  undefined1 local_14 [4];
  undefined1 local_10 [4];
  undefined1 local_c [8];
  
  FUN_00bdea28(&DAT_00dfcab8);
  local_7f = '\0';
  cVar5 = '\x01';
  bVar1 = true;
  FUN_00bde42f();
  if (DAT_00f08b84 == 0) {
    uVar3 = 0;
    *in_FS_OFFSET = local_74;
  }
  else {
    uVar3 = FUN_00404754(local_1c);
    FUN_007e05a8(param_2,uVar3);
    puVar7 = local_1c;
    uVar3 = FUN_00404754(local_c);
    FUN_007e05a8(param_3,uVar3);
    uVar3 = FUN_00404754(local_10);
    FUN_00bee540(&DAT_00dfc77e,local_c,uVar3);
    uVar3 = FUN_00404754(local_18);
    FUN_00bedf20(local_14,&DAT_00dfc797);
    FUN_00bee170(local_10,local_14,uVar3);
    uVar3 = FUN_00404754(local_20);
    FUN_00bee170(local_18,puVar7,uVar3);
    puVar4 = (undefined4 *)FUN_0040eda4(local_24,local_20);
    FUN_0040fa18(*(undefined4 *)PTR__MainForm_00f06e7c,*puVar4,0);
    FUN_00404784(local_24,2);
    FUN_00bee120(local_20,2);
    FUN_00bee120(local_1c,2);
    FUN_00bee120(local_18,2);
    FUN_00bee120(local_14,2);
    FUN_00bee120(local_10,2);
    FUN_00bee120(local_c,2);
    uVar6 = 0;
    FUN_00bde42f();
    DAT_00fbaa80 = param_4;
    DAT_00fbbead = param_1 | 0xc0;
    DAT_00fbbeac = 0xa5;
    DAT_00fbbeb2 = 0;
    DAT_00fbbeae = param_2;
    _DAT_00fbbeb0 = param_3;
    FUN_00bde264();
    if (((DAT_00f08b84 == 0) || (*(char *)(DAT_00f08b84 + 8) == '\0')) ||
       (cVar2 = FUN_009de7e0(DAT_00f08b84,&DAT_00fbaa80,_DAT_00f0819e), cVar2 != '\0')) {
      puVar4 = (undefined4 *)FUN_00404b44(local_28,s_CurrentDevice_SetFeature_____00dfc79b);
      FUN_0040fa18(*(undefined4 *)PTR__MainForm_00f06e7c,*puVar4,0);
      FUN_00404784(local_28,2);
      Sleep(4);
      while( true ) {
        if ((!bVar1) || (DAT_00f08b84 == 0)) goto LAB_004e582c;
        Sleep((uint)DAT_00f086cd);
        if (DAT_00f08b84 == 0) break;
        cVar2 = FUN_004e4e30(DAT_00fbbeae,param_4);
        if (cVar2 == '\0') {
          bVar1 = false;
          local_7f = cVar5;
        }
        else {
          if (DAT_00f08b84 == 0) {
            local_7f = cVar5;
            goto LAB_004e582c;
          }
          cVar5 = cVar5 + '\x01';
          uVar6 = uVar6 + DAT_00fbbeae;
          if (param_2 <= uVar6) goto LAB_004e582c;
        }
        if (!bVar1) {
          puVar4 = (undefined4 *)FUN_00404b44(local_2c,s_Cycle_Stop_00dfc7b8);
          FUN_0040fa18(*(undefined4 *)PTR__MainForm_00f06e7c,*puVar4,0);
          FUN_00404784(local_2c,2);
        }
      }
      local_7f = cVar5;
LAB_004e582c:
      uVar3 = FUN_00404754(local_40);
      FUN_007e05a8(param_2,uVar3);
      puVar7 = local_40;
      uVar3 = FUN_00404754(local_30);
      FUN_007e05a8(param_3,uVar3);
      uVar3 = FUN_00404754(local_34);
      FUN_00bee540(&DAT_00dfc7c3,local_30,uVar3);
      uVar3 = FUN_00404754(local_3c);
      FUN_00bedf20(local_38,&DAT_00dfc7c7);
      FUN_00bee170(local_34,local_38,uVar3);
      uVar3 = FUN_00404754(local_44);
      FUN_00bee170(local_3c,puVar7,uVar3);
      puVar4 = (undefined4 *)FUN_0040eda4(local_48,local_44);
      FUN_0040fa18(*(undefined4 *)PTR__MainForm_00f06e7c,*puVar4,1);
      FUN_00404784(local_48,2);
      FUN_00bee120(local_44,2);
      FUN_00bee120(local_40,2);
      FUN_00bee120(local_3c,2);
      FUN_00bee120(local_38,2);
      FUN_00bee120(local_34,2);
      FUN_00bee120(local_30,2);
      FUN_0040fae8(*(undefined4 *)PTR__MainForm_00f06e7c,&DAT_00fbae9a,
                   CONCAT22(extraout_var,param_2),0);
      if (local_7f == '\0') {
        FUN_00bde264();
        puVar4 = (undefined4 *)FUN_00404b44(local_4c,&DAT_00dfc7c9);
        FUN_0040fa18(*(undefined4 *)PTR__MainForm_00f06e7c,*puVar4,0);
        FUN_00404784(local_4c,2);
        uVar3 = 1;
        *in_FS_OFFSET = local_74;
      }
      else {
        puVar4 = (undefined4 *)FUN_00404b44(local_50,&DAT_00dfc7dc);
        FUN_0040fa18(*(undefined4 *)PTR__MainForm_00f06e7c,*puVar4,0);
        FUN_00404784(local_50,2);
        uVar3 = 0;
        *in_FS_OFFSET = local_74;
      }
    }
    else {
      uVar3 = 0;
      *in_FS_OFFSET = local_74;
    }
  }
  return uVar3;
}

