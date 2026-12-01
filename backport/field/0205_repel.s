.include "backport/field/common.inc"
.data
.equ last_repel, 0x411d
.equ result, 0x800c
.short 0x49, 1500, 0x60
if_equal last_repel, 0, expired
.short 0x7e, last_repel, 1, result @ HasItem
if_equal result, 0, expired
.short 0xd1
.byte 0
.short last_repel
message 129
yes_no result
if_equal result, 1, done
.short 0x2d1, last_repel, result
if_equal result, 0, expired
message 130
finish
expired:
message 79
finish
done:
.short 0x34, 0x61, 2
