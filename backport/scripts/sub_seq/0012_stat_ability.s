.include "backport/scripts/new_moves.inc"

native_action 129, normal
.word CHECK_VAR, NOT_EQUAL, SIDE_EFFECT_TYPE, 1
branch_word reflect
.word 17, 14, 23, 1, 14
reflect:
native_action 122, normal
.word 60, 12
native_action 123, restored
restored:
.word END_SCRIPT
normal:
@ Relocate the successful announcement into the tail. Keeping the exact five
@ words at 37–41 preserves every offset into the retail failure branches.
.incbin "files/battle/skill/sub_seq/narc_0012.bin", 0, 37 * 4
.word 59
branch_word success
.word END_SCRIPT, END_SCRIPT, END_SCRIPT
.incbin "files/battle/skill/sub_seq/narc_0012.bin", 42 * 4
success:
.incbin "files/battle/skill/sub_seq/narc_0012.bin", 37 * 4, 4 * 4
native_action 97, done
.word 60, 12
native_action 98, done
done:
.word END_SCRIPT
