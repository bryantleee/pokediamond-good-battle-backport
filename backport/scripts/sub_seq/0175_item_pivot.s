.include "backport/scripts/new_moves.inc"
@ After hit abilities and items, keep the original destination for every stock
@ branch by appending a trampoline to the five-word move-user HP check.
.incbin "files/battle/skill/sub_seq/narc_0175.bin", 0, 108 * 4
go itemcheck
.word END_SCRIPT, END_SCRIPT, END_SCRIPT, END_SCRIPT
retailpivot:
.incbin "files/battle/skill/sub_seq/narc_0175.bin", 114 * 4
itemcheck:
native_action 125, hpcheck
.word END_SCRIPT
hpcheck:
if_mon EQUAL, ATTACKER, 47, 0, done
go retailpivot
done:
.word END_SCRIPT
