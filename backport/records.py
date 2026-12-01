"""Apply named Diamond record overrides, preserving order and untouched fields."""
from copy import deepcopy
import csv
import json
import sys
from pathlib import Path
from new_moves import extend_records
from gimmicks.moves import extend_records as extend_gimmicks
from species.data import append_personal
from mega.regional import append_form_personal
from machines import append_compatibility


def append_medicines(records, by_name):
    nutrients = (("HEALTH", "HP_UP", "hp"), ("MUSCLE", "PROTEIN", "atk"),
                 ("RESIST", "IRON", "def"), ("GENIUS", "CALCIUM", "spatk"),
                 ("CLEVER", "ZINC", "spdef"), ("SWIFT", "CARBOS", "speed"))
    for name, template, stat in nutrients:
        record = deepcopy(by_name["ITEM_" + template])
        record.update(name=f"ITEM_{name}_WING", price=300)
        record["partyUseParam"][f"{stat}_ev_up_param"] = 1
        records.append(record)
    records.append(dict(by_name["ITEM_TINYMUSHROOM"], name="ITEM_PRETTY_WING", price=1000))
    for name in ("ABILITY_CAPSULE", "DREAM_MIST"):
        medicine = deepcopy(by_name["ITEM_HP_UP"])
        medicine.update(name="ITEM_" + name, price=10000)
        medicine["partyUseParam"] = dict.fromkeys(medicine["partyUseParam"], 0)
        records.append(medicine)
    for name, template, gift_type in (("ROSELI", "HABAN", "FAIRY"), ("KEE", "GANLON", "FAIRY"),
                                       ("MARANGA", "APICOT", "DARK")):
        berry = deepcopy(by_name["ITEM_" + template + "_BERRY"])
        berry.update(name="ITEM_" + name + "_BERRY", holdEffect="HOLD_EFFECT_NONE",
                     naturalGiftType="TYPE_" + gift_type, naturalGiftPower=100)
        records.append(berry)
    powder = deepcopy(by_name["ITEM_HP_UP"])
    powder.update(name="ITEM_MAX_POWDER", price=5000)
    powder["partyUseParam"] = dict.fromkeys(powder["partyUseParam"], 0)
    records.append(powder)
    for name, price, fling in (
        ("BOTTLE_CAP", 5000, 30), ("GOLD_BOTTLE_CAP", 20000, 30),
        ("WISHING_PIECE", 3000, 50), ("BIG_NUGGET", 40000, 30),
        ("COMET_SHARD", 25000, 30), ("BALM_MUSHROOM", 15000, 30),
        ("PEARL_STRING", 20000, 30), ("HISUI_ROCK", 3000, 60),
        ("PRISM_SCALE", 2000, 30), ("PEAT_BLOCK", 3000, 60),
        ("BLACK_AUGURITE", 3000, 60), ("RELIC_SILVER", 10000, 30),
        ("RELIC_GOLD", 20000, 30),
    ):
        template = "ITEM_FIRE_STONE" if name in ("HISUI_ROCK","BLACK_AUGURITE","PEAT_BLOCK") else "ITEM_NUGGET"
        records.append(dict(by_name[template], name="ITEM_" + name, price=price, unk6=fling))

    for color in ("RED", "YELLOW", "PINK", "PURPLE"):
        nectar = deepcopy(by_name["ITEM_HP_UP"])
        nectar.update(name=f"ITEM_{color}_NECTAR", price=300, unk6=10)
        nectar["partyUseParam"] = dict.fromkeys(nectar["partyUseParam"], 0)
        records.append(nectar)
    for name, price in (("COPPER", 2000), ("VASE", 50000), ("BAND", 50000),
                        ("STATUE", 50000), ("CROWN", 50000)):
        records.append(dict(by_name["ITEM_NUGGET"], name="ITEM_RELIC_" + name, price=price, unk6=30))

    records.append(dict(by_name["ITEM_MASTER_BALL"], name="ITEM_PARK_BALL", price=50000))


def update(data, changes):
    if "nuts_data" in data:
        rows = data["nuts_data"]
        templates = {row["name"]:row for row in rows}
        for name, template in (("ROSELI", "HABAN"), ("KEE", "GANLON"), ("MARANGA", "APICOT")):
            rows.append(dict(templates[template + "_BERRY"], name=name + "_BERRY"))
        return data
    if "waza_tbl" in data:
        records, key = data["waza_tbl"], "name"
        id_column = "move"
    elif "item_data" in data:
        records, key = data["item_data"], "name"
        id_column = "item"
    else:
        records, key = data["baseStats"], "species"
        id_column = "species"
    by_name = {record[key]: record for record in records}
    seen = set()
    for row in changes:
        name = row.pop(id_column)
        if name in seen:
            raise ValueError(f"duplicate {id_column} {name}")
        seen.add(name)
        record = by_name[name]
        for field, value in row.items():
            if not value:
                continue
            if field in ("type1", "type2"):
                record["types"][int(field[-1]) - 1] = value
            elif field in ("ability1", "ability2"):
                record["abilities"][int(field[-1]) - 1] = value
            elif isinstance(record[field], int):
                record[field] = int(value)
            elif isinstance(record[field], str):
                record[field] = value
            else:
                raise ValueError(f"unsupported field {field}")
    if "waza_tbl" in data:
        extend_records(records)
        extend_gimmicks(records)
    if "baseStats" in data:
        append_personal(records)
        append_form_personal(records)
        append_compatibility(records)
    if "item_data" in data:
        append_medicines(records, by_name)
    return data


if __name__ == "__main__":
    base, overrides, output = map(Path, sys.argv[1:])
    with overrides.open(newline="") as changes:
        data = update(json.loads(base.read_text()), csv.DictReader(changes))
    if output.suffix == ".inc":
        output.write_text("".join(f'{move["pp"]}, // {move["name"]}\n' for move in data["waza_tbl"]))
    else:
        output.write_text(json.dumps(data))
