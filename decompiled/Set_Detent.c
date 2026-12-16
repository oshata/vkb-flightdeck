/* Set_Detent @ 0x41bdfc */

void Set_Detent(undefined4 param_1,int param_2)

{
  char cVar1;
  uint uVar2;
  undefined4 uVar3;
  undefined4 *puVar4;
  char cVar5;
  undefined4 *in_FS_OFFSET;
  undefined4 uStack_44;
  undefined1 auStack_20 [4];
  undefined1 auStack_1c [4];
  undefined1 auStack_18 [4];
  undefined1 auStack_14 [4];
  undefined1 auStack_10 [4];
  undefined1 auStack_c [4];
  undefined1 auStack_8 [4];
  
  FUN_00bdea28(0xdb2bac);
  uVar2 = *(int *)(param_2 + 0xc) - 1U & 0x80000003;
  if ((int)uVar2 < 0) {
    uVar2 = (uVar2 - 1 | 0xfffffffc) + 1;
  }
  cVar5 = (char)DAT_00f086ac * '\x04' + (char)uVar2;
  uVar3 = FUN_00404754(auStack_8);
  FUN_00945098(param_2,uVar3);
  FUN_00bedf20(auStack_c,0xdacdf2);
  cVar1 = FUN_00bee1f4(auStack_8,auStack_c);
  FUN_00bee120(auStack_c,2);
  FUN_00bee120(auStack_8,2);
  if (cVar1 == '\0') {
    uVar3 = FUN_00404754(auStack_14);
    FUN_00945098(param_2,uVar3);
    FUN_00bedf20(auStack_18,0xdacdf5);
    cVar1 = FUN_00bee1f4(auStack_14,auStack_18);
    FUN_00bee120(auStack_18,2);
    FUN_00bee120(auStack_14,2);
    if (cVar1 == '\0') {
      if (cVar5 != cRam00dab5ad) {
        cRam00dab5ad = cVar5;
        puVar4 = (undefined4 *)FUN_00bedf20(auStack_20,0xdacdfb);
        FUN_009450f4(param_2,*puVar4);
        FUN_00bee120(auStack_20,2);
      }
    }
    else {
      DAT_00f08961 = cVar5;
      Show_Scale_DetentsV(param_1,1);
      puVar4 = (undefined4 *)FUN_00bedf20(auStack_1c,0xdacdf8);
      FUN_009450f4(param_2,*puVar4);
      FUN_00bee120(auStack_1c,2);
    }
  }
  else {
    Show_Scale_DetentsV(param_1,2);
    puVar4 = (undefined4 *)FUN_0040fd9c(auStack_10,*(undefined4 *)(param_2 + 0xc));
    FUN_009450f4(param_2,*puVar4);
    FUN_00bee120(auStack_10,2);
  }
  *in_FS_OFFSET = uStack_44;
  return;
}

