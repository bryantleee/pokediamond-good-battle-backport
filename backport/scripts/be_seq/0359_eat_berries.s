.include "backport/scripts/new_moves.inc"

if_move MOVE_TEATIME, tea
native_action 53, failed
.word 60, 76, 60, 327
.word 57, SET, 17, 15
stat_change 40
.word END_SCRIPT
tea:
.word 60, 76
.irp battler, 0, 1, 2, 3
    native_action (54 + \battler), 1f
    .word 60, 327
1:
.endr
.word END_SCRIPT
failed:
fail
