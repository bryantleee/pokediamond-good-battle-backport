"""Exercise both texture-loading paths in Diamond's field overlay."""

import re
import struct
import unittest
from pathlib import Path

import test_rom as support
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3


class FollowerGraphics(unittest.TestCase):
    call = support.DiamondROM.call
    intercept = support.DiamondROM.intercept
    archive = support.DiamondROM.archive
    set32 = support.DiamondROM.set32

    @classmethod
    def setUpClass(cls):
        support.DiamondROM.setUpClass.__func__(cls)
        field = cls.rom.loadArm9Overlays([5])[5]
        cls.cpu.mem_write(field.ramAddress, bytes(field.data))
        root = Path(__file__).resolve().parents[1]
        species = {}
        for name in ("species", "cfru_species"):
            header = (root / "include/constants" / f"{name}.h").read_text()
            species.update(
                (key, int(value))
                for key, value in re.findall(r"^#define (SPECIES_\w+)\s+(\d+)\s*$", header, re.MULTILINE)
            )
        manifest = (root / "backport/followers/forms.inc").read_text()
        cls.rows = {
            (species[key], int(form), int(female)): int(index)
            for key, form, female, index in re.findall(
                r"\{\s*(SPECIES_\w+),\s*(\d+),\s*(\d+),\s*(\d+)\s*\}", manifest
            )
        }
        cls.field_textures = cls.archive(cls, "data/mmodel/mmodel.narc")
        cls.personal = cls.archive(cls, "poketool/personal/personal.narc")
        cls.retail_members = sorted((root / "files/data/mmodel/mmodel").glob("narc_*.*"))

    def test_all_art_keys_reach_native_archive(self):
        self.assertEqual(sorted(self.rows.values()), list(range(len(self.rows))))
        self.assertEqual(len(self.field_textures), 414 + 2 * len(self.rows))
        self.assertEqual(len(self.retail_members), 414)
        for i, path in enumerate(self.retail_members):
            self.assertEqual(self.field_textures[i], path.read_bytes(), path.name)
        for (species, form, female), index in self.rows.items():
            for shiny in (0, 1):
                member = 414 + 2 * index + shiny
                sprite = 0x4000 + member - 414
                self.assertEqual(self.call("Cfru_FollowerTextureMember", species, form, female, shiny), member)
                self.assertEqual(self.call("Cfru_FieldFollowerTexture", sprite), member)
                texture = self.field_textures[member]
                self.assertEqual(texture[:4], b"BTX0")
                self.assertEqual(struct.unpack_from("<I", texture, 8)[0], len(texture))
        for sprite in (0, 71, 100, 0x1000, 0x10C0, 0x3FFF, 0x4000 + 2 * len(self.rows), 0xFFFF):
            self.assertEqual(self.call("Cfru_FieldFollowerTexture", sprite), 0)
            self.assertEqual(self.call("Cfru_FieldSpriteTemplate", sprite), sprite)
        for species in (0, 494, 495, 501, 914, 65535):
            self.assertEqual(self.call("Cfru_FollowerTextureMember", species, 0, 0, 0), 0)
        # An unknown form falls back to the native female base, if present.
        self.assertEqual(self.call("Cfru_FollowerTextureMember", 25, 31, 1, 1), 415 + 2 * self.rows[25, 0, 1])
        # A known cap form with no dimorphism keeps the cap for both sexes.
        self.assertEqual(self.call("Cfru_FollowerTextureMember", 25, 1, 1, 0), 414 + 2 * self.rows[25, 1, 0])

    def test_pokemon_sprite_and_idle_frame_cache(self):
        mon, value, allocation = 0x02320000, 0x02321000, 0x02322000
        reads = []

        def read_personal():
            dest = self.cpu.reg_read(UC_ARM_REG_R0)
            species = self.cpu.reg_read(UC_ARM_REG_R2)
            reads.append(species)
            self.cpu.mem_write(dest, bytes(self.personal[species]))

        def set_attr(attr, data):
            self.set32(value, data)
            self.call("SetMonData", mon, attr, value)

        def make_mon(species, pid, ot, form=0):
            self.cpu.mem_write(mon, bytes(236))
            self.cpu.mem_write(mon, struct.pack("<IH", pid, 3))
            for attr, data in ((5, species), (7, ot), (112, form)):
                set_attr(attr, data)
            self.call("ReleaseMonLock", mon, 1)

        self.assertEqual(self.call("Cfru_FollowerSpriteId", 0), 0)
        with self.intercept(
            {
                "ReadWholeNarcMemberByIdPair": read_personal,
                "Heap_Alloc": lambda: self.cpu.reg_write(UC_ARM_REG_R0, allocation),
                "Heap_Free": lambda: None,
            }
        ):
            for species, pid, ot, form, female, shiny in (
                (25, 0, 0, 0, 1, 1),
                (25, 0, 12345, 0, 1, 0),
                (25, 255, 12345, 0, 0, 0),
                (25, 255, 12345, 1, 0, 0),
                (913, 1, 1, 1, 0, 1),
            ):
                make_mon(species, pid, ot, form)
                before = bytes(self.cpu.mem_read(mon, 236))
                expected = 0x4000 + 2 * self.rows[species, form, female] + shiny
                self.assertEqual(self.call("Cfru_FollowerSpriteId", mon), expected)
                count = len(reads)
                self.assertGreater(count, 0)
                self.assertEqual(self.call("Cfru_FollowerSpriteId", mon), expected)
                self.assertEqual(len(reads), count)
                self.assertEqual(bytes(self.cpu.mem_read(mon, 236)), before)
            before = len(reads)
            set_attr(76, 1)
            self.assertEqual(self.call("Cfru_FollowerSpriteId", mon), 0)
            self.assertEqual(len(reads), before)

    def test_streamed_textures_use_independent_cache_keys(self):
        manager = 0x02321000
        cached = set()
        requests = []

        def resident():
            key = self.cpu.reg_read(UC_ARM_REG_R1)
            self.cpu.reg_write(UC_ARM_REG_R0, int(key in cached))

        def load():
            key, member, mode = [self.cpu.reg_read(r) for r in (UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3)]
            requests.append((key, member, mode))
            cached.add(key)
            self.cpu.reg_write(UC_ARM_REG_R0, 0)

        sprite = 0x4000 + 2 * self.rows[25, 0, 1]
        member = 414 + sprite - 0x4000
        with self.intercept(
            {
                "sub_02020EF8": lambda: self.cpu.reg_write(UC_ARM_REG_R0, 1),
                "ov05_021F3084": resident,
                "ov05_021F2FD0": load,
            }
        ):
            for fn, key in (
                ("ov05_021F2460", 71),
                ("ov05_021F244C", sprite),
                ("ov05_021F2460", sprite + 1),
                ("ov05_021F2460", sprite),
                ("ov05_021F244C", 71),
            ):
                self.assertEqual(self.call(fn, manager, key), 1)
        self.assertEqual(requests, [(71, 69, 1), (sprite, member, 0), (sprite + 1, member + 1, 1)])
        for fn in ("sub_02058D4C", "ov05_021F1DD4", "ov05_021F2DC0"):
            self.assertEqual(self.call(fn, sprite), self.call(fn, 71))

    def test_snapshot_loads_geometry_animation_and_unique_texture(self):
        obj, manager, allocation, buffer = (0x02321000, 0x02322000, 0x02323000, 0x02324000)

        class ModelReady(Exception):
            pass

        def result(value):
            return lambda: self.cpu.reg_write(UC_ARM_REG_R0, value)

        def resource():
            requests.append(self.cpu.reg_read(UC_ARM_REG_R1))
            self.cpu.reg_write(UC_ARM_REG_R0, buffer)

        def ready():
            raise ModelReady

        def snapshot(sprite):
            requests.clear()
            self.call("MapObject_SetSpriteID", obj, sprite)
            with self.assertRaises(ModelReady):
                self.call("ov05_021F34DC", obj, 0)
            return list(requests)

        requests = []
        with self.intercept(
            {
                "ov05_021F2F3C": result(manager),
                "ov05_021F2D48": result(manager),
                "ov05_021F0514": result(buffer),
                "Heap_AllocAtEnd": result(allocation),
                "ov05_021F2DB0": resource,
                "sub_0202227C": result(0),
                "NNS_G3dGetTex": ready,
            }
        ):
            retail = snapshot(71)
            self.assertEqual(len(retail), 3)
            self.assertEqual(retail[2], 69)
            sprite = 0x4000 + 2 * self.rows[913, 1, 0] + 1
            self.assertEqual(snapshot(sprite), [*retail[:2], 414 + sprite - 0x4000])


if __name__ == "__main__":
    unittest.main()
