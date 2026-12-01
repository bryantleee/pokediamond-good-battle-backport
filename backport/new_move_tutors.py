"""Build Pastoria's expanded tutor list for Diamond species, including five alternate forms.

Refresh from PokeAPI/pokeapi's data/v2/csv at de6760be38b60a3024f1d9054330ff265f0dc619.
Use ordinary machine and move-tutor compatibility from Generations V through VIII.
"""
import argparse
import csv
import json
from pathlib import Path

from new_moves import DIRECTORY, entries
from species.hisui_moves import catalog as hisui_catalog, personal_records

TABLE = DIRECTORY / "new_move_tutors.csv"
FORMS = {10001: 496, 10002: 497, 10003: 498, 10004: 499, 10005: 500}


def refresh(directory):
    def read(name):
        with (directory / f"{name}.csv").open(newline="") as source:
            yield from csv.DictReader(source)

    versions = {r["id"] for r in read("version_groups") if 5 <= int(r["generation_id"]) <= 8}
    supported = {m["symbol"] for _, m in entries()}
    moves = {r["id"]: r["identifier"].upper().replace("-", "_") for r in read("moves")}
    lists = [set() for _ in range(907)]
    for row in read("pokemon_moves"):
        species = int(row["pokemon_id"])
        if species > 898 and species not in FORMS:
            continue
        if row["version_group_id"] not in versions or row["pokemon_move_method_id"] not in ("3", "4"):
            continue
        move = moves[row["move_id"]]
        if move in supported:
            record = FORMS.get(species, species if species <= 493 else species + 8)
            lists[record].add(move)
    with TABLE.open("w", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(("personal_record", "moves"))
        for record, names in enumerate(lists):
            if names:
                writer.writerow((record, " ".join(sorted(names))))


def build(output):
    with TABLE.open(newline="") as stream:
        lists = {int(row["personal_record"]): row["moves"].split() for row in csv.DictReader(stream)}
    indices = {m["symbol"]: i for i, m in entries()}
    species_records = personal_records()
    native = json.loads((DIRECTORY.parent / "files/poketool/waza/waza_tbl.json").read_text())["waza_tbl"]
    indices.update((move["name"][5:], i) for i,move in enumerate(native[:468]))
    for name, methods in hisui_catalog().items():
        if name in species_records:
            lists[species_records[name]] = list(methods["tutor"])
    with (DIRECTORY / "hisui_learnsets.csv").open(newline="") as source:
        for row in csv.DictReader(source):
            names = row["pastoria_family"].split()
            if row["method"] == "tutor" and row["source_form"] in species_records:
                names.append(row["source_form"])
            for name in names:
                tutor = lists.setdefault(species_records[name],[])
                if row["move"] not in tutor:
                    tutor.append(row["move"])
    offsets, move_ids = [], []
    for species in range(max(species_records.values()) + 1):
        offsets.append(len(move_ids))
        moves = lists.get(species, ())
        # The reminder menu stores the move count plus Cancel in one byte.
        if len(moves) + 50 >= 255:
            raise ValueError(f"reminder menu capacity exceeded for record {species}")
        move_ids.extend(sorted(indices[m] for m in moves))
    offsets.append(len(move_ids))
    if len(move_ids) > 65535:
        raise ValueError("tutor indices exceed the reminder's 16-bit table")
    def table(name, data):
        lines = [", ".join(map(str, data[i:i + 16])) for i in range(0, len(data), 16)]
        return f"static const u16 {name}[] = {{\n    " + ",\n    ".join(lines) + "\n};\n"
    output.write_text(table("sTutorOffsets", offsets) + table("sTutorMoves", move_ids))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    parser.add_argument("--refresh", action="store_true")
    args = parser.parse_args()
    if args.refresh:
        refresh(args.path)
    else:
        build(args.path)
