.include "backport/scripts/new_moves.inc"

@ Use Diamond’s direct callback for hit checks, substitute and animation.
.word UPDATE_VAR, SET, DIRECT, 0x9000003b, END_SCRIPT
