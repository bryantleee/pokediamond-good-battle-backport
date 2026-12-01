.include "backport/scripts/new_moves.inc"
@ Use the native Transform command, which copies moves, PP, types and stat stages.
.word 103, 185, ATTACKER, 14, 18, 345, 14, ATTACKER, DEFENDER, 14, 30, 20
native_action 115, done
done:
.word END_SCRIPT
