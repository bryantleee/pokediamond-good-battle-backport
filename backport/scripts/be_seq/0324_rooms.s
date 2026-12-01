.include "backport/scripts/new_moves.inc"

.word 60, 76
native_action 15, done
.word 18, 1277, 0, 14, 30, 30
done:
    .word END_SCRIPT
