.include "backport/scripts/commands.inc"

@ Print the attacker's disabled move using the same DS message as Disable.
.word 18, 1260, 0, 14, 30, 20
.word 18, 366, 10, 1, MSG_TEMP_MON, 14, 30, 20, END_SCRIPT
