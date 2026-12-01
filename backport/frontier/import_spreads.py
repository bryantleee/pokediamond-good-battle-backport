"""Import representable frontier sets from CFRU's optional showcase roster.

Each little-endian record is species, held item, four moves, six IVs, six EVs,
nature, ability slot, format flags and roster tier. C reads one 28-byte record.
"""
from pathlib import Path
import json
import re
import struct
import sys

ROOT=Path(__file__).resolve().parents[2]
def symbols(prefix, files):
    table={}
    for file in files:
        source=(ROOT/file).read_text()
        for key, value in re.findall(r"^#define "+prefix+r"_(\w+)\s+(\d+)\s*$",source,re.M):
            table[key.replace("_","")]=int(value)
    return table

def species_forms():
    # Store the base species separately from the native five-bit form. The upper
    # six bits of the format byte were unused in the original cartridge records.
    form_names = [json.loads(line)["key"] for line in (ROOT/"backport/mega/regional.jsonl").read_text().splitlines()]
    form_ids = re.findall(r"REGIONAL_FORM\(SPECIES_(\w+), (\d+),", (ROOT/"backport/mega/regional.inc").read_text())
    forms = {name: (base,int(form)) for name,(base,form) in zip(form_names,form_ids,strict=True)}
    forms.update({
        "DEOXYS_ATTACK":("DEOXYS",1), "DEOXYS_DEFENSE":("DEOXYS",2), "DEOXYS_SPEED":("DEOXYS",3),
        "WORMADAM_SANDY":("WORMADAM",1), "WORMADAM_TRASH":("WORMADAM",2),
        "BURMY_SANDY":("BURMY",1), "BURMY_TRASH":("BURMY",2),
        "KYUREM_WHITE":("KYUREM",1), "KYUREM_BLACK":("KYUREM",2),
        "NECROZMA_DUSK_MANE":("NECROZMA",1), "NECROZMA_DAWN_WINGS":("NECROZMA",2),
        "CALYREX_ICE_RIDER":("CALYREX",1), "CALYREX_SHADOW_RIDER":("CALYREX",2)
    })
    for alias in ("MINIOR_SHIELD", "ALCREMIE_STRAWBERRY", "URSHIFU_SINGLE", "BASCULIN_RED"):
        forms[alias] = (alias.split("_")[0], 0)
    forms["BASCULEGION_M"] = ("BASCULEGION", 0)
    for name, number in symbols("TYPE", ["include/constants/pokemon.h"]).items():
        forms["SILVALLY_" + name] = ("SILVALLY", number)
    return forms


def main(donor):
    species=symbols("SPECIES",["include/constants/species.h","include/constants/cfru_species.h"])
    forms = species_forms()
    items=symbols("ITEM",["include/constants/items.h"])
    for file in ["backport/mega/items.inc","backport/battle_items.inc"]:
        for name,number in re.findall(r"\w+_ITEM\((\w+), (\d+),",(ROOT/file).read_text()):
            items[name.replace("_","")]=int(number)
    items["LEEK"] = items["STICK"]
    moves=symbols("MOVE",["include/constants/moves.h"])
    natures=symbols("NATURE",["include/constants/pokemon.h"])
    natures["0"] = 0  # The donor also initializes Hardy numerically.
    packed=[]
    invalid_stats = placeholders = outside_roster = 0
    source=(donor/'src/Tables/battle_tower_spreads.h').read_text().split('#else\n\nconst struct BattleTowerSpread')[0]
    tiers=['gFrontierSpreads','gMiddleCupSpreads','gLittleCupSpreads','gFrontierLegendarySpreads']
    for tier,table in enumerate(tiers):
        body=source.split('BattleTowerSpread '+table+'[] =',1)[1].split('\n};',1)[0]
        for candidate in re.split(r"(?=\.species\s*=)",body)[1:]:
            if ".moves" not in candidate:
                placeholders += 1
                continue
            fields=dict(re.findall(r'\.(\w+)\s*=\s*(\w+)',candidate))
            pick=lambda field,table,prefix:table[fields[field].removeprefix(prefix).replace('_','')]
            source_species=fields['species'].removeprefix('SPECIES_')
            base,form=forms.get(source_species,(source_species,0))
            if base.replace('_','') not in species:
                outside_roster += 1
                continue
            mon=species[base.replace('_','')]
            held=pick('item',items,'ITEM_') if 'item' in fields else 0
            nature=pick('nature',natures,'NATURE_')
            attacks=[moves[name.replace('_','')] for name in re.findall(r'\bMOVE_(\w+)',candidate.split('.moves',1)[1].split('}',1)[0])]
            if len(attacks) != 4: raise ValueError((source_species,attacks))
            flags=(fields.get('forSingles')=='TRUE') | ((fields.get('forDoubles')=='TRUE')<<1)
            if not flags: continue
            flags |= (form << 2) | ((fields.get("gigantamax") == "TRUE") << 7)
            order=['hp','atk','def','spd','spAtk','spDef']
            iv=[int(fields.get(stat+'Iv','0')) for stat in order]
            ev=[int(fields.get(stat+'Ev','0')) for stat in order]
            if sum(ev)>510 or max(ev)>252 or max(iv)>31:
                invalid_stats += 1
                continue
            slot={'FRONTIER_ABILITY_1':1,'FRONTIER_ABILITY_2':2,'FRONTIER_ABILITY_HIDDEN':0}.get(fields.get('ability'),1)
            packed.append(struct.pack('<6H16B',mon,held,*attacks,*iv,*ev,nature,slot,flags,tier))
    packed=list(dict.fromkeys(packed))
    assert len(packed)>1000
    counts=[sum(row[-1]==tier for row in packed) for tier in range(4)]
    (Path(__file__).parent/'tiers.inc').write_text(''.join(f'    {{ {sum(counts[:tier])}, {size} }},\n' for tier,size in enumerate(counts)))
    (Path(__file__).parent/'0850_spreads.bin').write_bytes(b''.join(packed))
    forms = sum(bool((row[-2] >> 2) & 31) for row in packed)
    gems = sum(629 <= int.from_bytes(row[2:4], 'little') <= 646 for row in packed)
    print(f'{len(packed)} sets, {len({row[:2] for row in packed})} species, {forms} alternate forms, {gems} Gem sets, {invalid_stats} invalid stat spreads, {outside_roster} outside the supported roster, {placeholders} empty placeholders')
if __name__=='__main__':
    main(Path(sys.argv[1]))
