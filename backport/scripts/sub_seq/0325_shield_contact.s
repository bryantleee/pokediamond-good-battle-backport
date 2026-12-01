.include "backport/scripts/new_moves.inc"

.word CHECK_VAR, EQUAL, CALC_TEMP, 1
branch_word spikes
.word CHECK_VAR, EQUAL, CALC_TEMP, 2
branch_word poison
.word 60, 12, END_SCRIPT @ King's Shield or Obstruct
spikes:
    .word 60, 2, END_SCRIPT
poison:
    .word 60, 22, END_SCRIPT
