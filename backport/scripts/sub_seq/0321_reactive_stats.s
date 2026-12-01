.include "backport/scripts/commands.inc"

.word 55, EQUAL, 2, 243
branch_word steam
@ Weak Armor lowers Defense and raises Speed by two stages.
.word UPDATE_VAR, SET, SIDE_EFFECT_TYPE, 1, 60, 12
.word UPDATE_VAR, SET, SIDE_EFFECT_TYPE, 3
.word UPDATE_VAR, SET, 34, 41, 60, 12, END_SCRIPT
steam:
@ Steam Engine raises Speed by six, respecting the range at each step.
.word 60, 12, 60, 12, 60, 12, END_SCRIPT
