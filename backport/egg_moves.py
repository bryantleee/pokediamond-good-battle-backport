"""Refresh breeding compatibility from Dynamic Pokémon Expansion and emit Diamond's IDs."""
import csv
import json
import re
import sys
from pathlib import Path
from new_moves import DIRECTORY, entries
from species.hisui_moves import catalog as hisui_catalog, personal_records

TABLE = DIRECTORY / 'egg_moves.csv'
ROOT = DIRECTORY.parent


def refresh(checkout):
    source = (checkout / "src/Egg_Moves.c").read_text()
    with TABLE.open("w", newline="") as out:
        rows = csv.writer(out, lineterminator="\n")
        rows.writerow(("species", "moves"))
        for name, moves in re.findall(r"egg_moves\(([A-Z0-9_]+),([^)]*)\)", source):
            rows.writerow((name, " ".join(re.findall(r"MOVE_(\w+)", moves))))


def build(output):
    species = {}
    for file in ("species.h", "cfru_species.h"):
        src = (ROOT / "include/constants" / file).read_text()
        for name, idx in re.findall(r"^#define SPECIES_(\w+)\s+(\d+)\b", src, re.M):
            species[name.replace("_", "")] = int(idx)
    records = json.loads((ROOT / "files/poketool/waza/waza_tbl.json").read_text())["waza_tbl"]
    moves = {m["name"][5:].replace("_", ""): i for i, m in enumerate(records[:468])}
    moves.update({m["symbol"].replace("_", ""): i for i, m in entries()})
    moves["VICEGRIP"] = moves["VISEGRIP"]
    records = personal_records()
    groups = [[] for _ in range(max(records.values()) + 1)]
    donor = {}
    with TABLE.open() as stream:
        for row in csv.DictReader(stream):
            name = row["species"].replace("_", "")
            donor[name] = [moves[m] for m in row["moves"].split() if m in moves]
            idx = species.get(name)
            if idx is not None and idx < len(groups):
                groups[idx] = donor[name]
    # Regional eggs can inherit form-exclusive moves even when the base species shares a number.
    forms = (DIRECTORY / "mega/regional.jsonl").read_text().splitlines()
    for form in map(json.loads, forms):
        groups[records[form["key"]]] = donor.get(form["key"].replace("_",""), groups[records[form["species"]]])
    for name, methods in hisui_catalog().items():
        if name in records:
            groups[records[name]] = [moves[m.replace("_","")] for m in methods["egg"]]
    offsets, ids = [], []
    for group in groups:
        offsets.append(len(ids))
        ids.extend(group)
    offsets.append(len(ids))
    def declare(name, values):
        lines = [", ".join(map(str, values[i:i+16])) for i in range(0, len(values), 16)]
        return "static const u16 " + name + "[] = {\n    " + ",\n    ".join(lines) + "\n};\n"
    output.write_text(declare("sEggOffsets", offsets) + declare("sEggMoves", ids))


if __name__ == "__main__":
    if sys.argv[1] == "--refresh":
        refresh(Path(sys.argv[2]))
    else:
        build(Path(sys.argv[1]))
