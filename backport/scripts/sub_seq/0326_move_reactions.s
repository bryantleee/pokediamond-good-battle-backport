.include "backport/scripts/new_moves.inc"

if_move MOVE_PARTING_SHOT, parting
if_move MOVE_RELIC_SONG, song
.word END_SCRIPT
parting:
    native_action 46, failed
    stat_change 22
    stat_change 25
    native_action 66, failed
    native_action 125, pivot
    .word END_SCRIPT
pivot:
    .word 116, ATTACKER, 1
    branch_word done
    .incbin "files/battle/skill/sub_seq/narc_0175.bin", 114 * 4
failed:
    fail
song:
    native_action 45, done
done:
    .word END_SCRIPT
