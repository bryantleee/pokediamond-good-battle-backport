.include "backport/scripts/commands.inc"

@ The five powder moves in Diamond all use the standard move-to-effect handoff.
.equ DEFENDER, 2
.equ TYPE_GRASS, 12
.word CHECK_MON, EQUAL, DEFENDER, MON_TYPE_1, TYPE_GRASS
branch_word immune
.word CHECK_MON, EQUAL, DEFENDER, MON_TYPE_2, TYPE_GRASS
branch_word immune
.word 36 @ GoToEffectScript
immune:
.word UPDATE_VAR, FLAG_ON, 10, 8 @ MOVE_STATUS_NO_EFFECT
.word END_SCRIPT
