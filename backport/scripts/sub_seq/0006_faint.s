.include "backport/scripts/new_moves.inc"

native_action 24, faint
faint:
    .incbin "files/battle/skill/sub_seq/narc_0006.bin", 0, 24 * 4
    native_action 111, stat_abilities
    .word 60, 345
stat_abilities:
    native_action 112, stats
    .word 60, 346
stats:
    native_action 90, battler1
    .word 60, 12
battler1:
    native_action 91, battler2
    .word 60, 12
battler2:
    native_action 92, battler3
    .word 60, 12
battler3:
    native_action 93, end_faint
    .word 60, 12
end_faint:
    native_action 95, done
    .word 60, 41
done:
    .word END_SCRIPT
