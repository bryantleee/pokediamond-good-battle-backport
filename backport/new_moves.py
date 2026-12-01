"""Shared IDs, records and text for the second bank of native Diamond moves."""
import json
import sys
from pathlib import Path

DIRECTORY = Path(__file__).resolve().parent
FIRST = 768


def entries():
    moves = json.loads((DIRECTORY / "new_moves.json").read_text())
    for index, move in enumerate(moves, FIRST):
        if move["id"] != index:
            raise ValueError(f"{move['symbol']} has move ID {move['id']}, expected {index}")
        yield index, move


def extend_records(records):
    originals = {row["name"]: row for row in records}
    for index, move in entries():
        while len(records) < index:
            records.append(dict(records[0], name=f"MOVE_UNUSED_{len(records)}", pp=0))
        records.append(dict(originals["MOVE_" + move["template"]], name="MOVE_" + move["symbol"],
                            type=move["type"], **move["changes"]))


def messages(bank):
    result = {}
    for index, move in entries():
        if bank == 0:
            for i, prefix in enumerate(("", "The wild ", "The foe’s ")):
                result[3 * index + i] = prefix + "{STRVAR_1 1, 0} used\n" + move["name"] + "!"
        elif bank in (587, 588, 589):
            result[index] = {587: move["description"], 588: move["name"], 589: move["name"].upper()}[bank]
    return result


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[2] == "--asm-ids":
        Path(sys.argv[1]).write_text("".join(f'.equ MOVE_{move["symbol"]}, {index}\n' for index, move in entries()) + f'.equ CFRU_LAST_ORDINARY_MOVE, {max(i for i, _ in entries())}\n')
        sys.exit(0)
    Path(sys.argv[1]).write_text("".join(f'    MOVE_{move["animation"]},\n' for _, move in entries()))
