.include "backport/scripts/new_moves.inc"

if_mon EQUAL, ATTACKER, STAGE_SPE, 12, failed
native_action 16, failed
.word UPDATE_VAR, SET, DIRECT, 0x40000029, END_SCRIPT
failed:
    fail
