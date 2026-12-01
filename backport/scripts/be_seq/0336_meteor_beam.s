.include "backport/scripts/new_moves.inc"

@ Skull Bash shares the charge, Power Herb and cleanup timing.
.incbin "files/battle/skill/be_seq/narc_0145.bin", 0, 18 * 4
.word 0x40000012 @ boost Sp. Atk during the charge turn
.incbin "files/battle/skill/be_seq/narc_0145.bin", 19 * 4
