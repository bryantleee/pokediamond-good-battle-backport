.include "backport/scripts/new_moves.inc"
.word CHECK_VAR, FLAG_SET, 6, 34816
branch_word finished
.word CHECK_VAR, FLAG_SET, STATUS_FLAGS, 32
branch_word finished
native_action 220, stock
.word 59
branch_word activate
stock:
.incbin "files/battle/skill/sub_seq/narc_0264.bin", 10 * 4, 236 * 4
activate:
.incbin "files/battle/skill/sub_seq/narc_0264.bin", 246 * 4, 4 * 4
native_action 120, resume
resume:
.incbin "files/battle/skill/sub_seq/narc_0264.bin", 253 * 4, 10 * 4
finished:
.word END_SCRIPT
