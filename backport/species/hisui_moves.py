"""Learnsets for the Legends: Arceus roster from PokeAPI/pokeapi de6760be.

Legends: Arceus supplies levels and training-ground moves. Scarlet/Violet supplies
breeding and machine compatibility for these same forms, which debuted without
breeding or TMs. Only moves implemented by the Diamond engine are retained.
"""
import csv
import json
import sys
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

TABLE = Path(__file__).with_suffix(".json")
BASES = ("WYRDEER", "KLEAVOR", "URSALUNA", "BASCULEGION", "SNEASLER", "OVERQWIL", "ENAMORUS")
FORMS = ("GROWLITHE", "ARCANINE", "VOLTORB", "ELECTRODE", "TYPHLOSION", "QWILFISH",
         "SNEASEL", "SAMUROTT", "LILLIGANT", "ZORUA", "ZOROARK", "BRAVIARY",
         "SLIGGOO", "GOODRA", "AVALUGG", "DECIDUEYE", "DIALGA", "PALKIA",
         "BASCULIN", "BASCULEGION", "ENAMORUS")
SPECIAL = {"ENAMORUS": "ENAMORUS_THERIAN", "BASCULEGION": "BASCULEGION_F",
           "DIALGA": "DIALGA_ORIGIN", "PALKIA": "PALKIA_ORIGIN"}


def key(base, form=0):
    if not form:
        return base
    if (base == "BASCULIN" and form == 2) or (base != "BASCULIN" and form == 1 and base in FORMS):
        return SPECIAL.get(base, base + "_H")
    return None


@lru_cache
def catalog():
    return json.loads(TABLE.read_text())


def personal_records():
    """Use the same record order as the packed personal and learnset archives."""
    root = TABLE.parent.parent
    stock = json.loads((root.parent / "files/poketool/personal/wotbl.json").read_text())["wotbl"]
    ids = {r["species"]:i for i,r in enumerate(stock)}
    extra = [json.loads(line) for line in (root / "species/species.jsonl").read_text().splitlines()]
    ids.update((r["symbol"], r["dex"]+8) for r in extra)
    regions = [json.loads(line) for line in (root / "mega/regional.jsonl").read_text().splitlines()]
    ids.update((r["key"], i) for i,r in enumerate(regions,max(ids.values())+1))
    return ids


def level_moves(base, form=0):
    row = catalog()[key(base, form)]
    return [{"level": level, "move": move} for level, move in row["level"]]


def refresh(directory):
    from species.data import species_moves
    supported = species_moves()
    def read(name):
        with (directory / (name + ".csv")).open(newline="") as source:
            yield from csv.DictReader(source)
    names = {r["id"]: r["identifier"].upper().replace("-", "") for r in read("moves")}
    roster = dict(zip(range(899, 906), BASES))
    for idx, base in enumerate(FORMS, 10229):
        roster[idx] = key(base, 2 if base == "BASCULIN" else 1)
    levels = defaultdict(list)
    tutors, eggs, machines = (defaultdict(set) for _ in range(3))
    for row in read("pokemon_moves"):
        species = roster.get(int(row["pokemon_id"]))
        move = supported.get(names[row["move_id"]])
        if not species or not move:
            continue
        group, method = int(row["version_group_id"]), int(row["pokemon_move_method_id"])
        if group == 24 and method == 1:
            levels[species].append([int(row["level"]), move])
        elif group == 24 and method == 3:
            tutors[species].add(move)
        elif group in (25, 26, 27) and method == 2:
            eggs[species].add(move)
        elif group in (25, 26, 27) and method == 4:
            machines[species].add(move)
    result = {}
    for idx, name in roster.items():
        # Both Origin formes share their species' level-up and training-ground moves.
        if not levels[name]:
            raise ValueError("Missing Legends: Arceus levels for " + name)
        result[name] = dict(level=sorted(levels[name], key=lambda m:m[0]), tutor=sorted(tutors[name]),
                            egg=sorted(eggs[name]), machines=sorted(machines[name]))
    TABLE.write_text(json.dumps(result, indent=1) + "\n")


if __name__ == "__main__":
    refresh(Path(sys.argv[1]))
