.include "backport/scripts/commands.inc"
@ Use Diamond's stat messages and hold-effect suppression checks.
.word 60, 12
.word CHECK_HELD_EFFECT, NOT_EQUAL, MSG_TEMP_MON, 601
branch_word consume
.word UPDATE_VAR, SET, 34, 42, 60, 12
consume:
.word 202, MSG_TEMP_MON, END_SCRIPT
