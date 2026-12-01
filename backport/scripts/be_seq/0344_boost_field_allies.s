.include "backport/scripts/new_moves.inc"

.word 60, 76
.irp battler, 0, 1, 2, 3
    native_action (40 + \battler), 1f
    .word 60, 324
1:
.endr
.word END_SCRIPT
