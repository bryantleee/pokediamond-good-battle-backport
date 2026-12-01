"""Generate Eviolite eligibility from ordinary evolution lines, including split lines."""
import json
from pathlib import Path
import sys

from data import ROOT, catalog


def eligibility():
    original = json.loads((ROOT / "files/poketool/personal/evo.json").read_text())
    eligible = {idx for idx, row in enumerate(original["evos"]) if row["evos"]}
    for row in catalog():
        if any(method not in ("EVO_MEGA", "EVO_GIGANTAMAX") for method, *_ in row["evolution"]):
            eligible.add(row["dex"] + 8)
    bits = bytearray((502 + len(catalog()) + 7) // 8)
    for idx in eligible:
        bits[idx // 8] |= 1 << (idx % 8)
    return bits


if __name__ == "__main__":
    bits = eligibility()
    Path(sys.argv[1]).write_text("".join(
        "    " + ", ".join(f"0x{x:02X}" for x in bits[i:i+12]) + ",\n"
        for i in range(0, len(bits), 12)))
