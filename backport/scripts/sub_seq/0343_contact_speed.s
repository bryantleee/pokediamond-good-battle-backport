.include "backport/scripts/new_moves.inc"

@ The defender is the ability source. Restore attacker and defender after the
@ native stat script resolves immunities, animation and reactive abilities.
native_action 99, done
.word 60, 12
native_action 99, done
done:
.word END_SCRIPT
