.include "backport/scripts/new_moves.inc"

native_action 60, pickup
native_action 52, failed
if_mon EQUAL, DEFENDER, 27, 2, release
if_mon EQUAL, DEFENDER, 28, 2, release
.word 38, 15
release:
.word 52, 11, ATTACKER, 59, 64
.word 60, 259, END_SCRIPT
pickup:
native_action 52, failed
.word 52, FLAG_ON, ATTACKER, 59, 64
.word UPDATE_VAR, SET, DIRECT, 0x4000000c
.word UPDATE_VAR, FLAG_ON, 6, 35, END_SCRIPT
failed:
fail
