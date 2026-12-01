.include "backport/scripts/new_moves.inc"
@ Keep the native Rock Head, Magic Guard and stored damage checks.
.word 55, 0, 1, 69
branch_word done
.word 55, 0, 1, 98
branch_word done
.incbin "files/battle/skill/sub_seq/narc_0246.bin", 10*4, 16*4
native_action 135, damage
damage:
.incbin "files/battle/skill/sub_seq/narc_0246.bin", 26*4, 13*4
done:
.word END_SCRIPT
