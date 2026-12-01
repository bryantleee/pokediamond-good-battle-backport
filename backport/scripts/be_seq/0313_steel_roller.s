.include "backport/scripts/new_moves.inc"

.word CHECK_VAR, FLAG_NOT, FIELD_CONDITION, 0x00780000
branch_word failed
on_hit 0x6000003b
failed:
    fail
