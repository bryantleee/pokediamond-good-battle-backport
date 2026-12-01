.include "backport/scripts/new_moves.inc"
.include "backport/scripts/terrain.inc"

major_status_guard

terrain_status_guard MISTY_TERRAIN
@ Use Water Veil's existing message paths for Water Bubble, including Mold Breaker.
.word CHECK_VAR, EQUAL, SIDE_EFFECT_TYPE, 5
branch_word indirect
.word 161, EQUAL, SIDE_EFFECT_MON, 199
branch_word prevented
.word 59
branch_word retail
indirect:
.word 55, EQUAL, SIDE_EFFECT_MON, 199
branch_word prevented_indirectly
retail:
.incbin "files/battle/skill/sub_seq/narc_0025.bin", 0, 212 * 4
prevented_indirectly:
.incbin "files/battle/skill/sub_seq/narc_0025.bin", 212 * 4, 53 * 4
prevented:
.incbin "files/battle/skill/sub_seq/narc_0025.bin", 265 * 4
