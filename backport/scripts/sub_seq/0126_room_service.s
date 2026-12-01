.include "backport/scripts/new_moves.inc"

.incbin "files/battle/skill/sub_seq/narc_0126.bin", 0, 14*4
.word CHECK_VAR, NOT_EQUAL, CURRENT_MOVE, 433
branch_word done
.word CHECK_VAR, FLAG_NOT, FIELD_CONDITION, 0x70000
branch_word done
.irp action, 80,81,82,83
    native_action \action, next\action
    .word 60, 337
next\action:
.endr
done:
.word END_SCRIPT
