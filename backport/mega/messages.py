"""Item names, articles and descriptions for stones available in Diamond's shops."""
import re
from pathlib import Path

def stone_messages(bank):
    if bank == 324:
        return {"1261": "Mega Evolution!", "1262": "Primal Reversion!", "1268": "The raid boss raised a barrier!", "1269": "The raid barrier shattered!", "1293": "Sharp steel dug into the Pokémon!", "1292": "The Totem’s aura boosted its stats!", "1290": "The raid boss drove everyone out!", "1291": "Max Guard blocked the move!", "1267": "The extreme weather stopped the move!", "1266": "Ultra Burst!", "1263": "Dynamax!", "1264": "Dynamax ended!", "1265": "Z-Power surrounds the Pokémon!"}
    if bank not in range(343, 348):
        return {}
    items = Path(__file__).with_name("items.inc").read_text()
    entries = {}
    for index, name, species in re.findall(r'MEGA_ITEM\(\w+, (\d+), "([^"]+)", (\w+)\)', items):
        if name == "Key Stone":
            desc = "A stone that enables Mega Evolution.\nHold L when choosing a move."
        elif name.endswith(" Orb"):
            desc = f"A held orb that awakens\n{species[8:].title()}’s primal form."
        else:
            desc = f"A Mega Stone for {species[8:].title()}.\nHold L when choosing a move."
        article = "an" if name[0].lower() in "aeiou" else "a"
        plural = name if name.endswith((" X", " Y")) else name + "s"
        entries[index] = [desc, name, name.upper(), f"{article} {{COLOR 255}}{name}{{COLOR 0}}", plural][bank - 343]
    return entries
