"""Battle-only move IDs. Physical and special derivatives keep their source move's category."""
import json
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FIRST = 1100
TYPES = "NORMAL FIGHTING FLYING POISON GROUND ROCK BUG GHOST STEEL FIRE WATER GRASS ELECTRIC PSYCHIC ICE DRAGON DARK FAIRY".split()
Z_NAMES = ["Breakneck Blitz", "All-Out Pummeling", "Supersonic Skystrike", "Acid Downpour", "Tectonic Rage", "Continental Crush", "Savage Spin-Out", "Never-Ending Nightmare", "Corkscrew Crash", "Inferno Overdrive", "Hydro Vortex", "Bloom Doom", "Gigavolt Havoc", "Shattered Psyche", "Subzero Slammer", "Devastating Drake", "Black Hole Eclipse", "Twinkle Tackle"]
MAX_NAMES = ["Max Strike", "Max Knuckle", "Max Airstream", "Max Ooze", "Max Quake", "Max Rockfall", "Max Flutterby", "Max Phantasm", "Max Steelspike", "Max Flare", "Max Geyser", "Max Overgrowth", "Max Lightning", "Max Mindstorm", "Max Hailstorm", "Max Wyrmwind", "Max Darkness", "Max Starfall"]
ANIMS = "GIGA_IMPACT CLOSE_COMBAT SKY_ATTACK SLUDGE_BOMB EARTHQUAKE ROCK_WRECKER X_SCISSOR SHADOW_FORCE FLASH_CANNON BLAST_BURN HYDRO_CANNON FRENZY_PLANT THUNDER PSYCHO_BOOST BLIZZARD DRACO_METEOR DARK_PULSE SWIFT".split()


def entries():
    rows = []
    for names in (Z_NAMES, MAX_NAMES):
        for name, typ, anim in zip(names, TYPES, ANIMS):
            for category in ("PHYSICAL", "SPECIAL"):
                rows.append((name, typ, category, anim, 100, "TACKLE"))
    rows.append(("Max Guard", "NORMAL", "STATUS", "PROTECT", 0, "PROTECT"))
    for form in json.loads((ROOT / "gmax.json").read_text()):
        assert FIRST + len(rows) == form["id"]
        typ = form["type"]
        status_hits = {"G-Max Volt Crash": "THUNDERBOLT", "G-Max Gold Rush": "WATER_PULSE",
                       "G-Max Malodor": "SLUDGE_BOMB", "G-Max Smite": "WATER_PULSE"}
        for category in ("PHYSICAL", "SPECIAL"):
            rows.append((form["name"], typ, category, ANIMS[TYPES.index(typ)], 100, status_hits.get(form["name"], "TACKLE")))
    with (ROOT / "signatures.csv").open() as source:
        for move in csv.DictReader(source):
            typ = move["type"]
            rows.append((move["name"], typ, move["category"], ANIMS[TYPES.index(typ)], int(move["power"]), move["template"]))
    return enumerate(rows, FIRST)


def extend_records(records):
    table = {r["name"]: r for r in records}
    for index, (name, typ, category, anim, power, template) in entries():
        while len(records) < index:
            records.append(dict(records[0], name=f"MOVE_UNUSED_{len(records)}"))
        row = dict(table["MOVE_" + template], name=f"MOVE_BATTLE_ONLY_{index}", type="TYPE_" + typ,
                   power=power, accuracy=0, pp=1)
        row["class"] = "CLASS_" + category
        if category != "STATUS":
            row["unkB"] = 0
            if template in ("WATER_PULSE", "SLUDGE_BOMB", "THUNDERBOLT", "ZAP_CANNON"):
                row["effectChance"] = 100
        if name in ("G-Max Befuddle", "G-Max Stun Shock"):
            row["effect"] = 362
            row["effectChance"] = 100
        if name == "Guardian of Alola":
            row["effect"] = 363
        records.append(row)


def messages(bank):
    output = {}
    for i, (name, typ, category, anim, power, template) in entries():
        if bank == 0:
            for j, prefix in enumerate(("", "The wild ", "The foe’s ")):
                output[3*i + j] = prefix + "{STRVAR_1 1, 0} used\n" + name + "!"
        if bank in (587, 588, 589):
            output[i] = {587: "A battle transformation move.", 588: name, 589: name.upper()}[bank]
    return output


if __name__ == "__main__":
    import sys
    if len(sys.argv) == 3 and sys.argv[2] == "--signatures":
        lines = []
        with (ROOT / "signatures.csv").open() as source:
            for i, row in enumerate(csv.DictReader(source), 1239):
                species = [(row["species"], row["form"])]
                if row["item"] == "TAPUNIUM_Z":
                    species += [(s, "-1") for s in ("TAPU_LELE", "TAPU_BULU", "TAPU_FINI")]
                if row["item"] in ("SOLGANIUM_Z", "LUNALIUM_Z"):
                    species.append(("NECROZMA", "1" if row["item"] == "SOLGANIUM_Z" else "2"))
                lines.append("#ifdef MOVE_" + row["base"])
                for species, form in species:
                    lines.append("    { SPECIES_%s, %s, ITEM_%s, MOVE_%s, %d }," % (species, form, row["item"], row["base"], i))
                lines.append("#endif")
        Path(sys.argv[1]).write_text("\n".join(lines) + "\n")
        sys.exit(0)
    Path(sys.argv[1]).write_text("".join(f"    MOVE_{anim},\n" for _, (_, _, _, anim, _, _) in entries()))
