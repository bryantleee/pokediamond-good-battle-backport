.include "backport/scripts/new_moves.inc"

if_move MOVE_REFLECT_TYPE, reflect_type
.word 210, DEFENDER @ CheckSubstitute
branch_word failed
if_move MOVE_SPEED_SWAP, speed_swap
if_move MOVE_GUARD_SPLIT, guard_split
if_move MOVE_POWER_SPLIT, power_split
if_mon EQUAL, DEFENDER, 26, 121, failed @ Multitype
if_move MOVE_SIMPLE_BEAM, simple_beam
if_move MOVE_ENTRAINMENT, entrainment
if_move MOVE_SOAK, soak
@ Grass types are immune to Magic Powder.
if_mon EQUAL, DEFENDER, MON_TYPE_1, 12, failed
if_mon EQUAL, DEFENDER, MON_TYPE_2, 12, failed
.word UPDATE_VAR, SET, CALC_TEMP, 14 @ Psychic
go change_type
soak:
    .word UPDATE_VAR, SET, CALC_TEMP, 11 @ Water
change_type:
    .word 79, NOT_EQUAL, DEFENDER, MON_TYPE_1, CALC_TEMP
    branch_word apply_type
    .word 79, EQUAL, DEFENDER, MON_TYPE_2, CALC_TEMP
    branch_word failed
apply_type:
    .word 60, 76
    .word 58, SET, DEFENDER, MON_TYPE_1, CALC_TEMP
    .word 58, SET, DEFENDER, MON_TYPE_2, CALC_TEMP
    .word END_SCRIPT
reflect_type:
    if_mon EQUAL, ATTACKER, 26, 121, failed
    .word 60, 76
    .word 58, GET, DEFENDER, MON_TYPE_1, CALC_TEMP
    .word 58, SET, ATTACKER, MON_TYPE_1, CALC_TEMP
    .word 58, GET, DEFENDER, MON_TYPE_2, CALC_TEMP
    .word 58, SET, ATTACKER, MON_TYPE_2, CALC_TEMP
    .word END_SCRIPT
simple_beam:
    if_mon EQUAL, DEFENDER, 26, 54, failed @ Truant
    .word UPDATE_VAR, SET, CALC_TEMP, 86
    go change_ability
entrainment:
    .irp ability, 0, 36, 59, 122
        if_mon EQUAL, ATTACKER, 26, \ability, failed
    .endr
    if_mon EQUAL, DEFENDER, 26, 54, failed
    .word 58, GET, ATTACKER, 26, CALC_TEMP
change_ability:
    .word 79, EQUAL, DEFENDER, 26, CALC_TEMP
    branch_word failed
    .word 60, 76
    .word 58, SET, DEFENDER, 26, CALC_TEMP
    .word 18, 1021, 10, DEFENDER, DEFENDER, 14, 30, 30, END_SCRIPT
failed:
    fail

speed_swap:
    .word 60, 76
    .word 58, GET, ATTACKER, 3, CALC_TEMP
    .word 58, GET, DEFENDER, 3, 32
    .word 58, SET, ATTACKER, 3, 32
    .word 58, SET, DEFENDER, 3, CALC_TEMP
    .word END_SCRIPT

.macro split stat
    .word 58, GET, ATTACKER, \stat, CALC_TEMP
    .word 58, GET, DEFENDER, \stat, 32
    .word 57, ADD, CALC_TEMP, 32
    .word UPDATE_VAR, 13, CALC_TEMP, 2
    .word 58, SET, ATTACKER, \stat, CALC_TEMP
    .word 58, SET, DEFENDER, \stat, CALC_TEMP
.endm

guard_split:
    .word 60, 76
    split 2 @ Defense
    split 5 @ Sp. Def
    .word END_SCRIPT
power_split:
    .word 60, 76
    split 1 @ Attack
    split 4 @ Sp. Atk
    .word END_SCRIPT
