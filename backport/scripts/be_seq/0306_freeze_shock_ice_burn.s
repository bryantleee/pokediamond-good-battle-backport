.include "backport/scripts/new_moves.inc"

@ Keep Diamond’s charge, Power Herb, target loss and cleanup paths at their
@ stock word positions. Replace Sky Attack’s crit boost with a no-op.
.incbin "files/battle/skill/be_seq/narc_0075.bin", 0, 26 * 4
branch_word cleanup
.word UPDATE_VAR, ADD, CRITICAL_STAGES, 0
.word 38, 15
if_move MOVE_FREEZE_SHOCK, paralyze
.word UPDATE_VAR, SET, INDIRECT, 0x80000003
go cleanup
paralyze:
    .word UPDATE_VAR, SET, INDIRECT, 0x80000005
cleanup:
    .word 60, 259, END_SCRIPT
