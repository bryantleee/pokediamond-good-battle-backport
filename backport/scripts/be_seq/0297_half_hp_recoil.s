.include "backport/scripts/new_moves.inc"

@ Steel Beam and Mind Blown spend HP even if the attack misses or is protected.
.word 161, 0, ATTACKER, 98 @ Magic Guard
branch_word damage
.word 57, SET, 20, 15
.word 58, GET, ATTACKER, 48, 32
.word UPDATE_VAR, ADD, 32, 1
.word 85, 32, 2
.word UPDATE_VAR, MULTIPLY, 32, -1
.word UPDATE_VAR, FLAG_ON, 6, 64
.word 60, 2
damage:
    hit
