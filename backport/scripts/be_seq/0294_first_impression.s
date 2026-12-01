.include "backport/scripts/new_moves.inc"

.word 79, NOT_EQUAL, ATTACKER, 88, 25 @ compare entry turn with turn number
branch_word too_late
hit
too_late:
    fail
