.include "backport/scripts/new_moves.inc"

.word 49, 3, 253 @ fixed three hits
.word UPDATE_VAR, SET, 31, 1 @ display hit count
.word UPDATE_VAR, ADD, CRITICAL_STAGES, 3
hit
