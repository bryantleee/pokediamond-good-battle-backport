"""Reindex CFRU's per-move powers into the Diamond move ID space."""
import json
import sys
from pathlib import Path

root = Path(__file__).resolve().parent
moves = json.loads((root.parents[1] / "files/poketool/waza/waza_tbl.json").read_text())["waza_tbl"]
ordinary = json.loads((root.parent / "new_moves.json").read_text())
powers = json.loads((root / "power.json").read_text())
names = {i: r["name"][5:] for i,r in enumerate(moves)}
names.update({r["id"]: r["symbol"] for r in ordinary})
with Path(sys.argv[1]).open("w") as out:
    for i in range(max(names) + 1):
        name = names.get(i, "")
        power = powers.get(name.replace("_", ""), [0,0,0])
        out.write("    {" + ", ".join(map(str,power)) + "},\n")
