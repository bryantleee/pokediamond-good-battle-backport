.include "backport/scripts/new_moves.inc"
.include "backport/scripts/terrain.inc"

.word 55, EQUAL, ATTACKER, 213
branch_word cannot_sleep
.incbin "files/battle/skill/sub_seq/narc_0055.bin"
cannot_sleep:
fail
