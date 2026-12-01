.include "backport/scripts/new_moves.inc"

native_action 144, start_rain
.word 18, 1477, 0, 14, 30, 20, END_SCRIPT
start_rain:
weather_duration files/battle/skill/sub_seq/narc_0183.bin, 16, 1, 112
