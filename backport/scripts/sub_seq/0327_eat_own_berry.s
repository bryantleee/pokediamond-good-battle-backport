.include "backport/scripts/new_moves.inc"

.word 202, MSG_TEMP_MON
.word CHECK_VAR, EQUAL, 43, 0
branch_word done
.word 61, 43
done:
.word END_SCRIPT
