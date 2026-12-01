.include "backport/scripts/new_moves.inc"

if_move MOVE_POLLEN_PUFF, pollen
heal:
    .word UPDATE_VAR, SET, DIRECT, 0xa000003b, END_SCRIPT
pollen:
    native_action 0, attack
    go heal
attack:
    hit
