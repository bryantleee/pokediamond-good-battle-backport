.include "backport/scripts/new_moves.inc"
native_action 128, button
.word 18, 1453, 0
go consume
button:
.word 18, 1452, 0
consume:
.word 14, 30, 20, 202, MSG_TEMP_MON, 35, 362
