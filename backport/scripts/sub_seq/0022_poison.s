.include "backport/scripts/new_moves.inc"
.include "backport/scripts/terrain.inc"

major_status_guard

native_action 110, check_terrain
.word UPDATE_VAR, FLAG_ON, 10, 0x80000000, END_SCRIPT
check_terrain:
terrain_status_guard MISTY_TERRAIN
.incbin "files/battle/skill/sub_seq/narc_0022.bin"
