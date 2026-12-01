.include "backport/scripts/new_moves.inc"

@ Boots skip all hazards including Sticky Web. Its native action checks groundedness.
.word CHECK_HELD_EFFECT, EQUAL, 6, 559
branch_word done
native_action 101, web
.word 57, SET, 20, 19, UPDATE_VAR, FLAG_ON, 6, 64, 60, 2
.word 18, 1293, 0, 14, 30, 20
web:
native_action 36, other_hazards
.word 60, 12
other_hazards:
.word CHECK_VAR, 4, FIELD_CONDITION, 0x7000
branch_word retail
.word CHECK_MON, 4, 6, 59, 0x400
branch_word retail
.word CHECK_HELD_EFFECT, EQUAL, 6, 558
branch_word rocks
retail:
.incbin "files/battle/skill/sub_seq/narc_0099.bin", 0, 86 * 4
rocks:
.incbin "files/battle/skill/sub_seq/narc_0099.bin", 86 * 4, 20 * 4
done:
.word END_SCRIPT
