.include "backport/scripts/new_moves.inc"

.word UPDATE_VAR, SET, DIRECT, 0x90000039, END_SCRIPT @ Tickle’s two-stat callback
