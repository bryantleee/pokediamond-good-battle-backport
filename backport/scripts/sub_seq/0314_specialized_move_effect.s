.include "backport/scripts/new_moves.inc"

.word CHECK_VAR, 2, CURRENT_MOVE, MOVE_AURA_WHEEL
branch_word hisui
.word CHECK_VAR, 2, CURRENT_MOVE, MOVE_JUNGLE_HEALING
branch_word next_group
.word CHECK_VAR, 2, CURRENT_MOVE, MOVE_EERIE_SPELL
branch_word next_group
.irp item_move, INCINERATE, CORROSIVE_GAS
    if_move MOVE_\item_move, remove_item
.endr
if_move MOVE_FELL_STINGER, fell_stinger
if_move MOVE_BURN_UP, burn_up
if_move MOVE_EERIE_SPELL, eerie_spell
if_move MOVE_FLAME_BURST, flame_burst
if_move MOVE_TOPSY_TURVY, invert
if_move MOVE_VENOM_DRENCH, venom_drench
if_move MOVE_TOXIC_THREAD, toxic_thread
if_move MOVE_DECORATE, decorate
if_move MOVE_COACHING, coaching
if_move MOVE_AROMATIC_MIST, aromatic_mist
if_move MOVE_SPARKLING_ARIA, sparkling_aria
if_move MOVE_JAW_LOCK, jaw_lock
if_move MOVE_SCALE_SHOT, scale_shot
if_move MOVE_STEEL_ROLLER, steel_roller
if_move MOVE_STRENGTH_SAP, strength_sap
@ Heal Pulse, Floral Healing, Shore Up and ally-targeted Pollen Puff.
native_action 2, failed
.word 17, 14, 60, 111, END_SCRIPT

strength_sap:
    if_mon EQUAL, DEFENDER, STAGE_ATK, 0, failed
    native_action 2, failed
    stat_change 22
    native_action 77, heal_sap
    .word UPDATE_VAR, MULTIPLY, 32, -1, UPDATE_VAR, FLAG_ON, 6, 64, 60, 2, END_SCRIPT
heal_sap:
    .word 60, 111, END_SCRIPT
remove_item:
    native_action 1, cannot_destroy
    .word 60, 76, 202, DEFENDER, END_SCRIPT @ RemoveItem
cannot_destroy:
    if_move MOVE_CORROSIVE_GAS, failed
    .word END_SCRIPT
fell_stinger:
    if_mon NOT_EQUAL, DEFENDER, 47, 0, done
    stat_change 39
    stat_change 15
    .word END_SCRIPT
burn_up:
    if_mon NOT_EQUAL, ATTACKER, MON_TYPE_1, 10, second_type
    .word 52, SET, ATTACKER, MON_TYPE_1, 9
second_type:
    if_mon NOT_EQUAL, ATTACKER, MON_TYPE_2, 10, done
    .word 52, SET, ATTACKER, MON_TYPE_2, 9, END_SCRIPT
eerie_spell:
    native_action 5, done
    .word END_SCRIPT
flame_burst:
    native_action 3, done
    .word UPDATE_VAR, FLAG_ON, 6, 64, 60, 2, END_SCRIPT
invert:
    native_action 4, failed
    .word 60, 76, END_SCRIPT
venom_drench:
    if_mon FLAG_NOT, DEFENDER, 52, 0x88, failed
    stat_change 22
    stat_change 25
    stat_change 24
    .word END_SCRIPT
toxic_thread:
    stat_change 24
    .word 60, 22, END_SCRIPT
decorate:
    stat_change 39
    stat_change 42
    .word END_SCRIPT
coaching:
    stat_change 15
    stat_change 16
    .word END_SCRIPT
aromatic_mist:
    stat_change 19
    .word END_SCRIPT
sparkling_aria:
    .word 52, 11, DEFENDER, 52, 0x10, END_SCRIPT
jaw_lock:
    if_mon EQUAL, ATTACKER, MON_TYPE_1, 7, done
    if_mon EQUAL, ATTACKER, MON_TYPE_2, 7, done
    if_mon EQUAL, DEFENDER, MON_TYPE_1, 7, done
    if_mon EQUAL, DEFENDER, MON_TYPE_2, 7, done
    if_mon FLAG_SET, ATTACKER, 53, 0x04000000, done
    if_mon FLAG_SET, DEFENDER, 53, 0x04000000, done
    .word 52, FLAG_ON, ATTACKER, 53, 0x04000000
    .word 58, SET, ATTACKER, 77, 16
    .word 52, FLAG_ON, DEFENDER, 53, 0x04000000
    .word 58, SET, DEFENDER, 77, 15, END_SCRIPT
scale_shot:
    @ The multi-hit controller reruns the effect script for each successful hit.
    native_action 10, done
    stat_change 23
    stat_change 17
    .word END_SCRIPT
steel_roller:
    native_action 76, done
    .word 18, 1274, 0, 14, 30, 30, END_SCRIPT
failed:
    fail
done:
    .word END_SCRIPT

next_group:
    .word 60, 316, END_SCRIPT

hisui:
    .word 35, 360
