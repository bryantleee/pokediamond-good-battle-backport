.include "backport/scripts/new_moves.inc"

native_action 64, done
.word 117 @ RapidSpin returns here after clearing each hazard.
.word CHECK_MON, EQUAL, 1, 47, 0
branch_word done
.word 57, SET, 17, 15 @ side-effect battler = attacker
.word UPDATE_VAR, SET, 34, 17 @ Speed +1
.word 35, 12
done:
.word END_SCRIPT
