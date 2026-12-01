.include "backport/scripts/new_moves.inc"

if_mon EQUAL, DEFENDER, 55, 0, no_item
hit
no_item:
    fail
