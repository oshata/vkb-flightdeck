/* sub_9df50c @ 0x9df4a8 */

void __stdcall FUN_009df4a8(int param_1)

{
  undefined1 *puVar1;
  undefined4 *puVar2;
  char cVar3;
  DWORD DVar4;
  int iVar5;
  int *in_FS_OFFSET;
  int iStack_b0;
  undefined1 *puStack_ac;
  undefined1 *puStack_a8;
  undefined4 uStack_a4;
  undefined4 *puStack_a0;
  undefined4 *puStack_9c;
  undefined4 *puStack_98;
  undefined4 *puStack_94;
  undefined4 *puStack_90;
  int *piStack_8c;
  undefined4 *puStack_88;
  int iStack_84;
  int *piStack_80;
  undefined4 *puStack_7c;
  int iStack_78;
  undefined1 *puStack_74;
  undefined1 *puStack_70;
  undefined4 local_5e [7];
  undefined4 local_42 [7];
  char local_26;
  undefined4 local_24;
  int local_20;
  int local_1c;
  int local_18;
  int local_14;
  undefined4 *local_10;
  undefined4 *local_c;
  undefined4 local_8;
  
  puStack_70 = (undefined1 *)((int)local_42 + 0x3e);
  local_8 = 0;
  puStack_74 = &LAB_009df701;
  iStack_78 = *in_FS_OFFSET;
  *in_FS_OFFSET = (int)&iStack_78;
  puStack_7c = (undefined4 *)0x9df4c9;
  cVar3 = FUN_009e7f9c();
  if (cVar3 != '\0') {
    puStack_7c = (undefined4 *)0x12;
    piStack_80 = (int *)0x0;
    iStack_84 = 0;
    puStack_88 = (undefined4 *)(*(int *)(param_1 + -4) + 0x3c);
    piStack_8c = (undefined4 *)0x9df4ea;
    local_c = (undefined4 *)(**(code **)PTR_DAT_00f07760)();
    if (local_c != (undefined4 *)0xffffffff) {
      local_18 = 0;
      do {
        local_5e[0] = 0x1c;
        puStack_7c = local_5e;
        piStack_80 = (int *)local_18;
        iStack_84 = *(int *)(param_1 + -4) + 0x3c;
        puStack_88 = (undefined4 *)0x0;
        piStack_8c = local_c;
        puStack_90 = (undefined4 *)0x9df524;
        local_14 = (**(code **)PTR_DAT_00f07758)();
        if (local_14 != 0) {
          local_42[0] = 0x1c;
          local_1c = 0;
          puStack_7c = local_42;
          piStack_80 = &local_1c;
          iStack_84 = 0;
          puStack_88 = (undefined4 *)0x0;
          piStack_8c = local_5e;
          puStack_90 = local_c;
          puStack_94 = (undefined4 *)0x9df55a;
          (**(code **)PTR_DAT_00f0775c)();
          if (local_1c != 0) {
            puStack_7c = (undefined4 *)0x9df569;
            DVar4 = GetLastError();
            if (DVar4 == 0x7a) {
              puStack_7c = (undefined4 *)0x9df57a;
              puStack_94 = (undefined4 *)FUN_0080136c(local_1c);
              piStack_80 = (int *)&LAB_009df6ca;
              iStack_84 = *in_FS_OFFSET;
              *in_FS_OFFSET = (int)&iStack_84;
              *puStack_94 = 6;
              puStack_88 = local_42;
              piStack_8c = &local_1c;
              puStack_90 = (undefined4 *)local_1c;
              puStack_98 = local_5e;
              puStack_9c = local_c;
              puStack_a0 = (undefined4 *)0x9df5b5;
              puStack_7c = (undefined4 *)((int)local_42 + 0x3e);
              local_10 = puStack_94;
              iVar5 = (**(code **)PTR_DAT_00f0775c)();
              if (iVar5 != 0) {
                puStack_a0 = (undefined4 *)0x9df5d3;
                FUN_00803e64(&local_8,local_10 + 1,local_1c - 6U >> 1);
                puStack_a0 = local_42;
                uStack_a4 = local_8;
                puStack_a8 = (undefined1 *)0x9df5ea;
                local_24 = FUN_009dd22c(PTR_DAT_009d9c6c,1,local_c);
                local_26 = '\0';
                local_20 = 0;
                do {
                  puStack_ac = &LAB_009df627;
                  iStack_b0 = *in_FS_OFFSET;
                  *in_FS_OFFSET = (int)&iStack_b0;
                  puStack_a8 = (undefined1 *)((int)local_42 + 0x3e);
                  local_20 = FUN_009dd898(PTR_DAT_009da7ac,1,local_24,*(undefined4 *)(param_1 + -4))
                  ;
                  puVar1 = puStack_a8;
                  *in_FS_OFFSET = iStack_b0;
                } while (local_26 != '\0');
                if (local_20 != 0) {
                  puStack_a8 = (undefined1 *)0x9df6b4;
                  FUN_0079e82c(*(undefined4 *)(param_1 + -8),local_20,puVar1);
                }
              }
              puVar2 = puStack_94;
              *in_FS_OFFSET = (int)puStack_9c;
              puStack_94 = (undefined4 *)0x9df6d1;
              puStack_98 = (undefined4 *)0x9df6c9;
              FUN_008013a0(local_10,puStack_9c,puVar2);
              return;
            }
          }
        }
        local_18 = local_18 + 1;
      } while (local_14 != 0);
      puStack_7c = local_c;
      piStack_80 = (int *)0x9df6eb;
      (**(code **)PTR_DAT_00f07754)();
    }
  }
  puVar1 = puStack_70;
  *in_FS_OFFSET = iStack_78;
  puStack_70 = &LAB_009df708;
  puStack_74 = (undefined1 *)0x9df700;
  FUN_00803cdc(&local_8,iStack_78,puVar1);
  return;
}

