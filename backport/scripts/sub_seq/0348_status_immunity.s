.include "backport/scripts/new_moves.inc"

.word CHECK_VAR, NOT_EQUAL, SIDE_EFFECT_TYPE, 1
branch_word done
.word 17, 14, 30, 20, 18, 27, 2, SIDE_EFFECT_MON, 14, 30, 20
.word UPDATE_VAR, FLAG_ON, 10, 0x80000000
done:
.word END_SCRIPT
