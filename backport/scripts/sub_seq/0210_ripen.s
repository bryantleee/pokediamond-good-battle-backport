.include "backport/scripts/new_moves.inc"
.incbin "files/battle/skill/sub_seq/narc_0210.bin", 0, 27 * 4
native_action 120, resume
resume:
.incbin "files/battle/skill/sub_seq/narc_0210.bin", 27 * 4
