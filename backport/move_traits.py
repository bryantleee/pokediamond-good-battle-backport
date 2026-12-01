"""Map CFRU move properties onto both banks of Diamond move IDs."""
import json
import sys
from pathlib import Path
from new_moves import DIRECTORY, entries

TRAITS = ("gPulseAuraMoves", "gBitingMoves", "gBallBombMoves", "gPowderMoves",
          "gSoundMoves", "gTypeChangeExceptionMoves", "gSheerForceBoostedMoves", "gTriageMoves",
          "gParentalBondExcluded", "gSubstituteBypassMoves")


def properties():
    tables = json.loads((DIRECTORY / "move_traits.json").read_text())
    original = json.loads((DIRECTORY.parent / "files/poketool/waza/waza_tbl.json").read_text())
    moves = {i: m["name"] for i, m in enumerate(original["waza_tbl"])}
    moves.update((i, "MOVE_" + m["symbol"]) for i, m in entries())
    for i, name in moves.items():
        normalized = name.removeprefix("MOVE_").replace("_", "")
        flags = sum(1 << bit for bit, key in enumerate(TRAITS) if normalized in tables[key])
        if flags:
            yield f"    [{i}] = {flags}, // {name}\n"


if __name__ == "__main__":
    Path(sys.argv[1]).write_text("".join(properties()))
