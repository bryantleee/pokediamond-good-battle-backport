@ Diamond's field VM reads the operands byte-by-byte, including unaligned jumps.
.macro message id
    .short 0x2c
    .byte \id
.endm
.macro yes_no result
    .short 0x3e, \result
.endm
.macro if_equal var, value, target
    .short 0x11, \var, \value, 0x1c
    .byte 1
    .long \target - . - 4
.endm
.macro jump target
    .short 0x16
    .long \target - . - 4
.endm
.macro finish
    .short 0x30, 0x34, 0x61, 2  @ wait for input, close, release, end
.endm
