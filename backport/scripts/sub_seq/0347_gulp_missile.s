.include "backport/scripts/new_moves.inc"
.word 185, DEFENDER, 14, 18, 1384, 0, 14, 30, 20
.word 57, SET, 20, 15, UPDATE_VAR, FLAG_ON, 6, 64, 60, 2
native_action 113, defense
.word 60, 31, END_SCRIPT
defense:
.word 60, 12, END_SCRIPT
