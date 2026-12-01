.include "backport/scripts/new_moves.inc"

if_move MOVE_HURRICANE, hurricane
.incbin "files/battle/skill/be_seq/narc_0152.bin"
hurricane:
    .word UPDATE_VAR, SET, INDIRECT, 0x80000007
    .incbin "files/battle/skill/be_seq/narc_0152.bin", 4 * 4
