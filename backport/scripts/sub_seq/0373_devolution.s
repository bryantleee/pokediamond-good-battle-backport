.include "backport/scripts/new_moves.inc"
@ Refresh the battler sprite and rebuild its health bar with the previous species' name and HP.
.word 13, MSG_TEMP_MON, 14, 69, MSG_TEMP_MON, 8, 14, 185, MSG_TEMP_MON, 14
.word 11, MSG_TEMP_MON, 14, 18, 1466, 14, MSG_TEMP_MON, MSG_TEMP_MON, 14, 30, 20
abilities:
native_action 140, done
.word 59
branch_word abilities
done:
.word END_SCRIPT
