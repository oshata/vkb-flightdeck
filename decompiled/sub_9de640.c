/* sub_9de640 @ 0x9de640 */

void FUN_009de640(int param_1)

{
  if (*(int *)(param_1 + 0xb4) != 0) {
    FUN_007ad92c();
    FUN_007ad954(*(undefined4 *)(param_1 + 0xb4));
    FUN_0080210c(*(undefined4 *)(param_1 + 0xb4));
    *(undefined4 *)(param_1 + 0xb4) = 0;
  }
  return;
}

