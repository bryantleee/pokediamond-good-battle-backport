.include "backport/scripts/commands.inc"

@ Keep Magic Guard, Heatproof, the HP clamp, animation and text.
.incbin "files/battle/skill/sub_seq/narc_0026.bin", 0, 12*4
.word 16 @ DivideVarByValue HP_CALC divisor
.incbin "files/battle/skill/sub_seq/narc_0026.bin", 13*4
