.include "backport/scripts/commands.inc"
.include "move_ids.inc"

.equ ATTACKER, 1
.equ DEFENDER, 2
.equ DIRECT, 2
.equ INDIRECT, 3
.equ CURRENT_MOVE, 24
.equ POWER, 30
.equ DAMAGE, 14
.equ CRITICAL_STAGES, 1
.equ CALC_TEMP, 9
.equ STATUS_FLAGS, 10
.equ FAILED, 64
.equ FLAG_SET, 4
.equ FLAG_NOT, 5
.equ GET, 17
.equ MULTIPLY, 12
.equ ADD, 8
.equ SUBTRACT, 9
.equ STAGE_ATK, 19
.equ STAGE_DEF, 20
.equ STAGE_SPE, 21
.equ STAGE_SPA, 22
.equ STAGE_SPD, 23
.equ STAGE_ACC, 24
.equ STAGE_EVA, 25

.macro if_move move, label
    .word CHECK_VAR, EQUAL, CURRENT_MOVE, \move
    branch_word \label
.endm

.macro if_mon op, battler, field, value, label
    .word CHECK_MON, \op, \battler, \field, \value
    branch_word \label
.endm

.macro hit
    .word 38, 15, END_SCRIPT @ critical-hit roll followed by damage
.endm

.macro on_hit flags
    .word UPDATE_VAR, SET, INDIRECT, \flags
    hit
.endm

.macro fail
    .word UPDATE_VAR, FLAG_ON, STATUS_FLAGS, FAILED, END_SCRIPT
.endm

.macro go label
    .word 59
    branch_word \label
.endm

.macro stat_change stage
    .word UPDATE_VAR, SET, 34, \stage, 60, 12
.endm

@ Command 219 runs a move-specific action. A false result follows the given branch.
.macro native_action action, no_effect
    .word 219, \action
    branch_word \no_effect
.endm
