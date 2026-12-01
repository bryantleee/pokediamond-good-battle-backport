.include "backport/scripts/new_moves.inc"

.incbin "files/battle/skill/sub_seq/narc_0292.bin", 0, 20*4
if_move MOVE_METEOR_BEAM, special
.word UPDATE_VAR, SET, 34, 16
go boost
special:
.word UPDATE_VAR, SET, 34, 18
boost:
.incbin "files/battle/skill/sub_seq/narc_0292.bin", 24*4
