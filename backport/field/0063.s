.include "backport/field/common.inc"
.data
@ The original script already handles handing over a single fossil, the
@ waiting period, and collecting the revived Pokémon. Replace the fixed
@ seven-type selector without relocating any of the stock map scripts.
.incbin "files/fielddata/script/scr_seq_release/narc_0063.bin",0,0xa9
jump fossilMenu
.incbin "files/fielddata/script/scr_seq_release/narc_0063.bin",0xaf,0x2af-0xaf
fossilChosen:
.incbin "files/fielddata/script/scr_seq_release/narc_0063.bin",0x2af,0x3db-0x2af
declined:
.incbin "files/fielddata/script/scr_seq_release/narc_0063.bin",0x3db

.macro fossil item, choice
    .short 0x7e, \item, 1, 0x800c  @ HasItem
    if_equal 0x800c, 0, skip\@
    .short 0x46, (24+\choice), 0xff, \choice
skip\@:
.endm

.macro selectFossil item, choice
    if_equal 0x8002, \choice, choose\@
    jump next\@
choose\@:
    .short 0x28, 0x8002, \item
    jump fossilChosen
next\@:
.endm

.macro allFossils operation
    \operation 103, 0  @ Old Amber
    \operation 101, 1  @ Helix
    \operation 102, 2  @ Dome
    \operation  99, 3  @ Root
    \operation 100, 4  @ Claw
    \operation 104, 5  @ Armor
    \operation 105, 6  @ Skull
    \operation 683, 7  @ Cover
    \operation 684, 8  @ Plume
    \operation 685, 9  @ Jaw
    \operation 686, 10 @ Sail
.endm

fossilMenu:
    message 3
    .short 0x45
    .byte 1, 1, 0, 1
    .short 0x8002
    allFossils fossil
    .short 0x46, 35, 0xff, 11
    .short 0x47
    allFossils selectFossil
    jump declined
