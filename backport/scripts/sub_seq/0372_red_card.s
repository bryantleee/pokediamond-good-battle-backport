.include "backport/scripts/new_moves.inc"
.word 18, 1451, 0, 14, 30, 20, 202, MSG_TEMP_MON
native_action 126, done
@ Diamond's Whirlwind redraw, bench dispatch, hazards and wild escape sequence.
.incbin "files/battle/skill/sub_seq/narc_0091.bin", 25 * 4, (36 - 25) * 4
.word CHECK_VAR, FLAG_NOT, 0, 1
branch_word wild
.incbin "files/battle/skill/sub_seq/narc_0091.bin", 41 * 4, (66 - 41) * 4
native_action 127, done
.word END_SCRIPT
wild:
.word 34, 14, UPDATE_VAR, FLAG_ON, 33, 5
native_action 127, done
done:
.word END_SCRIPT
