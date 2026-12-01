.include "backport/scripts/new_moves.inc"

.word 211
branch_word failed
.word CHECK_VAR, FLAG_NOT, FIELD_CONDITION, 0xc0
branch_word failed
native_action 27, failed
.word 60, 76, END_SCRIPT
failed:
    fail
