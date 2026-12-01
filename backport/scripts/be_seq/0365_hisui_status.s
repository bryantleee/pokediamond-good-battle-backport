.include "backport/scripts/new_moves.inc"

if_move MOVE_POWER_SHIFT, power_shift
native_action 73, failed
.word 60, 76
if_move MOVE_SHELTER, shelter
if_move MOVE_VICTORY_DANCE, victory
if_move MOVE_LUNAR_BLESSING, lunar
@ Take Heart cures burn, poison, and paralysis before the two stat boosts.
.word 52, 11, ATTACKER, 52, 0xFD8
stat_change 18
stat_change 19
.word END_SCRIPT
shelter:
    stat_change 16
    stat_change 17
    .word END_SCRIPT
victory:
    stat_change 15
    stat_change 16
    stat_change 17
    .word END_SCRIPT
lunar:
    .word 52, SET, ATTACKER, 52, 0
    native_action 75, evasion
    .word 60, 111
evasion:
    stat_change 21
    .word END_SCRIPT
power_shift:
    .word 60, 76
    native_action 72, failed
    .word 18, 1330, 0, 14, 30, 30, END_SCRIPT
failed:
    fail
