"""Refresh Diamond's Mega form table and sprite sources from Dynamic Pokémon Expansion."""
import re
import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

DIRECTORY = Path(__file__).resolve().parent
ROOT = DIRECTORY.parents[1]
MODERN_ABILITIES = {
    "HEALER": 131, "SHEERFORCE": 125, "MAGICBOUNCE": 156, "PRANKSTER": 158, "SANDFORCE": 159,
    "STRONGJAW": 173, "REFRIGERATE": 174, "MEGALAUNCHER": 178, "TOUGHCLAWS": 181,
    "PIXILATE": 182, "AERILATE": 184, "PARENTALBOND": 185, "PRIMORDIALSEA": 189,
    "DESOLATELAND": 190, "DELTASTREAM": 191,
}


def import_sprites(dpe, sprites, index, form):
    for facing in ("Front", "Back"):
        table = (dpe / f"src/{facing}_Pic_Table.c").read_text()
        stem = re.search(rf"\[{form}\]\s*=\s*\{{(\w+)Tiles", table)[1]
        sprite = dpe / f"graphics/{facing.lower()}spr/{stem}.png"
        info = ZipInfo(f"{index:02}_{facing.lower()}.png")
        info.compress_type = ZIP_DEFLATED
        sprites.writestr(info, sprite.read_bytes())


def import_forms(dpe, cfru):
    abilities = {name.replace("_", ""): int(value) for name, value in re.findall(
        r"^#define ABILITY_(\w+)\s+(\d+)$", (ROOT / "include/constants/abilities.h").read_text(), re.M)}
    abilities.update(MODERN_ABILITIES)
    evolutions = (dpe / "src/Evolution Table.c").read_text()
    stats = (dpe / "src/Base_Stats.c").read_text()
    rows = []
    items = ['MEGA_ITEM(KEY_STONE, 465, "Key Stone", 0)']
    sprites = ZipFile(DIRECTORY / "sprites.zip", "w")
    for item, species, suffix in re.findall(
        r"\{EVO_MEGA, (?:ITEM_|MOVE_)(\w+), SPECIES_(\w+?)_(MEGA(?:_[XY])?|PRIMAL),", evolutions):
        form = f"SPECIES_{species}_{suffix}"
        body = re.search(rf"\[{form}\]\s*=\s*\{{([^}}]+)", stats)[1]
        fields = dict(re.findall(r"\.(\w+)\s*=\s*(\w+)", body))
        if item == "DRAGONASCENT":
            stone = "ITEM_NONE"
        else:
            number = 465 + len(items)
            label = item.capitalize().replace("_x", " X").replace("_y", " Y").replace("_orb", " Orb")
            items.append(f'MEGA_ITEM({item}, {number}, "{label}", SPECIES_{species})')
            stone = "ITEM_" + item
        attributes = [fields[key] for key in ("baseAttack", "baseDefense", "baseSpeed", "baseSpAttack", "baseSpDefense", "type1", "type2")]
        attributes.append(str(abilities[fields["ability1"].removeprefix("ABILITY_")]))
        flag = 31 if suffix == "PRIMAL" else 30 if suffix.endswith("_Y") else 29
        rows.append(f'MEGA_FORM(SPECIES_{species}, {stone}, {flag}, ' + ", ".join(attributes) + ')')
        import_sprites(dpe, sprites, len(rows) - 1, form)
    # Preserve the order of the Mega sprite members and append the other transformations.
    gmax = []
    gfx = []
    move_index = {}
    data = (cfru / "src/dynamax.c").read_text()
    for form, typ, move in re.findall(r"\{(SPECIES_\w+_GIGA),\s+(TYPE_\w+),\s+MOVE_G_MAX_(\w+)_P\}", data):
        base = form.removesuffix("_GIGA")
        original = 0
        if base == "SPECIES_TOXTRICITY_LOW_KEY":
            base, original = "SPECIES_TOXTRICITY", 1
        if base == "SPECIES_URSHIFU_SINGLE":
            base = "SPECIES_URSHIFU"
        if base == "SPECIES_URSHIFU_RAPID":
            base, original = "SPECIES_URSHIFU", 1
        offset = len(rows) + len(gfx)
        import_sprites(dpe, sprites, offset, form)
        gform = 28 if original == 0 else 27
        gfx.append(f"FORM_GRAPHICS({base}, {gform}, {offset})")
        index = move_index.setdefault(move, 1173 + len(move_index)*2)
        gmax.append(f"GMAX_FORM({base}, {original}, {gform}, {typ}, {index})")
    offset = len(rows) + len(gfx)
    fusion = []
    for form, num, ability in (("NECROZMA_DUSK_MANE",1,232), ("NECROZMA_DAWN_WINGS",2,232), ("NECROZMA_ULTRA",29,233),
                               ("KYUREM_WHITE",1,163), ("KYUREM_BLACK",2,164),
                               ("CALYREX_ICE_RIDER",1,127), ("CALYREX_SHADOW_RIDER",2,127)):
        import_sprites(dpe, sprites, offset, "SPECIES_" + form)
        base = form.split("_")[0]
        species = "SPECIES_" + base
        body = re.search(rf"\[SPECIES_{form}\]\s*=\s*\{{([^}}]+)", stats)[1]
        fields = dict(re.findall(r"\.(\w+)\s*=\s*(\w+)", body))
        attributes = [fields[key] for key in ("baseAttack","baseDefense","baseSpeed","baseSpAttack","baseSpDefense","type1","type2")]
        fusion.append(f"MEGA_FORM({species}, ITEM_NONE, {num}, " + ", ".join(attributes) + f", {ability})")
        gfx.append(f"FORM_GRAPHICS({species}, {num}, {offset})")
        offset += 1
    import_sprites(dpe,sprites,offset,"SPECIES_MIMIKYU_BUSTED")
    gfx.append(f"FORM_GRAPHICS(SPECIES_MIMIKYU, 1, {offset})")
    offset += 1
    silvally = ["FIGHT", "FLYING", "POISON", "GROUND", "ROCK", "BUG", "GHOST", "STEEL",
                "FIRE", "WATER", "GRASS", "ELECTRIC", "PSYCHIC", "ICE", "DRAGON", "DARK", "FAIRY"]
    for typ, form_id in zip(silvally, [*range(1,9), *range(10,18), 23]):
        import_sprites(dpe, sprites, offset, "SPECIES_SILVALLY_" + typ)
        gfx.append(f"FORM_GRAPHICS(SPECIES_SILVALLY, {form_id}, {offset})")
        offset += 1
    from regional import refresh
    refresh(dpe, cfru, sprites, gfx, offset, import_sprites)
    zen = []
    for name, form_id in (("DARMANITAN",0), ("DARMANITAN_G",1), ("DARMANITANZEN",2), ("DARMANITAN_G_ZEN",3)):
        key = "SPECIES_" + name
        body = re.search(rf"\[{key}\]\s*=\s*\{{([^}}]+)", stats)[1]
        fields = dict(re.findall(r"\.(\w+)\s*=\s*(\w+)", body))
        attrs = [fields[k] for k in ("baseAttack","baseDefense","baseSpeed","baseSpAttack","baseSpDefense","type1","type2")]
        zen.append(f"MEGA_FORM(SPECIES_DARMANITAN, ITEM_NONE, {form_id}, " + ", ".join(attrs) + ", ABILITY_ZEN_MODE)")
        if form_id >= 2:
            member = len(gfx) + len(rows)
            import_sprites(dpe,sprites,member,key)
            gfx.append(f"FORM_GRAPHICS(SPECIES_DARMANITAN, {form_id}, {member})")
    (DIRECTORY / "zen.inc").write_text("\n".join(zen)+"\n")
    (DIRECTORY / "fusion.inc").write_text("\n".join(fusion) + "\n")
    import json
    (DIRECTORY / "gmax.inc").write_text("\n".join(gmax) + "\n")
    (DIRECTORY / "other_forms.inc").write_text("\n".join(gfx) + "\n")
    (DIRECTORY.parent / "gimmicks/gmax.json").write_text(json.dumps([
        {"id": index, "name": "G-Max " + move.replace("_", " ").title(),
         "type": re.search(rf"(TYPE_\w+),\s+MOVE_G_MAX_{move}_P\}}",data)[1][5:]}
        for move, index in move_index.items()], indent=2) + "\n")
    sprites.close()
    assert len(rows) == 50 and len(items) == 50
    for filename, lines in (("forms.inc", rows), ("items.inc", items)):
        (DIRECTORY / filename).write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    import_forms(Path(sys.argv[1]), Path(sys.argv[2]))
