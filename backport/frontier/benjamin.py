"""Refresh the Battle Mine's one-stage ancestry and compatible move masks from pinned DPE/CFRU."""
import csv
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

DIRECTORY = Path(__file__).resolve().parent
sys.path.insert(0, str(DIRECTORY.parent))
from species.hisui_moves import personal_records, catalog as hisui
from species.import_species import records
from new_moves import entries

def refresh(dpe, cfru):
    backport = DIRECTORY.parent
    data = backport.parent / "files/poketool"
    personal = personal_records()
    extra = [json.loads(s) for s in (backport/"species/species.jsonl").read_text().splitlines()]
    regional = [json.loads(s) for s in (backport/"mega/regional.jsonl").read_text().splitlines()]
    forms = re.findall(r"REGIONAL_FORM\(SPECIES_(\w+), (\d+),", (backport/"mega/regional.inc").read_text())
    address = {key:(record,0) for key,record in personal.items()}
    for row, (base, form) in zip(regional, forms, strict=True):
        assert row["species"] == base
        address[row["key"]] = (personal[base],int(form))
    for row in extra:
        address[row["source"]] = address[row["symbol"]]
    for key, base, form in (("WORMADAM_SANDY","WORMADAM",1),("WORMADAM_TRASH","WORMADAM",2)):
        address[key] = (personal[base],form)
    coord_to_record = {address[key]:record for key,record in personal.items()}
    key_by_address = {address[key]:key for key in address}
    # Physical evolutions only. DPE lists temporary changes alongside regular evolution.
    parents = {}
    evo = re.sub(r"/\*.*?\*/|//[^\n]*", "", (dpe/"src/Evolution Table.c").read_text(), flags=re.S)
    for base, body in records(evo).items():
        if base not in address:
            continue
        for method, dest in re.findall(r"\{(EVO_\w+),[^{}]*?SPECIES_(\w+),", body):
            if dest in address and method not in ("EVO_MEGA", "EVO_GIGANTAMAX") and address[dest] != address[base]:
                parents.setdefault(address[dest],address[base])
    # Seed Diamond-only symbolic matches, including the Wormadam cloaks.
    for row in json.loads((data/"personal/evo.json").read_text())["evos"]:
        for evo in row["evos"]:
            if row["species"] in address and evo["target"] in address:
                parents.setdefault(address[evo["target"]],address[row["species"]])
    for child, parent in {
        "WYRDEER":"STANTLER", "KLEAVOR":"SCYTHER", "URSALUNA":"URSARING",
        "BASCULEGION":"BASCULIN_H", "BASCULEGION_F":"BASCULIN_H", "OVERQWIL":"QWILFISH_H",
        "SNEASLER":"SNEASEL_H", "ARCANINE_H":"GROWLITHE_H", "ELECTRODE_H":"VOLTORB_H",
        "ZOROARK_H":"ZORUA_H", "GOODRA_H":"SLIGGOO_H", "TYPHLOSION_H":"QUILAVA",
        "SAMUROTT_H":"DEWOTT", "LILLIGANT_H":"PETILIL", "BRAVIARY_H":"RUFFLET",
        "SLIGGOO_H":"GOOMY", "AVALUGG_H":"BERGMITE", "DECIDUEYE_H":"DARTRIX",
    }.items():
        parents[address[child]] = address[parent]
    for c in address.values():
        if c[0] == personal["PIKACHU"]: parents[c] = address["PICHU"]
        if c[0] == personal["VIVILLON"]: parents[c] = address["SPEWPA"]
    for base in ("WORMADAM",):
        for form in (1,2):
            parents[personal[base],form] = (personal["BURMY"],form)
    # Selectable cosmetics use the base ancestry when their evolution is not separately enumerated.
    for c in address.values():
        if c[1] and c not in parents and (c[0],0) in parents:
            parents[c] = parents[c[0],0]
    # Moves available from level-up, breeding (including the non-incense baby), TMs/HMs, and tutors.
    norm = lambda s: re.sub(r"[^A-Z0-9]", "", s.upper())
    native = json.loads((data/"waza/waza_tbl.json").read_text())["waza_tbl"]
    moves = {norm(r["name"][5:]):i for i,r in enumerate(native[:468])}
    moves.update((norm(m["symbol"]),468+n) for n,(_,m) in enumerate(entries()))
    moves["VICEGRIP"] = moves["VISEGRIP"]
    master = (dpe/"src/Learnsets.c").read_text() + (cfru/"src/Tables/level_up_learnsets.c").read_text()
    master = re.sub(r"//[^\n]*", "", master)
    tables = {name:set(re.findall(r"LEVEL_UP_MOVE\(\s*\d+\s*,\s*MOVE_(\w+)",body))
              for name,body in re.findall(r"static const struct LevelUpMove (\w+)\[\] = \{(.*?)\};",master,re.S)}
    by_species = dict(re.findall(r"\[SPECIES_(\w+)\]\s*=\s*(\w+)",master))
    methods = defaultdict(set)
    for kind in ("tm_compatibility","tutor_compatibility"):
        for file in (dpe/"src"/kind).glob("*.txt"):
            move = norm(file.stem.split(" - ")[-1])
            for name in file.read_text().splitlines()[1:]:
                methods[name.strip()].add(move)
    with (backport/"egg_moves.csv").open() as f:
        eggs = {row["species"]:set(row["moves"].split()) for row in csv.DictReader(f)}
    for key,row in hisui().items():
        methods[key].update(m for _,m in row["level"])
        methods[key].update(row["tutor"] + row["machines"])
        eggs[key] = set(row["egg"])
    inherited = {"AZURILL":"MARILL","WYNAUT":"WOBBUFFET","BUDEW":"ROSELIA","CHINGLING":"CHIMECHO",
                 "BONSLY":"SUDOWOODO","MIME_JR":"MR_MIME","HAPPINY":"CHANSEY","MUNCHLAX":"SNORLAX","MANTYKE":"MANTINE"}
    needed = set(parents.values())
    masks = [bytes(96)]
    indices = [0] * (max(personal.values())+1)
    ancestry = [0] * len(indices)
    for child, parent in parents.items():
        if child in coord_to_record:
            ancestry[coord_to_record[child]] = parent[0]*32 + parent[1]
    for coord in sorted(needed):
        key = key_by_address.get(coord, key_by_address[coord[0],0])
        record = coord_to_record.get(coord, coord[0])
        legal = set(methods[key]) | tables.get(by_species.get(key), set())
        baby = coord
        visited = set()
        while baby in parents:
            assert baby not in visited, baby
            visited.add(baby)
            baby = parents[baby]
        egg_key = key_by_address.get(baby, key_by_address[baby[0],0])
        legal.update(eggs.get(egg_key, ()))
        legal.update(eggs.get(inherited.get(egg_key), ()))
        bitmap = bytearray(96)
        for name in legal:
            idx = moves.get(norm(name))
            if idx: bitmap[idx//8] |= 1<<(idx%8)
        if bitmap not in masks: masks.append(bytes(bitmap))
        indices[record] = masks.index(bitmap)
    def words(name, values):
        return "static const u16 "+name+"[] = {\n"+"".join("    "+", ".join(map(str,values[i:i+16]))+",\n" for i in range(0,len(values),16))+"};\n"
    result = words("sPreviousStage",ancestry) + words("sMoveMaskIndex",indices)
    result += "static const u8 sCompatibleMoves[][96] = {\n"
    result += "".join("    {"+",".join(map(str,mask))+"},\n" for mask in masks) + "};\n"
    (DIRECTORY/"benjamin.inc").write_text(result)

if __name__ == "__main__":
    refresh(Path(sys.argv[1]),Path(sys.argv[2]))
