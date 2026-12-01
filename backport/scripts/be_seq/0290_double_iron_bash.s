.include "backport/scripts/new_moves.inc"

.word 49, 2, 253
.word UPDATE_VAR, SET, 31, 1
on_hit 0x80000008 @ flinch chance on each hit
