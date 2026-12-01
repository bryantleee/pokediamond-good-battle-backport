"""Normalize upstream overworld sheets into Diamond's four facing directions."""

import argparse
import json
import re
import struct
import subprocess
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from PIL import Image, ImageOps

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
EMERALD = "bb1093a7c72d3961d9a37d8e02ad2abc2c866682"
HG = "edbf254b9d54d57d88fe117511144ce2274e86e8"
TYPES = {
    1: "Fighting",
    2: "Flying",
    3: "Poison",
    4: "Ground",
    5: "Rock",
    6: "Bug",
    7: "Ghost",
    8: "Steel",
    10: "Fire",
    11: "Water",
    12: "Grass",
    13: "Electric",
    14: "Psychic",
    15: "Ice",
    16: "Dragon",
    17: "Dark",
    23: "Fairy",
}


def norm(name):
    return re.sub(r"[^a-z0-9]", "", name.lower())


def rgb555(path):
    lines = path.read_text().splitlines()
    if lines[0] != "JASC-PAL":
        raise ValueError(path)
    colors = []
    for line in lines[3:19]:
        r, g, b = map(int, line.split())
        colors.append((r >> 3) | ((g >> 3) << 5) | ((b >> 3) << 10))
    return struct.pack("<16H", *(colors + [0] * (16 - len(colors))))


def convert(path, normal, shiny, hg=False):
    sheet = Image.open(path)
    if sheet.mode != "P":
        raise ValueError(f"not indexed: {path}")
    size = sheet.width if hg else sheet.height
    count = (sheet.height if hg else sheet.width) // size
    if count not in (6, 8):
        raise ValueError((path, sheet.size))
    frames = []
    for i in range(count):
        x, y = (0, i * size) if hg else (i * size, 0)
        frames.append(sheet.crop((x, y, x + size, y + size)))
    if not hg:
        frames = frames[2:4] + frames[:2] + frames[4:]
    if count == 6:
        frames += list(map(ImageOps.mirror, frames[4:6]))
    # Keep the original pixel scale on sheets using a 32-pixel character cell.
    # Fit larger sprites uniformly across all eight poses; a shared crop keeps the feet steady.
    if size != 32:
        bbox = [f.getbbox() for f in frames]
        left, top = min(b[0] for b in bbox), min(b[1] for b in bbox)
        right, bottom = max(b[2] for b in bbox), max(b[3] for b in bbox)
        scale = min(32 / (right - left), 32 / (bottom - top), 1)
        dims = max(1, round((right - left) * scale)), max(1, round((bottom - top) * scale))
        fitted = []
        for f in frames:
            image = Image.new("P", (32, 32))
            image.paste(
                f.crop((left, top, right, bottom)).resize(dims, Image.Resampling.NEAREST),
                ((32 - dims[0]) // 2, 32 - dims[1]),
            )
            fitted.append(image)
        frames = fitted
    packed = bytearray()
    for f in frames:
        raw = f.tobytes()
        if max(raw) > 15:
            raise ValueError((path, max(raw)))
        packed.extend((a | b << 4) for a, b in zip(raw[::2], raw[1::2]))
    return bytes(packed) + rgb555(normal) + rgb555(shiny)


def roster():
    symbols = {}
    for file in ("species", "cfru_species"):
        for name, num in re.findall(
            r"^#define SPECIES_(\w+)\s+(\d+)\s*$",
            (ROOT / f"include/constants/{file}.h").read_text(),
            re.MULTILINE,
        ):
            i = int(num)
            if 1 <= i <= 493 or 502 <= i <= 913:
                symbols[i] = name
    rows = [(i, 0, 0, name, name) for i, name in sorted(symbols.items())]
    byname = {s: i for i, s in symbols.items()}
    seen = {(i, 0, 0) for i in symbols}

    def add(species, form, name, female=0):
        key = byname[species], form, female
        if key not in seen:
            seen.add(key)
            rows.append((*key, species, name))

    source = ROOT / "backport/mega"
    records = map(json.loads, (source / "regional.jsonl").read_text().splitlines())
    ids = re.findall(r"REGIONAL_FORM\(SPECIES_(\w+), (\d+),", (source / "regional.inc").read_text())
    for (base, form), info in zip(ids, records, strict=True):
        add(base, int(form), info["key"])
    for base, suffixes in {
        "DEOXYS": ("Attack", "Defense", "Speed"),
        "BURMY": ("Sandy", "Trash"),
        "WORMADAM": ("Sandy", "Trash"),
        "CHERRIM": ("Sunshine",),
        "SHELLOS": ("East",),
        "GASTRODON": ("East",),
        "CASTFORM": ("Sunny", "Rainy", "Snowy"),
        "KYUREM": ("White", "Black"),
        "NECROZMA": ("DuskMane", "DawnWings"),
        "CALYREX": ("Ice", "Shadow"),
        "MIMIKYU": ("Busted",),
        "UNOWN": tuple("BCDEFGHIJKLMNOPQRSTUVWXYZ") + ("Exclamation", "Question"),
    }.items():
        for form, suffix in enumerate(suffixes, 1):
            add(base, form, base + suffix)
    for base, stone, form in re.findall(
        r"MEGA_FORM\(SPECIES_(\w+), ITEM_(\w+), (\d+),", (source / "forms.inc").read_text()
    ):
        kind = "Primal" if int(form) == 31 else "Mega" + (stone[-1] if stone.endswith(("_X", "_Y")) else "")
        add(base, int(form), base + kind)
    for base, form, index in re.findall(
        r"FORM_GRAPHICS\(SPECIES_(\w+), (\d+), (\d+)\)", (source / "other_forms.inc").read_text()
    ):
        if int(index) in range(50, 84):
            suffix = "Gmax"
            if base == "TOXTRICITY" and form == "27":
                suffix = "LowKeyGmax"
            if base == "URSHIFU":
                suffix = ("SingleStrike" if form == "28" else "RapidStrike") + suffix
            add(base, int(form), base + suffix)
        elif base == "NECROZMA" and form == "29":
            add(base, 29, "NecrozmaUltra")
    for base in ("ARCEUS", "SILVALLY"):
        for form, suffix in TYPES.items():
            add(base, form, base + suffix)
    return rows


def resources(emerald):
    text = (emerald / "src/data/graphics/pokemon.h").read_text()
    text = re.sub(r"/\*.*?\*/|//[^\n]*", "", text, flags=re.DOTALL)

    def lookup(prefix):
        return {
            norm(k): emerald / p
            for k, p in re.findall(r" " + prefix + r'(\w+)\[\]\s*=\s*INC\w*\("([^"]+)', text)
        }

    return tuple(lookup(p) for p in ("gObjectEventPic_", "gOverworldPalette_", "gShinyOverworldPalette_"))


ALIASES = {
    "CASTFORM": "CastformNormal",
    "SPINDA": "Spinda",
    "UNOWN": "UnownA",
    "DEOXYS": "DeoxysNormal",
    "BURMY": "BurmyPlant",
    "WORMADAM": "WormadamPlant",
    "SHELLOS": "ShellosWestSea",
    "GASTRODON": "GastrodonWestSea",
    "CHERRIM": "CherrimOvercast",
    "GIRATINA": "GiratinaAltered",
    "SHAYMIN": "ShayminLand",
    "ARCEUS": "ArceusNormal",
    "BASCULIN": "BasculinRedStriped",
    "BASCULIN_BLUE": "BasculinBlueStriped",
    "BASCULIN_H": "BasculinWhiteStriped",
    "BASCULEGION": "BasculegionM",
    "VIVILLON": "VivillonMeadow",
    "TORNADUS": "TornadusIncarnate",
    "THUNDURUS": "ThundurusIncarnate",
    "LANDORUS": "LandorusIncarnate",
    "KELDEO": "KeldeoOrdinary",
    "MELOETTA": "MeloettaAria",
    "DARMANITAN": "DarmanitanStandard",
    "DEERLING": "DeerlingSpring",
    "SAWSBUCK": "SawsbuckSpring",
    "FLABEBE": "FlabebeRed",
    "FLOETTE": "FloetteRed",
    "FLORGES": "FlorgesRed",
    "FURFROU": "FurfrouNatural",
    "FURFROU_PHAROAH": "FurfrouPharaoh",
    "MEOWSTIC": "MeowsticM",
    "INDEEDEE": "IndeedeeM",
    "AEGISLASH": "AegislashShield",
    "PUMPKABOO": "PumpkabooSmall",
    "GOURGEIST": "GourgeistSmall",
    "ZYGARDE": "Zygarde50",
    "ORICORIO": "OricorioBaile",
    "ORICORIO_Y": "OricorioPomPom",
    "ORICORIO_P": "OricorioPau",
    "ORICORIO_S": "OricorioSensu",
    "LYCANROC": "LycanrocMidday",
    "LYCANROC_N": "LycanrocMidnight",
    "WISHIWASHI": "WishiwashiSolo",
    "WISHIWASHI_S": "WishiwashiSchool",
    "MINIOR": "MiniorMeteor",
    "MIMIKYU": "MimikyuDisguised",
    "HOOPA": "HoopaConfined",
    "TOXTRICITY": "ToxtricityAmped",
    "ZACIAN": "ZacianHero",
    "ZAMAZENTA": "ZamazentaHero",
    "EISCUE": "EiscueIce",
    "MORPEKO": "MorpekoFullBelly",
    "ENAMORUS": "EnamorusIncarnate",
    "ALCREMIE": "AlcremieStrawberry",
    "XERNEAS": "XerneasNeutral",
    "XERNEAS_NATURAL": "XerneasNeutral",
    "ZARUDE": "Zarude",
    "PICHU_SPIKY": "PichuSpikyEared",
    "PIKACHU_CAP_ORIGINAL": "PikachuOriginal",
    "ASHGRENINJA": "GreninjaAsh",
    "SINISTEA": "SinisteaPhony",
    "POLTEAGEIST": "PolteageistPhony",
    "SINISTEA_CHIPPED": "SinisteaAntique",
    "POLTEAGEIST_CHIPPED": "PolteageistAntique",
    "MAGEARNA_P": "MagearnaOriginal",
    "URSHIFU_RAPID": "UrshifuRapidStrike",
    "BASCULEGION_F": "BasculegionF",
}


# Regional naming and size suffixes differ between DPE and the expansion.
def candidates(base, name):
    keys = [ALIASES.get(name, name), name]
    for suffix, replacement in (
        ("_A", "Alola"),
        ("_G", "Galar"),
        ("_H", "Hisui"),
        ("_FEMALE", "F"),
        ("_XL", "Super"),
        ("_L", "Large"),
        ("_M", "Average"),
    ):
        if name.endswith(suffix):
            keys.insert(0, name[: -len(suffix)] + replacement)
    if name.startswith("PIKACHU_"):
        keys.append(name.replace("CAP_", "").replace("_CAP", ""))
    return list(dict.fromkeys(map(norm, keys)))


def select(sheet, normal, shiny, base, name):
    preferred = candidates(base, name)
    default = candidates(base, base)
    for key in preferred:
        if key not in sheet:
            continue
        order = [key] + default + [norm(base)]
        if base == "ALCREMIE":
            order.insert(1, "alcremiestrawberryvanillacream")
        pal = next((p for p in order if p in normal and p in shiny), None)
        if pal:
            return (sheet[key], normal[pal], shiny[pal], False)
    return None


def hg_art(hg, base, name):
    root = hg / "data/graphics/sprites"
    names = [name.lower()]
    lower = name.lower()
    aliases = {
        "URSHIFU_RAPID": "urshifu_rapid_strike",
        "SINISTEA_CHIPPED": "sinistea_antique",
        "POLTEAGEIST_CHIPPED": "polteageist_antique",
        "MIMIKYUBusted": "mimikyu_busted",
        "EISCUE_NOICE": "eiscue_noice_face",
        "WISHIWASHI_S": "wishiwashi_school",
        "PIKACHU_PHD": "pikachu_ph_d",
        "NecrozmaUltra": "ultra_necrozma",
    }
    if name in aliases:
        names.append(aliases[name])
    if name.startswith("PIKACHU_CAP_"):
        names.append("pikachu_" + name[12:].lower() + "_cap")
    if "mega" in lower:
        names.append("mega_" + base.lower() + ("_" + lower[-1] if lower.endswith(("x", "y")) else ""))
    if lower.endswith("primal"):
        names.append("primal_" + base.lower())
    if lower.endswith("gmax"):
        names.append(
            "gigantamax_"
            + base.lower()
            + ("_rapid_strike" if "rapid" in lower else "_low_key" if "lowkey" in lower else "")
        )

    for suffix, region in (("_A", "alolan"), ("_G", "galarian"), ("_H", "hisuian")):
        if name.endswith(suffix):
            names.append(base.lower() + "_" + region)
    if name.startswith("ALCREMIE_"):
        names.append(name.lower() + "_sweet")
    if name.startswith("MINIOR_"):
        names.append("minior_core_" + name[7:].lower())
    if name.startswith("GENESECT_"):
        names.extend([name.lower() + "_drive"])
    if name.startswith("SILVALLY") and name != "SILVALLY":
        suffix = norm(name)[8:].replace("fighting", "fight").replace("flying", "fly")
        names.append("silvally/overworld_" + suffix)
    for key in names:
        prefix = root / key if "/overworld_" in key else root / key / "overworld"
        files = (
            prefix.with_suffix(".png"),
            prefix.with_name(prefix.name + "-tsure_poke0.pal"),
            prefix.with_name(prefix.name + "-tsure_poke1.pal"),
        )
        if all(p.is_file() and p.stat().st_size for p in files):
            return (*files, True)
    return None


def dpe_picture(base, form, walking=None, flying=False):
    """Four facings for DPE-only forms without a published overworld walk."""
    import io

    table = ROOT / "backport/mega"
    triples = re.findall(
        r"FORM_GRAPHICS\(SPECIES_(\w+), (\d+), (\d+)\)", (table / "other_forms.inc").read_text()
    )
    index = next((int(i) for b, f, i in triples if b == base and int(f) == form), None)
    if index is None:
        return None
    with ZipFile(table / "sprites.zip") as archive:
        pics = [
            Image.open(io.BytesIO(archive.read(f"{index:02}_{direction}.png")))
            for direction in ("front", "back")
        ]
    pals = []
    frames = []
    for f in pics:
        rgb = f.getpalette()
        colors = [(rgb[i] >> 3) | ((rgb[i + 1] >> 3) << 5) | ((rgb[i + 2] >> 3) << 10) for i in range(0, 48, 3)]
        pals.append(struct.pack("<16H", *colors))
        crop = f.crop((0, 0, 64, 64))
        box = crop.getbbox()
        crop = crop.crop(box)
        crop.thumbnail((28, 26), Image.Resampling.NEAREST)
        idle = Image.new("P", (32, 32))
        idle.paste(crop, ((32 - crop.width) // 2, 31 - crop.height))
        frames.append(idle)
    if walking is not None:
        return pikachu_equipment(pics[0], pals, walking, flying)
    front, back = frames
    out = bytearray()
    for orig in (back, front, front, ImageOps.mirror(front)):
        for y in (0, -1):
            f = Image.new("P", (32, 32))
            f.paste(orig, (0, y))
            raw = f.tobytes()
            out.extend(a | b << 4 for a, b in zip(raw[::2], raw[1::2]))
    return bytes(out) + b"".join(pals)


def pikachu_equipment(picture, palettes, walking, flying):
    """Keep Pikachu's native walk poses. Add the donor's board or balloon cluster."""
    from PIL import ImageDraw

    # The board's exclusively pink shades and the balloon primaries isolate the
    # equipment from the yellow Pikachu in the donor's indexed front sprite.
    mask = {1, 2, 3, 5, 6, 8, 9} if flying else {9, 12, 13, 14, 15}
    lower, upper = (0, 30) if flying else (44, 58)
    layer = Image.new("P", picture.size)
    for y in range(lower, upper):
        for x in range(picture.width):
            color = picture.getpixel((x, y))
            if (
                color in mask
                or color == (7 if flying else 1)
                and any(
                    picture.getpixel((nx, ny)) in mask
                    for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1))
                    if 0 <= nx < picture.width and lower <= ny < upper
                )
            ):
                layer.putpixel((x, y), color)
    layer = layer.crop(layer.getbbox()).resize((23, 14) if flying else (24, 7), Image.Resampling.NEAREST)

    def rgb(color):
        return (color & 31, (color >> 5) & 31, (color >> 10) & 31)

    originals = [list(map(rgb, struct.unpack("<16H", p))) for p in (walking[-64:-32], walking[-32:])]
    target = [list(map(rgb, struct.unpack("<16H", p))) for p in palettes]
    translate = [0] + [
        min(
            range(1, 16),
            key=lambda new: sum(
                (originals[j][i][k] - target[j][new][k]) ** 2 for j in range(2) for k in range(3)
            ),
        )
        for i in range(1, 16)
    ]
    out = bytearray()
    for step in range(8):
        raw = walking[step * 512 : (step + 1) * 512]
        pic = Image.frombytes("L", (32, 32), bytes(translate[n] for b in raw for n in (b & 15, b >> 4)))
        frame = Image.new("L", (32, 32))
        equipment = ImageOps.mirror(layer) if step >= 6 else layer
        equipment = Image.frombytes("L", equipment.size, equipment.tobytes())
        x, y = (4, step % 2) if flying else (4, 25)
        frame.paste(equipment, (x, y), equipment.point(lambda i: 255 if i else 0))
        if flying:
            lines = ImageDraw.Draw(frame)
            lines.line((8, 11 + step % 2, 15, 22), fill=7)
            lines.line((24, 10 + step % 2, 17, 22), fill=7)
        frame.paste(pic, (0, 0 if flying else -2), pic.point(lambda i: 255 if i else 0))
        raw = frame.tobytes()
        out.extend(a | b << 4 for a, b in zip(raw[::2], raw[1::2]))
    return bytes(out) + b"".join(palettes)


def main(emerald, hg):
    for checkout, revision, paths in (
        (emerald, EMERALD, (":(glob)graphics/pokemon/**/overworld*", "src/data/graphics/pokemon.h")),
        (hg, HG, (":(glob)data/graphics/sprites/**/overworld*",)),
    ):
        subprocess.run(["git", "-C", checkout, "diff", "--quiet", revision, "--", *paths], check=True)
    lookup = resources(emerald)
    rows = roster()
    stats = {}
    sheets = []
    mappings = []
    manifest = []
    source_for = {}
    bases = {}
    for species, form, female, base, name in rows:
        selected = select(*lookup, base, name) or hg_art(hg, base, name)
        if selected:
            path, normal, shiny, native = selected
            raw = convert(*selected)
            provider = "hg-engine" if native else "pokeemerald-expansion"
            file = str(path.relative_to(hg if native else emerald))
            source_for[species, form] = selected
        elif name in ("CUBONE_A", "EXEGGCUTE_A", "MIME_JR_G", "KOFFING_G"):
            # The DPE uses a regional evolution flag on the unchanged juvenile species.
            provider = "shared juvenile"
            raw = sheets[bases[species]]
            file = base
        else:
            raw = dpe_picture(
                base, form, sheets[bases[species]] if base == "PIKACHU" else None, name == "PIKACHU_FLYING"
            )
            if raw is None:
                raise ValueError(("unresolved follower art", base, form, name))
            provider = "DPE equipment and native walk" if base == "PIKACHU" else "DPE form portrait"
            file = name
        index = len(sheets)
        if form == 0:
            assert index == species - (9 if species >= 502 else 1)
            bases[species] = index
        if len(raw) != 4160:
            raise ValueError((name, len(raw)))
        stats[provider] = stats.get(provider, 0) + 1
        sheets.append(raw)
        mappings.append((species, base, form, 0, index))
        manifest.append(f"{index}\t{provider}\t{file}")
    for species, form, _, base, name in rows:
        generic = source_for.get((species, form))
        if not generic or generic[3]:
            continue
        for stem in candidates(base, name):
            k = stem.removesuffix("m") + "f"
            path = lookup[0].get(k)
            if path is None or path == generic[0]:
                continue
            normal, shiny = lookup[1].get(k, generic[1]), lookup[2].get(k, generic[2])
            raw = convert(path, normal, shiny)
            index = len(sheets)
            sheets.append(raw)
            mappings.append((species, base, form, 1, index))
            manifest.append(f"{index}\tpokeemerald-expansion female\t{path.relative_to(emerald)}")
            break
    females = len(sheets) - len(rows)
    # Preserve the existing variant ordering when appending transient Zen forms.
    darmanitan = next(number for number, _, _, key, _ in rows if key == "DARMANITAN")
    for form, folder in ((2, "darmanitan_zen_mode"), (3, "darmanitan_zen_mode_galarian")):
        art = hg_art(hg, "DARMANITAN", folder)
        if not art:
            raise ValueError(folder)
        index = len(sheets)
        sheets.append(convert(*art))
        mappings.append((darmanitan, "DARMANITAN", form, 0, index))
        manifest.append(f"{index}\thg-engine\t{art[0].relative_to(hg)}")
        stats["hg-engine"] += 1
    with ZipFile(HERE / "walk_cycles.zip", "w") as archive:
        for i, raw in enumerate(sheets):
            archive.writestr(ZipInfo(f"{i:04}.bin"), raw, ZIP_DEFLATED)
    (HERE / "forms.inc").write_text(
        "".join(
            f"    {{ SPECIES_{base}, {form}, {female}, {index} }},\n"
            for _, base, form, female, index in sorted(mappings, key=lambda r: (r[0], r[2], r[3]))
        )
    )
    (HERE / "sources.tsv").write_text("index\tsource\tfile\n" + "\n".join(manifest) + "\n")
    print(f"{len(sheets)} pairs; {females} female overrides; {stats}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("emerald", type=Path)
    parser.add_argument("hg", type=Path)
    args = parser.parse_args()
    main(args.emerald, args.hg)
