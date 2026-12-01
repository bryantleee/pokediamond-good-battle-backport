.include "backport/scripts/new_moves.inc"

native_action 38, announce
.word 60, 325
announce:
    .incbin "files/battle/skill/sub_seq/narc_0007.bin"
