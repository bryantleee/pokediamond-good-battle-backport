@ Diamond battle VM. Branch displacements count words after the operand.
.data
.equ END_SCRIPT, 218
.equ UPDATE_VAR, 50
.equ SET, 7
.equ FLAG_ON, 10
.equ CHECK_MON, 33
.equ CHECK_VAR, 32
.equ EQUAL, 0
.equ NOT_EQUAL, 1
.equ SIDE_EFFECT_MON, 7
.equ SIDE_EFFECT_TYPE, 5
.equ TYPE_ELECTRIC, 13
.equ MON_TYPE_1, 27
.equ MON_TYPE_2, 28
.equ WEATHER_TURNS, 38
.equ FIELD_CONDITION, 7
.equ MSG_TEMP_MON, 255
.equ CHECK_HELD_EFFECT, 166

.macro branch_word dest
    .word (\dest - . - 4) / 4
.endm

.macro weather_duration source, prefix_words, weather, rock
    @ Preserve the weather announcement, animation and outgoing weather clear.
    .incbin "\source", 0, \prefix_words * 4
    .word UPDATE_VAR, FLAG_ON, FIELD_CONDITION, \weather
    .word UPDATE_VAR, SET, WEATHER_TURNS, 5
    .word CHECK_HELD_EFFECT, NOT_EQUAL, MSG_TEMP_MON, \rock
    branch_word 1f
    .word UPDATE_VAR, SET, WEATHER_TURNS, 8
1:  .word END_SCRIPT
.endm
