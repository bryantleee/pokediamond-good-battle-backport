.include "backport/scripts/new_moves.inc"

native_action 6, damage
.word UPDATE_VAR, SET, INDIRECT, 0x80000003
damage:
    hit
