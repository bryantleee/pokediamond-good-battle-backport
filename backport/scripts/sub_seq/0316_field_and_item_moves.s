.include "backport/scripts/new_moves.inc"

.word CHECK_VAR, 2, CURRENT_MOVE, MOVE_JUNGLE_HEALING
branch_word later_moves
if_move MOVE_PURIFY, purify
if_move MOVE_BESTOW, bestow
if_move MOVE_TAR_SHOT, tar
if_move MOVE_THROAT_CHOP, throat
if_move MOVE_FUSION_FLARE, fusion
if_move MOVE_FUSION_BOLT, fusion
native_action 19, failed
.word END_SCRIPT
purify:
    if_mon EQUAL, DEFENDER, 52, 0, failed
    .word 60, 76
    .word 52, SET, DEFENDER, 52, 0
    .word 57, SET, 20, 15
    .word 58, GET, ATTACKER, 48, 32
    .word 85, 32, 2
    .word 60, 111, END_SCRIPT
bestow:
    native_action 20, failed
    .word 60, 76
    .word 58, GET, ATTACKER, 55, CALC_TEMP
    .word 58, SET, DEFENDER, 55, CALC_TEMP
    .word 52, SET, ATTACKER, 55, 0, END_SCRIPT
tar:
    native_action 21, failed
    stat_change 24
    .word END_SCRIPT
throat:
    native_action 22, done
    .word END_SCRIPT
fusion:
    native_action 23, done
done:
    .word END_SCRIPT
failed:
    fail

later_moves:
    .word 60, 324, END_SCRIPT
