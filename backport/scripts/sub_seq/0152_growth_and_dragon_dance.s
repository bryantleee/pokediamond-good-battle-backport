.include "backport/scripts/new_moves.inc"

.word CHECK_VAR, 2, CURRENT_MOVE, CFRU_LAST_ORDINARY_MOVE
branch_word stock
.word CHECK_VAR, 2, CURRENT_MOVE, MOVE_RISING_VOLTAGE @ later ordinary callback family
branch_word specialized

@ Additional moves share the stock side-effect pointer, so that direct and
@ indirect effects run in the correct phase of the battle controller.
.irp move, HONE_CLAWS, WORK_UP, QUIVER_DANCE, COIL, SHIFT_GEAR, SHELL_SMASH, COTTON_GUARD, V_CREATE
    if_move MOVE_\move, multi_stat
.endr
.irp move, ENTRAINMENT, SIMPLE_BEAM, SOAK, MAGIC_POWDER, REFLECT_TYPE, POWER_SPLIT, GUARD_SPLIT, SPEED_SWAP
    if_move MOVE_\move, type_or_ability
.endr
.irp move, CLEAR_SMOG, ANCHOR_SHOT, THOUSAND_WAVES, SPIRIT_SHACKLE, FINAL_GAMBIT
    if_move MOVE_\move, on_success
.endr

stock:
.equ MOVE_GROWTH, 74
.word CHECK_VAR, EQUAL, 24, MOVE_GROWTH
branch_word growth
.incbin "files/battle/skill/sub_seq/narc_0152.bin"

growth:
.word CHECK_MON, NOT_EQUAL, SIDE_EFFECT_MON, 19, 12 @ Attack below the cap
branch_word animate
.word CHECK_MON, EQUAL, SIDE_EFFECT_MON, 22, 12 @ Sp. Atk also capped
branch_word capped
animate:
@ Use Diamond's normal multi-stat message and animation handling.
.incbin "files/battle/skill/sub_seq/narc_0152.bin", 12*4, 14*4
.word 211 @ CheckIgnoreWeather (Air Lock and Cloud Nine)
branch_word one_stage
.word CHECK_VAR, 5, FIELD_CONDITION, 48 @ no active sun
branch_word one_stage
.word UPDATE_VAR, SET, 34, 39, 60, 12 @ Attack +2
.word UPDATE_VAR, SET, 34, 42, 60, 12 @ Sp. Atk +2
.word 59
branch_word finish
one_stage:
.word UPDATE_VAR, SET, 34, 15, 60, 12 @ Attack +1
.word UPDATE_VAR, SET, 34, 18, 60, 12 @ Sp. Atk +1
finish:
.incbin "files/battle/skill/sub_seq/narc_0152.bin", 38*4, 9*4
capped:
.incbin "files/battle/skill/sub_seq/narc_0152.bin", 47*4

multi_stat:
    .word 60, 308, END_SCRIPT
type_or_ability:
    .word 60, 309, END_SCRIPT
on_success:
    .word 60, 310, END_SCRIPT

specialized:
    .word 60, 314, END_SCRIPT
