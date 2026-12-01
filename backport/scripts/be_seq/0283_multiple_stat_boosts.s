.include "backport/scripts/new_moves.inc"

@ Use the native multi-stat dispatch and its failure/animation handling.
.word UPDATE_VAR, SET, DIRECT, 0x4000003b, END_SCRIPT
