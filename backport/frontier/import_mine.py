"""Build Diamond's Battle Mine tier flags from the pinned CFRU tables."""
import json
import re
import sys
from pathlib import Path
from import_spreads import ROOT, species_forms, symbols

FLAGS = ("smogonOUBan","smogonOUDoublesBan","smogonCamomonsBan","smogonBenjaminButterfreeBan",
         "smogonLittleCup","smogonScalemonsBan","smogon350CupBan","smogonAverageMonsBan","goodForUbers","badForUbers")
TABLES = ("gSmogonOU_ItemBanList","gSmogonOUDoubles_ItemBanList","gSmogonLittleCup_ItemBanList",
          "gSmogonScalemons_ItemBanList","gSmogon350Cup_ItemBanList","gSmogonAverageMons_ItemBanList",
          "gSmogonOU_AbilityBanList","gSmogonOUDoubles_AbilityBanList","gSmogonScalemons_AbilityBanList",
          "gSmogon350Cup_AbilityBanList","gSmogonAverageMons_AbilityBanList",
          "gSmogon_MoveBanList","gSmogonOUDoubles_MoveBanList","gSmogonLittleCup_MoveBanList")


def refresh(donor):
    directory = Path(__file__).parent
    species = symbols("SPECIES",["include/constants/species.h","include/constants/cfru_species.h"])
    forms = species_forms()
    types = symbols("TYPE",["include/constants/pokemon.h"])
    for name,number in types.items():
        forms["ARCEUS_"+name] = ("ARCEUS",number)
    forms["ARCEUS_FIGHT"] = ("ARCEUS",types["FIGHTING"])
    forms["ARCEUS_FAIRY"] = ("ARCEUS",types["FAIRY"])
    forms["SHELLOS_EAST"] = ("SHELLOS",1)
    forms["URSHIFU_SINGLE_STRIKE"] = ("URSHIFU",0)
    forms["GIRATINA_ORIGIN"] = ("GIRATINA",1)
    forms["SHAYMIN_SKY"] = ("SHAYMIN",1)
    data = json.loads((donor/"assembly/data/species_tables.json").read_text())
    flags = {}
    for bit,flag in enumerate(FLAGS):
        for raw in data[flag]:
            name = raw.removeprefix("SPECIES_")
            base,form = forms.get(name,(name,0))
            if base.replace("_","") not in species:
                raise ValueError((flag,name))
            key = species[base.replace("_","")]*32+form
            flags[key] = flags.get(key,0) | (1<<bit)
    (directory/"mine_species.inc").write_text("".join(f"    {{ {key}, 0x{value:03x} }},\n" for key,value in sorted(flags.items())))
    source = (donor/"src/Tables/pokemon_tables.c").read_text()
    tables = []
    for table in TABLES:
        body = source.split(" "+table+"[] =",1)[1].split("};",1)[0]
        body = re.sub(r"#ifdef OLD_SOUL_DEW_EFFECT.*?#endif","",body,flags=re.S)
        entries = re.findall(r"\b(?:ITEM|MOVE|ABILITY)_[A-Z0-9_]+",body)
        entries = [e for e in entries if not e.endswith("_TERMIN") and e != "ABILITY_PUREPOWER"] + (["ABILITY_PUREPOWER"] if "ABILITY_PUREPOWER," in body else [])
        names = {}
        for file in ("include/constants/items.h","include/constants/moves.h","include/constants/abilities.h"):
            names.update({m.replace("_",""):m for m in re.findall(r"#define ((?:MOVE|ABILITY|ITEM)_\w+)",(ROOT/file).read_text())})
        for file in ("backport/mega/items.inc","backport/battle_items.inc"):
            names.update({("ITEM"+m).replace("_",""):"ITEM_"+m for m in re.findall(r"_ITEM\((\w+),",(ROOT/file).read_text())})
        tables.append("static const u16 "+table+"[] = { "+", ".join(names[n.replace("_","")] for n in dict.fromkeys(entries))+" };\n")
    (directory/"mine_bans.inc").write_text("".join(tables))


if __name__ == "__main__":
    refresh(Path(sys.argv[1]))
