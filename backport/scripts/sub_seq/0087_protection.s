.include "backport/scripts/new_moves.inc"

.word 100 @ TryProtection
branch_word failed
native_action 37, announce
announce:
    .word 60, 76, 60, 57, END_SCRIPT
failed:
    fail
