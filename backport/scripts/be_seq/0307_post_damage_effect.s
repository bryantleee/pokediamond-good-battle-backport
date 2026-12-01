.include "backport/scripts/new_moves.inc"

if_move MOVE_BURN_UP, check_fire
if_move MOVE_FELL_STINGER, check_knockout
if_move MOVE_FLAME_BURST, splash
on_hit 0x8200003b
check_fire:
    if_mon EQUAL, ATTACKER, MON_TYPE_1, 10, burn_up
    if_mon NOT_EQUAL, ATTACKER, MON_TYPE_2, 10, failed
burn_up:
    on_hit 0x6000003b
check_knockout:
    on_hit 0x6000003b
splash:
    on_hit 0x2000003b
failed:
    fail
