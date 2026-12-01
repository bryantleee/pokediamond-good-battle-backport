.include "backport/scripts/new_moves.inc"

if_move MOVE_MYSTICAL_POWER, mystical
if_move MOVE_TRIPLE_ARROWS, arrows
native_action 69, done
.word 18, 1331, 0, 14, 30, 30, END_SCRIPT
mystical:
    native_action 70, offenses
    stat_change 16
    stat_change 19
    .word END_SCRIPT
offenses:
    stat_change 15
    stat_change 18
    .word END_SCRIPT
arrows:
    stat_change 23
    native_action 71, done
    .word 18, 1332, 0, 14, 30, 30
done:
    .word END_SCRIPT
