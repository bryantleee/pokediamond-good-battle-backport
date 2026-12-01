.include "backport/scripts/new_moves.inc"

native_action 144, start_rain
.word 18, 1477, 0, 14, 30, 20
fail
start_rain:
.incbin "files/battle/skill/be_seq/narc_0136.bin"
