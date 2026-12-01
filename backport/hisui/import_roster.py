"""Append the Legends: Arceus species and forms used by the CFRU Frontier roster."""
import csv
import io
import json
import re
import struct
import subprocess
import sys
import wave
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile, ZIP_DEFLATED, ZipInfo
from PIL import Image

BACKPORT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BACKPORT))
from species.hisui_moves import BASES, FORMS, SPECIAL, catalog
from species.resources import icon, icon_colors
from species.import_species import records

BASE_DIR = BACKPORT / "species"
FORM_DIR = BACKPORT / "mega"
DPE_BASES = 405
DPE_FORMS = 174
DPE_GRAPHICS = 285


def update_zip(path, additions):
    with ZipFile(path) as source:
        data = {name:source.read(name) for name in source.namelist()}
    data.update(additions)
    with ZipFile(path,"w") as out:
        for name,raw in data.items():
            out.writestr(ZipInfo(name),raw,ZIP_DEFLATED)


def write_rows(path, existing, additions):
    old = path.read_text().splitlines()[:existing]
    path.write_text("\n".join(old + additions) + "\n")


def write_json(path, existing, rows):
    write_rows(path,existing,[json.dumps(r,ensure_ascii=False,separators=(",",":")) for r in rows])


def convert_cry(source, number):
    # hg-engine's SDAT reserves 50 indices between Arceus and Victini.
    name = f"sound/cries/{number+50}.wav"
    if (source/name).is_file():
        raw = (source/name).read_bytes()
    else:
        raw = subprocess.check_output(["git","-C",source,"show","HEAD:"+name])
    with wave.open(io.BytesIO(raw)) as wav:
        if wav.getsampwidth()!=2 or wav.getnchannels()!=1:
            raise ValueError(name)
        rate = wav.getframerate()
        samples = bytes((sample+32768)>>8 for sample, in struct.iter_unpack("<h",wav.readframes(wav.getnframes())))
    result = io.BytesIO()
    with wave.open(result,"wb") as wav:
        wav.setparams((1,1,rate,0,"NONE","not compressed"))
        wav.writeframes(samples)
    return result.getvalue()


def refresh(source, shape_csv):
    stats = records((source/"data/Species.c").read_text())
    hidden = dict(re.findall(r"\[SPECIES_(\w+)\s*\]\s*= (ABILITY_\w+)",(source/"data/HiddenAbilityTable.c").read_text()))
    experience = dict(re.findall(r"\[SPECIES_(\w+)\s*\]\s*= (\d+)",(source/"data/BaseExperienceTable.c").read_text()))
    with shape_csv.open(newline="") as file:
        shapes = {int(row["id"]):row for row in csv.DictReader(file)}
    ids = {}
    for path in (BACKPORT.parent/"include/constants/species.h",BACKPORT.parent/"include/constants/cfru_species.h"):
        ids.update({key:int(num) for key,num in re.findall(r"^#define SPECIES_(\w+)\s+(\d+)",path.read_text(),re.M)})
    machine_names = ["FOCUS_PUNCH",*re.findall(r"MOVE_(\w+),",(BACKPORT.parent/"arm9/src/itemtool.c").read_text().split("MOVE_FOCUS_PUNCH",1)[1])[:99]]
    all_moves = catalog()
    form_rows,base_rows,base_shapes,base_pals,form_pals,entries,graphics = [],[],[],[],[],[],[]
    sprites,form_sprites,icons,cries = {},{},{},{}
    colors = icon_colors()
    labels = ET.parse(FORM_DIR/"0624.gmm").getroot()
    def label(text):
        for i,row in enumerate(labels):
            if row.find("language").text==text: return i
        i=len(labels)
        row=ET.SubElement(labels,"row",id=f"narc_0624_{i:05}",index=str(i))
        ET.SubElement(row,"attribute",name="window_context_name").text="used"
        ET.SubElement(row,"language",name="English").text=text
        return i
    for base, form in [(base,0) for base in BASES]+[(base,2 if base=="BASCULIN" else 1) for base in FORMS]:
        key = SPECIAL.get(base,base+"_H") if form else base
        if form and base=="BASCULIN":
            donor="BASCULIN_WHITE_STRIPED"
        elif form and key=="BASCULEGION_F":
            donor="BASCULEGION_FEMALE"
        else:
            donor=key.removesuffix("_H")+"_HISUIAN" if key.endswith("_H") else key
        data = stats[donor]
        def group(name):
            return re.search(r"\."+name+r"\s*=\s*\{([^}]*)\}",data)[1]
        def value(name,body=data):
            return re.search(r"\."+name+r"\s*=\s*([^,\n]+),",body)[1]
        level = [[n,move.replace("_","")] for n,move in all_moves[key]["level"]]
        machines = [i for i,move in enumerate(machine_names,1) if move in all_moves[key]["machines"]]
        types = re.findall(r"TYPE_\w+",group("types"))
        abilities = re.findall(r"ABILITY_\w+",group("abilities"))+[hidden[donor]]
        # Store this later ability in a species-qualified one-byte field.
        abilities = ["ABILITY_TOUGH_CLAWS" if a=="ABILITY_SHARPNESS" else a for a in abilities]
        st = [int(value(name,group("baseStats"))) for name in ("hp","attack","defense","speed","spAttack","spDefense")]
        ev = [int(value(name,group("evYields"))) for name in ("hp","attack","defense","speed","spAttack","spDefense")]
        number = ids[base]-(8 if ids[base]>=502 else 0)
        shape = shapes[number]
        folder=source/"data/graphics/sprites"/donor.lower()
        facing={face:next(p.read_bytes() for p in (folder/"male"/(face+".png"),folder/"female"/(face+".png")) if p.is_file() and p.stat().st_size)
                for face in ("front","back")}
        raw_icon=(folder/"icon.png").read_bytes()
        bank,_=icon(Image.open(io.BytesIO(raw_icon)),colors,b"")
        if not form:
            row = dict(category=value("classification").strip('"').removesuffix(" Pokémon"),dex=number,symbol=base,
                       source="BASCULEGION_M" if base=="BASCULEGION" else base,name=shape["identifier"].capitalize(),
                       hp=st[0],atk=st[1],defense=st[2],speed=st[3],spatk=st[4],spdef=st[5],types=types,
                       catch=int(shape["capture_rate"]),exp=min(255,int(experience[donor])),ev=ev,
                       items=[value("common"),value("rare")],gender=f'PERCENT_FEMALE({12.5*int(shape["gender_rate"]):g})',
                       cycles=int(shape["hatch_counter"]),friendship=int(shape["base_happiness"]),growth=value("expRate"),
                       groups=re.findall(r"EGG_GROUP_\w+",group("eggGroups")),abilities=abilities,machines=machines,
                       level=level,evolution=[],height=int(value("heightDecimetres")),weight=int(value("weightHectograms")),
                       entry=re.search(r'\.pokedexEntry = "([^"]+)"',data)[1].replace(r"\\n",r"\n").replace("'", "’"))
            base_rows.append(row)
            base_shapes.append(f'{number},{shape["color_id"]},{shape["shape_id"]}')
            base_pals.append(str(bank))
            sprites.update({f"{number}_{face}.png":raw for face,raw in facing.items()})
            sprites[f"{number}_icon.png"]=raw_icon
            cries[f"{number}.wav"]=convert_cry(source,number)
        else:
            personal = dict(hp=st[0],atk=st[1],speed=st[3],spatk=st[4],spdef=st[5],
                            types=types,catchRate=int(value("catchRate")),expYield=min(255,int(experience[donor])),
                            eggCycles=int(shape["hatch_counter"]),friendship=int(shape["base_happiness"]),abilities=abilities[:2],
                            tms=[i for i in machines if i<=92],hms=[i-92 for i in machines if i>92])
            personal["def"]=st[2]
            personal.update(zip(("hp_yield","atk_yield","def_yield","speed_yield","spatk_yield","spdef_yield"),ev))
            form_no = DPE_FORMS+len(form_rows)
            gfx_no = DPE_GRAPHICS+len(form_rows)
            form_rows.append(dict(key=key,species=base,personal=personal,level=level))
            group_id,description = (0,"Female") if key=="BASCULEGION_F" else (7,{"ENAMORUS_THERIAN":"Therian Forme","DIALGA_ORIGIN":"Origin Forme","PALKIA_ORIGIN":"Origin Forme","BASCULIN_H":"White Stripe"}.get(key,"Hisuian"))
            base_label={"BASCULIN":"Red Stripe","ENAMORUS":"Incarnate Forme"}.get(base,"Standard")
            entries.append(f"REGIONAL_FORM(SPECIES_{base}, {form}, {group_id}, {abilities[2]}, {label(base_label)}, {label(description)})")
            graphics.append(f"FORM_GRAPHICS(SPECIES_{base}, {form}, {gfx_no})")
            icons[f"{form_no:02}.png"]=raw_icon
            form_sprites.update({f"{gfx_no}_{face}.png":raw for face,raw in facing.items()})
            form_pals.append(str(bank))
    write_json(BASE_DIR/"species.jsonl",DPE_BASES,base_rows)
    write_rows(BASE_DIR/"shapes.csv",DPE_BASES+1,base_shapes)
    write_json(FORM_DIR/"regional.jsonl",DPE_FORMS,form_rows)
    write_rows(FORM_DIR/"regional.inc",DPE_FORMS,entries)
    write_rows(FORM_DIR/"other_forms.inc",DPE_GRAPHICS-50,graphics)
    for path,count,extra in [(BASE_DIR/"icon_palettes.inc",DPE_BASES,base_pals),(FORM_DIR/"regional_palettes.inc",DPE_FORMS,form_pals)]:
        old=path.read_text().strip().split(", ")[:count]
        path.write_text(", ".join(old+extra)+"\n")
    ET.indent(labels)
    ET.ElementTree(labels).write(FORM_DIR/"0624.gmm",encoding="utf-8",xml_declaration=True)
    update_zip(BASE_DIR/"sprites.zip",sprites)
    update_zip(BASE_DIR/"cries.zip",cries)
    update_zip(FORM_DIR/"sprites.zip",form_sprites)
    update_zip(FORM_DIR/"regional_icons.zip",icons)


if __name__=="__main__":
    refresh(*map(Path,sys.argv[1:]))
