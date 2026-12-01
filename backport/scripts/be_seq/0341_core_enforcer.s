.include "backport/scripts/new_moves.inc"

native_action 29, damage
.word UPDATE_VAR, SET, INDIRECT, 0x8200007c @ suppress the target ability
damage:
    hit
