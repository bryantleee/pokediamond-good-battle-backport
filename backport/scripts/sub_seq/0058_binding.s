.include "backport/scripts/new_moves.inc"
@ Retain Diamond's substitute/previous bind checks, messages, ownership and move name.
.word 210, SIDE_EFFECT_MON
branch_word done
if_mon FLAG_SET, DEFENDER, 53, 0xE000, done
.incbin "files/battle/skill/sub_seq/narc_0058.bin", 9*4, 4*4
.word 56, 1, 4
.incbin "files/battle/skill/sub_seq/narc_0058.bin", 16*4, 8*4
.word 7
.incbin "files/battle/skill/sub_seq/narc_0058.bin", 25*4, 19*4
native_action 84, done
done:
.word END_SCRIPT
