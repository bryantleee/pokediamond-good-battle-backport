"""Build retail-format NARC members for species that are new to Diamond."""
import io
import json
import xml.etree.ElementTree as ET
import re
import struct
import sys
from pathlib import Path
from zipfile import ZipFile

from PIL import Image
if __package__:
    from .data import FIRST, ROOT, catalog
else:
    from data import FIRST, ROOT, catalog

sys.path.insert(0, str(ROOT / "backport"))
from mega.graphics import characters, palette


def members(base):
    if base[:4] != b"NARC" or base[16:20] != b"BTAF":
        raise ValueError("Invalid Diamond NARC")
    count = struct.unpack_from("<H", base, 24)[0]
    fnt = 16 + struct.unpack_from("<I", base, 20)[0]
    image = fnt + struct.unpack_from("<I", base, fnt + 4)[0] + 8
    return [base[image+a:image+b] for a,b in struct.iter_unpack("<II", base[28:28+count*8])], base[fnt:image-8]


def write_archive(output, files, directory):
    payload = bytearray()
    offsets = []
    for file in files:
        offsets.append(struct.pack("<II",len(payload),len(payload)+len(file)))
        payload.extend(file)
        payload.extend(b"\xff" * (-len(payload)%4))
    fat = struct.pack("<4sII",b"BTAF",12+len(offsets)*8,len(files)) + b"".join(offsets)
    image = struct.pack("<4sI",b"GMIF",8+len(payload)) + payload
    size = 16 + len(fat)+len(directory)+len(image)
    output.write_bytes(struct.pack("<4sHHIHH", b"NARC",0xFFFE,0x100,size,16,3)+fat+directory+image)


def icon(sprite, ds_palette, header):
    # Diamond draws icons from three shared 16-color palettes. Pick the palette
    # with the smallest pixel-weighted color error, reserving index 0 for transparency.
    colors = sprite.getpalette()
    histogram = sprite.histogram()
    candidates = []
    for bank in range(3):
        dst = ds_palette[bank*16:(bank+1)*16]
        mapping = [0]
        loss = 0
        for index in range(1,16):
            rgb = colors[index*3:index*3+3]
            scores = [sum((a-b)**2 for a,b in zip(rgb,color)) for color in dst[1:]]
            best = min(range(15),key=scores.__getitem__)
            mapping.append(best+1)
            loss += histogram[index]*scores[best]
        candidates.append((loss,bank,mapping))
    _,bank,mapping = min(candidates)
    pixels = sprite.load()
    tiles = [mapping[pixels[x+i,y+j]] for y in range(0,64,8) for x in range(0,32,8) for j in range(8) for i in range(8)]
    return bank,header + bytes(a | b<<4 for a,b in zip(tiles[::2],tiles[1::2]))


def icon_colors():
    raw = (ROOT/"files/poketool/icongra/poke_icon/narc_0000.NCLR").read_bytes()[40:40+3*32]
    return [tuple(((v>>shift)&31)*255//31 for shift in (0,5,10)) for v, in struct.iter_unpack("<H",raw)]


def footprint(graphics, mask):
    # The upper eight rows occupy the second row of tiles in Diamond's NCGR.
    # The right two tiles of each row carry the sprite's palette padding.
    result = bytearray(graphics)
    for y in range(16):
        tile_y = (y + 8) % 16
        for x in range(0, 16, 2):
            bits = mask[y * 2 + x // 8] >> (x % 8)
            offset = 48 + (tile_y // 8 * 4 + x // 8) * 32 + (tile_y % 8) * 4 + (x % 8) // 2
            result[offset] = ((bits & 1) << 2) | ((bits & 2) << 5)
    # The Pokédex loader expects an LZ10 member. A zero group flag stores
    # the following eight bytes verbatim.
    return struct.pack("<I", len(result) << 8 | 0x10) + b"".join(
        b"\0" + result[i:i+8] for i in range(0,len(result),8))


def evolved_records():
    ids = {s.removeprefix("SPECIES_"): int(n) for s,n in re.findall(r"^#define (SPECIES_\w+)\s+(\d+)",(ROOT/"include/constants/species.h").read_text(),re.M)}
    ids.update({r["source"]:r["dex"]+8 for r in catalog()})
    ids.update({alias: ids[base] for alias, base in (
        ("MEOWSTIC_FEMALE", "MEOWSTIC"), ("LYCANROC_N", "LYCANROC"),
        ("TOXTRICITY_LOW_KEY", "TOXTRICITY"), ("URSHIFU_RAPID", "URSHIFU_SINGLE"))})
    methods = {name:i for i,name in enumerate(re.findall(r"\b(EVO_\w+)",(ROOT/"include/constants/pokemon.h").read_text().split("EVO_NONE = 0")[1].split("};")[0]),1)}
    methods.update(EVO_ITEM=methods["EVO_STONE"],EVO_FEMALE_LEVEL=methods["EVO_LEVEL_FEMALE"],EVO_MALE_LEVEL=methods["EVO_LEVEL_MALE"],EVO_MOVE=methods["EVO_HAS_MOVE"])
    items = {s.replace("_",""):int(n) for s,n in re.findall(r"^#define (ITEM_\w+)\s+(\d+)", (ROOT/"include/constants/items.h").read_text(), re.M)}
    methods.update(EVO_LEVEL_CASCOON=methods["EVO_LEVEL_PID_HI"], EVO_LEVEL_SILCOON=methods["EVO_LEVEL_PID_LO"])
    for name, value in re.findall(r"BATTLE_ITEM\((\w+), (\d+),", (ROOT / "backport/battle_items.inc").read_text()):
        items[("ITEM_"+name).replace("_", "")] = int(value)
    from new_moves import entries
    base_moves = {r["name"].replace("_",""):i for i,r in enumerate(json.loads((ROOT/"files/poketool/waza/waza_tbl.json").read_text())["waza_tbl"])}
    base_moves.update({("MOVE"+r["symbol"]).replace("_",""):i for i,r in entries()})
    result = {}
    parent = {}
    for row in catalog():
        evolutions = []
        for method,param,target,extra in row["evolution"]:
            if target not in ids or method in ("EVO_MEGA","EVO_GIGANTAMAX"):
                continue
            parent.setdefault(ids[target],row["dex"]+8)
            parameter = int(param) if param.isdigit() else (items | base_moves).get(param.replace("_",""))
            if method == "EVO_TYPE_IN_PARTY" and extra == "TYPE_DARK":
                parameter = int(param) | (17 << 8)
            elif method == "EVO_MAP":
                # Map the Kanto magnetic and icy locations to Diamond's equivalent signals.
                method = {"MAPSEC_POWER_PLANT": "EVO_CORONET", "MAPSEC_ICEFALL_CAVE": "EVO_ROUTE217"}.get(param, "")
                parameter = 0
            if method in methods and parameter is not None:
                evolutions.append(struct.pack("<HHH",methods[method],parameter,ids[target]))
        result[row["dex"]+8]=b"".join(evolutions).ljust(44,b"\0")
    # These cross-generation lines evolve through native field/battle checks.
    for child,ancestor in (("WYRDEER","STANTLER"),("KLEAVOR","SCYTHER"),("URSALUNA","TEDDIURSA"),
                           ("BASCULEGION_M","BASCULIN_RED"),("SNEASLER","SNEASEL"),("OVERQWIL","QWILFISH")):
        parent[ids[child]]=ids[ancestor]
    return result,parent


def generate(kind, base, output, personal_path=None):
    if kind=="pms":
        _, parents = evolved_records()
        data=bytearray(base)
        data.extend(bytes(2*FIRST-len(data)))
        for row in catalog():
            root=row["dex"]+8
            while root in parents: root=parents[root]
            data.extend(struct.pack("<H",root))
        output.write_bytes(data)
        return
    if kind == "iconpal":
        files = []
        directory = b""
    else:
        files,directory=members(base)
    count=len(catalog())
    if kind in ("pokegra","poke_icon","iconpal"):
        with ZipFile(Path(__file__).with_name("sprites.zip")) as sprites:
            def sprite(row,face):
                return Image.open(io.BytesIO(sprites.read(f'{row["dex"]}_{face}.png')))
            if kind=="pokegra":
                ch,pl = files[0][:48],files[4][:40]
                files += files[:6]*(FIRST-len(files)//6)
                for row in catalog():
                    front,back = sprite(row,"front"),sprite(row,"back")
                    f,b = characters(front,ch),characters(back,ch)
                    files.extend((b,b,f,f,palette(front,pl),palette(back,pl)))
            else:
                colors=icon_colors()
                header=files[7][:48] if files else b""
                pals=[]
                for row in catalog():
                    bank,graphics=icon(sprite(row,"icon"),colors,header)
                    files.append(graphics)
                    pals.append(str(bank))
                if kind=="poke_icon":
                    with ZipFile(ROOT / "backport/mega/regional_icons.zip") as forms:
                        for member in sorted(forms.namelist(),key=lambda n:int(Path(n).stem)):
                            sprite_data = Image.open(io.BytesIO(forms.read(member)))
                            _, graphics = icon(sprite_data, colors, header)
                            files.append(graphics)
                if kind=="iconpal":
                    output.write_text(", ".join(pals)+"\n")
                    return
    elif kind=="evo":
        records,_=evolved_records()
        files.extend([bytes(44)]*(FIRST-len(files)))
        files.extend(records[k] for k in sorted(records))
    elif kind=="zukan_data":
        for slot in range(11):
            stride = len(files[slot]) // 494
            files[slot] += files[slot][:stride] * (FIRST-494)
            for row in catalog():
                if slot in (0,1):
                    value = row["height"] if slot==0 else row["weight"]
                    files[slot] += struct.pack("<I",value)
                else:
                    files[slot] += files[slot][:stride]
        all_species = list(range(1, 494)) + list(range(FIRST, FIRST+count))
        names = {i: row.find("language").text for i, row in enumerate(
            ET.parse(ROOT/"files/msgdata/msg/narc_0362.gmm").getroot().findall("row"))}
        names.update({row["dex"]+8:row["name"].upper() for row in catalog()})
        ordered = {11: all_species, 13: sorted(all_species,key=lambda s:(names[s],s))}
        for slot, metric, sign in [(14,1,-1),(15,1,1),(16,0,-1),(17,0,1)]:
            ordered[slot] = sorted(all_species,key=lambda s:(sign*struct.unpack_from("<I",files[metric],4*s)[0],s))
        for i,group in enumerate(("ABC","DEF","GHI","JKL","MNO","PQR","STU","VWX","YZ"),18):
            ordered[i] = [s for s in ordered[13] if names[s][0] in group]
        types = ("NORMAL","FIGHTING","FLYING","POISON","GROUND","ROCK","BUG","GHOST","STEEL",
                 "FIRE","WATER","GRASS","ELECTRIC","PSYCHIC","ICE","DRAGON","DARK","FAIRY")
        personal = json.loads(personal_path.read_text())["baseStats"]
        # 44–57 are native body-shape filters. Append Fairy after them and
        # rebuild the original filters too, accounting for retyped Sinnoh species.
        files.append(b"")
        for slot, name in zip((*range(27,44),58),types):
            ordered[slot] = [s for s in all_species if "TYPE_"+name in personal[s]["types"]]
        for i,shape in enumerate((8,12,6,2,13,9,14,5,4,7,10,3,1,11),44):
            old = [s for s, in struct.iter_unpack("<H",files[i])]
            ordered[i] = old + [r["dex"]+8 for r in catalog() if r["shape"]==shape]
        for i, order in ordered.items():
            files[i] = struct.pack("<"+"H"*len(order),*order)
    elif kind=="pokefoot":
        masks = Path(__file__).with_name("footprints.bin").read_bytes()
        if len(masks) != 32 * count:
            raise ValueError("Footprint count differs from the species catalog")
        template = (ROOT / "files/poketool/pokefoot/pokefoot/narc_0003.NCGR").read_bytes()
        files.extend([files[3]] * (FIRST+3-len(files)))
        files.extend(footprint(template, masks[i:i+32]) for i in range(0,len(masks),32))
    elif kind=="height":
        files.extend([b"\0"]*(4*(FIRST+count)-len(files)))
    elif kind in ("pokeanm","poke_shadow","poke_shadow_ofx","poke_yofs"):
        stride = 28 if kind=="pokeanm" else 1
        # Entry zero's 0x55 sprite/shadow offsets are retail sentinels.
        # Applying them to real opponents places their front sprites offscreen.
        default = files[0][:stride] if kind in ("pokeanm", "poke_shadow") else bytes(stride)
        files[0] += default * ((FIRST + count) - len(files[0]) // stride)
    else:
        raise ValueError(kind)
    write_archive(output,files,directory)


if __name__=="__main__":
    kind,source,out,*extra=sys.argv[1:]
    generate(kind,Path(source).read_bytes() if source!="-" else b"",Path(out),*(Path(name) for name in extra))
