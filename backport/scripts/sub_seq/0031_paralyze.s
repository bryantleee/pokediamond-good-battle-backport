.include "backport/scripts/new_moves.inc"
.include "backport/scripts/terrain.inc"

major_status_guard

terrain_status_guard MISTY_TERRAIN

.word CHECK_MON, EQUAL, SIDE_EFFECT_MON, MON_TYPE_1, TYPE_ELECTRIC
branch_word immune
.word CHECK_MON, EQUAL, SIDE_EFFECT_MON, MON_TYPE_2, TYPE_ELECTRIC
branch_word immune
.incbin "files/battle/skill/sub_seq/narc_0031.bin"

immune:
@ Secondary effects and abilities fail silently. Direct moves announce immunity.
.word CHECK_VAR, NOT_EQUAL, SIDE_EFFECT_TYPE, 1
branch_word done
.word 17, 14, 30, 20 @ PrintAttackMessage, Wait, WaitButtonABTime
.word 18, 27, 2, SIDE_EFFECT_MON @ "It doesn't affect {nickname}..."
.word 14, 30, 20
.word UPDATE_VAR, FLAG_ON, 10, 0x80000000 @ suppress additional failure text
done:
.word END_SCRIPT
