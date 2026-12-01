"""Diamond's extra machine compatibility from the optional CFRU/DPE TM93–100 list."""
import csv
import json
import re
import textwrap
from pathlib import Path
from species.hisui_moves import catalog as hisui_catalog
from new_moves import DIRECTORY, entries

MACHINES = [(int(n), int(item), move) for n, item, move in
            re.findall(r"EXTRA_TM\((\d+), (\d+), (\w+),", (DIRECTORY / "machines.inc").read_text())]


def append_compatibility(records):
    normalize = lambda name: name.replace("_", "")
    compatible = {}
    with (DIRECTORY / "machines.csv").open() as table:
        for row in csv.DictReader(table):
            compatible[normalize(row["species"])] = [int(n) for n in row["tms"].split()]
    hisui = hisui_catalog()
    aliases = {r["symbol"]:r["source"] for r in map(json.loads,(DIRECTORY/"species/species.jsonl").read_text().splitlines())}
    aliases.update(DEOXYS_ATK="DEOXYS_ATTACK", DEOXYS_DEF="DEOXYS_DEFENSE", DEOXYS_SPD="DEOXYS_SPEED")
    native = (DIRECTORY.parent / "arm9/src/itemtool.c").read_text().split("static const u16 sTMHMMoves[] = {")[1].split("};")[0]
    stock = re.findall(r"\bMOVE_(\w+),", native)[:100]
    for record in records:
        name = record["species"]
        resolved = aliases.get(name,name)
        extra = compatible.get(normalize(resolved), ())
        if name in hisui:
            moves = set(hisui[name]["machines"] + hisui[name]["tutor"])
            record["tms"] = [i for i, move in enumerate(stock[:92], 1) if move in moves]
            record["hms"] = [i for i, move in enumerate(stock[92:], 1) if move in moves]
            extra = [n for n, _, move in MACHINES if move in moves]
        record["tms"] = [*record["tms"], *extra]


def messages(bank):
    out = {}
    if 343 <= bank <= 347:
        move_rows = {m["symbol"]:m for _,m in entries()}
        for number, item, move in MACHINES:
            name = f"TM{number:02}"
            description = textwrap.fill(" ".join(move_rows[move]["description"].split()), width=34)
            if len(description.splitlines()) > 3:
                raise ValueError(f"Bag description overflows for {name}")
            out[item] = (description, name, name, "a {COLOR 255}" + name + "{COLOR 0}", name)[bank - 343]
    return out


def refresh(dpe):
    rows = {}
    for number, _, _ in MACHINES:
        path, = (dpe / "src/tm_compatibility").glob(f"{number} - *.txt")
        for name in path.read_text().splitlines()[1:]:
            if name.strip():
                rows.setdefault(name.strip(), []).append(number)
    with (DIRECTORY / "machines.csv").open("w", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(("species", "tms"))
        writer.writerows((k, " ".join(map(str,v))) for k,v in sorted(rows.items()))


if __name__ == "__main__":
    import sys
    refresh(Path(sys.argv[1]))
