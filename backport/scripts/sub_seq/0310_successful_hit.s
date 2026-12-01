.include "backport/scripts/new_moves.inc"

if_move MOVE_CLEAR_SMOG, clear_smog
if_move MOVE_FINAL_GAMBIT, faint_user
if_mon EQUAL, DEFENDER, MON_TYPE_1, 7, finish @ Ghost types escape trapping effects
if_mon EQUAL, DEFENDER, MON_TYPE_2, 7, finish
if_mon FLAG_SET, DEFENDER, 53, 0x04000000, finish
.word 52, FLAG_ON, DEFENDER, 53, 0x04000000
.word 58, SET, DEFENDER, 77, 15 @ remember the trapping battler
.word 18, 408, 2, DEFENDER, 14, 30, 30
finish:
    .word END_SCRIPT
clear_smog:
    .irp stage, STAGE_ATK, STAGE_DEF, STAGE_SPE, STAGE_SPA, STAGE_SPD, STAGE_ACC, STAGE_EVA
        .word 52, SET, DEFENDER, \stage, 6
    .endr
    .word 18, 817, 0, 14, 30, 30, END_SCRIPT
faint_user:
    .word 57, SET, 20, 15
    .word 58, GET, ATTACKER, 47, 32
    .word UPDATE_VAR, MULTIPLY, 32, -1
    .word 60, 2, END_SCRIPT
