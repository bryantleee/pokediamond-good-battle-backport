.include "backport/scripts/new_moves.inc"

.word 17, 14, 18, 1320, 0, 14, 30, 20
.word CHECK_VAR, EQUAL, 32, 0
branch_word done
.word UPDATE_VAR, FLAG_ON, 6, 64, 60, 2
done:
.word END_SCRIPT
