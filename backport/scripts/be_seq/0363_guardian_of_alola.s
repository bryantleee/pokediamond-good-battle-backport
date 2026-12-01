.include "backport/scripts/new_moves.inc"
.word UPDATE_VAR, FLAG_ON, 6, 2048
.word 58, GET, DEFENDER, 47, DAMAGE
.word UPDATE_VAR, MULTIPLY, DAMAGE, -3, 85, DAMAGE, 4, END_SCRIPT
