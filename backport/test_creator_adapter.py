"""Exercise Diamond's native creator child overlay and packed Pokémon art."""

import struct
import unittest

from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2

import test_rom as support


class CreatorAdapter(unittest.TestCase):
    call = support.DiamondROM.call
    intercept = support.DiamondROM.intercept
    archive = support.DiamondROM.archive
    u32 = support.DiamondROM.u32

    @classmethod
    def setUpClass(cls):
        support.DiamondROM.setUpClass.__func__(cls)
        cls.child = cls.rom.loadArm9Overlays([72])[72]
        cls.cpu.mem_write(cls.child.ramAddress, bytes(cls.child.data))
        cls.packed = {
            key: cls.archive(cls, f"poketool/pokegra/{name}.narc")
            for key, name in ((4, "pokegra"), (117, "otherpoke"))
        }

    def test_field_command_and_overlay(self):
        command = self.u32(self.symbol["gScriptCmdTable"] + 0x2E3 * 4)
        self.assertEqual(command, self.symbol["ScrCmd_CfruCreator"] | 1)
        for name in ("CrUiSize", "CrUiDraw", "CrUiInput", "CrAdd", "CrLevelMoves"):
            self.assertLessEqual(self.child.ramAddress, self.symbol[name])
            self.assertLess(self.symbol[name], self.child.ramAddress + self.child.ramSize)
        self.assertGreater(self.call("CrUiSize"), 80 * 80 * 2)

    def render(self, species, form=0, gender=0, shiny=0):
        mon, output, scratch = 0x02300000, 0x02301000, 0x02310000
        self.cpu.mem_write(mon, bytes(192))
        self.cpu.mem_write(mon, struct.pack("<HH", species, form))
        self.cpu.mem_write(mon + 19, bytes((gender, shiny)))
        self.cpu.mem_write(output, bytes([0x77]) * (80 * 80 * 2))
        frees = []
        allocs = []

        def member(a, b):
            return self.packed[self.cpu.reg_read(a)][self.cpu.reg_read(b)]

        def size():
            self.cpu.reg_write(UC_ARM_REG_R0, len(member(UC_ARM_REG_R0, UC_ARM_REG_R1)))

        def alloc():
            address = scratch + len(allocs) * 0x4000
            allocs.append(address)
            self.cpu.reg_write(UC_ARM_REG_R0, address)

        def read():
            data = member(UC_ARM_REG_R1, UC_ARM_REG_R2)
            self.cpu.mem_write(self.cpu.reg_read(UC_ARM_REG_R0), bytes(data))

        with self.intercept({
            "GetNarcMemberSizeByIdPair": size,
            "Heap_Alloc": alloc,
            "ReadWholeNarcMemberByIdPair": read,
            "Heap_Free": lambda: frees.append(self.cpu.reg_read(UC_ARM_REG_R0)),
        }):
            self.call("CrPortrait", 0, mon, output, instruction_limit=400000)
        self.assertEqual(sorted(frees), allocs)
        self.assertEqual(len(allocs), 2)
        pixels = struct.unpack("<6400H", self.cpu.mem_read(output, 12800))
        opaque = [p for p in pixels if p]
        self.assertGreater(len(opaque), 250)
        self.assertLess(len(opaque), 6200)
        self.assertGreater(len(set(opaque)), 3)
        self.assertTrue(all(p & 0x8000 for p in opaque))
        return pixels

    def test_front_art_forms_and_shiny_palette(self):
        male = self.render(25)
        female = self.render(25, gender=1)
        shiny = self.render(25, shiny=1)
        self.assertNotEqual(male, female)
        self.assertNotEqual(male, shiny)
        self.assertEqual([bool(p) for p in male], [bool(p) for p in shiny])
        self.assertNotEqual(self.render(25, form=1), male)
        self.assertNotEqual(self.render(502), male)
