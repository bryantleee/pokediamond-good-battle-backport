.include "backport/scripts/new_moves.inc"

native_action 78, failed
.word 60, 76
native_action 17, ally
.word 60, 2
ally:
    native_action 18, done
    .word 60, 2
done:
    .word END_SCRIPT

failed:
    fail
