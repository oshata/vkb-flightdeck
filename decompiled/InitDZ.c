/* InitDZ @ 0x4a4590 */

void InitDZ(int param_1)

{
  char cVar1;
  int iVar2;
  int extraout_EDX;
  
  iVar2 = _Sspinedit_TsSpinEdit_GetValue_qqrv(*(undefined4 *)(param_1 + 0x3c4));
  if ((extraout_EDX == 0) && (iVar2 == 0)) {
    *(undefined1 *)(*(int *)PTR__MainForm_00f06e7c + 0x6ef7) = *(undefined1 *)(param_1 + 0x1512);
  }
  else {
    cVar1 = _Sspinedit_TsSpinEdit_GetValue_qqrv(*(undefined4 *)(param_1 + 0x3c4));
    *(char *)(*(int *)PTR__MainForm_00f06e7c + 0x6ef7) = cVar1 + -1;
  }
  *(char *)(*(int *)PTR__MainForm_00f06e7c + 0x6ef8) =
       '\x01' << (*(byte *)(*(int *)PTR__MainForm_00f06e7c + 0x6ef7) & 0x1f);
  return;
}

