"""Replace numbered members in one of Diamond's anonymous Nitro archives."""
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from new_moves import DIRECTORY, entries
from gimmicks.moves import entries as gimmicks
import json


def repack(knarc, base, output, replacements):
    with TemporaryDirectory(dir=output.parent) as scratch:
        directory = Path(scratch)
        subprocess.run([knarc, "-d", directory, "-u", base], check=True)
        count = len(list(directory.glob("*.bin")))
        if base.name == "waza_seq.narc":
            original = json.loads((DIRECTORY.parent / "files/poketool/waza/waza_tbl.json").read_text())["waza_tbl"]
            ids = {record["name"]: index for index, record in enumerate(original)}
            for index, move in entries():
                while count < index:
                    (directory / f"waza_seq_{count:08d}.bin").write_bytes((36).to_bytes(4, "little"))
                    count += 1
                source_id = ids["MOVE_" + move["template"]]
                shutil.copyfile(directory / f"waza_seq_{source_id:08d}.bin", directory / f"waza_seq_{index:08d}.bin")
                count = index + 1
            for index, (_, _, _, _, _, template) in gimmicks():
                while count < index:
                    (directory / f"waza_seq_{count:08d}.bin").write_bytes((36).to_bytes(4, "little"))
                    count += 1
                source_id = ids["MOVE_" + template]
                shutil.copyfile(directory / f"waza_seq_{source_id:08d}.bin", directory / f"waza_seq_{index:08d}.bin")
                count = index + 1
        indexed = {}
        for replacement in replacements:
            index = int(replacement.stem.split("_")[0])
            if index in indexed:
                raise ValueError(f"duplicate member {index} in {base}")
            indexed[index] = replacement
        for index, replacement in sorted(indexed.items()):
            if base.name == "sub_seq.narc":
                while count < index:
                    (directory / f"{base.stem}_{count:08d}.bin").write_bytes((218).to_bytes(4, "little"))
                    count += 1
            member = directory / f"{base.stem}_{index:08d}.bin"
            if index == count:
                count += 1
            elif not member.is_file():
                raise ValueError(f"missing member {index} in {base}")
            shutil.copyfile(replacement, member)
        subprocess.run([knarc, "-d", directory, "-p", output], check=True)


if __name__ == "__main__":
    base, output, *members = map(Path, sys.argv[2:])
    repack(sys.argv[1], base, output, members)
