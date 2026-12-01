"""Verify every packed walk cycle and the four DPE accessory/form palettes."""

import re
import struct
import unittest
from pathlib import Path
from zipfile import ZipFile

from followers.resources import ORIGINAL_COUNT, texture_slots
from ndspy.narc import NARC
from ndspy.rom import NintendoDSRom
from test_rom import BUILD_DIR

ROOT = Path(__file__).resolve().parents[1]


def png_palette(png):
    # PLTE precedes IDAT on these indexed PNGs.
    offset = 8
    while offset + 12 <= len(png):
        length = struct.unpack_from(">I", png, offset)[0]
        if png[offset + 4 : offset + 8] == b"PLTE":
            rgb = png[offset + 8 : offset + 8 + 48]
            return struct.pack(
                "<16H",
                *(
                    (r >> 3) | ((g >> 3) << 5) | ((b >> 3) << 10)
                    for r, g, b in zip(rgb[::3], rgb[1::3], rgb[2::3])
                ),
            )
        offset += 12 + length
    raise ValueError("missing PLTE")


class FollowerArt(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        rom = NintendoDSRom.fromFile(ROOT / BUILD_DIR / "pokediamond.us.nds")
        cls.members = NARC(rom.getFileByName("data/mmodel/mmodel.narc")).files
        cls.stock = NARC((ROOT / "files/data/mmodel/mmodel.narc").read_bytes()).files
        cls.offsets, cls.palette = texture_slots(cls.stock[69])

    def test_every_facing_and_palette(self):
        self.assertEqual(self.members[:ORIGINAL_COUNT], self.stock)
        with ZipFile(ROOT / "backport/followers/walk_cycles.zip") as archive:
            self.assertEqual(len(self.members), ORIGINAL_COUNT + 2 * len(archive.namelist()))
            for i in range(len(archive.namelist())):
                sheet = archive.read(f"{i:04}.bin")
                for shiny in (0, 1):
                    member = self.members[ORIGINAL_COUNT + 2 * i + shiny]
                    self.assertEqual(member[: min(self.offsets)], self.stock[69][: min(self.offsets)])
                    self.assertEqual(member[self.palette :], sheet[4096 + 32 * shiny : 4128 + 32 * shiny])
                    for address, pose in self.offsets.items():
                        self.assertEqual(member[address : address + 512], sheet[pose * 512 : (pose + 1) * 512])

    def test_special_forms_use_their_donor_normal_and_shiny_palettes(self):
        rows = re.findall(
            r"\{ SPECIES_(\w+), (\d+), 0, (\d+)", (ROOT / "backport/followers/forms.inc").read_text()
        )
        followers = {(s, int(f)): int(index) for s, f, index in rows}
        forms = re.findall(
            r"FORM_GRAPHICS\(SPECIES_(\w+), (\d+), (\d+)\)",
            (ROOT / "backport/mega/other_forms.inc").read_text(),
        )
        portraits = {(s, int(f)): int(index) for s, f, index in forms}
        with ZipFile(ROOT / "backport/mega/sprites.zip") as archive:
            for key in (("PIKACHU", 8), ("PIKACHU", 9), ("ZYGARDE", 1), ("ZYGARDE", 2)):
                first = ORIGINAL_COUNT + 2 * followers[key]
                for shiny, facing in enumerate(("front", "back")):
                    rendered = self.members[first + shiny][self.palette :]
                    self.assertEqual(rendered, png_palette(archive.read(f"{portraits[key]:02}_{facing}.png")))
                self.assertNotEqual(
                    self.members[first][self.palette :], self.members[first + 1][self.palette :]
                )
