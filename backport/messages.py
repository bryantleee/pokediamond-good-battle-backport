"""Apply message replacements and append new IDs in the existing GMM format."""
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from new_moves import messages
from species.data import names as species_names
from mega.messages import stone_messages
from gimmicks.moves import messages as gimmick_messages
from battle_items import gear_messages
from machines import messages as machine_messages


def write_bank(base, output, overrides=None):
    tree = ET.parse(base)
    root = tree.getroot()
    rows = root.findall("row")
    changes = json.loads(overrides.read_text()) if overrides else {}
    changes.update(messages(int(base.stem.split("_")[-1])))
    changes.update(species_names(int(base.stem.split("_")[-1])))
    changes.update(machine_messages(int(base.stem.split("_")[-1])))
    changes.update(gear_messages(int(base.stem.split("_")[-1])))
    changes.update(stone_messages(int(base.stem.split("_")[-1])))
    changes.update(gimmick_messages(int(base.stem.split("_")[-1])))
    for index, value in changes.items():
        slot = int(index)
        while slot >= len(rows):
            next_id = len(rows)
            row = ET.SubElement(root, "row", id=f"{base.stem}_{next_id:05}", index=str(next_id))
            ET.SubElement(row, "attribute", name="window_context_name").text = "used"
            ET.SubElement(row, "language", name="English").text = "-"
            rows.append(row)
        rows[slot].find("language").text = value.replace("\n", r"\n")
    tree.write(output, encoding="utf-8", xml_declaration=True)


if __name__ == "__main__":
    write_bank(*map(Path, sys.argv[1:]))
