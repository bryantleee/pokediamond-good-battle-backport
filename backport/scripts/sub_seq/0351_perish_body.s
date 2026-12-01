.include "backport/scripts/new_moves.inc"
if_mon FLAG_SET, ATTACKER, 59, 32, defender
.word 52, FLAG_ON, ATTACKER, 59, 32, 52, SET, ATTACKER, 66, 3
defender:
if_mon FLAG_SET, DEFENDER, 59, 32, message
.word 52, FLAG_ON, DEFENDER, 59, 32, 52, SET, DEFENDER, 66, 3
message:
.word 18, 1386, 0, 14, 30, 20, END_SCRIPT
