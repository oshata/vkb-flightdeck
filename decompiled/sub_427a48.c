/* sub_427a48 @ 0x425aa4 */

/* WARNING: Globals starting with '_' overlap smaller symbols at the same address */

void Set_ButtonsP_Active(int param_1)

{
  byte bVar1;
  char cVar2;
  int iVar3;
  undefined4 uVar4;
  byte *pbVar5;
  undefined *puVar6;
  int iVar7;
  int iVar8;
  uint uVar9;
  undefined4 *in_FS_OFFSET;
  byte *local_1e8;
  undefined4 *local_1e4;
  int local_1d4;
  int local_1d0;
  int local_1c8;
  uint local_1c0;
  int local_1bc;
  byte bStack_1b3;
  undefined1 *local_1b0;
  int local_1ac;
  byte local_1a5;
  byte *local_19c;
  byte local_198;
  byte local_196;
  int local_194;
  int local_178;
  int local_174;
  int local_16c;
  int local_168;
  int local_160;
  byte local_155;
  uint local_154;
  byte local_150 [8];
  undefined4 *local_148;
  int local_144;
  int local_140;
  int local_13c;
  byte local_135;
  uint local_134;
  char local_12d;
  byte local_12c [8];
  int local_124;
  int local_120;
  int local_11c;
  uint local_118;
  int local_114;
  int local_110;
  int local_10c;
  int local_108;
  undefined *local_104;
  undefined *local_100;
  byte local_fc;
  byte local_fb;
  byte local_fa;
  byte local_f9;
  byte local_f8;
  byte local_f7;
  byte local_f6;
  byte local_f5;
  int local_f4;
  undefined4 local_f0;
  undefined2 local_e0;
  int local_d4;
  undefined1 local_cc [4];
  undefined1 local_c8 [4];
  undefined1 local_c4 [4];
  undefined1 local_c0 [4];
  undefined1 local_bc [4];
  undefined1 local_b8 [4];
  undefined1 local_b4 [4];
  undefined1 local_b0 [4];
  undefined1 local_ac [4];
  undefined1 local_a8 [4];
  undefined1 local_a4 [4];
  undefined1 local_a0 [4];
  undefined1 local_9c [4];
  undefined1 local_98 [4];
  undefined1 local_94 [4];
  undefined1 local_90 [4];
  undefined1 local_8c [4];
  undefined1 local_88 [4];
  undefined1 local_84 [4];
  undefined1 local_80 [4];
  undefined1 local_7c [4];
  undefined1 local_78 [4];
  undefined1 local_74 [4];
  undefined1 local_70 [4];
  undefined1 local_6c [4];
  undefined1 local_68 [4];
  undefined1 local_64 [4];
  undefined1 local_60 [4];
  undefined1 local_5c [4];
  undefined1 local_58 [4];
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
  undefined1 local_8 [4];
  
  local_f4 = param_1;
  FUN_00bdea28(&DAT_00db5678);
  local_e0 = 0xc;
  FUN_004047d8(local_8);
  local_d4 = local_d4 + 2;
  local_e0 = 0x18;
  if (DAT_00f08192 == '\x06') {
    FUN_00bde42f();
    FUN_00bde42f();
    if (DAT_00f081a3 == '\0') {
      local_104 = &DAT_00f08de8;
      local_f8 = DAT_00f08dfa >> 3;
      local_f9 = (byte)((DAT_00f08dff & 0x1c) >> 2);
      local_fc = DAT_00f08dfb & 1;
      local_fb = DAT_00f08e00;
      local_f7 = DAT_00f08dfa;
      local_fa = DAT_00f08dff;
      local_f5 = DAT_00f08df9;
    }
    else {
      local_100 = &DAT_00f09de8;
      local_f8 = (byte)((_DAT_00f09dfa & 0x1f8) >> 3);
      local_f9 = (byte)((DAT_00f09dff & 0x1c) >> 2);
      local_fb = DAT_00f09e00;
      local_f7 = DAT_00f09dfa;
      local_fa = DAT_00f09dff;
      local_f5 = DAT_00f09df9;
    }
    local_f6 = local_f5 >> 3;
    local_fa = local_fa >> 5;
    local_f5 = local_f5 & 7;
    local_f7 = local_f7 & 7;
    local_fb = local_fb & 0xf;
    if (local_f5 != 1) {
      local_f6 = 0;
    }
    if (local_f7 != 1) {
      local_f8 = 0;
    }
    local_108 = 0;
    local_1e8 = (byte *)&DAT_00f10048;
    local_1e4 = &DAT_00f10008;
    do {
      local_e0 = 0x24;
      FUN_00bedf20(local_c,&DAT_00dad6ce);
      local_d4 = local_d4 + 1;
      FUN_00bee148(&DAT_00f0ffc8 + local_108 * 4,local_c);
      local_d4 = local_d4 + -1;
      FUN_00bee120(local_c,2);
      *local_1e4 = 0;
      local_1e8[0] = 0;
      local_1e8[1] = 0;
      local_1e8[2] = 0;
      local_1e8[3] = 0;
      local_108 = local_108 + 1;
      local_1e8 = (byte *)((int)local_1e8 + 4);
      local_1e4 = local_1e4 + 1;
    } while (local_108 < 0x10);
    local_e0 = 0x30;
    FUN_00404b44(local_10,&DAT_00dad6cf);
    local_d4 = local_d4 + 2;
    FUN_00bed368(local_8,local_10);
    local_d4 = local_d4 + -2;
    FUN_00404784(local_10,2);
    if ((DAT_00f081af != '\0') || (DAT_00f081b2 != '\0')) {
      local_10c = 0;
      local_e0 = 0x18;
      local_1e8 = (byte *)&DAT_00f0f848;
      do {
        local_1e8[0] = 0;
        local_1e8[1] = 0x80;
        local_1e8[2] = 0;
        local_1e8[3] = 0;
        local_10c = local_10c + 1;
        local_1e8 = (byte *)((int)local_1e8 + 4);
      } while (local_10c < 8);
      FUN_00bee148(&DAT_00f0ffc8,&DAT_00fb6db8);
      DAT_00f10048 = DAT_00f10048 + 1;
      if (DAT_00f081b1 != '\0') {
        local_110 = 8;
        local_1e8 = (byte *)&DAT_00f0f868;
        do {
          local_1e8[0] = 0;
          local_1e8[1] = 0x80;
          local_1e8[2] = 0;
          local_1e8[3] = 0;
          local_110 = local_110 + 1;
          local_1e8 = (byte *)((int)local_1e8 + 4);
        } while (local_110 < 0x16);
        local_e0 = 0x3c;
        FUN_00bedf20(local_14,&DAT_00dad6d0);
        local_d4 = local_d4 + 1;
        FUN_00bee148(&DAT_00f0ffcc,local_14);
        local_d4 = local_d4 + -1;
        FUN_00bee120(local_14,2);
        local_e0 = 0x48;
        FUN_00bedf20(local_18,&DAT_00dad6d5);
        local_d4 = local_d4 + 1;
        FUN_00bee148(&DAT_00f0ffd0,local_18);
        local_d4 = local_d4 + -1;
        FUN_00bee120(local_18,2);
        DAT_00f1004c = DAT_00f1004c + 1;
        _DAT_00f10050 = _DAT_00f10050 + 1;
      }
    }
    if (DAT_00f081aa != '\0') {
      local_114 = 0;
      local_e0 = 0x18;
      local_1e8 = (byte *)&DAT_00f0f848;
      do {
        local_1e8[0] = 0;
        local_1e8[1] = 0x80;
        local_1e8[2] = 0;
        local_1e8[3] = 0;
        local_114 = local_114 + 1;
        local_1e8 = (byte *)((int)local_1e8 + 4);
      } while (local_114 < 8);
      FUN_00bee148(&DAT_00f0ffc8,&DAT_00fb6d18);
      DAT_00f10048 = DAT_00f10048 + 1;
    }
    if (local_f5 == 1) {
      local_1e8 = (byte *)&DAT_00f10048;
      for (iVar8 = 0; iVar8 < (int)(uint)local_f6; iVar8 = iVar8 + 1) {
        iVar7 = 0;
        do {
          (&DAT_00f0f848)[iVar7 + iVar8 * 8] = 8;
          iVar7 = iVar7 + 1;
        } while (iVar7 < 8);
        local_e0 = 0x54;
        FUN_00bedf20(local_1c,&DAT_00dad6da);
        local_d4 = local_d4 + 1;
        cVar2 = FUN_00bee200(&DAT_00f0ffc8 + iVar8 * 4,local_1c);
        local_d4 = local_d4 + -1;
        FUN_00bee120(local_1c,2);
        if (cVar2 != '\0') {
          local_e0 = 0x60;
          FUN_00bedf20(local_20,&DAT_00dad6db);
          local_d4 = local_d4 + 1;
          FUN_00bee15c(&DAT_00f0ffc8 + iVar8 * 4,local_20);
          local_d4 = local_d4 + -1;
          FUN_00bee120(local_20,2);
        }
        local_e0 = 0x6c;
        uVar4 = FUN_00404754(local_28);
        local_d4 = local_d4 + 1;
        FUN_00bedf20(local_24,&DAT_00dad6df);
        local_d4 = local_d4 + 1;
        FUN_00bee170(&DAT_00fb6d84,local_24,uVar4);
        FUN_00bee148(&DAT_00f0ffc8 + iVar8 * 4,local_28);
        local_d4 = local_d4 + -1;
        FUN_00bee120(local_28,2);
        local_d4 = local_d4 + -1;
        FUN_00bee120(local_24,2);
        *(int *)local_1e8 = *(int *)local_1e8 + 1;
        if ((iVar8 == 0) && (local_f9 != 0)) {
          local_e0 = 0x78;
          uVar4 = FUN_00404754(local_3c);
          local_d4 = local_d4 + 1;
          FUN_007e05a8(local_fa + 1,uVar4);
          uVar4 = FUN_00404754(local_2c);
          local_d4 = local_d4 + 1;
          FUN_007e05a8(local_f9,uVar4);
          uVar4 = FUN_00404754(local_30);
          local_d4 = local_d4 + 1;
          FUN_00bee170(&DAT_00fb6d40,local_2c,uVar4);
          uVar4 = FUN_00404754(local_38);
          local_d4 = local_d4 + 1;
          FUN_00bedf20(local_34,&DAT_00dad6e1);
          local_d4 = local_d4 + 1;
          FUN_00bee170(local_30,local_34,uVar4);
          uVar4 = FUN_00404754(local_40);
          local_d4 = local_d4 + 1;
          FUN_00bee170(local_38,local_3c,uVar4);
          uVar4 = FUN_00404754(local_48);
          local_d4 = local_d4 + 1;
          FUN_00bedf20(local_44,s_Row__1_00dad6e3);
          local_d4 = local_d4 + 1;
          FUN_00bee170(local_40,local_44,uVar4);
          FUN_00bee15c(&DAT_00f0ffc8,local_48);
          local_d4 = local_d4 + -1;
          FUN_00bee120(local_48,2);
          local_d4 = local_d4 + -1;
          FUN_00bee120(local_44,2);
          local_d4 = local_d4 + -1;
          FUN_00bee120(local_40,2);
          local_d4 = local_d4 + -1;
          FUN_00bee120(local_3c,2);
          local_d4 = local_d4 + -1;
          FUN_00bee120(local_38,2);
          local_d4 = local_d4 + -1;
          FUN_00bee120(local_34,2);
          local_d4 = local_d4 + -1;
          FUN_00bee120(local_30,2);
          local_d4 = local_d4 + -1;
          FUN_00bee120(local_2c,2);
        }
        local_1e8 = (byte *)((int)local_1e8 + 4);
      }
    }
    if (local_f7 == 1) {
      local_118 = (uint)local_f6;
      local_1e8 = (byte *)(&DAT_00f10048 + local_118);
      for (; (int)local_118 <= (int)((uint)local_f6 + (uint)local_f8); local_118 = local_118 + 1) {
        iVar8 = 0;
        do {
          (&DAT_00f0f848)[local_118 * 8 + iVar8] = 0x10;
          iVar8 = iVar8 + 1;
        } while (iVar8 < 8);
        local_e0 = 0x84;
        FUN_00bedf20(local_4c,&DAT_00dad6eb);
        local_d4 = local_d4 + 1;
        cVar2 = FUN_00bee200(&DAT_00f0ffc8 + local_118 * 4,local_4c);
        local_d4 = local_d4 + -1;
        FUN_00bee120(local_4c,2);
        if (cVar2 != '\0') {
          local_e0 = 0x90;
          FUN_00bedf20(local_50,&DAT_00dad6ec);
          local_d4 = local_d4 + 1;
          FUN_00bee15c(&DAT_00f0ffc8 + local_118 * 4,local_50);
          local_d4 = local_d4 + -1;
          FUN_00bee120(local_50,2);
        }
        local_e0 = 0x9c;
        uVar4 = FUN_00404754(local_58);
        local_d4 = local_d4 + 1;
        FUN_00bedf20(local_54,&DAT_00dad6f0);
        local_d4 = local_d4 + 1;
        FUN_00bee170(&DAT_00fb6d84,local_54,uVar4);
        FUN_00bee15c(&DAT_00f0ffc8 + local_118 * 4,local_58);
        local_d4 = local_d4 + -1;
        FUN_00bee120(local_58,2);
        local_d4 = local_d4 + -1;
        FUN_00bee120(local_54,2);
        *(int *)local_1e8 = *(int *)local_1e8 + 1;
        local_1e8 = (byte *)((int)local_1e8 + 4);
      }
    }
    if ((local_f5 == 1) && (local_f9 != 0)) {
      for (local_11c = 0; local_11c < (int)(local_f9 - 1); local_11c = local_11c + 1) {
        local_120 = (uint)local_fb + local_11c + -1;
        iVar8 = 0;
        do {
          if (iVar8 <= (int)(uint)local_fa) {
            (&DAT_00f0f848)[local_120 * 8 + iVar8] = (&DAT_00f0f848)[local_120 * 8 + iVar8] | 0x20;
          }
          iVar8 = iVar8 + 1;
        } while (iVar8 < 8);
        if (0 < (&DAT_00f10048)[local_120]) {
          local_e0 = 0xa8;
          FUN_00bedf20(local_5c,&DAT_00dad6f2);
          local_d4 = local_d4 + 1;
          FUN_00bee15c(&DAT_00f0ffc8 + local_120 * 4,local_5c);
          local_d4 = local_d4 + -1;
          FUN_00bee120(local_5c,2);
        }
        local_e0 = 0xb4;
        uVar4 = FUN_00404754(local_60);
        local_d4 = local_d4 + 1;
        FUN_007e05a8(local_11c + 2,uVar4);
        uVar4 = FUN_00404754(local_64);
        local_d4 = local_d4 + 1;
        FUN_00bee170(&DAT_00fb6d44,local_60,uVar4);
        uVar4 = FUN_00404754(local_6c);
        local_d4 = local_d4 + 1;
        FUN_00bedf20(local_68,&DAT_00dad6f4);
        local_d4 = local_d4 + 1;
        FUN_00bee170(local_64,local_68,uVar4);
        FUN_00bee15c(&DAT_00f0ffc8 + local_120 * 4,local_6c);
        local_d4 = local_d4 + -1;
        FUN_00bee120(local_6c,2);
        local_d4 = local_d4 + -1;
        FUN_00bee120(local_68,2);
        local_d4 = local_d4 + -1;
        FUN_00bee120(local_64,2);
        local_d4 = local_d4 + -1;
        FUN_00bee120(local_60,2);
        (&DAT_00f10048)[local_120] = (&DAT_00f10048)[local_120] + 1;
      }
    }
    if (DAT_00f081a3 == '\0') {
      local_144 = 0;
      local_1e8 = local_150;
      do {
        local_148 = &DAT_00f09118 + local_144 * 4;
        if ((*(byte *)((int)&DAT_00f09118 + local_144 * 0x10 + 2) & 0x1f) != 0) {
          *local_1e8 = *(byte *)((int)&DAT_00f09118 + local_144 * 0x10 + 3) & 3;
          for (local_154 = 0; local_154 < (*(ushort *)(local_148 + 1) & 0x1f0) >> 4;
              local_154 = local_154 + 1) {
            if ((*(byte *)(local_148 + 1) & 0xf) == 0) {
              local_155 = 0x10;
            }
            else {
              local_155 = *(byte *)(local_148 + 1) & 0xf;
            }
            iVar7 = local_155 + local_154 + -1;
            iVar8 = 0;
            do {
              (&DAT_00f0f848)[iVar8 + iVar7 * 8] =
                   (&DAT_00f0f848)[iVar8 + iVar7 * 8] | local_144 + 0x80U;
              iVar8 = iVar8 + 1;
            } while (iVar8 < 8);
            if (0 < (&DAT_00f10048)[iVar7]) {
              local_e0 = 0x108;
              FUN_00bedf20(local_b0,&DAT_00dad705);
              local_d4 = local_d4 + 1;
              FUN_00bee15c(&DAT_00f0ffc8 + iVar7 * 4,local_b0);
              local_d4 = local_d4 + -1;
              FUN_00bee120(local_b0,2);
            }
            local_e0 = 0x114;
            FUN_00bedf20(local_b4,&DAT_00dad70a);
            local_d4 = local_d4 + 1;
            cVar2 = FUN_00bee200(&DAT_00f0ffc8 + iVar7 * 4,local_b4);
            local_d4 = local_d4 + -1;
            FUN_00bee120(local_b4,2);
            if (cVar2 != '\0') {
              local_e0 = 0x120;
              FUN_00bedf20(local_b8,&DAT_00dad70b);
              local_d4 = local_d4 + 1;
              FUN_00bee15c(&DAT_00f0ffc8 + iVar7 * 4,local_b8);
              local_d4 = local_d4 + -1;
              FUN_00bee120(local_b8,2);
            }
            local_e0 = 300;
            uVar4 = FUN_00404754(local_bc);
            local_d4 = local_d4 + 1;
            FUN_007e05a8(local_144 + 1,uVar4);
            uVar4 = FUN_00404754(local_c0);
            local_d4 = local_d4 + 1;
            FUN_00bee540(s_Extern_Device___00dad70f,local_bc,uVar4);
            uVar4 = FUN_00404754(local_c8);
            local_d4 = local_d4 + 1;
            FUN_00bedf20(local_c4,&DAT_00dad720);
            local_d4 = local_d4 + 1;
            FUN_00bee170(local_c0,local_c4,uVar4);
            FUN_00bee15c(&DAT_00f0ffc8 + iVar7 * 4,local_c8);
            local_d4 = local_d4 + -1;
            FUN_00bee120(local_c8,2);
            local_d4 = local_d4 + -1;
            FUN_00bee120(local_c4,2);
            local_d4 = local_d4 + -1;
            FUN_00bee120(local_c0,2);
            local_d4 = local_d4 + -1;
            FUN_00bee120(local_bc,2);
            if ((*(byte *)((int)local_148 + 3) & 3) == 0) {
              (&DAT_00f10048)[iVar7] = (&DAT_00f10048)[iVar7] + 1;
            }
            else {
              if ((*(byte *)((int)local_148 + 3) & 3) != (&DAT_00f10008)[iVar7]) {
                (&DAT_00f10048)[iVar7] = (&DAT_00f10048)[iVar7] + 1;
              }
              (&DAT_00f10008)[iVar7] = *(byte *)((int)local_148 + 3) & 3;
            }
          }
        }
        local_144 = local_144 + 1;
        local_1e8 = local_1e8 + 1;
      } while (local_144 < 8);
    }
    else {
      local_e0 = 0xc0;
      FUN_004047d8(local_70);
      local_d4 = local_d4 + 2;
      local_1e8 = local_12c;
      local_124 = 0;
      local_e0 = 0xcc;
      do {
        iVar7 = local_124;
        iVar8 = local_124 * 0x18;
        if ((*(byte *)((int)&DAT_00f09e36 + iVar8 + 2) & 0x1f) != 0) {
          *local_1e8 = *(byte *)((int)&DAT_00f09e36 + iVar8 + 3) & 3;
          local_12d = '\0';
          local_e0 = 0xcc;
          if (((&DAT_00f09e46)[iVar8] & 1) == 0) {
            local_12d = '\x01';
          }
          else if ((((&DAT_00f09e46)[iVar8] & 1) == 1) &&
                  ((byte)(((byte)(&DAT_00f09e46)[iVar8] >> 1 & 0xf) + 1) == DAT_00f0819a)) {
            if ((*(byte *)((int)&DAT_00f09e36 + iVar8 + 3) & 3) == 0) {
              local_12d = '\x01';
            }
            else if ((uint)DAT_00f0819b == local_124 + 1U) {
              local_12d = '\x01';
            }
          }
          if (local_12d != '\0') {
            local_e0 = 0xcc;
            for (local_134 = 0; local_134 < (*(ushort *)(&DAT_00f09e3a + iVar7 * 6) & 0x1f0) >> 4;
                local_134 = local_134 + 1) {
              if ((*(byte *)(&DAT_00f09e3a + iVar7 * 6) & 0xf) == 0) {
                local_135 = 0x10;
              }
              else {
                local_135 = *(byte *)(&DAT_00f09e3a + iVar7 * 6) & 0xf;
              }
              local_13c = local_135 + local_134 + -1;
              local_140 = local_13c * 8;
              iVar3 = 0;
              do {
                (&DAT_00f0f848)[local_140 + iVar3] =
                     (&DAT_00f0f848)[local_140 + iVar3] | local_124 + 0x80U;
                iVar3 = iVar3 + 1;
              } while (iVar3 < 8);
              local_e0 = 0xd8;
              FUN_00bedf20(local_74,&DAT_00dad6f7);
              local_d4 = local_d4 + 1;
              cVar2 = FUN_00bee200(&DAT_00f0ffc8 + local_13c * 4,local_74);
              local_d4 = local_d4 + -1;
              FUN_00bee120(local_74,2);
              if (cVar2 == '\0') {
                local_e0 = 0xf0;
                FUN_00404b44(local_7c,&DAT_00dad6fd);
                local_d4 = local_d4 + 2;
                FUN_00bed368(local_70,local_7c);
                local_d4 = local_d4 + -2;
                FUN_00404784(local_7c,2);
              }
              else {
                local_e0 = 0xe4;
                FUN_00404b44(local_78,&DAT_00dad6f8);
                local_d4 = local_d4 + 2;
                FUN_00bed368(local_70,local_78);
                local_d4 = local_d4 + -2;
                FUN_00404784(local_78,2);
              }
              local_e0 = 0xfc;
              uVar4 = FUN_004047d8(local_a4);
              local_d4 = local_d4 + 2;
              FUN_006d6258(local_f4,*(byte *)((int)&DAT_00f09e36 + iVar8 + 2) & 0x1f,uVar4);
              uVar4 = FUN_00404754(local_90);
              local_d4 = local_d4 + 1;
              FUN_007e05a8(local_124 + 1,uVar4);
              FUN_0040eda4(local_94,local_90);
              local_d4 = local_d4 + 2;
              uVar4 = FUN_004047d8(local_84);
              local_d4 = local_d4 + 2;
              FUN_0040eda4(local_80,&DAT_00fb68f8);
              local_d4 = local_d4 + 2;
              FUN_0040ef78(local_70,local_80,uVar4);
              uVar4 = FUN_004047d8(local_8c);
              local_d4 = local_d4 + 2;
              FUN_00404b44(local_88,&DAT_00dad6fe);
              local_d4 = local_d4 + 2;
              FUN_0040ef78(local_84,local_88,uVar4);
              uVar4 = FUN_004047d8(local_98);
              local_d4 = local_d4 + 2;
              FUN_0040ef78(local_8c,local_94,uVar4);
              uVar4 = FUN_004047d8(local_a0);
              local_d4 = local_d4 + 2;
              FUN_00404b44(local_9c,&DAT_00dad701);
              local_d4 = local_d4 + 2;
              FUN_0040ef78(local_98,local_9c,uVar4);
              uVar4 = FUN_004047d8(local_a8);
              local_d4 = local_d4 + 2;
              FUN_0040ef78(local_a0,local_a4,uVar4);
              FUN_004069fc(local_ac,local_a8);
              local_d4 = local_d4 + 1;
              FUN_00bee15c(&DAT_00f0ffc8 + local_13c * 4,local_ac);
              local_d4 = local_d4 + -1;
              FUN_00bee120(local_ac,2);
              local_d4 = local_d4 + -2;
              FUN_00404784(local_a8,2);
              local_d4 = local_d4 + -2;
              FUN_00404784(local_a4,2);
              local_d4 = local_d4 + -2;
              FUN_00404784(local_a0,2);
              local_d4 = local_d4 + -2;
              FUN_00404784(local_9c,2);
              local_d4 = local_d4 + -2;
              FUN_00404784(local_98,2);
              local_d4 = local_d4 + -2;
              FUN_00404784(local_94,2);
              local_d4 = local_d4 + -1;
              FUN_00bee120(local_90,2);
              local_d4 = local_d4 + -2;
              FUN_00404784(local_8c,2);
              local_d4 = local_d4 + -2;
              FUN_00404784(local_88,2);
              local_d4 = local_d4 + -2;
              FUN_00404784(local_84,2);
              local_d4 = local_d4 + -2;
              FUN_00404784(local_80,2);
              if (((*(byte *)((int)&DAT_00f09e36 + iVar8 + 3) & 3) == 0) &&
                 (((&DAT_00f09e46)[iVar8] & 1) == 0)) {
                (&DAT_00f10048)[local_13c] = (&DAT_00f10048)[local_13c] + 1;
              }
              else {
                if ((*(byte *)((int)&DAT_00f09e36 + iVar8 + 3) & 3) != 0) {
                  if ((*(byte *)((int)&DAT_00f09e36 + iVar8 + 3) & 3) != (&DAT_00f10008)[local_13c])
                  {
                    (&DAT_00f10048)[local_13c] = (&DAT_00f10048)[local_13c] + 1;
                  }
                  (&DAT_00f10008)[local_13c] = *(byte *)((int)&DAT_00f09e36 + iVar8 + 3) & 3;
                }
                if ((((&DAT_00f09e46)[iVar8] & 1) != 0) && ((&DAT_00f10048)[local_13c] == 0)) {
                  (&DAT_00f10048)[local_13c] = (&DAT_00f10048)[local_13c] + 1;
                }
              }
            }
          }
        }
        local_124 = local_124 + 1;
        local_1e8 = local_1e8 + 1;
      } while (local_124 < 8);
      local_d4 = local_d4 + -2;
      FUN_00404784(local_70,2);
    }
    if ((local_fc != 0) && (DAT_00f081a3 == '\0')) {
      local_160 = 0;
      do {
        iVar8 = local_160 * 2;
        pbVar5 = &DAT_00f090f4 + iVar8;
        if ((*pbVar5 & 3) != 0) {
          if ((*pbVar5 & 0x3c) >> 2 < 2) {
            if ((*pbVar5 & 3) == 2) {
              *(uint *)(&DAT_00f0f844 + (uint)((byte)(&DAT_00f090f5)[iVar8] >> 1) * 4) =
                   *(uint *)(&DAT_00f0f844 + (uint)((byte)(&DAT_00f090f5)[iVar8] >> 1) * 4) | 0x40;
              (&DAT_00f0f848)[(byte)(&DAT_00f090f5)[iVar8] >> 1] =
                   (&DAT_00f0f848)[(byte)(&DAT_00f090f5)[iVar8] >> 1] | 0x40;
            }
            else {
              *(uint *)(&DAT_00f0f844 + (uint)((byte)(&DAT_00f090f5)[iVar8] >> 1) * 4) =
                   *(uint *)(&DAT_00f0f844 + (uint)((byte)(&DAT_00f090f5)[iVar8] >> 1) * 4) | 0x40;
            }
          }
          else {
            for (local_168 = 0; local_168 < (int)((*pbVar5 & 0x3c) >> 2); local_168 = local_168 + 1)
            {
              (&DAT_00f0f848)[(byte)((((byte)(&DAT_00f090f5)[iVar8] >> 1) + (char)local_168) - 1)] =
                   (&DAT_00f0f848)
                   [(byte)((((byte)(&DAT_00f090f5)[iVar8] >> 1) + (char)local_168) - 1)] | 0x40;
            }
          }
        }
        local_160 = local_160 + 1;
      } while (local_160 < 8);
    }
    if ((local_fc != 0) && (DAT_00f081a3 != '\0')) {
      local_16c = 0;
      do {
        iVar8 = local_16c * 4;
        pbVar5 = &DAT_00f0c8a8 + iVar8;
        if ((*pbVar5 & 3) != 0) {
          if ((*pbVar5 & 0x3c) >> 2 < 2) {
            if ((*pbVar5 & 3) == 2) {
              *(uint *)(&DAT_00f0f844 + (uint)((byte)(&DAT_00f0c8a9)[iVar8] >> 1) * 4) =
                   *(uint *)(&DAT_00f0f844 + (uint)((byte)(&DAT_00f0c8a9)[iVar8] >> 1) * 4) | 0x40;
              (&DAT_00f0f848)[(byte)(&DAT_00f0c8a9)[iVar8] >> 1] =
                   (&DAT_00f0f848)[(byte)(&DAT_00f0c8a9)[iVar8] >> 1] | 0x40;
            }
            else {
              *(uint *)(&DAT_00f0f844 + (uint)((byte)(&DAT_00f0c8a9)[iVar8] >> 1) * 4) =
                   *(uint *)(&DAT_00f0f844 + (uint)((byte)(&DAT_00f0c8a9)[iVar8] >> 1) * 4) | 0x40;
            }
          }
          else {
            for (local_174 = 0; local_174 < (int)((*pbVar5 & 0x3c) >> 2); local_174 = local_174 + 1)
            {
              (&DAT_00f0f848)[(byte)((((byte)(&DAT_00f0c8a9)[iVar8] >> 1) + (char)local_174) - 1)] =
                   (&DAT_00f0f848)
                   [(byte)((((byte)(&DAT_00f0c8a9)[iVar8] >> 1) + (char)local_174) - 1)] | 0x40;
            }
          }
        }
        local_16c = local_16c + 1;
      } while (local_16c < 8);
    }
    if (DAT_00f081a3 != '\0') {
      local_178 = 0;
      do {
        iVar8 = local_178 * 6;
        if ((byte)(&DAT_00f0c8cd)[iVar8] >> 5 != 0) {
          bVar1 = (&DAT_00f0c8c8)[iVar8];
          (&DAT_00f0f848)[bVar1 & 0x7f] = (&DAT_00f0f848)[bVar1 & 0x7f] | 0x4000;
          if ((byte)(&DAT_00f0c8cd)[iVar8] >> 5 == 2) {
            (&DAT_00f0f84c)[bVar1 & 0x7f] = (&DAT_00f0f84c)[bVar1 & 0x7f] | 0x4000;
          }
        }
        local_178 = local_178 + 1;
      } while (local_178 < 8);
    }
    if (DAT_00f081c5 != '\0') {
      local_e0 = 0x138;
      FUN_00404b44(local_cc,&DAT_00dad723);
      local_d4 = local_d4 + 2;
      FUN_00bed368(local_8,local_cc);
      local_d4 = local_d4 + -2;
      FUN_00404784(local_cc,2);
      if (DAT_00f081a3 == '\0') {
        if ((DAT_00f09108._1_1_ & 0x80) != 0) {
          bVar1 = DAT_00f09105 >> 1;
          if ((DAT_00f0910a & 1) != 0) {
            (&DAT_00f0f848)[bVar1] = (&DAT_00f0f848)[bVar1] | 0x200;
          }
          if ((DAT_00f0910a & 2) != 0) {
            (&DAT_00f0f84c)[bVar1] = (&DAT_00f0f84c)[bVar1] | 0x200;
          }
          if ((DAT_00f0910a & 4) != 0) {
            *(uint *)(&DAT_00f0f850 + (uint)bVar1 * 4) =
                 *(uint *)(&DAT_00f0f850 + (uint)bVar1 * 4) | 0x200;
          }
          if ((DAT_00f0910a & 0x40) != 0) {
            *(uint *)(&DAT_00f0f854 + (uint)bVar1 * 4) =
                 *(uint *)(&DAT_00f0f854 + (uint)bVar1 * 4) | 0x200;
          }
        }
      }
      else if ((DAT_00f0c8a3 & 1) != 0) {
        bVar1 = DAT_00f0c8a1 >> 1;
        if ((DAT_00f0c8a2 & 1) != 0) {
          (&DAT_00f0f848)[bVar1] = (&DAT_00f0f848)[bVar1] | 0x200;
        }
        if ((DAT_00f0c8a2 & 2) != 0) {
          (&DAT_00f0f84c)[bVar1] = (&DAT_00f0f84c)[bVar1] | 0x200;
        }
        if ((DAT_00f0c8a2 & 4) != 0) {
          *(uint *)(&DAT_00f0f850 + (uint)bVar1 * 4) =
               *(uint *)(&DAT_00f0f850 + (uint)bVar1 * 4) | 0x200;
        }
        if ((DAT_00f0c8a2 & 0x40) != 0) {
          *(uint *)(&DAT_00f0f854 + (uint)bVar1 * 4) =
               *(uint *)(&DAT_00f0f854 + (uint)bVar1 * 4) | 0x200;
        }
      }
      iVar8 = 0;
      do {
        iVar8 = iVar8 + 1;
      } while (iVar8 < 0x10);
      for (local_194 = 0; local_194 < (int)(uint)DAT_00f08184; local_194 = local_194 + 1) {
        if (DAT_00f081a3 == '\0') {
          iVar8 = local_194 * 4;
          if ((((&DAT_00f08e1c)[iVar8] & 7) < 4) &&
             ((byte)(((byte)(&DAT_00f08e1d)[iVar8] >> 6) +
                    (char)((((byte)(&DAT_00f08e1e)[iVar8] & 0x20) >> 5) << 2)) == '\x01')) {
            if (((&DAT_00f08e1c)[iVar8] & 7) == 1) {
              local_198 = 4;
            }
            else {
              local_198 = 8;
            }
            for (iVar7 = 0; iVar7 < (int)(uint)local_198; iVar7 = iVar7 + 1) {
              (&DAT_00f0f848)[((byte)(&DAT_00f08e1f)[iVar8] & 0x7f) + iVar7] =
                   (&DAT_00f0f848)[((byte)(&DAT_00f08e1f)[iVar8] & 0x7f) + iVar7] | 0x100;
            }
          }
        }
        else {
          iVar8 = local_194 * 6;
          if ((((&DAT_00f0c858)[iVar8] & 7) < 4) &&
             ((byte)((char)(((byte)(&DAT_00f0c85a)[iVar8] & 0xc) >> 2) +
                    ((byte)(&DAT_00f0c85b)[iVar8] >> 1 & 1) * '\x04') == '\x01')) {
            if (((&DAT_00f0c858)[iVar8] & 7) == 1) {
              local_196 = 4;
            }
            else {
              local_196 = 8;
            }
            for (iVar7 = 0; iVar7 < (int)(uint)local_196; iVar7 = iVar7 + 1) {
              (&DAT_00f0f848)[((byte)(&DAT_00f0c85c)[iVar8] & 0x7f) + iVar7] =
                   (&DAT_00f0f848)[((byte)(&DAT_00f0c85c)[iVar8] & 0x7f) + iVar7] | 0x100;
            }
          }
        }
      }
    }
    if (DAT_00f081c6 != '\0') {
      if (DAT_00f081a3 == '\0') {
        local_19c = &DAT_00f09110;
      }
      else {
        local_19c = &DAT_00f0c8a5;
      }
      if ((*local_19c & 1) != 0) {
        bVar1 = *local_19c >> 1;
        (&DAT_00f0f848)[bVar1] = (&DAT_00f0f848)[bVar1] | 0x400;
        if ((local_19c[1] & 2) != 0) {
          (&DAT_00f0f84c)[bVar1] = (&DAT_00f0f84c)[bVar1] | 0x400;
        }
        if ((local_19c[1] & 4) != 0) {
          *(uint *)(&DAT_00f0f850 + (uint)bVar1 * 4) =
               *(uint *)(&DAT_00f0f850 + (uint)bVar1 * 4) | 0x400;
        }
      }
    }
    if ((DAT_00f081af != '\0') || (DAT_00f081b2 != '\0')) {
      if (DAT_00f089be == '\0') {
        local_1a5 = 3;
      }
      else {
        local_1a5 = 4;
      }
      uVar9 = (uint)(DAT_00f089be == '\0');
      if (uVar9 < 5) {
        do {
          for (iVar8 = 0; iVar8 < (int)(uint)local_1a5; iVar8 = iVar8 + 1) {
            iVar7 = (iVar8 + uVar9 * 4) * 6;
            if (((((&DAT_00f098f8)[iVar7] & 7) != 0) && (((&DAT_00f098fa)[iVar7] & 0xe0) != 0)) &&
               (((&DAT_00f098fc)[iVar7] & 0x7f) != 0)) {
              *(uint *)(&DAT_00f0f844 + ((byte)(&DAT_00f098fc)[iVar7] & 0x7f) * 4) =
                   *(uint *)(&DAT_00f0f844 + ((byte)(&DAT_00f098fc)[iVar7] & 0x7f) * 4) | 0x10000;
              (&DAT_00f0f848)[(byte)(&DAT_00f098fc)[iVar7] & 0x7f] =
                   (&DAT_00f0f848)[(byte)(&DAT_00f098fc)[iVar7] & 0x7f] | 0x10000;
            }
          }
          uVar9 = uVar9 + 1;
        } while ((int)uVar9 < 5);
      }
    }
    local_1ac = 0;
    do {
      if (DAT_00f081a3 == '\0') {
        pbVar5 = (byte *)(&DAT_00f0ede8 + local_1ac);
        local_1b0 = (undefined1 *)(local_1ac * 2 + 0xf0ede9);
      }
      else {
        pbVar5 = &DAT_00f0f2e8 + local_1ac * 3;
        local_1b0 = &DAT_00f0f2e9 + local_1ac * 3;
      }
      if (((DAT_00f081af != '\0') || (DAT_00f081b2 != '\0')) &&
         (*(char *)(&DAT_00f0ede8 + local_1ac) == '\x7f')) {
        (&DAT_00f0f848)[local_1ac] = (&DAT_00f0f848)[local_1ac] | 0x8000;
      }
      if ((*pbVar5 >> 3 == 4) || (*pbVar5 >> 3 == 0xc)) {
        if ((*pbVar5 >> 3 == 4) &&
           (((*pbVar5 & 7) == 0 &&
            ((char)((char)(((byte)local_1b0[2] & 0x60) >> 5) +
                   (char)((((byte)local_1b0[2] & 0x10) >> 4) << 2)) == '\x06')))) {
          (&DAT_00f0f848)[local_1b0[1] & 0x7f] = (&DAT_00f0f848)[local_1b0[1] & 0x7f] | 0x800;
        }
        local_1ac = local_1ac + 1;
      }
      else {
        if (((DAT_00f081a3 != '\0') && (*pbVar5 >> 3 == 3)) &&
           (((*pbVar5 & 7) == 0 || ((*pbVar5 & 7) == 1)))) {
          for (local_1bc = 0;
              bStack_1b3 = (byte)((ushort)*(undefined2 *)(&DAT_00f0f2e8 + local_1ac * 3) >> 8),
              local_1bc < (int)((bStack_1b3 & 7) + 1); local_1bc = local_1bc + 1) {
          }
        }
        if (DAT_00f081a3 == '\0') {
          if ((*pbVar5 >> 3 == 8) && ((*pbVar5 & 4) != 0)) {
            (&DAT_00f0f848)[*(byte *)((int)&DAT_00f0ede8 + local_1ac * 2 + 1) & 0x7f] =
                 (&DAT_00f0f848)[*(byte *)((int)&DAT_00f0ede8 + local_1ac * 2 + 1) & 0x7f] | 0x2000;
          }
        }
        else if ((*pbVar5 >> 3 == 3) && ((*pbVar5 & 7) == 3)) {
          (&DAT_00f0f848)[(byte)(&DAT_00f0f2e9)[local_1ac * 3] & 0x7f] =
               (&DAT_00f0f848)[(byte)(&DAT_00f0f2e9)[local_1ac * 3] & 0x7f] | 0x2000;
        }
      }
      local_1ac = local_1ac + 1;
    } while (local_1ac < 0x80);
    if ((DAT_00f081a3 != '\0') || (DAT_00f081a4 != '\0')) {
      iVar8 = 0;
      do {
        puVar6 = &DAT_00f0ca58 + iVar8 * 8;
        if (DAT_00f081a4 != '\0') {
          puVar6 = &DAT_00f092d8 + iVar8 * 8;
        }
        if (((*(ushort *)(puVar6 + 5) & 0x7c0) != 0) && (puVar6[3] != -1)) {
          if ((puVar6[5] & 2) == 0) {
            (&DAT_00f0f848)[(byte)puVar6[3]] = (&DAT_00f0f848)[(byte)puVar6[3]] | 0x800;
          }
          else if (DAT_00f081a3 != '\0') {
            *(uint *)(&DAT_00f0fb48 + (uint)(byte)puVar6[3] * 4) =
                 *(uint *)(&DAT_00f0fb48 + (uint)(byte)puVar6[3] * 4) | 0x800;
          }
          if ((((*(ushort *)(puVar6 + 5) & 0x7c0) != 0) &&
              ((*(ushort *)(puVar6 + 5) & 0x7c0) >> 6 < 0xd)) && ((puVar6[6] & 0x78) != 0)) {
            for (local_1c0 = 0; local_1c0 < ((byte)puVar6[6] & 0x78) >> 3; local_1c0 = local_1c0 + 1
                ) {
              if ((byte)puVar6[3] + local_1c0 + 1 < 0x80) {
                if ((puVar6[5] & 2) == 0) {
                  (&DAT_00f0f84c)[(byte)puVar6[3] + local_1c0] =
                       (&DAT_00f0f84c)[(byte)puVar6[3] + local_1c0] | 0x800;
                }
                else if (DAT_00f081a3 != '\0') {
                  *(uint *)(&DAT_00f0fb4c + ((byte)puVar6[3] + local_1c0) * 4) =
                       *(uint *)(&DAT_00f0fb4c + ((byte)puVar6[3] + local_1c0) * 4) | 0x800;
                }
              }
            }
          }
          if (((*(ushort *)(puVar6 + 5) & 0x7c0) == 0x340) && ((puVar6[6] & 0x80) != 0)) {
            bVar1 = puVar6[6];
            for (local_1c8 = 0; local_1c8 < (int)(uint)(byte)((char)((bVar1 & 0x78) >> 3) + 1);
                local_1c8 = local_1c8 + 1) {
              if ((uint)(byte)puVar6[3] + local_1c8 + 1 < 0x80) {
                if ((puVar6[5] & 2) == 0) {
                  (&DAT_00f0f84c)[(uint)(byte)puVar6[3] + local_1c8] =
                       (&DAT_00f0f84c)[(uint)(byte)puVar6[3] + local_1c8] | 0x800;
                }
                else if (DAT_00f081a5 != '\0') {
                  *(uint *)(&DAT_00f0fb4c + ((uint)(byte)puVar6[3] + local_1c8) * 4) =
                       *(uint *)(&DAT_00f0fb4c + ((uint)(byte)puVar6[3] + local_1c8) * 4) | 0x800;
                }
              }
            }
          }
          if ((*(ushort *)(puVar6 + 5) & 0x7c0) == 0x440) {
            cVar2 = puVar6[1];
            for (local_1d0 = 0; local_1d0 < (int)(uint)(byte)(cVar2 - 1); local_1d0 = local_1d0 + 1)
            {
              if ((uint)(byte)puVar6[3] + local_1d0 + 1 < 0x80) {
                if ((puVar6[5] & 2) == 0) {
                  (&DAT_00f0f84c)[(uint)(byte)puVar6[3] + local_1d0] =
                       (&DAT_00f0f84c)[(uint)(byte)puVar6[3] + local_1d0] | 0x800;
                }
                else if (DAT_00f081a5 != '\0') {
                  *(uint *)(&DAT_00f0fb4c + ((uint)(byte)puVar6[3] + local_1d0) * 4) =
                       *(uint *)(&DAT_00f0fb4c + ((uint)(byte)puVar6[3] + local_1d0) * 4) | 0x800;
                }
              }
            }
          }
        }
        iVar8 = iVar8 + 1;
      } while (iVar8 < 0x1e);
    }
    for (local_1d4 = 0; local_1d4 < (int)(uint)DAT_00f08184; local_1d4 = local_1d4 + 1) {
    }
    local_e0 = 0x18;
    iVar8 = 0;
    do {
      if (*(int *)(local_f4 + 0x34b8 + iVar8 * 4) != 0) {
        if ((&DAT_00f10048)[iVar8] == 0) {
          FUN_00bee148(*(int *)(local_f4 + 0x34b8 + iVar8 * 4) + 0x88,&DAT_00fb6a00);
          _Slabel_TsLabel_SetUseSkinColor_qqrxo(*(undefined4 *)(local_f4 + 0x34b8 + iVar8 * 4),0);
          FUN_008ec5f0(*(undefined4 *)(*(int *)(local_f4 + 0x34b8 + iVar8 * 4) + 0x6c),0x505050);
        }
        if (0 < (&DAT_00f10048)[iVar8]) {
          FUN_00bee148(*(int *)(local_f4 + 0x34b8 + iVar8 * 4) + 0x88,&DAT_00f0ffc8 + iVar8 * 4);
          if ((&DAT_00f10048)[iVar8] == 1) {
            _Slabel_TsLabel_SetUseSkinColor_qqrxo(*(undefined4 *)(local_f4 + 0x34b8 + iVar8 * 4),1);
          }
          else {
            _Slabel_TsLabel_SetUseSkinColor_qqrxo(*(undefined4 *)(local_f4 + 0x34b8 + iVar8 * 4),0);
            FUN_008ec5f0(*(undefined4 *)(*(int *)(local_f4 + 0x34b8 + iVar8 * 4) + 0x6c),0xff);
          }
        }
      }
      iVar8 = iVar8 + 1;
    } while (iVar8 < 0x10);
  }
  local_d4 = local_d4 + -2;
  FUN_00404784(local_8,2);
  *in_FS_OFFSET = local_f0;
  return;
}

