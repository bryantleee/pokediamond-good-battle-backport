"""Run after make cfru. Exercise the delivered Diamond executable and Nitro archives."""
import csv
import json
import struct
import unittest
from pathlib import Path

from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3, UC_ARM_REG_SP
import test_rom
import animations


class Expansion(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.game = test_rom.DiamondROM()
        cls.game.setUpClass()
        entries = json.loads(Path("backport/new_moves.json").read_text())
        cls.moves = {entry["symbol"]: entry["id"] for entry in entries}

    def setUp(self):
        self.game.setUp()

    def test_vm_buffer_and_effect_links(self):
        g = self.game
        records = g.archive("poketool/waza/waza_tbl.narc")
        effects = g.archive("battle/skill/be_seq.narc")
        for move in self.moves.values():
            effect, = struct.unpack_from("<H", records[move])
            self.assertGreater(len(effects[effect]), 0)
        for bank in ("be_seq", "sub_seq", "waza_seq"):
            for source in Path(f"backport/scripts/{bank}").glob("*.s"):
                index = int(source.stem.split("_")[0])
                script = g.archive(f"battle/skill/{bank}.narc")[index]
                self.assertLessEqual(len(script), 400 * 4, source)
                self.assertEqual(len(script) % 4, 0, source)

    def test_native_animation_programs(self):
        g = self.game
        archive = g.archive("wazaeffect/we.arc")
        particles = g.archive("wazaeffect/effectdata/waza_particle.narc")
        for index, name, _, _, _ in animations.moves():
            self.assertEqual(g.call("Cfru_MoveAnimationMember", index), index)
            program = animations.unpack(archive[index])
            self.assertEqual(animations.check(program), bytes(archive[index]), name)
            self.assertGreater(len(program), 2, name)
            for command in program:
                if command[0] == 51:
                    self.assertLess(command[2], len(particles), name)
                    self.assertEqual(particles[command[2]][:8], b" APS12_1", name)
        self.assertEqual(g.call("Cfru_MoveAnimationMember", 740), 1)
        self.assertNotEqual(archive[self.moves["MOONBLAST"]], archive[296])
        self.assertNotEqual(archive[self.moves["SCALD"]], archive[352])

    def test_hp_bar_animation_option_and_interruption(self):
        g = self.game
        system, task1, task2 = 0x02310000, 0x02316000, 0x02317000
        flags = 0x02318000
        # Use the real native animation setup, with no NitroFS reads for the move's other graphics flag.
        with g.intercept({"GetWazaAttr": lambda: g.cpu.reg_write(UC_ARM_REG_R0, 0x80),
                          "Save_SetDirtyBit": lambda: None}):
            for setting in (1, 0):
                g.call("Cfru_SetHideMoveHpBars", setting)
                g.set32(0x023F0000, self.moves["SCALD"])
                g.call("ov11_022545B4", flags, flags + 1, 0, 0)
                self.assertEqual(bytes(g.cpu.mem_read(flags, 2)), bytes([setting, 1]))

        g.set32(system + 0x30, g.ctx)
        g.set32(system + 0x44, 4)
        graphics = []
        for battler in range(4):
            display = 0x02311000 + battler * 0x200
            g.set32(system + 0x34 + 4 * battler, display)
            g.set32(display + 0x50, 100)
            for part in range(2):
                managed = 0x02312000 + 8 * battler + 4 * part
                sprite = 0x02313000 + 0x100 * battler + 0x60 * part
                g.set32(display + 0x2C + 4 * part, managed)
                g.set32(managed, sprite)
                graphics.append(sprite + 0x34)
        initial = [1, 0, 1, 1, 0, 0, 1, 0]
        for address, value in zip(graphics, initial):
            g.cpu.mem_write(address, bytes([value]))
        def values():
            return [g.cpu.mem_read(address, 1)[0] for address in graphics]
        for owner in (task1, task1, task2):
            g.call("Cfru_HideAnimationBars", system, owner)
            self.assertEqual(values(), [0] * 8)
        g.call("Cfru_RestoreAnimationBars", system, task1)  # Late cleanup for the replaced animation.
        self.assertEqual(values(), [0] * 8)
        g.set32(0x02311000 + 3 * 0x200 + 0x50, 0)  # Fainted while the panel was hidden.
        g.call("Cfru_RestoreAnimationBars", system, 0)  # Command-selection fallback after interruption.
        self.assertEqual(values(), initial[:6] + [0, 0])
        g.call("Cfru_RestoreAnimationBars", system, task2)
        self.assertEqual(values(), initial[:6] + [0, 0])

    def test_shared_variable_power(self):
        g = self.game
        mon = g.ctx + 0x2D40
        target = mon + 0xC0
        def power(name, base):
            g.set32(0x023F0000, base)  # fifth argument, ARM calling convention
            return g.call("Cfru_VariableMovePower", g.ctx, self.moves[name], 0, 1)

        self.assertEqual(power("ACROBATICS", 55), 110)
        g.cpu.mem_write(mon + 0x78, b"\x01\0")
        self.assertEqual(power("ACROBATICS", 55), 55)
        for status, hex_power, poison_power in ((0, 65, 65), (8, 130, 130), (128, 130, 130), (16, 130, 65)):
            g.set32(target + 0x6C, status)
            self.assertEqual(power("HEX", 65), hex_power)
            self.assertEqual(power("VENOSHOCK", 65), poison_power)
        g.cpu.mem_write(mon + 0x18, bytes([6, 8, 4, 12, 6, 7, 6, 6]))
        self.assertEqual(power("STORED_POWER", 20), 200)
        g.set32(mon + 0x20, 500)
        for weight, expected in ((501, 40), (250, 60), (125, 100), (100, 120)):
            g.set32(target + 0x20, weight)
            self.assertEqual(power("HEAT_CRASH", 1), expected)
        g.set32(g.ctx + 0x21F4, 100)
        for speed, expected in ((99, 40), (100, 60), (200, 80), (300, 120), (400, 150)):
            g.set32(g.ctx + 0x21F0, speed)
            self.assertEqual(power("ELECTRO_BALL", 1), expected)

    def test_terrain_lifecycle(self):
        g = self.game
        mon = g.ctx + 0x2D40
        target = mon + 0xC0
        g.set32(g.ctx + 0x180, 0x11)  # two unrelated field bits
        self.assertEqual(g.call("Cfru_SetTerrain", g.ctx, 12, 5), 1)
        self.assertEqual(g.call("Cfru_SetTerrain", g.ctx, 12, 8), 0)
        g.set32(mon + 0x4C, 60)
        g.set32(mon + 0x50, 100)
        self.assertEqual(g.call("Cfru_GrassyRecovery", g.ctx, 0), 1)
        g.cpu.mem_write(mon + 0x24, bytes([2, 0]))  # airborne Flying type
        self.assertEqual(g.call("Cfru_GrassyRecovery", g.ctx, 0), 0)
        g.cpu.mem_write(mon + 0x78, struct.pack("<H", 278))  # Iron Ball
        self.assertEqual(g.call("Cfru_GrassyRecovery", g.ctx, 0), 1)
        self.assertEqual([g.call("Cfru_TickTerrain", g.ctx) for _ in range(5)], [0, 0, 0, 0, 1])
        self.assertEqual(g.u32(g.ctx + 0x180), 0x11)
        self.assertEqual(g.call("Cfru_SetTerrain", g.ctx, 23, 8), 1)
        for battler in (0, 1):
            self.assertEqual(g.call("Cfru_TerrainBlocksStatus", g.ctx, battler, 0), 1)
        g.cpu.mem_write(target + 0x27, bytes([26]))  # Levitate
        self.assertEqual(g.call("Cfru_TerrainBlocksStatus", g.ctx, 1, 0), 0)
        self.assertEqual(g.call("Cfru_SetTerrain", g.ctx, 13, 5), 1)
        self.assertEqual(g.call("Cfru_TerrainBlocksStatus", g.ctx, 0, 0), 0)
        self.assertEqual(g.call("Cfru_TerrainBlocksStatus", g.ctx, 0, 1), 1)
        self.assertEqual(g.call("Cfru_SetTerrain", g.ctx, 255, 0), 1)
        self.assertEqual(g.u32(g.ctx + 0x180), 0x11)

    def test_ring_target_and_binding_band(self):
        g = self.game
        mon, foe, row, system = g.ctx+0x2D40, g.ctx+0x2E00, 0x02318000, 0x02310000
        g.set32(system+0x44,2)
        g.set32(g.ctx+0x2120,0x02320000)
        g.set32(g.ctx+0x6C,1)
        g.cpu.mem_write(mon+0x24,bytes([10,10]))
        g.cpu.mem_write(foe+0x24,bytes([2,2]))
        g.cpu.mem_write(row,bytes([4,2,0]))
        for item, expected in ((649,10),(648,0)):
            g.cpu.mem_write(foe+0x78,struct.pack("<H",item))
            self.assertEqual(g.call("Cfru_HeldMatchup",89,row,g.ctx,1),expected)
            g.script("be_seq",301)
            self.assertEqual(g.step_until({38,50}),38 if item == 649 else 50)
        self.assertEqual(g.call("ov11_0224C12C",g.ctx,649,1),249)
        self.assertEqual(g.call("Cfru_PreviewHeldMatchup",89,row,249),10)
        g.cpu.mem_write(row,bytes([12,10,5]))
        self.assertEqual(g.call("Cfru_PreviewHeldMatchup",22,row,249),5)
        g.cpu.mem_write(foe+0x78,bytes(2))
        g.set32(foe+0x50,120)
        g.set32(foe+0x8C,0)
        for item, expected in ((648,-20),(649,-15)):
            g.cpu.mem_write(mon+0x78,struct.pack("<H",item))
            self.assertEqual(g.call("Cfru_BindingLoss",g.ctx,1),expected & 0xFFFFFFFF)
        g.cpu.mem_write(mon+0x78,struct.pack("<H",648))
        g.call("Cfru_GmaxBind",g.ctx,0,1,1219)
        self.assertIn((g.u32(foe+0x70)>>13)&7,(4,5))
        self.assertEqual((g.u32(foe+0x8C)>>6)&3,1)
        self.assertEqual(struct.unpack("<H",g.cpu.mem_read(foe+0xAA,2))[0],328)  # Sand Tomb
        g.cpu.mem_write(mon+0x78,bytes(2))
        g.cpu.mem_write(g.ctx+0x219C,b"\x01")
        self.assertEqual(g.call("Cfru_BindingLoss",g.ctx,1),0xFFFFFFEC)
        g.call("Cfru_ClearMoveVolatiles",g.ctx,1)
        self.assertEqual(g.call("Cfru_BindingLoss",g.ctx,1),0xFFFFFFF1)
        g.set32(foe+0x50,1)
        self.assertEqual(g.call("Cfru_BindingLoss",g.ctx,1),0xFFFFFFFF)

    def test_room_service_and_utility_umbrella(self):
        g = self.game
        user, target, system = g.ctx+0x2D40, g.ctx+0x2E00, 0x02310000
        g.set32(system+0x44,2)
        g.set32(g.ctx+0x2120,0x02320000)
        g.set32(g.ctx+0x6C,1)
        g.set32(target+0x4C,100)
        g.cpu.mem_write(target+0x78,struct.pack("<H",650))
        g.cpu.mem_write(target+0x1B,b"\x06")
        self.assertEqual(g.call("Cfru_ReadyReactiveItem",g.ctx,1),0)
        g.set32(g.ctx+0x180,5<<16)
        self.assertEqual(g.call("Cfru_ReadyReactiveItem",g.ctx,1),337)
        self.assertEqual(g.u32(g.ctx+0x8C),24)
        self.assertEqual(g.u32(g.ctx+0x118),1)
        g.cpu.mem_write(target+0x1B,b"\0")
        self.assertEqual(g.call("Cfru_ReadyReactiveItem",g.ctx,1),0)
        g.cpu.mem_write(target+0x78,struct.pack("<H",651))
        for raw, shielded in ((0x30,0),(3,0),(0x0C,0x0C),(0xC0,0xC0),(0x20031,0x20000)):
            self.assertEqual(g.call("Cfru_LocalWeather",g.ctx,1,raw),shielded)
            self.assertEqual(g.call("Cfru_LocalWeather",g.ctx,0,raw),raw)
        g.set32(g.ctx+0x64,1)
        g.set32(target+0x50,120)
        g.set32(g.ctx+0x3044,311)
        g.cpu.mem_write(g.ctx+0x3E1+16*311,b"\x32")
        def command(opcode):
            g.set32(g.ctx+0x2700,opcode)
            g.set32(g.ctx+0xB4,0)
            fn=g.u32(g.symbol["ov11_0225DDE4"]+4*opcode)
            g.call(fn,system,g.ctx)
        with g.intercept({"ov11_02246870":lambda:g.cpu.reg_write(UC_ARM_REG_R0,0)}):
            for field,item,power,healing in ((3,651,50,60),(3,0,100,30),(0x30,651,50,60),(0x30,0,100,80),(0xC0,651,100,30)):
                g.set32(g.ctx+0x180,field)
                g.cpu.mem_write(target+0x78,struct.pack("<H",item))
                command(141)
                self.assertEqual(g.u32(g.ctx+0x2154),power)
                command(118)
                self.assertEqual(g.u32(g.ctx+0x215C),healing)
                self.assertEqual(g.u32(g.ctx+0x180),field)
        g.set32(g.ctx+0x64,0)
        g.set32(g.ctx+0x94,1)
        g.set32(g.ctx+0x180,0x30)
        g.set32(g.ctx+0xB0,18)
        self.assertEqual(g.call("Cfru_ScriptUmbrella",g.ctx),1)
        g.set32(g.ctx+0xB0,151)
        g.set32(g.ctx+0x3044,76)
        self.assertEqual(g.call("Cfru_ScriptUmbrella",g.ctx),0)

    def test_predictive_trainer_switching_and_replacement(self):
        g = self.game
        overlay = g.rom.loadArm9Overlays([16])[16]
        g.cpu.mem_write(overlay.ramAddress, bytes(overlay.data))
        system, party = 0x02310000, 0x02328000
        g.set32(system+0x30,g.ctx)
        g.set32(system+0x2C,1)
        g.set32(system+0x44,2)
        g.set32(system+0x6C,party)
        for battler in range(4):
            display = 0x02312000 + 0x200*battler
            g.set32(system+0x34+4*battler,display)
            g.cpu.mem_write(display+0x195,bytes([battler]))
        g.set32(g.ctx+0x2120,0x02320000)
        g.cpu.mem_write(g.ctx+0x21A4,bytes([6]*4))
        g.cpu.mem_write(party,bytes(8+236*5))
        g.set32(party,6)
        g.set32(party+4,5)
        records = g.archive("poketool/waza/waza_tbl.narc")
        for move in (33,53,55,56,85,89):
            g.cpu.mem_write(g.ctx+0x3DE+16*move,bytes(records[move]))
        mons = g.ctx+0x2D40
        def active(battler,types,move,hp,speed):
            mon = mons+0xC0*battler
            g.cpu.mem_write(mon,struct.pack("<6H",25,100,100,speed,100,100))
            g.cpu.mem_write(mon+0x18, bytes([6]*8))
            g.cpu.mem_write(mon+0x24,bytes(types))
            g.cpu.mem_write(mon+0xC,struct.pack("<4H",move,0,0,0))
            g.cpu.mem_write(mon+0x2C,bytes([20,0,0,0]))
            g.cpu.mem_write(mon+0x34,bytes([50]))
            g.set32(mon+0x4C,hp)
            g.set32(mon+0x50,120)
        def bench(slot,species,move,hp,ability=0):
            mon = party+8+slot*236
            g.cpu.mem_write(mon+4,struct.pack("<H",3))  # Unencrypted boxed and party data.
            g.cpu.mem_write(mon+8,struct.pack("<H",species))
            g.cpu.mem_write(mon+8+13,bytes([ability]))
            g.cpu.mem_write(mon+40,struct.pack("<4H",move,0,0,0))
            g.cpu.mem_write(mon+48,bytes([20,0,0,0]))
            g.cpu.mem_write(mon+140,bytes([50,0]))
            g.cpu.mem_write(mon+142,struct.pack("<7H",hp,120,100,100,90,100,100))
        active(0,(13,13),85,120,110)
        active(1,(11,11),55,35,80)
        bench(0,7,55,35)
        bench(1,27,89,120)
        bench(2,60,55,120,11)  # Water Absorb
        bench(3,4,53,0)
        bench(4,1,33,0)
        types = {7:11,27:4,60:11,4:10,1:12}
        def personal():
            species = g.cpu.reg_read(UC_ARM_REG_R0)
            g.cpu.reg_write(UC_ARM_REG_R0,types[species])
        def decision(symbol,*args):
            return g.call(symbol,*args,instruction_limit=1600000)
        with g.intercept({"GetMonBaseStat_HandleFormConversion":personal}):
            # The trainer does not use the player's unobserved Thunderbolt.
            self.assertEqual(decision("Cfru_ChooseSwitch",system,g.ctx,1,1),6)
            g.cpu.mem_write(g.ctx+0x370,struct.pack("<H",85))
            # The actual trainer command commits a switch, choosing the Ground reserve.
            self.assertEqual(decision("ov16_021F45A4",system,1),3)
            self.assertEqual(g.cpu.mem_read(g.ctx+0x21A5,1)[0],1)
            g.cpu.mem_write(g.ctx+0x21A5,b"\x06")
            self.assertEqual(decision("Cfru_ChooseSwitch",system,g.ctx,1,1),6)
            # Forced party selection also considers an observed attack. Water Absorb
            # can take Hydro Pump safely while a Ground replacement is vulnerable.
            active(0,(11,11),56,120,110)
            g.cpu.mem_write(g.ctx+0x370,struct.pack("<H",56))
            self.assertEqual(decision("ov16_021F4698",system,1),2)
            # A doubles partner sharing the reserve prevents selecting its occupied slot.
            g.set32(system+0x44,4)
            g.set32(system+0x2C,3)
            g.cpu.mem_write(g.ctx+0x219C+3,b"\x02")
            active(3,(11,11),55,120,95)
            self.assertEqual(decision("ov16_021F4698",system,1),1)
            # With only Thunderbolt revealed, choose Ground. The second foe's Hydro
            # Pump changes the choice, even while considering the first foe's attack.
            g.cpu.mem_write(g.ctx+0x219C+3,b"\x04")
            active(0,(13,13),85,120,110)
            g.cpu.mem_write(mons+8,struct.pack("<H",45))
            g.cpu.mem_write(g.ctx+0x370,struct.pack("<H",85))
            self.assertEqual(decision("ov16_021F4698",system,1),1)
            active(2,(11,11),56,120,115)
            g.cpu.mem_write(mons+2*0xC0+8,struct.pack("<H",180))
            g.cpu.mem_write(g.ctx+0x370+16,struct.pack("<H",56))
            self.assertEqual(decision("ov16_021F4698",system,1),2)
            # A resist/immune reserve cannot enter the field at 1 HP through
            # Stealth Rock unless it has Heavy-Duty Boots.
            g.set32(system+0x44,2)
            g.set32(system+0x2C,1)
            bench(1,27,89,1)
            g.set32(g.ctx+0x1C0,128)
            self.assertEqual(decision("ov16_021F4698",system,1),2)
            g.cpu.mem_write(party+8+236+10,struct.pack("<H",559))
            self.assertEqual(decision("ov16_021F4698",system,1),1)

    def test_modern_switch_restrictions(self):
        g,system = self.game,0x02310000
        g.set32(system+0x44,4)
        mon,enemy,ally = g.ctx+0x2D40,g.ctx+0x2E00,g.ctx+0x2EC0
        g.set32(enemy+0x4C,100)
        g.cpu.mem_write(enemy+0x27,bytes([71]))  # Arena Trap
        for typ,item,expected in ((0,0,1),(2,0,0),(7,0,0),(0,558,0),(0,295,0)):
            g.cpu.mem_write(mon+0x24,bytes([typ,typ]))
            g.cpu.mem_write(mon+0x78,struct.pack("<H",item))
            self.assertEqual(g.call("ov11_02249E80",system,g.ctx,0),expected)
        g.cpu.mem_write(mon+0x78,struct.pack("<H",558))
        g.set32(mon+0x8C,1<<19)  # An embargoed Air Balloon cannot lift its holder.
        self.assertEqual(g.call("ov11_02249E80",system,g.ctx,0),1)
        g.set32(mon+0x8C,0)
        g.cpu.mem_write(mon+0x78,bytes(2))
        g.cpu.mem_write(mon+0x27,bytes([26]))
        self.assertEqual(g.call("ov11_02249E80",system,g.ctx,0),0)
        g.set32(ally+0x4C,100)
        g.cpu.mem_write(ally+0x27,bytes([236]))
        self.assertEqual(g.call("Cfru_IsGrounded",g.ctx,0),1)
        g.cpu.mem_write(ally+0x27,bytes([0]))
        g.cpu.mem_write(enemy+0x27,bytes([23]))
        g.cpu.mem_write(mon+0x27,bytes([23]))
        self.assertEqual(g.call("ov11_02249E80",system,g.ctx,0),0)
        g.set32(mon+0x70,1<<26)
        self.assertEqual(g.call("ov11_02249E80",system,g.ctx,0),1)
        g.cpu.mem_write(mon+0x24,bytes([7,7]))
        self.assertEqual(g.call("ov11_02249E80",system,g.ctx,0),0)

    def test_mat_block_uses_actual_entry_turn(self):
        g = self.game
        g.set32(g.ctx+0x3044,self.moves["MAT_BLOCK"])
        g.set32(g.ctx+0x2DD4,4)
        g.set32(g.ctx+0x2DE0,55)  # An unrelated active substitute can have HP.
        for turn,expected in ((4,60),(5,50)):
            g.set32(g.ctx+0x150,turn)
            g.script("be_seq",339)
            self.assertEqual(g.step_until({50,60}),expected)

    def test_persistent_terrain_graphics(self):
        g = self.game
        backgrounds = g.archive("battle/graphic/batt_bg.narc")
        system, original, palette, packed = 0x02310000, 0x02350000, 0x02360000, 0x02370000
        for offset, address in ((0x30, g.ctx), (4, 0x02330000), (0x28, 0x02331000),
                                (0x21C, original), (0x220, palette)):
            g.set32(system + offset, address)
        original_pixels = bytes([1, 0x71]) * 32768
        g.cpu.mem_write(original, original_pixels)
        g.cpu.mem_write(palette, bytes(range(256)) * 2)
        output, loaded, palettes = bytearray(65536), [], []
        reg = g.cpu.reg_read
        def read_terrain():
            index = reg(UC_ARM_REG_R1)
            loaded.append(index)
            g.cpu.mem_write(packed, bytes(backgrounds[index]))
            g.cpu.reg_write(UC_ARM_REG_R0, packed)
        def tiles():
            start = 64 * g.u32(reg(UC_ARM_REG_SP))
            size = reg(UC_ARM_REG_R3)
            self.assertEqual(reg(UC_ARM_REG_R1), 3)
            self.assertLessEqual(start + size, len(output))
            output[start:start + size] = g.cpu.mem_read(reg(UC_ARM_REG_R2), size)
        def upload_palette():
            palettes.append(bytes(g.cpu.mem_read(reg(UC_ARM_REG_R1), 32)))
        with g.intercept({"AllocAtEndAndReadWholeNarcMemberByIdPair": read_terrain, "Heap_Free": lambda: None,
                          "BG_LoadCharTilesData": tiles, "PaletteData_LoadPalette": upload_palette,
                          "BG_LoadPlttData": upload_palette}):
            for kind, type_id in enumerate((13, 12, 23, 14), 257):
                g.call("Cfru_SetTerrain", g.ctx, type_id, 5)
                g.call("Cfru_RenderTerrain", system, 0, instruction_limit=2000000)
                art = backgrounds[kind]
                expected = b"".join(bytes([color]) * (count + 1) for count, color in zip(art[32::2], art[33::2]))
                self.assertEqual(len(expected), len(output))
                self.assertEqual(output[::2], expected[::2])
                self.assertEqual(output[1::2], original_pixels[1::2])
                self.assertEqual(palettes[-2:], [art[:32]] * 2)
                g.call("Cfru_RenderTerrain", system, 0)
                self.assertEqual(loaded.count(kind), 1)
                g.call("Cfru_RenderTerrain", system, 1, instruction_limit=2000000)
                self.assertEqual(loaded.count(kind), 2)
            for _ in range(5):
                g.call("Cfru_TickTerrain", g.ctx)
            g.call("Cfru_RenderTerrain", system, 0)
            self.assertEqual(output, original_pixels)
            self.assertEqual(palettes[-2:], [bytes(range(32, 64))] * 2)

    def test_raid_move_restrictions_in_selection_and_execution(self):
        g = self.game
        boss = g.ctx + 0x2E00
        g.cpu.mem_write(boss, struct.pack("<H", 25))
        g.set32(boss + 0x4C, 60)
        g.set32(boss + 0x50, 60)
        instruct, shell_trap = self.moves["INSTRUCT"], self.moves["SHELL_TRAP"]
        moves = struct.pack("<4H", 33, instruct, shell_trap, self.moves["HEAVY_SLAM"])
        g.cpu.mem_write(g.ctx + 0x2D40 + 12, moves)
        g.cpu.mem_write(boss + 12, moves)
        self.assertFalse(g.call("Cfru_FormatForbidsMove", g.ctx, 0, 1, instruct))
        g.call("Cfru_SetPendingRaid", 25, 2)
        with g.intercept({"ov11_02230014": lambda: g.cpu.reg_write(UC_ARM_REG_R0, 0x02320000)}):
            g.call("Cfru_GimmickOnLoad", 0x02310000, g.ctx, 1)
        self.assertEqual(g.call("Cfru_UnusableMoveMask", g.ctx, 0, 1, 0x100), 3)
        self.assertEqual(g.call("Cfru_UnusableMoveMask", g.ctx, 1, 1, 0x100), 7)
        self.assertEqual(g.call("Cfru_UnusableMoveMask", g.ctx, 1, 0, 4), 0)
        for move, user, target, result in ((instruct, 0, 1, 75), (shell_trap, 0, 1, 0),
                                           (shell_trap, 1, 0, 75), (self.moves["HEAVY_SLAM"], 0, 1, 75),
                                           (self.moves["HEAVY_SLAM"], 1, 0, 0)):
            g.set32(g.ctx + 0x3044, move)
            self.assertEqual(g.call("Cfru_MoveImmune", g.ctx, user, target, 0), result)

    def test_freeze_dry_matchups(self):
        g = self.game
        row = 0x02340000
        g.cpu.mem_write(row, bytes([15, 11, 5]))
        move = self.moves["FREEZE_DRY"]
        for mode, expected in ((0, 20), (3, 5)):
            with g.intercept({"Cfru_FacilityInverse": lambda: g.cpu.reg_write(UC_ARM_REG_R0, int(mode == 3))}):
                self.assertEqual(g.call("Cfru_MoveMatchup", move, row), expected)
                self.assertEqual(g.call("Cfru_MoveMatchup", 58, row), 5)

    def test_drive_memory_and_flying_press(self):
        g = self.game
        item = g.ctx + 0x2DB8
        for held, move, expected in ((580, "TECHNO_BLAST", 11), (581, "TECHNO_BLAST", 13),
                                    (582, "TECHNO_BLAST", 10), (583, "TECHNO_BLAST", 15),
                                    (584, "MULTI_ATTACK", 1), (600, "MULTI_ATTACK", 23),
                                    (100, "MULTI_ATTACK", 0)):
            with self.subTest(item=held):
                g.cpu.mem_write(item, struct.pack("<H", held))
                self.assertEqual(g.call("Cfru_FieldMoveType", g.ctx, self.moves[move], 0, 0), expected)
        self.assertEqual(g.call("Cfru_UsesTypeRow", self.moves["FLYING_PRESS"], 1, 2), 1)
        self.assertEqual(g.call("Cfru_UsesTypeRow", self.moves["FLYING_PRESS"], 1, 1), 1)
        self.assertEqual(g.call("Cfru_UsesTypeRow", self.moves["FLYING_PRESS"], 1, 11), 0)
        self.assertEqual(g.call("Cfru_UsesTypeRow", 2, 1, 2), 0)

    def test_double_battle_darts_and_terrain_range(self):
        g = self.game
        system = 0x02310000
        g.set32(system + 0x44, 4)
        mon = g.ctx + 0x2D40
        for battler in (1, 3):
            g.set32(mon + battler * 0xC0 + 0x4C, 100)
        darts = self.moves["DRAGON_DARTS"]
        g.set32(g.ctx + 0x3044, darts)
        g.set32(g.ctx + 0x6C, 1)
        g.cpu.mem_write(g.ctx + 0x217C, b"\x02")
        self.assertEqual(g.call("Cfru_FirstDart", system, g.ctx, 0, 1), 1)
        self.assertEqual(g.call("Cfru_SecondDart", system, g.ctx), 1)
        self.assertEqual(g.u32(g.ctx + 0x6C), 3)
        g.cpu.mem_write(mon + 0xC0 + 0x24, bytes([23, 23]))  # Fairy
        self.assertEqual(g.call("Cfru_FirstDart", system, g.ctx, 0, 1), 3)
        self.assertEqual(g.call("Cfru_SecondDart", system, g.ctx), 0)
        move = self.moves["EXPANDING_FORCE"]
        self.assertEqual(g.call("Cfru_TargetRange", g.ctx, 0, move, 0), 0)
        g.call("Cfru_SetTerrain", g.ctx, 14, 5)
        self.assertEqual(g.call("Cfru_TargetRange", g.ctx, 0, move, 0), 4)
        g.cpu.mem_write(mon + 0x24, b"\x02\x02")
        self.assertEqual(g.call("Cfru_TargetRange", g.ctx, 0, move, 4), 0)

    def test_third_type_sky_drop_and_telekinesis(self):
        g = self.game
        system = 0x02310000
        g.set32(system + 0x44, 2)
        g.set32(g.ctx + 0x6C, 1)
        for name, kind in (("TRICK_OR_TREAT", 7), ("FORESTS_CURSE", 12)):
            g.set32(g.ctx + 0x3044, self.moves[name])
            g.script("be_seq", 356)
            self.assertEqual(g.step_until({60, 218}), 60)
            self.assertEqual(g.call("Cfru_ExtraType", g.ctx, 1), kind)
            g.script("be_seq", 356)
            self.assertEqual(g.step_until({60, 218}), 218)
        g.call("Cfru_ClearMoveVolatiles", g.ctx, 1)
        self.assertEqual(g.call("Cfru_ExtraType", g.ctx, 1), 0)
        g.set32(g.ctx + 0x3044, self.moves["TELEKINESIS"])
        g.script("be_seq", 356)
        self.assertEqual(g.step_until({60, 218}), 60)
        self.assertEqual(g.call("Cfru_IsGrounded", g.ctx, 1), 0)
        self.assertEqual(g.call("Cfru_IgnoreAccuracy", g.ctx, 1, 1), 1)
        g.set32(g.ctx + 0x150, 3)
        self.assertEqual(g.call("Cfru_IgnoreAccuracy", g.ctx, 1, 1), 0)
        g.set32(g.ctx + 0x3044, self.moves["SKY_DROP"])
        g.script("be_seq", 358)
        self.assertEqual(g.step_until({52}), 52)  # pickup now queues the native Fly animation
        self.assertEqual(g.call("Cfru_CannotSwitch", g.ctx, 1), 1)
        self.assertEqual(g.call("Cfru_MoveImmune", g.ctx, 1, 0, 0), 329)
        g.script("be_seq", 358)
        self.assertEqual(g.step_until({38}), 38)
        self.assertEqual(g.call("Cfru_CannotSwitch", g.ctx, 1), 0)

    def test_ai_uses_battle_state_and_original_slots(self):
        g = self.game
        system = 0x02310000
        g.set32(system + 0x44, 2)
        g.cpu.mem_write(g.ctx + 0x3D0, b"\1")
        g.cpu.mem_write(g.ctx + 0x358, bytes([100] * 4))
        moves = [self.moves[name] for name in ("BELCH", "SPOTLIGHT", "STICKY_WEB", "ELECTRIC_TERRAIN")]
        g.cpu.mem_write(g.ctx + 0x2D4C, struct.pack("<4H", *moves))
        g.call("Cfru_AIScoreMoves", system, g.ctx, 0)
        self.assertEqual(bytes(g.cpu.mem_read(g.ctx + 0x358, 4)), bytes([0, 0, 102, 101]))
        g.set32(g.ctx + 0x3044, self.moves["STICKY_WEB"])
        g.script("be_seq", 337)
        self.assertEqual(g.step_until({60, 18, 218}), 60)
        g.call("Cfru_SetTerrain", g.ctx, 13, 5)
        g.cpu.mem_write(g.ctx + 0x358, bytes([100] * 4))
        g.call("Cfru_AIScoreMoves", system, g.ctx, 0)
        self.assertEqual(bytes(g.cpu.mem_read(g.ctx + 0x358, 4)), bytes(4))

    def test_all_three_pledge_combinations(self):
        g = self.game
        for first, second, combined_type, residual, speed, rainbow in (
            ("FIRE", "GRASS", 10, 335, 100, 0),
            ("WATER", "GRASS", 12, 0, 25, 0),
            ("FIRE", "WATER", 11, 0, 100, 1),
        ):
            with self.subTest(first=first, second=second):
                g.setUp()
                g.set32(0x02310044, 4)
                for battler in range(4):
                    g.set32(g.ctx + 0x2D8C + battler * 0xC0, 100)
                g.cpu.mem_write(g.ctx + 0x21E8, bytes(range(4)))
                moves = [self.moves[name + "_PLEDGE"] for name in (first, second)]
                g.set32(g.ctx + 0x3044, moves[0])
                g.set32(g.ctx + 0x6C, 1)
                g.cpu.mem_write(g.ctx + 0x30B8, struct.pack("<H", moves[1]))
                g.script("be_seq", 354)
                self.assertEqual(g.step_until({38, 60}), 60)
                self.assertEqual(bytes(g.cpu.mem_read(g.ctx + 0x21E8, 4)), bytes([0, 2, 1, 3]))
                g.set32(g.ctx + 0x3044, moves[1])
                g.set32(g.ctx + 0x64, 2)
                g.script("be_seq", 354)
                self.assertEqual(g.step_until({38, 60}), 38)
                self.assertEqual(g.u32(g.call("ov11_0223A444", 0, g.ctx, 30)), 150)
                self.assertEqual(g.u32(g.call("ov11_0223A444", 0, g.ctx, 57)), combined_type)
                for _ in range(4):
                    self.assertEqual(g.call("Cfru_PledgeSpeed", g.ctx, 1, 100), speed)
                    self.assertEqual(g.call("Cfru_ResidualMoveScript", g.ctx, 1), residual)
                    self.assertEqual(g.call("Cfru_Rainbow", g.ctx), rainbow)
                    g.call("Cfru_TickTerrain", g.ctx)
                self.assertEqual(g.call("Cfru_PledgeSpeed", g.ctx, 1, 100), 100)
                self.assertEqual(g.call("Cfru_ResidualMoveScript", g.ctx, 1), 0)
                self.assertEqual(g.call("Cfru_Rainbow", g.ctx), 0)

    def test_instruct_uses_targets_move_slot_pp_and_previous_opponent(self):
        g = self.game
        ally, foe, move = 2, 3, 85  # Thunderbolt
        ally_mon = g.ctx + 0x2D40 + 0xC0 * ally
        g.set32(0x02310044, 4)
        g.set32(g.ctx + 0x2D8C + 0xC0 * foe, 100)
        g.set32(g.ctx + 0x64, ally)
        g.set32(g.ctx + 0x6C, foe)
        g.call("Cfru_RecordMoveResult", g.ctx)
        g.cpu.mem_write(ally_mon + 0x0C, struct.pack("<4H", 1, 2, move, 4))
        g.cpu.mem_write(ally_mon + 0x2C, bytes([6, 9, 10, 7]))
        for previous, success in ((165, False), (118, False), (move, True)):
            g.set32(g.ctx + 0x64, 0)
            g.set32(g.ctx + 0x6C, ally)
            g.cpu.mem_write(g.ctx + 0x307C + 2 * ally, struct.pack("<H", previous))
            g.script("be_seq", 357)
            g.set32(g.ctx + 0xB4, 2)
            with g.intercept({"ov11_02245190": lambda: None}):
                command = g.step_until({37, 218})
            self.assertEqual(command, 37 if success else 218)
        self.assertEqual(g.u32(g.ctx + 0x64), ally)
        self.assertEqual(g.u32(g.ctx + 0x6C), foe)
        self.assertEqual(g.u32(g.ctx + 0x124), move)
        self.assertEqual(bytes(g.cpu.mem_read(ally_mon + 0x2C, 4)), bytes([6, 9, 9, 7]))
        g.call("Cfru_FinishInstruct", g.ctx)
        self.assertEqual(g.u32(g.ctx + 0x64), 0)
        self.assertEqual(int.from_bytes(g.cpu.mem_read(g.ctx + 0x307C, 2), "little"), self.moves["INSTRUCT"])

    def test_modern_knock_off_and_called_move_restrictions(self):
        g = self.game
        system = 0x02310000
        mon = g.ctx + 0x2D40
        for trainer, target, item, expected in ((0, 1, 0, 65), (0, 1, 155, 97), (0, 0, 155, 65),
                                                 (1, 0, 155, 97), (1, 1, 555, 97)):
            g.set32(system + 0x2C, trainer)
            g.cpu.mem_write(mon + target * 0xC0 + 0x78, struct.pack("<H", item))
            self.assertEqual(g.call("Cfru_KnockOffPower", system, g.ctx, target, 65), expected)
        for move, banned in ((1, 0), (165, 1), (self.moves["INSTRUCT"], 1)):
            self.assertEqual(bool(g.call("Cfru_BansMetronome", move)), bool(banned))

    def test_dark_void_and_teleport(self):
        g = self.game
        g.set32(0x02310044, 2)
        for species, reflected, result in ((491, 0, 36), (235, 0, 218), (235, 8, 36)):
            g.cpu.mem_write(g.ctx + 0x2D40, struct.pack("<H", species))
            g.set32(g.call("ov11_0223A444", 0, g.ctx, 60), reflected)
            g.script("waza_seq", 464)
            self.assertEqual(g.step_until({36, 218}), result)
        for trainer, user, command in ((0, 0, 116), (0, 1, 32), (1, 0, 116), (1, 1, 116)):
            g.set32(0x0231002C, trainer)
            g.set32(g.ctx + 0x64, user)
            g.script("be_seq", 153)
            self.assertEqual(g.step_until({32, 116}), command)

    def test_environment_move_commands_in_every_terrain(self):
        g = self.game
        system = 0x02310000
        g.set32(system + 0x44, 2)
        for kind, move, secondary in ((13, 85, 5), (12, 412, 1), (23, self.moves["MOONBLAST"], 25), (14, 94, 24)):
            self.assertEqual(g.call("Cfru_SetTerrain", g.ctx, kind, 5), 1)
            g.cpu.mem_write(g.ctx + 0x2D64, bytes(2))
            g.script("be_seq", 197)
            g.call("ov11_022394E8", system, g.ctx)
            self.assertEqual(bytes(g.cpu.mem_read(g.ctx + 0x2D64, 2)), bytes([kind, kind]))
            g.call("ov11_02239578", system, g.ctx)
            self.assertEqual(g.u32(g.ctx + 0x124), move)
            g.call("ov11_022395A0", system, g.ctx)
            self.assertEqual(g.u32(g.ctx + 0x2174), 0x80000000 | secondary)

    def test_minimized_targets_thawing_and_round_order(self):
        g = self.game
        system = 0x02310000
        g.set32(system + 0x44, 4)
        for minimized in (0, 1):
            g.set32(g.ctx + 0x2DC0 + 0xC0, minimized << 8)
            for move, affected in ((34, True), (23, True), (self.moves["FLYING_PRESS"], True),
                                   (1246, True), (self.moves["FISHIOUS_REND"], False)):
                g.set32(0x023F0000, 100)
                self.assertEqual(bool(g.call("Cfru_IgnoreAccuracy", g.ctx, 1, move)), bool(minimized and affected))
                if affected:
                    self.assertEqual(g.call("Cfru_VariableMovePower", g.ctx, move, 0, 1), 100 * (minimized + 1))
        for name, attacker, target in (("SCALD", 1, 1), ("STEAM_ERUPTION", 1, 1), ("SCORCHING_SANDS", 1, 1),
                                      ("BURN_UP", 1, 0), ("FUSION_FLARE", 1, 0), ("SPARKLING_ARIA", 0, 0)):
            g.set32(g.ctx + 0x3044, self.moves[name])
            self.assertEqual(g.call("Cfru_MoveThaws", g.ctx, 0), attacker)
            self.assertEqual(g.call("Cfru_MoveThaws", g.ctx, 1), target)
        move = self.moves["ROUND"]
        g.cpu.mem_write(g.ctx + 0x21E8, bytes(range(4)))
        g.cpu.mem_write(g.ctx + 0x30B4, struct.pack("<4H", move, 1, move, move))
        g.set32(g.ctx + 0x3044, move)
        g.script("be_seq", 342)
        self.assertEqual(g.step_until({38}), 38)
        self.assertEqual(bytes(g.cpu.mem_read(g.ctx + 0x21E8, 4)), bytes([0, 2, 3, 1]))

    def test_ai_court_change_and_heal_partner(self):
        g = self.game
        system = 0x02310000
        g.set32(system + 0x44, 4)
        g.set32(g.ctx + 0x2D8C + 0x180, 25)
        g.set32(g.ctx + 0x2D90 + 0x180, 100)
        g.cpu.mem_write(g.ctx + 0x2D4C, struct.pack("<4H", *(self.moves[name] for name in (
            "HEAL_PULSE", "COURT_CHANGE", "INSTRUCT", "HYPERSPACE_FURY"))))
        for target, hazards, expected in ((1, 0, [0, 0, 0, 0]), (2, 128, [103, 103, 0, 0])):
            g.cpu.mem_write(g.ctx + 0x3D0, bytes([target]))
            g.cpu.mem_write(g.ctx + 0x358, bytes([100] * 4))
            g.set32(g.ctx + 0x1BC, hazards)
            g.call("Cfru_AIScoreMoves", system, g.ctx, 0)
            self.assertEqual(bytes(g.cpu.mem_read(g.ctx + 0x358, 4)), bytes(expected))
        g.set32(g.ctx + 0x1BC, 0x10 | 128)
        g.set32(g.ctx + 0x1C0, 0x300 | 0x7000)
        g.script("be_seq", 347)
        g.step_until({60})
        self.assertEqual(g.u32(g.ctx + 0x1BC), 0x10 | 0x300 | 0x7000)
        self.assertEqual(g.u32(g.ctx + 0x1C0), 128)

    def test_called_moves_gravity_and_heal_block_at_native_gates(self):
        g = self.game
        system = 0x02310000
        g.set32(system + 0x44, 2)
        for move, valid in ((self.moves["BEAK_BLAST"], False), (self.moves["SCALD"], True), (1100, False)):
            g.set32(g.ctx + 0x3048, move)
            g.script("be_seq", 242)
            self.assertEqual(g.step_until({17, 218}), 17 if valid else 218)
            if valid:
                self.assertEqual(g.u32(g.ctx + 0x124), move)
        for active in (0, 1):
            g.set32(g.ctx + 0x180, 0x1000 * active)
            g.set32(g.ctx + 0x2DCC, (1 << 16) * active)
            for name in ("FLYING_PRESS", "SKY_DROP", "TELEKINESIS", "SCALD"):
                self.assertEqual(bool(g.call("ov11_02247314", system, g.ctx, 0, self.moves[name])),
                                 bool(active and name != "SCALD"))
            for name in ("DRAINING_KISS", "LIFE_DEW", "POLLEN_PUFF", "FLORAL_HEALING", "SCALD"):
                self.assertEqual(bool(g.call("ov11_02247348", system, g.ctx, 0, self.moves[name])),
                                 bool(active and name not in ("SCALD", "POLLEN_PUFF")))

    def test_changed_target_stats(self):
        g = self.game
        g.set32(0x02310044, 2)
        g.set32(g.ctx + 0x6C, 1)
        mon = g.ctx + 0x2D40
        foe = mon + 0xC0
        g.cpu.mem_write(mon + 0x18, bytes([6] * 8))
        g.cpu.mem_write(foe + 0x18, bytes([6, 10, 2, 7, 6, 12, 7, 6]))
        g.set32(g.ctx + 0x3044, self.moves["SPECTRAL_THIEF"])
        g.script("be_seq", 334)
        g.step_until({38})
        self.assertEqual(bytes(g.cpu.mem_read(mon + 0x19, 7)), bytes([10, 6, 7, 6, 12, 7, 6]))
        self.assertEqual(bytes(g.cpu.mem_read(foe + 0x19, 7)), bytes([6, 2, 6, 6, 6, 6, 6]))
        g.cpu.mem_write(mon + 2, struct.pack("<5H", 120, 90, 70, 100, 60))
        g.cpu.mem_write(mon + 0x18, bytes([6] * 8))
        g.set32(0x023F0000, 1)
        self.assertEqual(g.call("Cfru_AdaptiveCategory", g.ctx, self.moves["PHOTON_GEYSER"], 0, 1), 0)
        g.cpu.mem_write(mon + 0x19, bytes([4]))
        self.assertEqual(g.call("Cfru_AdaptiveCategory", g.ctx, self.moves["PHOTON_GEYSER"], 0, 1), 1)

    def test_stat_callbacks(self):
        g = self.game
        g.set32(0x02310044, 2)
        for name, wanted in {
            "SHELL_SMASH": [23, 26, 39, 42, 41], "QUIVER_DANCE": [18, 19, 17],
            "COTTON_GUARD": [40, 16], "COIL": [15, 16, 20], "SHIFT_GEAR": [41, 15],
            "V_CREATE": [23, 26, 24],
        }.items():
            with self.subTest(move=name):
                g.script("sub_seq", 308)
                g.set32(g.ctx + 0x3044, self.moves[name])
                g.cpu.mem_write(g.ctx + 0x2D58, bytes([6] * 8))
                stages = []
                while g.step_until({60, 218}) == 60:
                    cursor = g.u32(g.ctx + 0xB4)
                    sub = g.u32(g.ctx + 0x2700 + (cursor + 1) * 4)
                    if sub == 12:
                        stages.append(g.u32(g.call("ov11_0223A444", 0, g.ctx, 34)))
                    g.set32(g.ctx + 0xB4, cursor + 2)
                self.assertEqual(stages, wanted)

    def test_hisui_effects_and_residuals(self):
        g, system = self.game, 0x02310000
        user, target = g.ctx + 0x2D40, g.ctx + 0x2E00
        g.set32(system+0x44, 2)
        g.set32(g.ctx+0x2120, 0x02320000)  # Preloaded item records for the native damage/type calculator.
        g.set32(g.ctx+0x6C, 1)
        g.set32(target+0x4C, 100)
        g.cpu.mem_write(user+0x18, bytes([6]*8))
        g.cpu.mem_write(target+0x18, bytes([6]*8))
        def named(name):
            g.set32(g.ctx+0x3044, self.moves[name])
        for name, status in (("BARB_BARRAGE", 8), ("BITTER_MALICE", 32), ("INFERNAL_PARADE", 16)):
            for value, expected in ((status, 120), (0, 60)):
                g.set32(target+0x6C, value)
                g.set32(0x023F0000, 60)
                self.assertEqual(g.call("Cfru_VariableMovePower", g.ctx, self.moves[name], 0, 1), expected)
        named("DIRE_CLAW")
        for roll, secondary in ((0, 1), (1, 2), (2, 5)):
            g.script("be_seq", 364)
            with g.intercept({"LCRandom":lambda:g.cpu.reg_write(UC_ARM_REG_R0,roll)}):
                self.assertEqual(g.step_until({38}), 38)
            self.assertEqual(g.u32(g.ctx+0x2174), 0x80000000|secondary)
        named("POWER_SHIFT")
        g.cpu.mem_write(user+2, struct.pack("<5H", 40, 90, 55, 70, 100))
        g.script("be_seq", 365)
        self.assertEqual(g.step_until({60}), 60)
        g.set32(g.ctx+0xB4, g.u32(g.ctx+0xB4)+2)
        self.assertEqual(g.step_until({18}), 18)
        self.assertEqual(struct.unpack("<5H",g.cpu.mem_read(user+2,10)), (90,40,55,100,70))
        named("STONE_AXE")
        g.script("sub_seq", 360)
        self.assertEqual(g.step_until({18,218}), 18)
        g.script("sub_seq", 360)
        self.assertEqual(g.step_until({18,218}), 218)  # A second blow cannot reset the timer.
        g.set32(g.call("ov11_0223A444", system, g.ctx, 20), 1)
        with g.intercept({"ov11_0224B310":lambda:g.cpu.reg_write(UC_ARM_REG_R0,17)}):
            for turn in range(4):
                g.script("sub_seq",335)
                self.assertEqual(g.step_until({18,218}), 18 if turn<3 else 218)
                if turn<3:
                    self.assertEqual(g.u32(g.call("ov11_0223A444",system,g.ctx,32)), 0xFFFFFFEF)
        self.assertEqual(g.call("Cfru_ResidualMoveScript",g.ctx,1),0)
        named("MYSTICAL_POWER")
        for attack, defense, expected in ((70, 100, 16), (140, 50, 15)):
            g.cpu.mem_write(user+2, struct.pack("<5H",attack,defense,70,attack,defense))
            g.script("sub_seq",360)
            self.assertEqual(g.step_until({60}),60)
            self.assertEqual(g.u32(g.call("ov11_0223A444",system,g.ctx,34)),expected)

    def test_sky_selection_and_move_label_width(self):
        g = self.game
        user = g.ctx+0x2D40
        g.cpu.mem_write(user+12, struct.pack("<4H", 57, self.moves["HEADLONG_RUSH"], 33, self.moves["PSYCHIC_TERRAIN"]))
        address = g.symbol["sFormat"]
        previous = bytes(g.cpu.mem_read(address, 1))
        try:
            for mode, mask in ((0,0),(4,11)):
                g.cpu.mem_write(address, bytes([mode]))
                self.assertEqual(g.call("Cfru_UnusableMoveMask",g.ctx,0,0,0x100),mask)
                self.assertEqual(g.call("Cfru_FormatMoveMessage",g.ctx,0,1),1326 if mode else 0)
                self.assertEqual(g.call("Cfru_FormatMoveMessage",g.ctx,0,2),0)
                g.set32(g.ctx+0x3044,self.moves["HEADLONG_RUSH"])
                self.assertEqual(g.call("Cfru_MoveImmune",g.ctx,0,1,4),75 if mode else 0)
        finally:
            g.cpu.mem_write(address, previous)
        label, pixels = 0x02320000, 0x02330000
        width, tiles = 130, 17
        memory = bytes((x*13+39) % 256 for x in range(tiles*64))
        g.cpu.mem_write(label+7,bytes([tiles,2]))
        g.cpu.mem_write(label+0x10,struct.pack("<HH",tiles,width))
        g.set32(label+0xC,pixels)
        g.cpu.mem_write(pixels,memory)
        g.call("Cfru_FitMoveButton",label,instruction_limit=500000)
        self.assertEqual(g.cpu.mem_read(label+7,1)[0],12)
        self.assertEqual(tuple(struct.unpack("<HH",g.cpu.mem_read(label+0x10,4))),(12,96))
        def pixel(data, stride, x, y):
            index = 32*((y//8)*stride+x//8)+4*(y%8)+(x%8)//2
            return (data[index]>>((x&1)*4)) & 15
        fit = g.cpu.mem_read(pixels,768)
        for y in range(16):
            for x in range(96):
                self.assertEqual(pixel(fit,12,x,y),pixel(memory,tiles,x*(width-1)//95,y))

    def test_hisui_native_level_and_pastoria_family_access(self):
        g = self.game
        records = g.archive("poketool/personal/wotbl.narc")
        for species, level, move in ((234,21,"PSYSHIELD_BASH"),(480,46,"MYSTICAL_POWER"),
                                     (395,57,"WAVE_CRASH"),(488,57,"LUNAR_BLESSING"),(490,46,"TAKE_HEART")):
            self.assertIn((level << 16)|self.moves[move],struct.unpack("<%dI"%(len(records[species])//4),records[species]))
        for species, move in ((123,"STONE_AXE"),(215,"DIRE_CLAW"),(649,"SPRINGTIDE_STORM")):
            allocs = iter((0x02340000,0x02350000))
            def data():
                g.cpu.reg_write(UC_ARM_REG_R0,{5:species,112:0,160:1}.get(g.cpu.reg_read(UC_ARM_REG_R1),0))
            with g.intercept({"GetMonData":data,"Heap_Alloc":lambda:g.cpu.reg_write(UC_ARM_REG_R0,next(allocs)),
                              "LoadLevelUpLearnset_HandleAlternateForm":lambda:g.cpu.mem_write(g.cpu.reg_read(UC_ARM_REG_R2),bytes(records[species])),
                              "Heap_Free":lambda:None}):
                result = g.call("MoveRelearner_GetEligibleLevelUpMoves",0x02360000,32)
            values=struct.unpack("<255H",g.cpu.mem_read(result,510))
            self.assertIn(self.moves[move],values[:values.index(65535)])

    def test_tm_pocket_migration_and_bag_capacity(self):
        g = self.game
        bag = 0x02350000
        old_counts = (165, 50, 100, 12, 40, 64, 15, 30)
        sizes = (165, 43, 108, 12, 40, 67, 27, 14)
        self.assertEqual(g.call("Save_Bag_sizeof"), sum(old_counts) * 4 + 4)
        g.cpu.mem_write(bag, bytes(sum(old_counts)*4+4))
        start = 0
        for i, count in enumerate(old_counts):
            g.cpu.mem_write(bag + (start + count - 1)*4, struct.pack("<HH", 20+i, 2+i))
            start += count
        old_tms = bag + 4 * (165 + 50)
        g.cpu.mem_write(old_tms, b"".join(struct.pack("<HH", item, 1) for item in range(328,428)))
        g.set32(bag + start*4, 450)
        g.call("Cfru_MigrateMachinePocket", bag, instruction_limit=1200000)
        self.assertEqual(g.call("Bag_GetRegisteredItem",bag),450)
        self.assertEqual(g.u32(bag+start*4) >> 16, 0x434D)
        start = 0
        for i, (old,new) in enumerate(zip(old_counts,sizes)):
            index = 0 if i in (1,7) else old-1
            expected = (427,1) if i == 2 else (20+i,2+i)
            self.assertEqual(struct.unpack("<HH",g.cpu.mem_read(bag+4*(start+index),4)), expected)
            start += new
        g.call("Bag_SetRegisteredItem",bag,433)
        before = bytes(g.cpu.mem_read(bag,start*4+4))
        g.call("Cfru_MigrateMachinePocket",bag)
        self.assertEqual(bytes(g.cpu.mem_read(bag,start*4+4)), before)
        def item_attr():
            g.cpu.reg_write(UC_ARM_REG_R0, 3)
        with g.intercept({"GetItemAttr":item_attr}):
            for tm in range(698,706):
                self.assertTrue(g.call("Bag_AddItem",bag,tm,1,4,instruction_limit=1500000))
        first = g.call("Bag_GetPocketSlotN",bag,3,0)
        ordered = [int.from_bytes(g.cpu.mem_read(first+4*i,2),"little") for i in range(108)]
        self.assertEqual(ordered, [*range(328,420),*range(698,706),*range(420,428)])
        for pocket,count in enumerate((165,40,27,108,67,12,14,43)):
            self.assertNotEqual(g.call("Bag_GetPocketSlotN",bag,pocket,count-1),0)
            self.assertEqual(g.call("Bag_GetPocketSlotN",bag,pocket,count),0)

    def test_late_machines_native_teaching(self):
        from machines import MACHINES
        g = self.game
        data = g.archive("itemtool/itemdata/item_data.narc")
        icons = g.archive("itemtool/itemdata/item_icon.narc")
        personal = g.archive("poketool/personal/personal.narc")
        mon, dialog, args = 0x02330000, 0x02331000, 0x02332000
        g.set32(dialog+0x5a4,args)
        def load_personal():
            idx = g.cpu.reg_read(UC_ARM_REG_R0)
            g.cpu.mem_write(0x02334000,bytes(personal[idx]))
            g.cpu.reg_write(UC_ARM_REG_R0,0x02334000)
        with g.intercept({"AllocAndLoadMonPersonal":load_personal,"Heap_Free":lambda:None,
                          "MonApplyFriendshipMod":lambda:None,"sub_020772CC":lambda:None,
                          "Bag_TakeItem":lambda:self.fail("Reusable TM was consumed")}):
            for number,item,name in MACHINES:
                move = self.moves[name]
                self.assertEqual(g.call("TMHMGetMove",item),move)
                self.assertEqual(g.call("ItemToTMHMId",item),number+7)
                self.assertTrue(g.call("sub_02054CB0",item))
                self.assertFalse(g.call("MoveIsHM",move))
                image = g.call("GetItemIndexMapping",item,1)
                palette = g.call("GetItemIndexMapping",item,2)
                self.assertEqual(icons[image][:4],b"RGCN")
                self.assertEqual(icons[palette][:4],b"RLCN")
                addr = 0x02334000
                record = data[g.call("GetItemIndexMapping",item,0)]
                g.cpu.mem_write(addr,bytes(record))
                self.assertEqual(g.call("GetItemAttr_PreloadedItemData",addr,5),3)
                self.assertEqual(g.call("GetItemAttr_PreloadedItemData",addr,6),6)
                self.assertEqual(g.call("sub_0206A16C",129,0,number+7),0)
                eligible = next(i for i in range(1,494) if personal[i][-4+(number+7-96)//8] & (1 << ((number+7)%8)))
                g.cpu.mem_write(mon,bytes(236))
                g.cpu.mem_write(mon+4,struct.pack("<HHH",3,0,eligible))
                g.cpu.mem_write(args+0x24,struct.pack("<HH",item,move))
                self.assertEqual(g.call("sub_02076AA0",dialog,mon),0)
                g.call("sub_02076F2C",dialog,mon,0)
                self.assertEqual(g.call("GetMonData",mon,54,0),move)
                self.assertGreater(g.call("GetMonData",mon,58,0),0)
                self.assertEqual(g.call("sub_02076AA0",dialog,mon),253)
            for species,form,number,expected in ((782,0,96,1),(900,0,98,1),(906,0,96,0),
                                                  (906,1,96,1),(906,1,97,1),(906,2,96,1),(906,2,97,0)):
                self.assertEqual(g.call("sub_0206A16C",species,form,number+7),expected)
        self.assertEqual(g.call("TMHMGetMove",420),15)
        self.assertEqual(g.call("ItemToTMHMId",420),92)
        self.assertTrue(g.call("MoveIsHM",15))
        self.assertFalse(g.call("sub_02054CB0",697))

    def test_hisuian_parent_passes_form_specific_egg_move(self):
        g = self.game
        egg, father, mother, value = 0x02335000, 0x02335200, 0x02335400, 0x02335800
        for mon, species in ((father,111),(mother,58),(egg,58)):
            g.cpu.mem_write(mon,bytes(236))
            g.cpu.mem_write(mon+4,struct.pack("<HHH",3,0,species))
        g.set32(value,457)  # Head Smash belongs to Hisuian Growlithe's egg list.
        g.call("SetBoxMonData",father,54,value)
        with g.intercept({"Species_LoadLearnsetTable":lambda:g.cpu.reg_write(UC_ARM_REG_R0,0)}):
            g.call("Cfru_InheritMovesAndBall",egg,father,mother)
            self.assertEqual(g.call("GetMonData",egg,54,0),0)
            g.set32(value,1)
            g.call("SetBoxMonData",egg,112,value)
            g.call("Cfru_InheritMovesAndBall",egg,father,mother)
            self.assertEqual(g.call("GetMonData",egg,54,0),457)

    def test_hisui_roster_learnsets_and_tutors(self):
        from species.hisui_moves import catalog, key, personal_records, BASES, FORMS
        g = self.game
        levels = g.archive("poketool/personal/wotbl.narc")
        ids = personal_records()
        moves = {r["name"][5:]:i for i,r in enumerate(json.loads(Path("files/poketool/waza/waza_tbl.json").read_text())["waza_tbl"][:468])}
        moves.update(self.moves)
        for base,form in [*((name,0) for name in BASES), *((name,2 if name=="BASCULIN" else 1) for name in FORMS)]:
            name, species = key(base,form), ids[base]
            record = g.call("ResolveMonForm",species,form)
            self.assertEqual(record,ids[name],name)
            source = catalog()[name]
            pairs = struct.unpack("<%dI"%(len(levels[record])//4),levels[record])
            self.assertTrue(all(level << 16 | moves[move] in pairs for level,move in source["level"]),name)
            allocs = iter((0x02340000,0x02350000))
            def data():
                g.cpu.reg_write(UC_ARM_REG_R0,{5:species,112:form,160:1}.get(g.cpu.reg_read(UC_ARM_REG_R1),0))
            with g.intercept({"GetMonData":data,"Heap_Alloc":lambda:g.cpu.reg_write(UC_ARM_REG_R0,next(allocs)),
                              "LoadLevelUpLearnset_HandleAlternateForm":lambda:g.cpu.mem_write(g.cpu.reg_read(UC_ARM_REG_R2),bytes(levels[record])),
                              "Heap_Free":lambda:None}):
                result = g.call("MoveRelearner_GetEligibleLevelUpMoves",0x02360000,32)
            values = struct.unpack("<255H",g.cpu.mem_read(result,510))
            self.assertTrue(set(moves[move] for move in source["tutor"]).issubset(values[:values.index(65535)]),name)

    def test_pastoria_nonlevel_tutor(self):
        g = self.game
        records = g.archive("poketool/personal/wotbl.narc")
        tutor = {int(r["personal_record"]): r["moves"].split() for r in
                 csv.DictReader(Path("backport/new_move_tutors.csv").read_text().splitlines())}
        for species in (1, 25, 129, 151):
            with self.subTest(species=species):
                known = self.moves["VOLT_SWITCH"]
                allocs = iter((0x02340000, 0x02350000))
                def data():
                    # Query enums match arm9/include constants in this build.
                    key = g.cpu.reg_read(UC_ARM_REG_R1)
                    values = {5: species, 112: 0, 160: 1, 54: known}
                    g.cpu.reg_write(UC_ARM_REG_R0, values.get(key, 0))
                def level_moves():
                    dest = g.cpu.reg_read(UC_ARM_REG_R2)
                    g.cpu.mem_write(dest, bytes(records[species]))
                with g.intercept({
                    "GetMonData": data,
                    "Heap_Alloc": lambda: g.cpu.reg_write(UC_ARM_REG_R0, next(allocs)),
                    "LoadLevelUpLearnset_HandleAlternateForm": level_moves,
                    "Heap_Free": lambda: None,
                }):
                    dest = g.call("MoveRelearner_GetEligibleLevelUpMoves", 0x02360000, 32)
                learned = []
                for i in range(255):
                    move = int.from_bytes(g.cpu.mem_read(dest + i * 2, 2), "little")
                    if move == 0xFFFF:
                        break
                    learned.append(move)
                self.assertEqual(len(learned), len(set(learned)))
                self.assertNotIn(known, learned)
                expected = {self.moves[name] for name in tutor.get(species, ())} - {known}
                self.assertTrue(expected.issubset(set(learned)))
                if species == 129:
                    self.assertNotIn(self.moves["ACROBATICS"], learned)


if __name__ == "__main__":
    unittest.main()
