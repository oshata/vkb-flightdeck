/* sub_411e40 @ 0x411e40 */

char FUN_00411e40(int param_1,undefined1 param_2,undefined2 param_3,undefined4 param_4,uint param_5)

{
  bool bVar1;
  undefined4 uVar2;
  undefined4 *puVar3;
  LPCWSTR lpText;
  int iVar4;
  undefined2 extraout_var;
  undefined2 extraout_var_00;
  undefined2 extraout_var_01;
  undefined2 uVar5;
  undefined2 extraout_var_02;
  LPCWSTR lpCaption;
  undefined4 *in_FS_OFFSET;
  undefined1 *puVar6;
  undefined1 *puVar7;
  char local_7e;
  undefined4 local_78;
  undefined1 local_54 [4];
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
  undefined1 local_c [4];
  undefined4 local_8;
  
  FUN_00bdea28(&DAT_00db05f0);
  bVar1 = true;
  local_7e = '\0';
  uVar2 = FUN_00404754(&local_8);
  FUN_00945098(*(undefined4 *)(param_1 + 0x3cc),uVar2);
  FUN_007e07a4(local_8);
  FUN_00bee120(&local_8,2);
  if (DAT_00f08b84 != 0) {
    ShowForm(param_1,DAT_00fb6ed4,0);
    if (*(char *)(param_1 + 0x7195) != '\0') {
      puVar3 = (undefined4 *)FUN_00404b44(local_c,s_Wait_for_Sheet_Busy____00dac724);
      FUN_0040fa18(param_1,*puVar3,0);
      FUN_00404784(local_c,2);
    }
    do {
    } while (*(char *)(param_1 + 0x7195) != '\0');
    if (DAT_00f08192 == '\x06') {
      if (((DAT_00f0897b == '\0') || (DAT_00f08b5d == '\0')) && (DAT_00f0897b != '\0')) {
        bVar1 = false;
      }
      else {
        bVar1 = true;
      }
    }
    if (bVar1) {
      uVar2 = FUN_00404754(local_20);
      FUN_007e05a8(param_3,uVar2);
      puVar7 = local_20;
      uVar2 = FUN_00404754(local_10);
      FUN_007e05a8(param_5 & 0xffff,uVar2);
      puVar6 = local_10;
      uVar2 = FUN_00404754(local_14);
      FUN_00bee540(s_ReadParam_Begin_A__00dac73c,puVar6,uVar2);
      puVar6 = local_14;
      uVar2 = FUN_00404754(local_1c);
      FUN_00bedf20(local_18,&DAT_00dac74f);
      FUN_00bee170(puVar6,local_18,uVar2);
      puVar6 = local_1c;
      uVar2 = FUN_00404754(local_24);
      FUN_00bee170(puVar6,puVar7,uVar2);
      puVar3 = (undefined4 *)FUN_0040eda4(local_28,local_24);
      FUN_0040fa18(param_1,*puVar3,0);
      FUN_00404784(local_28,2);
      FUN_00bee120(local_24,2);
      FUN_00bee120(local_20,2);
      FUN_00bee120(local_1c,2);
      FUN_00bee120(local_18,2);
      FUN_00bee120(local_14,2);
      FUN_00bee120(local_10,2);
      local_7e = FUN_004e5514(param_2,CONCAT22(extraout_var_02,param_3),param_5,0x59,param_4);
      if (local_7e == '\0') {
        if (*(int *)(param_1 + 0x614c) == 0) {
          lpCaption = (LPCWSTR)&DAT_00dac756;
        }
        else {
          lpCaption = *(LPCWSTR *)(param_1 + 0x614c);
        }
        if (DAT_00fb6ee8 == (LPCWSTR)0x0) {
          lpText = (LPCWSTR)&DAT_00dac754;
        }
        else {
          lpText = DAT_00fb6ee8;
        }
        MessageBoxW((HWND)0x0,lpText,lpCaption,0x10);
      }
      else {
        DAT_00dab598 = DAT_00dab598 + 1;
        uVar2 = FUN_00404754(local_2c);
        FUN_007e05a8(DAT_00dab598,uVar2);
        puVar7 = local_2c;
        uVar2 = FUN_00404754(local_30);
        FUN_00bee540(s_Data_is_Read____00dac758,puVar7,uVar2);
        puVar3 = (undefined4 *)FUN_0040eda4(local_34,local_30);
        FUN_0040fa18(param_1,*puVar3,0);
        FUN_00404784(local_34,2);
        FUN_00bee120(local_30,2);
        FUN_00bee120(local_2c,2);
        ShowForm(param_1,DAT_00fb6ee0,2000);
        uVar5 = extraout_var;
        if (DAT_00f08192 == '\x06') {
          puVar3 = (undefined4 *)FUN_00404b44(local_38,s_Controller_Type__VKB_NJoy32_00dac768);
          FUN_0040fa18(param_1,*puVar3,0);
          FUN_00404784(local_38,2);
          DAT_00f0897b = DAT_00f081a3 == '\0';
          uVar5 = extraout_var_00;
          if ((bool)DAT_00f0897b) {
            puVar3 = (undefined4 *)FUN_00404b44(local_3c,s_SYS_Encode_00dac784);
            FUN_0040fa18(param_1,*puVar3,0);
            FUN_00404784(local_3c,2);
            FUN_004e9a58();
            uVar5 = extraout_var_01;
          }
        }
        iVar4 = 0;
        do {
          iVar4 = iVar4 + 1;
        } while (iVar4 < 0x20);
        FUN_0040fae8(param_1,param_4,CONCAT22(uVar5,param_3),0);
        uVar2 = FUN_00404754(local_40);
        FUN_007e05a8(local_7e,uVar2);
        puVar7 = local_40;
        uVar2 = FUN_00404754(local_44);
        FUN_00bee540(s_ReadParam_is_Done____REZ__00dac78f,puVar7,uVar2);
        puVar3 = (undefined4 *)FUN_0040eda4(local_48,local_44);
        FUN_0040fa18(param_1,*puVar3,0);
        FUN_00404784(local_48,2);
        FUN_00bee120(local_44,2);
        FUN_00bee120(local_40,2);
      }
    }
    else {
      if (DAT_00f08b5d == '\0') {
        ShowForm(param_1,DAT_00fb6eec,0);
      }
      uVar2 = FUN_00404754(local_4c);
      FUN_007e05a8(DAT_00dab598,uVar2);
      puVar7 = local_4c;
      uVar2 = FUN_00404754(local_50);
      FUN_00bee540(s_Data_Read_is_prohibited____00dac7a9,puVar7,uVar2);
      puVar3 = (undefined4 *)FUN_0040eda4(local_54,local_50);
      FUN_0040fa18(param_1,*puVar3,0);
      FUN_00404784(local_54,2);
      FUN_00bee120(local_50,2);
      FUN_00bee120(local_4c,2);
    }
  }
  *in_FS_OFFSET = local_78;
  return local_7e;
}

