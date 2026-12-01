.include "backport/scripts/new_moves.inc"

native_action 44, failed
if_move MOVE_SPOTLIGHT, center
.word 21, 484, 2, ATTACKER
go finish
center:
.word 21, 484, 2, DEFENDER
finish:
.word UPDATE_VAR, SET, INDIRECT, 0x2000005a, END_SCRIPT
failed:
fail
