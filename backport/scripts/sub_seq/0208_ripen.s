.include "backport/scripts/new_moves.inc"
.incbin "files/battle/skill/sub_seq/narc_0208.bin", 0, 12 * 4
native_action 120, resume
resume:
.incbin "files/battle/skill/sub_seq/narc_0208.bin", 12 * 4
