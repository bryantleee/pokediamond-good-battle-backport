.include "backport/scripts/new_moves.inc"

if_mon EQUAL, ATTACKER, 0, 491, sleep @ Darkrai
.word CHECK_VAR, FLAG_SET, 60, 8 @ Magic Coat or Magic Bounce has reflected Dark Void.
branch_word sleep
fail
sleep:
    .word 36
