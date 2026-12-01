@ The field word stores terrain independently of weather, Gravity and Trick Room.
.equ ELECTRIC_TERRAIN, 0x00080000
.equ GRASSY_TERRAIN, 0x00100000
.equ MISTY_TERRAIN, 0x00200000
.equ PSYCHIC_TERRAIN, 0x00400000
.equ TERRAIN_TURN, 0x00800000
.equ TERRAIN_MASK, 0x07f80000

.macro terrain_status_guard mask
    .if ((\mask) & ELECTRIC_TERRAIN)
        native_action 13, allow_status
    .else
        native_action 12, allow_status
    .endif
protected_by_terrain:
    .word CHECK_VAR, NOT_EQUAL, SIDE_EFFECT_TYPE, 1
    branch_word silently
    .word 17, 14, 30, 20, 18, 1276, 0, 14, 30, 20
    .word UPDATE_VAR, FLAG_ON, 10, 0x80000000
silently:
    .word END_SCRIPT
allow_status:
.endm


@ The status archive has a 400-word limit, so the direct-move message is shared.
.macro major_status_guard
    native_action 114, 1f
    .word 60, 348, END_SCRIPT
1:
.endm
