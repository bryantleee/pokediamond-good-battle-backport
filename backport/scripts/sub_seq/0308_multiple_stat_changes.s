.include "backport/scripts/new_moves.inc"

if_move MOVE_HONE_CLAWS, hone_claws
if_move MOVE_COIL, coil
if_move MOVE_WORK_UP, work_up
if_move MOVE_QUIVER_DANCE, quiver_dance
if_move MOVE_SHIFT_GEAR, shift_gear
if_move MOVE_SHELL_SMASH, shell_smash
if_move MOVE_COTTON_GUARD, cotton_guard
if_move MOVE_V_CREATE, v_create
.word END_SCRIPT

hone_claws:
    if_mon NOT_EQUAL, SIDE_EFFECT_MON, STAGE_ATK, 12, common
    if_mon NOT_EQUAL, SIDE_EFFECT_MON, STAGE_ACC, 12, common
    go capped

coil:
    if_mon NOT_EQUAL, SIDE_EFFECT_MON, STAGE_ATK, 12, common
    if_mon NOT_EQUAL, SIDE_EFFECT_MON, STAGE_DEF, 12, common
    if_mon NOT_EQUAL, SIDE_EFFECT_MON, STAGE_ACC, 12, common
    go capped

work_up:
    if_mon NOT_EQUAL, SIDE_EFFECT_MON, STAGE_ATK, 12, common
    if_mon NOT_EQUAL, SIDE_EFFECT_MON, STAGE_SPA, 12, common
    go capped

quiver_dance:
    if_mon NOT_EQUAL, SIDE_EFFECT_MON, STAGE_SPA, 12, common
    if_mon NOT_EQUAL, SIDE_EFFECT_MON, STAGE_SPD, 12, common
    if_mon NOT_EQUAL, SIDE_EFFECT_MON, STAGE_SPE, 12, common
    go capped

shift_gear:
    if_mon NOT_EQUAL, SIDE_EFFECT_MON, STAGE_SPE, 12, common
    if_mon NOT_EQUAL, SIDE_EFFECT_MON, STAGE_ATK, 12, common
    go capped

shell_smash:
    if_mon NOT_EQUAL, SIDE_EFFECT_MON, STAGE_DEF, 0, common
    if_mon NOT_EQUAL, SIDE_EFFECT_MON, STAGE_SPD, 0, common
    if_mon NOT_EQUAL, SIDE_EFFECT_MON, STAGE_ATK, 12, common
    if_mon NOT_EQUAL, SIDE_EFFECT_MON, STAGE_SPA, 12, common
    if_mon NOT_EQUAL, SIDE_EFFECT_MON, STAGE_SPE, 12, common
    go capped

cotton_guard:
    if_mon NOT_EQUAL, SIDE_EFFECT_MON, STAGE_DEF, 12, common
    go capped

v_create:
    if_mon NOT_EQUAL, SIDE_EFFECT_MON, STAGE_DEF, 0, common
    if_mon NOT_EQUAL, SIDE_EFFECT_MON, STAGE_SPD, 0, common
    if_mon NOT_EQUAL, SIDE_EFFECT_MON, STAGE_SPE, 0, common
    .word END_SCRIPT

common:
    .incbin "files/battle/skill/sub_seq/narc_0152.bin", 12 * 4, 14 * 4
    if_move MOVE_HONE_CLAWS, apply_hone_claws
    if_move MOVE_COIL, apply_coil
    if_move MOVE_WORK_UP, apply_work_up
    if_move MOVE_QUIVER_DANCE, apply_quiver_dance
    if_move MOVE_SHIFT_GEAR, apply_shift_gear
    if_move MOVE_SHELL_SMASH, apply_shell_smash
    if_move MOVE_COTTON_GUARD, apply_cotton_guard
    if_move MOVE_V_CREATE, apply_v_create

apply_hone_claws:
    stat_change 15 @ ATK +1
    stat_change 20 @ ACC +1
    go finish

apply_coil:
    stat_change 15 @ ATK +1
    stat_change 16 @ DEF +1
    stat_change 20 @ ACC +1
    go finish

apply_work_up:
    stat_change 15 @ ATK +1
    stat_change 18 @ SPA +1
    go finish

apply_quiver_dance:
    stat_change 18 @ SPA +1
    stat_change 19 @ SPD +1
    stat_change 17 @ SPE +1
    go finish

apply_shift_gear:
    stat_change 41 @ SPE +2
    stat_change 15 @ ATK +1
    go finish

apply_shell_smash:
    stat_change 23 @ DEF -1
    stat_change 26 @ SPD -1
    stat_change 39 @ ATK +2
    stat_change 42 @ SPA +2
    stat_change 41 @ SPE +2
    go finish

apply_cotton_guard:
    stat_change 40 @ DEF +2
    stat_change 16 @ DEF +1
    go finish

apply_v_create:
    stat_change 23 @ DEF -1
    stat_change 26 @ SPD -1
    stat_change 24 @ SPE -1
    go finish

finish:
    .incbin "files/battle/skill/sub_seq/narc_0152.bin", 38 * 4, 9 * 4

capped:
    fail
