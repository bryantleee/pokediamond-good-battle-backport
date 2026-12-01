.include "backport/scripts/new_moves.inc"

if_move MOVE_HYPERSPACE_HOLE, bypass
if_mon NOT_EQUAL, ATTACKER, 0, 728, failed @ Hoopa's Diamond personal record
if_mon NOT_EQUAL, ATTACKER, 98, 1, failed @ alternate form
.word UPDATE_VAR, SET, INDIRECT, 0x60000017
bypass:
    .word 156
    branch_word damage
    .word UPDATE_VAR, SET, DIRECT, 0xa000004f
damage:
    hit
failed:
    fail
