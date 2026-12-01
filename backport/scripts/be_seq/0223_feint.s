.include "backport/scripts/commands.inc"

.word 156 @ TryFeint branches when the target is unprotected
branch_word damage
.word UPDATE_VAR, SET, 3, 0x2000004f @ remove protection on hit
damage:
.word 38, 15, END_SCRIPT @ CalcCrit, CalcDamage
