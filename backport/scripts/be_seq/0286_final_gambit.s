.include "backport/scripts/new_moves.inc"

@ Use the attacker's current HP as fixed damage. Faint via the successful-hit callback.
.word UPDATE_VAR, FLAG_ON, 6, 2048 @ ignore effectiveness modifiers, preserve immunities
.word 58, GET, ATTACKER, 47, DAMAGE
.word UPDATE_VAR, MULTIPLY, DAMAGE, -1
.word UPDATE_VAR, SET, INDIRECT, 0x6000003b, END_SCRIPT
