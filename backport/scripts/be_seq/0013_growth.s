.include "backport/scripts/commands.inc"

@ The self-targeted, two-stat callback initializes SIDE_EFFECT_MON and checks
@ move failure before running the stat changes in subscript 152.
.word UPDATE_VAR, SET, 2, 0x4000003b, END_SCRIPT
