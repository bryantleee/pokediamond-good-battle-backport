.include "backport/scripts/new_moves.inc"

native_action 61, fire
.word 60, 312
fire:
native_action 62, splinters
.word 18, 1323, 0, 14, 30, 20, UPDATE_VAR, FLAG_ON, 6, 64, 60, 2
splinters:
native_action 74, octolock
.word 18, 1333, 0, 14, 30, 20, UPDATE_VAR, FLAG_ON, 6, 64, 60, 2
octolock:
native_action 63, thoughts
stat_change 23
stat_change 26
thoughts:
native_action 134, done
.word 18, 1460, 0, 14, 30, 20, UPDATE_VAR, FLAG_ON, 6, 64, 60, 2
done:
.word END_SCRIPT
