"""Import base species introduced after Diamond from pinned CFRU and DPE checkouts."""
import json
import re
import sys
from collections import defaultdict
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

DIRECTORY = Path(__file__).resolve().parent
ROOT = DIRECTORY.parents[1]


def records(source, key="SPECIES"):
    pieces = re.split(rf"\[{key}_(\w+)\]\s*=", source)
    return dict(zip(pieces[1::2], pieces[2::2]))


def fields(record):
    return dict(re.findall(r"\.(\w+)\s*=\s*([^,\n]+),", record))


def import_species(dpe, cfru):
    def src(name):
        return (dpe / "src" / name).read_text()
    dex = [(k, int(v)) for k, v in re.findall(r"^#define NATIONAL_DEX_(\w+) (\d+)$",
           (dpe / "include/pokedex.h").read_text(), re.M) if 494 <= int(v) <= 898]
    assert len(dex) == 405
    base = {}
    for species, number in re.findall(r"\[SPECIES_(\w+) - 1\] = NATIONAL_DEX_(\w+)", src("Species_To_Pokdex_Table.c")):
        base.setdefault(number, species)
    names = dict(re.findall(r"#org @NAME_(\w+)\n([^\n]+)", (dpe / "strings/Pokemon_Name_Table.string").read_text()))
    stats, evo = records(src("Base_Stats.c")), records(src("Evolution Table.c"))
    learn = src("Learnsets.c") + "\n" + (cfru / "src/Tables/level_up_learnsets.c").read_text()
    learn = re.sub(r"//[^\n]*", "", learn)
    tables = dict(re.findall(r"static const struct LevelUpMove (\w+)\[\] = \{(.*?)\};", learn, re.S))
    learntable = dict(re.findall(r"\[SPECIES_(\w+)\]\s*=\s*(\w+)", learn))
    sprites = {kind: dict(re.findall(r"\[SPECIES_(\w+)\]\s*=\s*\{?(\w+)Tiles", src(table))) for kind, table in
               (("front", "Front_Pic_Table.c"), ("back", "Back_Pic_Table.c"), ("icon", "Icon_Table.c"))}
    machine_moves = re.findall(r"MOVE_(\w+),", (ROOT / "arm9/src/itemtool.c").read_text().split("MOVE_FOCUS_PUNCH", 1)[-1])
    machine_moves = ["FOCUS_PUNCH"] + machine_moves[:99]
    learnable = defaultdict(set)
    for file in (dpe / "src/tm_compatibility").glob("*.txt"):
        move = re.sub(r"[^A-Z0-9]", "", file.stem.split(" - ")[-1].upper())
        for key in file.read_text().splitlines()[1:]:
            learnable[key.strip()].add(move)
    text = dict(re.findall(r"#org @DEX_ENTRY_(\w+)\n([^\n]+)", (dpe / "strings/Pokedex_Data.string").read_text()))
    dexstats = src("Pokedex_Data_Table.c").split("[NATIONAL_DEX_")
    metadata = {row.split("]")[0]: row.split("[NATIONAL_DEX_")[0] for row in dexstats[1:]}
    cries = records(src("Cry_Table.c"))
    rows = []
    with ZipFile(DIRECTORY / "sprites.zip", "w") as assets, ZipFile(DIRECTORY / "cries.zip", "w") as samples:
        for key, number in dex:
            species = base[key]
            info = fields(stats[species])
            dna = fields(metadata[key])
            level = re.findall(r"LEVEL_UP_MOVE\(\s*(\d+)\s*,\s*MOVE_(\w+)\)", tables[learntable[species]])
            evos = re.findall(r"\{(EVO_\w+),\s*(\w+),\s*SPECIES_(\w+),\s*(\w+)\}", evo.get(species, ""))
            learnset = [(int(level), move) for level, move in level]
            machines = [i for i, move in enumerate(machine_moves, 1) if move.replace("_", "") in learnable[species]]
            name = names.get(species, names.get(key, key.replace("_", " ").title()))
            name = name.replace("'", "’")
            description = text.get(dna.get("description", "").removeprefix("DEX_ENTRY_"), "").replace("'", "’")
            category = "".join(re.findall(r"_(\w+)", metadata[key].split(".categoryName = {", 1)[1].split("_END")[0])).replace("SPACE", " ")
            row = dict(category=category, dex=number, symbol=key, source=species, name=name,
                       hp=int(info["baseHP"]), atk=int(info["baseAttack"]), defense=int(info["baseDefense"]),
                       spatk=int(info["baseSpAttack"]), spdef=int(info["baseSpDefense"]), speed=int(info["baseSpeed"]),
                       types=[info["type1"], info["type2"]], catch=int(info["catchRate"]), exp=int(info["expYield"]),
                       ev=[int(info["evYield_"+k]) for k in ("HP", "Attack", "Defense", "Speed", "SpAttack", "SpDefense")],
                       items=[info["item1"], info["item2"]], gender=info["genderRatio"], cycles=int(info["eggCycles"]),
                       friendship=int(info["friendship"]), growth=info["growthRate"], groups=[info["eggGroup1"], info["eggGroup2"]],
                       abilities=[info["ability1"], info["ability2"], info["hiddenAbility"]], machines=machines,
                       level=learnset, evolution=evos, height=int(dna["height"]), weight=int(dna["weight"]), entry=description)
            rows.append(row)
            cry = fields(cries[species])["wav"]
            entry = ZipInfo(f"{number}.wav")
            entry.compress_type = ZIP_DEFLATED
            samples.writestr(entry, (dpe / "audio" / (cry+".wav")).read_bytes())
            for facing, folder in (("front", "frontspr"), ("back", "backspr"), ("icon", "pokeicon")):
                data = (dpe / "graphics" / folder / (sprites[facing][species]+".png")).read_bytes()
                entry = ZipInfo(f"{number}_{facing}.png")
                entry.compress_type = ZIP_DEFLATED
                assets.writestr(entry, data)
    (DIRECTORY / "species.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False, separators=(",", ":"))+"\n" for r in rows))
    (ROOT / "include/constants/cfru_species.h").write_text("// Diamond reserves species IDs 494-500 for eggs and alternate forms.\n"+
        "".join(f'#define SPECIES_{k} {v+8}\n' for k, v in dex))


if __name__ == "__main__":
    import_species(*map(Path, sys.argv[1:]))
