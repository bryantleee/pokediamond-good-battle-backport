.include "backport/scripts/new_moves.inc"

native_action 9, failed
native_action 7, failed
.word UPDATE_VAR, SET, DIRECT, 0x40000022, END_SCRIPT
failed:
    fail
