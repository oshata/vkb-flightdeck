/* Test_Leds_Packet_Setup @ 0x423a98 */

void Test_Leds_Packet_Setup(int param_1)

{
  char cVar1;
  int iVar2;
  int iVar3;
  undefined4 *puVar4;
  byte *local_94;
  byte local_90 [128];
  
  FUN_00bde42f();
  if (1 < *(byte *)(param_1 + 0x71a6)) {
    cVar1 = '\0';
    iVar3 = 0;
    puVar4 = &DAT_00f08d50;
    local_94 = local_90;
    do {
      if (DAT_00f081a3 == '\0') {
        iVar2 = iVar3 * 6 + param_1;
        FUN_0070fabc(param_1,iVar2 + 0x4d78,*puVar4);
        if ((*(byte *)(iVar2 + 0x4d7b) & 0x10) != 0) {
          *local_94 = *(byte *)(iVar2 + 0x4d7d) & 0x7f;
          FUN_00bde264();
          cVar1 = cVar1 + '\x01';
          local_94 = local_94 + 4;
        }
      }
      else {
        iVar2 = iVar3 * 6 + param_1;
        FUN_0070fabc(param_1,iVar2 + 0x4f58,*puVar4);
        if ((*(byte *)(iVar2 + 0x4f5b) & 0x10) != 0) {
          *local_94 = *(byte *)(iVar2 + 0x4f5d) & 0x7f;
          FUN_00bde264();
          cVar1 = cVar1 + '\x01';
          local_94 = local_94 + 4;
        }
      }
      iVar3 = iVar3 + 1;
      puVar4 = puVar4 + 1;
    } while (iVar3 < 0xc);
    ProfileIDChange(param_1,local_90,cVar1);
    Sleep(8);
  }
  return;
}

