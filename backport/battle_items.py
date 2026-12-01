"""Bag text for items added to the Diamond battle shop."""
import re
import textwrap
from pathlib import Path


def gear_messages(bank):
    if bank not in range(343, 348):
        return {}
    text = Path(__file__).with_suffix(".inc").read_text()
    result = {}
    for index, name, desc in re.findall(r'BATTLE_ITEM\(\w+, (\d+), "([^"]+)", \d+, "([^"]+)"\)', text):
        article = "an" if name[0].lower() in "aeiou" else "a"
        forms = [textwrap.fill(desc, 34), name, name.upper(), f"{article} {{COLOR 255}}{name}{{COLOR 0}}", name]
        result[index] = forms[bank - 343]
    return result
