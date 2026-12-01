.include "backport/scripts/new_moves.inc"
.include "backport/scripts/terrain.inc"

major_status_guard

terrain_status_guard ELECTRIC_TERRAIN | MISTY_TERRAIN
.incbin "files/battle/skill/sub_seq/narc_0018.bin"
