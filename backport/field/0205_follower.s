.include "backport/field/common.inc"
.data
.equ species, 0x8000
.equ greeting, 0x8001

.short 0x60, 0x68                 @ lock movement and face the player
.short 0x2e2, species, greeting
if_equal species, 0, done
.short 0x4c, species, 0           @ play the lead Pokémon's cry
.short 0x1fb, 199, greeting
finish
done:
.short 0x61, 2
