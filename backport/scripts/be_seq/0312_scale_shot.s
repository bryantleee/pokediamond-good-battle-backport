.include "backport/scripts/new_moves.inc"

.word 49, 0, 253
.word UPDATE_VAR, SET, 31, 1
on_hit 0x6000003b
