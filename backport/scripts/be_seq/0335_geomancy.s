.include "backport/scripts/new_moves.inc"

if_mon FLAG_SET, ATTACKER, 53, 4096, boost
.word CHECK_HELD_EFFECT, EQUAL, ATTACKER, 98
branch_word herb
.word UPDATE_VAR, SET, DIRECT, 0x4000000c
.word UPDATE_VAR, FLAG_ON, 6, 35, END_SCRIPT
herb:
    .word 60, 217
boost:
    .word 60, 259
    .word UPDATE_VAR, SET, DIRECT, 0x4000003b, END_SCRIPT
