"""Map the remaining representable DPE alternate forms onto Diamond's five-bit form field."""
import re
from collections import defaultdict

# Diamond supplies these natively or the battle gimmick importer owns them.
EXISTING = set("UNOWN DEOXYS BURMY WORMADAM CHERRIM SHELLOS GASTRODON HIPPOPOTAS HIPPOWDON SILVALLY MIMIKYU NECROZMA KYUREM CALYREX DARMANITAN TOXTRICITY URSHIFU".split())
GENDER = {"UNFEZANT","FRILLISH","JELLICENT","PYROAR","MEOWSTIC","INDEEDEE"}
BATTLE = set("AEGISLASH MELOETTA GRENINJA WISHIWASHI CRAMORANT EISCUE MORPEKO".split())
HELD = {"GENESECT","GIRATINA","ARCEUS","ZACIAN","ZAMAZENTA"}
NAMES = {"ASHGRENINJA":"Ash-Greninja","SHAYMIN_SKY":"Sky Forme","GIRATINA_ORIGIN":"Origin Forme","BASCULIN_BLUE":"Blue Stripe",
         "ORICORIO_Y":"Pom-Pom Style","ORICORIO_P":"Pa’u Style","ORICORIO_S":"Sensu Style",
         "LYCANROC_N":"Midnight Form","ZYGARDE_10":"10% Forme","FURFROU_PHAROAH":"Pharaoh Trim",
         "MAGEARNA_P":"Original Color","ALCREMIE_BERRY":"Berry Sweet","SINISTEA_CHIPPED":"Antique Form",
         "POLTEAGEIST_CHIPPED":"Antique Form","PUMPKABOO_M":"Medium","GOURGEIST_M":"Medium",
         "PUMPKABOO_L":"Large","GOURGEIST_L":"Large","PUMPKABOO_XL":"Super Size","GOURGEIST_XL":"Super Size"}
BASE_LABELS = {"PIKACHU":"No cap","TOXTRICITY":"Amped Form","URSHIFU":"Single Strike Style","ROTOM":"Rotom",
    "ORICORIO":"Baile Style","LYCANROC":"Midday Form","ZYGARDE":"50% Forme","HOOPA":"Confined",
    "BASCULIN":"Red Stripe","DEERLING":"Spring","SAWSBUCK":"Spring","FLABEBE":"Red Flower",
    "FLOETTE":"Red Flower","FLORGES":"Red Flower","GOURGEIST":"Small","PUMPKABOO":"Small",
    "VIVILLON":"Meadow","FURFROU":"Natural","MINIOR":"Meteor","ALCREMIE":"Strawberry Sweet"}


def extra_forms(dpe,roster,stats):
    groups=defaultdict(list)
    for name,national in re.findall(r"\[SPECIES_(\w+) - 1\] = NATIONAL_DEX_(\w+)",(dpe/"src/Species_To_Pokdex_Table.c").read_text()):
        groups[national].append(name)
    for base, variants in groups.items():
        if base in EXISTING: continue
        form = max((e[1] for e in roster.values() if e[0]==base),default=0)
        for name in variants[1:]:
            if name not in stats or name=="SHADOW_WARRIOR" or name in roster: continue
            if re.search(r"_(?:GIGA|PRIMAL|MEGA(?:_[XY])?|[AG])$",name): continue
            if base=="ARCEUS" and name!="ARCEUS_FAIRY": continue
            form = 23 if name=="ARCEUS_FAIRY" else form + 1
            assert form < 26
            menu = 7
            if base in BATTLE|HELD|GENDER or name in ("ZYGARDE_COMPLETE","KELDEO_RESOLUTE","XERNEAS_NATURAL"): menu=0
            roster[name] = (base,form,menu)


def label(base,key,group):
    if group in (1,2,3):return "Alolan" if key.endswith("_A") else "Galarian"
    if "_CAP_" in key:return key.split("_CAP_")[1].title() + " Cap"
    if group==5:return "Low Key Form"
    if group==6:return "Rapid Strike Style"
    return NAMES.get(key,key.removeprefix(base+"_").replace("_"," ").title())
