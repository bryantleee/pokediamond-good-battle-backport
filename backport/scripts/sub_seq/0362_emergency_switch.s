.include "backport/scripts/new_moves.inc"
@ Mark the switcher for Diamond's trainer AI or player choice, then run the
@ same party selection and hazard sequence as a pivot move.
.word 116, 6, 1
branch_word done
.word 72, 6, 14, 4, 6, 14, 13, 6, 14
.word UPDATE_VAR, FLAG_ON, 60, 16
.word UPDATE_VAR, 11, 6, 128
.word 35, 10
done:
.word END_SCRIPT
