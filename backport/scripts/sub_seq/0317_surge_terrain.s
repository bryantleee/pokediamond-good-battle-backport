.include "backport/scripts/commands.inc"

.word CHECK_VAR, 4, FIELD_CONDITION, 1 << 19
branch_word electric
.word CHECK_VAR, 4, FIELD_CONDITION, 1 << 20
branch_word grassy
.word CHECK_VAR, 4, FIELD_CONDITION, 1 << 21
branch_word misty
.word 18, 1273, 0, 14, 30, 30, END_SCRIPT
electric:
.word 18, 1270, 0, 14, 30, 30, END_SCRIPT
grassy:
.word 18, 1271, 0, 14, 30, 30, END_SCRIPT
misty:
.word 18, 1272, 0, 14, 30, 30, END_SCRIPT
