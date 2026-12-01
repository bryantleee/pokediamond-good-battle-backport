"""Merge Diamond's supported level-up moves, or refresh them from a CFRU checkout."""
import csv
import json
import re
import sys
from pathlib import Path
from new_moves import entries
from species.data import append_learnsets
from mega.regional import append_form_learnsets

BASE = Path("files/poketool/personal/wotbl.json")
OVERRIDES = Path("backport/learnsets.csv")
FORM_NAMES = {"DEOXYS_ATK": "DEOXYS_ATTACK", "DEOXYS_DEF": "DEOXYS_DEFENSE",
              "DEOXYS_SPD": "DEOXYS_SPEED"}


def refresh(checkout):
    source = (checkout / "src/Tables/level_up_learnsets.c").read_text()
    tables = dict(re.findall(r"static const struct LevelUpMove (\w+)\[\] = \{(.*?)\};", source, re.S))
    index = {species.replace("_", ""): table for species, table in
             re.findall(r"\[SPECIES_(\w+)\]\s*=\s*(\w+)", source)}
    moves = json.loads(Path("files/poketool/waza/waza_tbl.json").read_text())["waza_tbl"]
    names = {m["name"][5:].replace("_", ""): m["name"][5:] for m in moves[:468]}
    names.update({move["symbol"].replace("_", ""): move["symbol"] for _, move in entries()})
    names["VICEGRIP"] = "VISE_GRIP"
    with OVERRIDES.open("w", newline="") as output:
        writer = csv.writer(output, lineterminator="\n")
        writer.writerow(("species", "level", "move"))
        for entry in json.loads(BASE.read_text())["wotbl"]:
            species = entry["species"]
            if species in ("NONE", "EGG", "MANAPHY_EGG"):
                continue
            table = tables[index[FORM_NAMES.get(species, species).replace("_", "")]]
            values = re.findall(r"LEVEL_UP_MOVE\(\s*(\d+)\s*,\s*MOVE_(\w+)\)", table)
            supported = [{"level": int(level), "move": names[move]}
                         for level, move in values if move in names]
            # Diamond stops at the first move above the current level.
            supported.sort(key=lambda m: m["level"])
            if not supported:
                raise ValueError(f"{species} has no supported moves")
            if supported != entry["moves"]:
                writer.writerows((species, m["level"], m["move"]) for m in supported)


def build(output):
    data = json.loads(BASE.read_text())
    overrides = {}
    with OVERRIDES.open(newline="") as source:
        for row in csv.DictReader(source):
            overrides.setdefault(row["species"], []).append({"level": int(row["level"]), "move": row["move"]})
    for entry in data["wotbl"]:
        moves = overrides.pop(entry["species"], entry["moves"])
        levels = [m["level"] for m in moves]
        if len(moves) > 50 or any(level < 0 or level > 100 for level in levels) or levels != sorted(levels):
            raise ValueError(f"invalid learnset for {entry['species']}")
        entry["moves"] = moves
    if overrides:
        raise ValueError(f"unknown species: {list(overrides)}")
    append_learnsets(data["wotbl"])
    append_form_learnsets(data["wotbl"])
    tables = {record["species"]:record["moves"] for record in data["wotbl"]}
    with Path("backport/hisui_learnsets.csv").open(newline="") as source:
        for row in csv.DictReader(source):
            name = row["source_form"]
            if row["method"] == "level" and name in tables:
                level_move = {"level": int(row["level"]), "move": row["move"]}
                if level_move not in tables[name]:
                    tables[name].append(level_move)
                    tables[name].sort(key=lambda entry:entry["level"])
                    if len(tables[name]) >= 50:
                        raise ValueError(f"Move-list capacity exceeded for {name}")
    output.write_text(json.dumps(data))


if __name__ == "__main__":
    if sys.argv[1] == "--refresh":
        refresh(Path(sys.argv[2]))
    else:
        build(Path(sys.argv[1]))
