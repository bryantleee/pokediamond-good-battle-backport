"""Compile the six upstream raid tiers into Diamond's trainer-data archive."""
import json
import re
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def constants(prefix, *paths):
    result = {}
    for path in paths:
        text = (ROOT / path).read_text()
        pattern = rf"^#define {prefix}_(\w+)\s+(\d+)\s*$"
        for key, number in re.findall(pattern, text, re.M):
            result[key.replace("_", "")] = int(number)
    return result


def compile_dens(source):
    species = constants("SPECIES", "include/constants/species.h", "include/constants/cfru_species.h")
    items = constants("ITEM", "include/constants/items.h")
    for path in ("backport/mega/items.inc", "backport/battle_items.inc"):
        for name, number in re.findall(r"_ITEM\((\w+), (\d+),", (ROOT / path).read_text()):
            items[name.replace("_", "")] = int(number)
    items["LEEK"] = items["STICK"]
    form_info = (ROOT / "backport/mega/regional.inc").read_text()
    forms = {name: (base, int(form)) for (base, form), name in zip(
        re.findall(r"REGIONAL_FORM\(SPECIES_(\w+), (\d+),", form_info),
        (json.loads(line)["key"] for line in (ROOT / "backport/mega/regional.jsonl").read_text().splitlines()), strict=True)}
    forms.update(MINIOR_SHIELD=("MINIOR", 0), ALCREMIE_STRAWBERRY=("ALCREMIE", 0))
    abilities = {"HIDDEN": 0, "RANDOM_1_2": 3, "RANDOM_ALL": 4}
    tiers = [[] for _ in range(6)]
    data = re.sub(r"/\*.*?\*/|//[^\n]*", "", source.read_text(), flags=re.S)
    for rank, table in re.findall(r"static struct Raid \w+?([1-6])Star\[\]\s*=\s*\{(.*?)\n\};", data, re.S):
        for name, slot, loot in re.findall(
                r"\.species\s*=\s*SPECIES_(\w+),\s*\.ability\s*=\s*RAID_ABILITY_(\w+),\s*"
                r"\.drops\s*=\s*\{([^{}]*)\}", table, re.S):
            base, form = forms.get(name, (name, 0))
            drops = [items[match.replace("_", "")] for match in re.findall(r"ITEM_(\w+)", loot)]
            tiers[int(rank)-1].append(struct.pack("<HBB12H", species[base.replace("_", "")], form, abilities[slot], *drops))
    if sum(map(len, tiers)) != len(re.findall(r"\.species\s*=", data)):
        raise ValueError("Incomplete raid encounter table")
    (HERE / "0851_dens.bin").write_bytes(b"".join(row for tier in tiers for row in tier))
    counts = list(map(len, tiers))
    (HERE / "tiers.inc").write_text("".join(f"    {{ {sum(counts[:n])}, {count} }},\n" for n, count in enumerate(counts)))


if __name__ == "__main__":
    compile_dens(Path(sys.argv[1]) / "src/Tables/raid_encounters.h")
