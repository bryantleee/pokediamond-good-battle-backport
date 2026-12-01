.include "backport/scripts/commands.inc"

.word 55, EQUAL, 2, 156
branch_word bounced
.incbin "files/battle/skill/sub_seq/narc_0139.bin"
bounced:
.word 17, 14, 30, 10, 18, 1280, 0
.incbin "files/battle/skill/sub_seq/narc_0139.bin", 9 * 4
