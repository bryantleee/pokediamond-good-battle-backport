.include "backport/scripts/new_moves.inc"

if_move MOVE_PLASMA_FISTS, attack
if_move MOVE_ELECTRIFY, target
.word 60, 76
native_action 19, failed
.word END_SCRIPT
target:
    .word UPDATE_VAR, SET, DIRECT, 0x9000003b, END_SCRIPT
attack:
    on_hit 0x6000003b
failed:
    fail
