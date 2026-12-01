.include "backport/scripts/new_moves.inc"

native_action 9, failed
.word 58, GET, ATTACKER, 48, 32
.word 85, 32, 3
.word 79, 3, ATTACKER, 47, 32
branch_word failed
.word 60, 76
.word 57, SET, 20, 15
.word UPDATE_VAR, MULTIPLY, 32, -1
.word 60, 2
.word UPDATE_VAR, SET, DIRECT, 0x40000022, END_SCRIPT
failed:
    fail
