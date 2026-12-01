"""Translate the portable species catalog to the resources Diamond reads."""
import json
import csv
import re
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CATALOG = Path(__file__).with_name("species.jsonl")
FIRST = 502


@lru_cache
def catalog():
    rows = [json.loads(line) for line in CATALOG.read_text().splitlines()]
    with Path(__file__).with_name("shapes.csv").open() as file:
        for row, shape in zip(rows, csv.DictReader(file), strict=True):
            if row["dex"] != int(shape["dex"]):
                raise ValueError("Misaligned species metadata")
            row["color"] = (4, 1, 5, 7, 3, 9, 6, 0, 8, 2)[int(shape["color"])-1]
            row["shape"] = int(shape["shape"])
    if [r["dex"] for r in rows] != list(range(494, 906)):
        raise ValueError("Non-contiguous expanded National Dex")
    return rows


def constant_map(file, prefix):
    return {name.replace("_", ""): name for name in re.findall(rf"^#define ({prefix}_\w+)\s+\d+", (ROOT/file).read_text(), re.M)}


def species_moves():
    from new_moves import entries
    names = [row["name"][5:] for row in json.loads((ROOT/"files/poketool/waza/waza_tbl.json").read_text())["waza_tbl"]]
    names += [r["symbol"] for _, r in entries()]
    result = {name.replace("_", ""): name for name in names}
    result["VICEGRIP"] = "VISE_GRIP"
    return result


def append_personal(records):
    abilities = constant_map("include/constants/abilities.h", "ABILITY")
    abilities["ABILITYGULPMISSLE"] = "ABILITY_GULP_MISSILE"
    items = constant_map("include/constants/items.h", "ITEM")
    while len(records) < FIRST:
        records.append(dict(records[0], species="RESERVED_" + str(len(records))))
    for r in catalog():
        gender = r["gender"]
        ratio = 2 if gender == "MON_GENDERLESS" else float(gender[15:-1])/100
        normal = [abilities.get(value.replace("_", ""), "ABILITY_NONE") for value in r["abilities"][:2]]
        if r["symbol"] == "WIMPOD":
            normal[0] = "ABILITY_WIMP_OUT"
        # The source checkout uses Pressure as a placeholder for both steeds.
        if r["symbol"] in ("GLASTRIER", "SPECTRIER"):
            normal[0] = "ABILITY_MOXIE"
        row = dict(species=r["symbol"], hp=r["hp"], atk=r["atk"], speed=r["speed"], spatk=r["spatk"], spdef=r["spdef"],
                   types=r["types"], catchRate=r["catch"], expYield=r["exp"], eggCycles=r["cycles"], friendship=r["friendship"],
                   genderRatio=ratio, growthRate=r["growth"][7:], eggGroups=r["groups"], abilities=normal,
                   items=[items.get(value.replace("_", ""), "ITEM_NONE") for value in r["items"]],
                   color=r["color"], flip=0, greatMarshRate=0, tms=[i for i in r["machines"] if i<=92], hms=[i-92 for i in r["machines"] if i>92])
        row["def"] = r["defense"]
        row.update(zip(("hp_yield", "atk_yield","def_yield","speed_yield","spatk_yield","spdef_yield"),r["ev"]))
        records.append(row)


def append_learnsets(records):
    supported = species_moves()
    while len(records)<FIRST:
        records.append(dict(records[0], species="RESERVED_"+str(len(records))))
    for r in catalog():
        if r["dex"] >= 899:
            from species.hisui_moves import level_moves
            records.append({"species":r["symbol"],"moves":level_moves(r["symbol"])})
            continue
        moves = [{"level": level, "move": supported[move]} for level, move in sorted(r["level"],key=lambda m:m[0]) if move in supported]
        if not moves or len(moves)>50:
            raise ValueError(f"Invalid supported learnset for {r['symbol']}")
        records.append({"species":r["symbol"], "moves":moves})


def names(bank):
    if bank not in (362,363,615,616,619,620,621):
        return {}
    result = {}
    for r in catalog():
        name = r["name"].upper()
        article = "an" if name[0] in "AEIOU" else "a"
        inches = round(r["height"] * 100 / 25.4)
        entries = {362: name, 363: f"{article} {{COLOR 255}}{name}{{COLOR 0}}",
                   615: r["entry"].replace(r"\e", "é"), 616: r["entry"].replace(r"\e", "é"),
                   619: f'{r["weight"] * 0.22046226:.1f} lbs.', 620: f"{inches//12}’{inches%12:02}”",
                   621: r["category"] + " Pokémon"}
        result[r["dex"] + 8] = entries[bank]
    return result
