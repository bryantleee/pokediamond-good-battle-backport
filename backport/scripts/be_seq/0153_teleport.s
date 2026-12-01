.include "backport/scripts/new_moves.inc"

native_action 65, flee
.word 116, ATTACKER, 1 @ Check for an eligible reserve and mark the user as switching.
branch_word failed
.word 60, 76
.incbin "files/battle/skill/sub_seq/narc_0175.bin", 114 * 4
failed:
    fail
flee:
    .incbin "files/battle/skill/be_seq/narc_0153.bin"
