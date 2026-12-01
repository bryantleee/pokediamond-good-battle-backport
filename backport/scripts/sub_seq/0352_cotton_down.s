.include "backport/scripts/new_moves.inc"
.irp target,116,117,118,119
    native_action \target, 1f
    .word 60, 12
1:
.endr
native_action 115, done
done:
.word END_SCRIPT
