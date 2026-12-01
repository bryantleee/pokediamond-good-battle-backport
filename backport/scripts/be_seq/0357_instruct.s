.include "backport/scripts/new_moves.inc"

.word 60, 76
native_action 51, failed
.word CHECK_VAR, EQUAL, CALC_TEMP, 0
branch_word retarget
.word 37, 1
retarget:
.word 37, 0
failed:
fail
