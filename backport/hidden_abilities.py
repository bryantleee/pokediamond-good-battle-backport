"""Refresh the supported hidden slots from a Dynamic Pokemon Expansion checkout."""
import csv
import json
import re
import sys
from pathlib import Path

from learnsets import FORM_NAMES
from species.data import catalog


def refresh(checkout):
    parts = re.split(r"\[SPECIES_(\w+)\]\s*=", (checkout / "src/Base_Stats.c").read_text())
    stats = {key.replace("_", ""): value for key, value in zip(parts[1::2], parts[2::2])}
    names = re.findall(r"^#define ABILITY_(\w+)\s+\d+", Path("include/constants/abilities.h").read_text(), re.M)
    abilities = {key.replace("_", ""): key for key in names if key != "NONE"}
    overrides = Path("backport/species.csv")
    with overrides.open(newline="") as source:
        reader = csv.DictReader(source)
        columns = reader.fieldnames
        updates = {r["species"]: r for r in reader}
    ordered = []
    lines = ["// Supported hidden abilities from the Dynamic Pokemon Expansion species table."]
    for row in json.loads(Path("files/poketool/personal/personal.json").read_text())["baseStats"]:
        species = row["species"]
        if species in ("NONE", "EGG", "MANAPHY_EGG"):
            continue
        record = stats[FORM_NAMES.get(species, species).replace("_", "")]
        update = updates.get(species, {"species": species})
        for slot, original in enumerate(row["abilities"], 1):
            source = re.search(rf"\.ability{slot}\s*=\s*ABILITY_(\w+)", record)
            if source:
                modern = abilities.get(source[1].replace("_", ""))
                if modern and original != "ABILITY_" + modern:
                    update[f"ability{slot}"] = "ABILITY_" + modern
        if any(update.get(key) for key in columns[1:]):
            ordered.append(update)
        match = re.search(r"\.hiddenAbility\s*=\s*ABILITY_(\w+)", record)
        ability = abilities.get(match[1].replace("_", "")) if match else None
        if ability:
            lines.append(f"    [SPECIES_{species}] = ABILITY_{ability},")
    with overrides.open("w", newline="") as output:
        writer = csv.DictWriter(output, columns, lineterminator="\n")
        writer.writeheader()
        writer.writerows(ordered)
    for row in catalog():
        ability = abilities.get(row["abilities"][2][8:].replace("_", ""))
        if ability:
            lines.append(f'    [SPECIES_{row["symbol"]}] = ABILITY_{ability},')
    Path("backport/hidden_abilities.inc").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    refresh(Path(sys.argv[1]))
