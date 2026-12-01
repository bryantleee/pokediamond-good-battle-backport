"""Read Z/Max power and Z-status effects from the pinned CFRU move table."""
import json
import re
import sys
from pathlib import Path

source = Path(sys.argv[1])
root = Path(__file__).resolve().parent
data = (source / "src/Tables/battle_moves.c").read_text()
z, max_power = data.split("const u8 gDynamaxMovePowers[MOVES_COUNT]")
effects = {key: int(val) for key, val in re.findall(r"#define (Z_EFFECT_\w+) (\d+)", (source / "include/new/z_move_effects.h").read_text())}
effects["0"] = 0
maxp = {key: int(val) for key, val in re.findall(r"\[MOVE_(\w+)\]\s*=\s*(\d+)", max_power)}
records = {}
for key, row in re.findall(r"\[MOVE_(\w+)\]\s*=\s*\{([^}]+)", z):
    power = re.search(r"\.z_move_power\s*=\s*(\d+)",row)
    effect = re.search(r"\.z_move_effect\s*=\s*(\w+)",row)
    records[key.replace("_","")] = [int(power[1]),maxp.get(key,0),effects.get(effect[1],0)] if power and effect else [0,maxp.get(key,0),0]
(root / "power.json").write_text(json.dumps(records, sort_keys=True, separators=(",", ":")) + "\n")
