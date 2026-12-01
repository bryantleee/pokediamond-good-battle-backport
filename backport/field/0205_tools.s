.include "backport/field/common.inc"
.data
.equ choice, 0x800c
.equ hundreds, 0x8000
.equ tens, 0x8001
.equ units, 0x8002
.equ species, 0x8003
.equ level, 0x8004

.macro list result
    .short 0x45
    .byte 1, 1, 0, 1
    .short \result
.endm
.macro option msg, value
    .short 0x46, \msg, 0xff, \value
.endm
.macro digits result
    list \result
    .irp num,0,1,2,3,4,5,6,7,8,9
    option (150+\num), \num
    .endr
    .short 0x47
    if_equal \result, 0xfffe, close
.endm

.short 0x60
menu:
message 131
list choice
option 132, 0
option 133, 1
option 339, 14
option 134, 2
option 135, 3
option 160, 4
option 168, 5
option 177, 6
option 190, 7
option 226, 9
option 238, 10
option 246, 11
option 255, 12
option 260, 13
option 136, 8
.short 0x47
if_equal choice, 14, creator
if_equal choice, 0, dexnav
if_equal choice, 1, pc
if_equal choice, 2, shop
if_equal choice, 3, settings
if_equal choice, 4, raid
if_equal choice, 5, facility
if_equal choice, 6, fusion
if_equal choice, 7, field_options
if_equal choice, 9, totem
if_equal choice, 10, move_item
if_equal choice, 11, box_select
if_equal choice, 12, regional_forms
if_equal choice, 13, travel_partner
close:
.short 0x34, 0x61, 2
creator:
.short 0x34, 0x2e3, 0x61, 2
pc:
.short 0x34, 0xbc, 6, 1, 0, 0, 0xbd
.short 0xab
.byte 2
.short 0xa1, 0xbc, 6, 1, 1, 0, 0xbd, 0x61, 2
shop:
.short 0x34, 0x2d2, 0x61, 2
settings:
message 137
yes_no choice
if_equal choice, 1, trainer_off
.short 0x28, 0x411e, 1
jump ask_wild
trainer_off:
.short 0x28, 0x411e, 0
ask_wild:
message 138
yes_no choice
if_equal choice, 1, wild_off
.short 0x28, 0x411f, 1
jump saved
wild_off:
.short 0x28, 0x411f, 0
saved:
message 139
finish
dexnav:
message 140
digits hundreds
message 141
digits tens
message 142
digits units
.short 0x2d3, hundreds, tens, units, species, level
if_equal species, 0xffff, invalid
if_equal species, 0, cleared
.short 0xda
.byte 0
.short species, 0
.byte 0
.short 0xd5
.byte 1
.short level
message 143
finish
invalid:
message 144
finish
cleared:
message 145
finish

raid:
message 161
list choice
.irp stars,1,2,3,4,5
option (161+\stars), \stars
.endr
option 283, 10
.short 0x47
if_equal choice, 0xfffe, close
if_equal choice, 10, den_menu
jump start_raid
den_menu:
.short 0x1fb, 199, 284
list choice
option 283, 10
option 285, 20
.short 0x47
if_equal choice, 0xfffe, close
if_equal choice, 20, wishing_rank
list choice
.irp rank,1,2,3,4,5
option (161+\rank), (10+\rank)
.endr
option 286, 16
jump select_rank
wishing_rank:
list choice
.irp rank,1,2,3,4,5
option (161+\rank), (20+\rank)
.endr
option 286, 26
select_rank:
.short 0x47
if_equal choice, 0xfffe, close
start_raid:
.short 0x2d4, choice, species, level
if_equal species, 0xffff, missing_piece
if_equal species, 0, no_party
.short 0x34, 0x124, species, level, 0xec, choice
if_equal choice, 1, raid_won
.short 0xeb, 0x61, 2
raid_won:
.short 0x2d9, 0, 0, choice, units
if_equal choice, 0, close
if_equal units, 0, raid_full_bag
.short 0xd5
.byte 0
.short units
message 210
jump raid_offer
raid_full_bag:
message 211
raid_offer:
.short 0x2d9, 4, 0, tens, units
if_equal tens, 0, raid_offer_capture
.short 0xd1
.byte 0
.short tens, 0xd5
.byte 1
.short units, 0x1fb, 199, 287, 0x30
jump raid_offer
raid_offer_capture:
if_equal choice, 2, close
message 212
yes_no choice
if_equal choice, 1, raid_release
.short 0x28, units, 0
raid_next_ball:
.short 0x2d9, 1, units, units, level
if_equal units, 0, raid_no_ball
.short 0xD1
.byte 0
.short units
message 213
list choice
option 214, 0
option 215, 1
option 216, 2
.short 0x47
if_equal choice, 1, raid_next_ball
if_equal choice, 0, raid_capture
raid_release:
.short 0x2d9, 3, 0, choice, level
message 217
finish
raid_no_ball:
message 218
finish
raid_capture:
.short 0x2d9, 2, units, choice, level
if_equal choice, 1, raid_party
if_equal choice, 2, raid_pc
message 219
finish
raid_party:
message 220
finish
raid_pc:
message 221
finish
missing_piece:
.short 0x1fb, 199, 288
finish
no_party:
message 167
finish

facility:
message 169
list choice
.irp format,1,2,3,4
option (169+\format), \format
.endr
option 146, 5
option 147, 6
option 148, 7
.short 0x47
if_equal choice, 0xfffe, close
if_equal choice, 7, mine
.short 0x34, 0x2d5, choice, units
if_equal units, 0, ineligible
facility_result:
.short 0x2d6, level, units
if_equal units, 0, streak_end
.short 0xd5
.byte 0
.short level, 0xd5
.byte 1
.short units
message 174
finish
mine:
.short 0x1fb, 199, 304
list choice
.irp group,0,1,2,3
option (300+\group), (17+\group)
.endr
.short 0x47
if_equal choice, 0xfffe, close
.short 0x2d5, choice, units
if_equal units, 0, mine_six
if_equal units, 1, mine_round
.short 0xd5
.byte 0
.short hundreds, 0x1fb, 199, 306
finish
mine_six:
.short 0x1fb, 199, 305
finish
mine_round:
.short 0x1fb, 199, hundreds, 0x30
.short 0xd5
.byte 0
.short species, 0xd5
.byte 1
.short level, 0x1fb, 199, tens, 0x30
.short 0x1fb, 199, 0x8005
yes_no choice
if_equal choice, 1, close
.short 0x34, 0x2d5, 27, units
jump facility_result
ineligible:
message 175
finish
streak_end:
message 176
finish

fusion:
message 178
list choice
.irp pair,0,1,2,3,4,5
option (179+\pair), \pair
.endr
.short 0x47
if_equal choice, 0xfffe, close
.short 0x2d7, choice, units
if_equal units, 1, fused
if_equal units, 2, separated
if_equal units, 4, full
if_equal units, 5, away
if_equal units, 6, other_pair
message 185
finish
fused:
message 186
finish
separated:
message 187
finish
full:
message 188
finish
away:
message 189
finish
other_pair:
message 209
finish

field_options:
message 191
list choice
option 192, 0
option 193, 1
option 205, 2
option 222, 3
option 251, 4
option 270, 5
option 274, 6
option 328, 7
.short 0x47
if_equal choice, 0, wardrobe
if_equal choice, 1, menu_keys
if_equal choice, 2, dex_page
if_equal choice, 3, wild_pairs
if_equal choice, 4, blackout_spawn
if_equal choice, 5, animation_bars
if_equal choice, 6, trainer_sprite
if_equal choice, 7, follower
jump close
follower:
.short 0x2d8, 9, units
if_equal units, 0, follower_off
.short 0x1fb, 199, 329
jump follower_choice
follower_off:
.short 0x1fb, 199, 330
follower_choice:
list choice
option 331, 1
option 332, 0
.short 0x47
if_equal choice, 0xfffe, close
.short 0x2d8, 8, choice
jump close
wardrobe:
message 194
list choice
.irp look,0,1,2,3,4,5
option (195+\look), \look
.endr
.short 0x47
if_equal choice, 0xfffe, close
.short 0x2d8, 0, choice
message 201
finish
menu_keys:
message 202
yes_no choice
if_equal choice, 1, classic_keys
.short 0x2d8, 1, 1
message 203
finish
classic_keys:
.short 0x2d8, 1, 0
message 204
finish

dex_page:
message 206
yes_no choice
if_equal choice, 1, dex_flavor
.short 0x2d8, 2, 1
message 207
finish
dex_flavor:
.short 0x2d8, 2, 0
message 208
finish


totem:
message 227
list choice
.irp boss,0,1,2,3,4
option (228+\boss), \boss
.endr
.short 0x47
if_equal choice, 0xfffe, close
.short 0x34, 0x2da, choice, units
if_equal units, 0, totem_need_two
.short 0xec, choice
if_equal choice, 1, totem_win
.short 0xeb, 0x61, 2
totem_win:
message 233
finish
totem_need_two:
message 234
finish


wild_pairs:
message 223
yes_no choice
if_equal choice, 1, single_wild
.short 0x2d8, 3, 1
message 224
finish
single_wild:
.short 0x2d8, 3, 0
message 225
finish

.macro party_select output
.short 0x30, 0x34, 0xbc, 6, 1, 0, 0, 0xbd
.short 0x191, 0x193, \output
.short 0xa1, 0xbc, 6, 1, 1, 0, 0xbd
if_equal \output, 0xff, done_items
.endm

move_item:
message 239
party_select species
message 240
party_select level
.short 0x2db, species, level, choice
if_equal choice, 1, no_item
if_equal choice, 2, mail_item
if_equal choice, 3, item_moved
if_equal choice, 4, item_swap
message 241
finish
no_item:
message 242
finish
mail_item:
message 243
finish
item_moved:
message 244
finish
item_swap:
message 245
finish
done_items:
.short 0x61, 2

box_select:
message 247
.short 0x30, 0x34, 0xbc, 6, 1, 0, 0, 0xbd
.short 0x2dc, 0, hundreds, tens, species, level
.short 0xab
.byte 2
.short 0xa1, 0xbc, 6, 1, 1, 0, 0xbd
.short 0x2dc, 1, hundreds, tens, species, level
if_equal hundreds, 0xffff, done_items
if_equal species, 0, box_egg
.short 0xda
.byte 0
.short species, 0
.byte 0
.short 0xd5
.byte 1
.short level
message 248
yes_no choice
if_equal choice, 1, close
.short 0x2dc, 2, hundreds, tens, species, level
if_equal species, 0, box_denied
.short 0xd5
.byte 1
.short level
message 143
finish
box_egg:
message 249
finish
box_denied:
message 250
finish

blackout_spawn:
message 252
yes_no choice
if_equal choice, 1, blackout_default
.short 0x2d8, 4, 1
message 253
finish
blackout_default:
.short 0x2d8, 4, 0
message 254
finish

travel_partner:
.short 0x1fb, 199, 261
list choice
.irp partner,1,2,3,4,5
option (261+\partner), \partner
.endr
option 267, 0
.short 0x47
if_equal choice, 0xfffe, close
.short 0x2d8, 5, choice
if_equal choice, 0, travel_alone
.short 0x1fb, 199, 268
finish
travel_alone:
.short 0x1fb, 199, 269
finish

animation_bars:
.short 0x1fb, 199, 271
yes_no choice
if_equal choice, 1, keep_bars
.short 0x2d8, 6, 1
.short 0x1fb, 199, 272
finish
keep_bars:
.short 0x2d8, 6, 0
.short 0x1fb, 199, 273
finish

trainer_sprite:
.short 0x1fb, 199, 275
list choice
option 276, 0
option 277, 1
option 278, 2
option 279, 3
.irp partner,1,2,3,4,5
option (261+\partner), (3+\partner)
.endr
option 280, 9
option 281, 10
.short 0x47
if_equal choice, 0xfffe, close
.short 0x2d8, 7, choice
.short 0x1fb, 199, 282
finish

regional_forms:
.short 0x2dd, 0, 0, 0, units
if_equal units, 0, close
message 0
party_select species
.short 0x2dd, 1, species, 0, units
if_equal units, 0, no_regional_form
message 1
list choice
.short 0x2dd, 3, species, 0, units
.short 0x47
if_equal choice, 0xfffe, close
.short 0x2dd, 2, species, choice, units
if_equal units, 0, no_regional_form
message 2
finish
no_regional_form:
message 3
finish
