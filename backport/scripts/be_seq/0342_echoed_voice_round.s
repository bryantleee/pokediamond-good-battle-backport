.include "backport/scripts/new_moves.inc"

if_move MOVE_ROUND, round
damage:
    on_hit 0x6000003b
round:
    native_action 67, damage
    go damage
