.include "backport/scripts/new_moves.inc"

.word CHECK_VAR, 2, CURRENT_MOVE, MOVE_LASH_OUT
branch_word later
if_move MOVE_GEOMANCY, geomancy
if_move MOVE_ROTOTILLER, gear_up
if_move MOVE_GEAR_UP, gear_up
if_move MOVE_MAGNETIC_FLUX, magnetic_flux
if_move MOVE_FLOWER_SHIELD, flower_shield
if_move MOVE_SMACK_DOWN, ground
if_move MOVE_THOUSAND_ARROWS, ground
if_move MOVE_OCTOLOCK, lock
if_move MOVE_ROUND, echo
if_move MOVE_ECHOED_VOICE, echo
.word END_SCRIPT
later:
    .word 35, 326
geomancy:
    stat_change 42
    stat_change 43
    stat_change 41
    .word END_SCRIPT
gear_up:
    stat_change 15
    stat_change 18
    .word END_SCRIPT
magnetic_flux:
    stat_change 16
    stat_change 19
    .word END_SCRIPT
flower_shield:
    stat_change 16
    .word END_SCRIPT
ground:
    native_action 33, done
    .word 52, 11, DEFENDER, 59, 0x08000000
    .word 52, SET, DEFENDER, 79, 0
    .word END_SCRIPT
lock:
    native_action 34, failed
    .word 52, FLAG_ON, DEFENDER, 53, 0x04000000
    .word 58, SET, DEFENDER, 77, 15
    .word 60, 76, END_SCRIPT
echo:
    native_action 35, done
done:
    .word END_SCRIPT
failed:
    fail
