.include "backport/scripts/commands.inc"

.word 52, FLAG_ON, SIDE_EFFECT_MON, 59, 256 @ set the Minimize volatile effect
.word UPDATE_VAR, SET, 34, 45 @ raise evasion by two stages
.word 35, 12 @ GoToSubscript UPDATE_STAT_STAGE
