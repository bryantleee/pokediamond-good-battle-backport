.include "backport/scripts/new_moves.inc"
.include "backport/scripts/terrain.inc"

if_move MOVE_ELECTRIC_TERRAIN, electric
if_move MOVE_GRASSY_TERRAIN, grassy
if_move MOVE_MISTY_TERRAIN, misty

.macro terrain flag, message
    .word CHECK_VAR, FLAG_SET, FIELD_CONDITION, \flag
    branch_word already_active
    .word 60, 76
    native_action 11, already_active
    .word 18, \message, 0, 14, 30, 30, END_SCRIPT
.endm
terrain PSYCHIC_TERRAIN, 1273
electric:
    terrain ELECTRIC_TERRAIN, 1270
grassy:
    terrain GRASSY_TERRAIN, 1271
misty:
    terrain MISTY_TERRAIN, 1272
already_active:
    fail
