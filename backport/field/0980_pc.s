.include "backport/field/common.inc"
.data
.equ answer, 0x800c
.equ trainer, 0x411e
.equ wild, 0x411f
.short 0x49, 1500, 0x60, 0xcd
.byte 0
message 3
.short 0x30
message 4
yes_no answer
if_equal answer, 1, done
message 5
yes_no answer
if_equal answer, 1, trainer_off
.short 0x28, trainer, 1
jump ask_wild
trainer_off:
.short 0x28, trainer, 0
ask_wild:
message 6
yes_no answer
if_equal answer, 1, wild_off
.short 0x28, wild, 1
jump saved
wild_off:
.short 0x28, wild, 0
saved:
message 7
.short 0x30
done:
.short 0x34, 0x61, 2
