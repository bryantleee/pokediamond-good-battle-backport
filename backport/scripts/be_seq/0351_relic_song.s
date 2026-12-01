.include "backport/scripts/new_moves.inc"

.word UPDATE_VAR, SET, DIRECT, 0x6000003b
on_hit 0x80000001
