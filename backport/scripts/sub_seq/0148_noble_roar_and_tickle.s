.include "backport/scripts/new_moves.inc"

if_move MOVE_NOBLE_ROAR, lower_stats
if_move MOVE_TEARFUL_LOOK, lower_stats
.incbin "files/battle/skill/sub_seq/narc_0148.bin"

lower_stats:
    @ Use Tickle's existing blocked, already-at-minimum and message paths.
    .incbin "files/battle/skill/sub_seq/narc_0148.bin", 0, 9 * 4
    .word STAGE_SPA
    .incbin "files/battle/skill/sub_seq/narc_0148.bin", 10 * 4, 24 * 4
    .word 25
    .incbin "files/battle/skill/sub_seq/narc_0148.bin", 35 * 4
