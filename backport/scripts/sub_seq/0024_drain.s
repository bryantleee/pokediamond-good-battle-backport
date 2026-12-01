.include "backport/scripts/new_moves.inc"

if_move MOVE_DRAINING_KISS, three_quarters
if_move MOVE_OBLIVION_WING, three_quarters
.incbin "files/battle/skill/sub_seq/narc_0024.bin"
three_quarters:
    .word 57, SET, 32, 54 @ amount actually dealt, negative for damage
    .word UPDATE_VAR, MULTIPLY, 32, 3
    .word CHECK_VAR, EQUAL, 32, 0
    branch_word modifiers
    .word 85, 32, 4 @ minimum one HP for a nonzero hit
modifiers:
    .incbin "files/battle/skill/sub_seq/narc_0024.bin", 12 * 4
