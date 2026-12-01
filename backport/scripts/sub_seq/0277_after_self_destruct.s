.include "backport/scripts/new_moves.inc"
native_action 141, faint
.word 60, 373, END_SCRIPT
faint:
.incbin "files/battle/skill/sub_seq/narc_0277.bin"
