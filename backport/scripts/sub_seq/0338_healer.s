.include "backport/scripts/commands.inc"
@ Restore the partner’s battle status and update its HP bar.
.incbin "files/battle/skill/sub_seq/narc_0190.bin", 0, 10 * 4
.word 18, 1305, 0, 14, 66, MSG_TEMP_MON, 0, 30, 20, END_SCRIPT
