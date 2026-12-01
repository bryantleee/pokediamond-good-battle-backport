"""Refresh and build the regional and selectable-form personal and learnset records."""
import json
import re
import sys
from collections import defaultdict
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

DIRECTORY = Path(__file__).resolve().parent
sys.path.insert(0, str(DIRECTORY.parent))
from species.data import ROOT, species_moves
from species.import_species import records, fields
from mega.alternate import extra_forms, label, BASE_LABELS


def refresh(dpe, cfru, sprites, gfx, offset, import_sprites):
    stats = records((dpe / "src/Base_Stats.c").read_text())
    roster = {}
    for key in stats:
        if key.endswith(("_A", "_G")) and key != "UNOWN_G":
            base = key[:-2]
            roster[key] = (base, 2 if key == "MEOWTH_G" else 1,
                           3 if base == "MEOWTH" else 1 if key.endswith("_A") else 2)
    for i, cap in enumerate(("ORIGINAL","HOENN","SINNOH","UNOVA","KALOS","ALOLA","PARTNER"), 1):
        roster["PIKACHU_CAP_" + cap] = ("PIKACHU",i,4)
    roster["TOXTRICITY_LOW_KEY"] = ("TOXTRICITY",1,5)
    roster["URSHIFU_RAPID"] = ("URSHIFU",1,6)
    extra_forms(dpe,roster,stats)
    learn = (dpe / "src/Learnsets.c").read_text() + (cfru / "src/Tables/level_up_learnsets.c").read_text()
    learn = re.sub(r"//[^\n]*", "", learn)
    tables = dict(re.findall(r"static const struct LevelUpMove (\w+)\[\] = \{(.*?)\};", learn, re.S))
    move_table = dict(re.findall(r"\[SPECIES_(\w+)\]\s*=\s*(\w+)",learn))
    evolution = records(re.sub(r"/\*.*?\*/", "", (dpe / "src/Evolution Table.c").read_text(), flags=re.S))
    icons = dict(re.findall(r"\[SPECIES_(\w+)\]\s*=\s*(\w+)Tiles",(dpe / "src/Icon_Table.c").read_text()))
    available = {k.replace("_",""): k for k in re.findall(r"^#define (ABILITY_\w+)\s+\d+", (ROOT/"include/constants/abilities.h").read_text(), re.M)}
    available["ABILITYGULPMISSLE"] = "ABILITY_GULP_MISSILE"
    machine_moves = ["FOCUS_PUNCH", *re.findall(r"MOVE_(\w+),", (ROOT/"arm9/src/itemtool.c").read_text().split("MOVE_FOCUS_PUNCH",1)[1])[:99]]
    learnable = defaultdict(set)
    for file in (dpe / "src/tm_compatibility").glob("*.txt"):
        move = re.sub("[^A-Z0-9]","",file.stem.split(" - ")[-1].upper())
        for key in file.read_text().splitlines()[1:]:
            learnable[key.strip()].add(move)
    import io
    from PIL import Image
    sys.path.insert(0, str(DIRECTORY.parent/"species"))
    from resources import icon, icon_colors
    colors, palettes = icon_colors(), []
    labels = ["Choose a party Pokémon.","Choose its form.","The Pokémon is ready!","This Pokémon has no selectable form.","Standard"]
    forms, evos, personal = [], [], []
    with ZipFile(DIRECTORY/"regional_icons.zip", "w") as archive:
        for i, (key,(base,form,group)) in enumerate(roster.items()):
            import_sprites(dpe,sprites,offset+i,"SPECIES_"+key)
            gfx.append(f"FORM_GRAPHICS(SPECIES_{base}, {form}, {offset+i})")
            info = ZipInfo(f"{i:02}.png")
            info.compress_type = ZIP_DEFLATED
            artwork = (dpe / "graphics/pokeicon" / (icons[key]+".png")).read_bytes()
            archive.writestr(info,artwork)
            palette,_ = icon(Image.open(io.BytesIO(artwork)),colors,b"")
            palettes.append(str(palette))
            values=fields(stats[key])
            hidden=available[values["hiddenAbility"].replace("_","")]
            base_label, form_label = BASE_LABELS.get(base,"Standard"), label(base,key,group)
            for msg in (base_label,form_label):
                if msg not in labels: labels.append(msg)
            forms.append(f"REGIONAL_FORM(SPECIES_{base}, {form}, {group}, {hidden}, {labels.index(base_label)}, {labels.index(form_label)})")
            moves = [(int(level),move) for level,move in re.findall(r"LEVEL_UP_MOVE\(\s*(\d+)\s*,\s*MOVE_(\w+)\)",tables[move_table[key]])]
            raw = {key2:int(values[donor]) for key2,donor in (("hp","baseHP"),("atk","baseAttack"),("def","baseDefense"),("speed","baseSpeed"),("spatk","baseSpAttack"),("spdef","baseSpDefense"),("catchRate","catchRate"),("expYield","expYield"),("eggCycles","eggCycles"),("friendship","friendship"))}
            raw["types"] = [values["type1"],values["type2"]]
            raw["abilities"] = [available[values[k].replace("_","")] for k in ("ability1","ability2")]
            raw.update(zip(("hp_yield","atk_yield","def_yield","speed_yield","spatk_yield","spdef_yield"),
                           (int(values["evYield_"+k]) for k in ("HP","Attack","Defense","Speed","SpAttack","SpDefense"))))
            machines = [j for j,m in enumerate(machine_moves,1) if m.replace("_","") in learnable[key]]
            raw["tms"],raw["hms"] = [j for j in machines if j<=92], [j-92 for j in machines if j>92]
            personal.append({"key":key,"species":base,"personal":raw,"level":moves})
            for method,param,dest in re.findall(r"\{(EVO_\w+),\s*(\w+),\s*SPECIES_(\w+),", evolution.get(key,"")):
                if method in ("EVO_MEGA", "EVO_GIGANTAMAX"): continue
                target, target_form, _ = roster.get(dest,(dest,0,0))
                method={"EVO_ITEM":"EVO_STONE","EVO_MOVE":"EVO_HAS_MOVE"}.get(method,method)
                evos.append(f"REGIONAL_EVOLUTION(SPECIES_{base}, {form}, {method}, {param}, SPECIES_{target}, {target_form})")
    (DIRECTORY/"regional_palettes.inc").write_text(", ".join(palettes)+"\n")
    assert len(forms) == 174
    from xml.etree import ElementTree as ET
    bank=ET.Element("body",language="English")
    for i,msg in enumerate(labels):
        row=ET.SubElement(bank,"row",id=f"narc_0624_{i:05}",index=str(i))
        ET.SubElement(row,"attribute",name="window_context_name").text="used"
        ET.SubElement(row,"language",name="English").text=msg
    ET.indent(bank)
    ET.ElementTree(bank).write(DIRECTORY/"0624.gmm",encoding="utf-8",xml_declaration=True)
    for name,lines in (("regional.inc",forms),("regional_evolutions.inc",evos)):
        (DIRECTORY/name).write_text("\n".join(lines)+"\n")
    (DIRECTORY/"regional.jsonl").write_text("".join(json.dumps(row,separators=(",",":"))+"\n" for row in personal))


def form_catalog():
    return [json.loads(line) for line in (DIRECTORY/"regional.jsonl").read_text().splitlines()]


def append_form_personal(table):
    by_name = {r["species"]:r for r in table}
    for form in form_catalog():
        table.append(dict(by_name[form["species"]], **form["personal"], species=form["key"]))


def append_form_learnsets(table):
    supported = species_moves()
    from species.hisui_moves import FORMS, key, level_moves
    hisui={key(base,2 if base=="BASCULIN" else 1):(base,2 if base=="BASCULIN" else 1) for base in FORMS}
    for form in form_catalog():
        if form["key"] in hisui:
            table.append({"species":form["key"],"moves":level_moves(*hisui[form["key"]])})
            continue
        moves=[{"level":level,"move":supported[move]} for level,move in sorted(form["level"],key=lambda e:e[0]) if move in supported]
        if not 0 < len(moves) <= 50: raise ValueError(form["key"])
        table.append({"species":form["key"], "moves":moves})
