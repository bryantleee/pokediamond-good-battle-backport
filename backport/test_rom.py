"""Exercise the compiled Diamond patch. Run from the repository root after make cfru."""
import struct
import os
import subprocess
import unittest
import json
from contextlib import contextmanager
from pathlib import Path

BUILD_NAME = "diamond.us.cfru.unbound" if os.environ.get("CFRU_VARIANT") == "unbound" else "diamond.us.cfru"
BUILD_DIR = Path("build") / BUILD_NAME
ARM9_BUILD_DIR = Path("arm9") / BUILD_DIR

from ndspy import lz10, narc, rom
from unicorn import Uc, UC_ARCH_ARM, UC_HOOK_CODE, UC_MODE_ARM
from unicorn.arm_const import (UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0,
                               UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3, UC_ARM_REG_SP)


from test_gimmicks import GimmickTests


class DiamondROM(GimmickTests, unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rom = rom.NintendoDSRom.fromFile(BUILD_DIR / "pokediamond.us.nds")
        symbols = subprocess.check_output(
            ["arm-none-eabi-nm", ARM9_BUILD_DIR / "arm9.elf"], text=True)
        cls.symbol = {fields[2]: int(fields[0], 16) for line in symbols.splitlines()
                      if len(fields := line.split()) == 3}
        cls.cpu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
        cls.cpu.mem_map(0x02000000, 0x400000)
        cls.cpu.mem_write(cls.rom.arm9RamAddress, bytes(cls.rom.arm9))
        for overlay in cls.rom.loadArm9Overlays([8, 11]).values():
            cls.cpu.mem_write(overlay.ramAddress, bytes(overlay.data))
        cls.ctx = 0x02300000

    def setUp(self):
        self.cpu.mem_write(self.ctx, bytes(self.u32(self.symbol["gCfruBattleContextSize"])))
        self.cpu.mem_write(0x02310000, bytes(0x1000))  # BattleSystem fixture

    def archive(self, name):
        return narc.NARC(self.rom.getFileByName(name)).files

    def u32(self, addr):
        return int.from_bytes(self.cpu.mem_read(addr, 4), "little")

    def set32(self, addr, value):
        self.cpu.mem_write(addr, struct.pack("<I", value))

    @contextmanager
    def intercept(self, functions):
        hooks = []
        def callback(cpu, address, size, action):
            action()
            cpu.reg_write(UC_ARM_REG_PC, cpu.reg_read(UC_ARM_REG_LR))
        try:
            for name, action in functions.items():
                addr = self.symbol[name]
                self.cpu.ctl_remove_cache(addr, addr + 4)
                hooks.append(self.cpu.hook_add(UC_HOOK_CODE, callback, action, addr, addr))
            yield
        finally:
            for hook in hooks:
                self.cpu.hook_del(hook)

    def load_items(self):
        items = self.archive("itemtool/itemdata/item_data.narc")
        self.cpu.mem_write(0x02320000, b"".join(item.ljust(36, b"\0") for item in items))
        self.set32(self.ctx + 0x2120, 0x02320000)
        return items

    def call(self, entry, *args, instruction_limit=100000):
        addr = self.symbol[entry] if isinstance(entry, str) else entry
        stop = 0x023FFFF0
        regs = [UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3]
        for register, value in zip(regs, args):
            self.cpu.reg_write(register, value)
        self.cpu.reg_write(UC_ARM_REG_SP, 0x023F0000)
        self.cpu.reg_write(UC_ARM_REG_LR, stop | 1)
        self.cpu.emu_start(addr | 1, stop, count=instruction_limit)
        self.assertEqual(self.cpu.reg_read(UC_ARM_REG_PC), stop, entry)
        return self.cpu.reg_read(UC_ARM_REG_R0)

    def script(self, bank, index):
        script = self.archive(f"battle/skill/{bank}.narc")[index]
        self.cpu.mem_write(self.ctx + 0x2700, bytes(script))
        self.set32(self.ctx + 0xB4, 0)

    def step_until(self, stop_opcodes):
        for _ in range(40):
            cursor = self.u32(self.ctx + 0xB4)
            opcode = self.u32(self.ctx + 0x2700 + cursor * 4)
            if opcode in stop_opcodes:
                return opcode
            self.call(self.u32(self.symbol["ov11_0225DDE4"] + opcode * 4), 0x02310000, self.ctx)
        self.fail("Battle script did not reach its expected command")

    def test_critical_captures_and_shortened_animation(self):
        from math import isqrt
        from unicorn import UC_HOOK_MEM_WRITE
        for caught, tier in ((30,0),(31,1),(150,1),(151,2),(301,3),(451,4),(600,4),(601,5),(898,5)):
            for charm in range(2):
                self.assertEqual(self.call("Cfru_CriticalCaptureThreshold",caught,300,charm),
                                 255*tier*(1+charm)//12)
        hw = 0x04000000
        self.cpu.mem_map(hw, 0x1000)
        def sqrt_write(cpu, access, address, size, value, data):
            cpu.mem_write(hw+0x2b4,struct.pack("<I",isqrt(value)))
        hook = self.cpu.hook_add(UC_HOOK_MEM_WRITE,sqrt_write,None,hw+0x2b8,hw+0x2b8)
        try:
            system, ctx = 0x02310000,self.ctx
            self.set32(ctx+0x64,0)
            self.set32(ctx+0x6c,1)
            self.set32(ctx+0x128,4)  # Poké Ball
            self.set32(ctx+0x2d8c+0xc0,100)
            self.set32(ctx+0x2d90+0xc0,100)
            for rolls, expected in (([0, 0, 0],260), ([0, 0, 65535],257),
                                     ([255, 0, 0, 65535],2), ([255, 0, 0, 0, 0],4)):
                random = iter(rolls)
                def result(value):
                    self.cpu.reg_write(UC_ARM_REG_R0,value)
                with self.intercept({"GetMonBaseStat":lambda:result(180),
                                     "Pokedex_CountNationalDexOwned":lambda:result(898),
                                     "Bag_HasItem":lambda:result(1), "LCRandom":lambda:result(next(random))}):
                    self.assertEqual(self.call("CalcBallShakesOnMonCatch",system,ctx),expected)
                self.assertEqual(list(random),[])
        finally:
            self.cpu.hook_del(hook)
            self.cpu.mem_unmap(hw,0x1000)

    def test_gem_damage_consumption_and_new_berries(self):
        user,target,ctx = 0,1,self.ctx
        self.set32(0x023F0000, user)  # Fifth argument to the native power helper.
        moves=self.archive("poketool/waza/waza_tbl.narc")
        move=141  # Leech Life
        self.cpu.mem_write(ctx+0x3de+16*move,bytes(moves[move]))
        self.set32(ctx+0x64,user)
        self.set32(ctx+0x6c,target)
        self.set32(ctx+0x3044,move)
        self.set32(ctx+0x2144,(-30)&0xffffffff)
        self.cpu.mem_write(ctx+0x2db8,struct.pack("<H",635))
        self.assertEqual(self.call("Cfru_GemPower",ctx,move,100,6),130)
        self.assertTrue(self.call("Cfru_BeginGemHit",ctx))
        self.cpu.mem_write(ctx+0x2db8,bytes(2))
        self.assertFalse(self.call("Cfru_BeginGemHit",ctx))
        self.assertEqual(self.call("Cfru_GemPower",ctx,move,100,6),130)
        self.call("Cfru_RecordMoveItem",ctx)
        self.assertEqual(self.call("Cfru_GemPower",ctx,move,100,6),100)
        self.assertEqual(len(self.archive("itemtool/itemdata/nuts_data.narc")),67)
        for i in range(64,67):
            self.assertEqual(self.call("BerryToItemId",i),656+i-64)
            self.assertEqual(self.call("ItemToBerryId",656+i-64),i)
            self.assertTrue(self.call("ItemIdIsBerry",656+i-64))
        self.assertEqual(self.call("ItemToBerryId",655),255)

    def test_weather_rocks(self):
        self.load_items()
        for index, flag, rock, prefix in ((183, 1, 285, 22), (184, 4, 283, 12),
                                         (185, 16, 284, 12), (252, 64, 282, 14)):
            for held in (0, rock, 1):
                self.script("sub_seq", index)
                # Skip the weather announcement and waits. Run every state-changing opcode.
                self.set32(self.ctx + 0xB4, prefix)
                self.set32(self.ctx + 0x180, 0xFFFF)
                self.set32(self.ctx + 0x118, 1)
                self.cpu.mem_write(self.ctx + 0x2DB8 + 0xC0, struct.pack("<H", held))
                self.step_until({218})
                self.assertEqual(self.u32(self.ctx + 0x180), (0xFFFF & ~33023) | flag)
                self.assertEqual(self.u32(self.ctx + 0x184), 8 if held == rock else 5, (index, held))

    def test_fairy_resistance_and_stat_berries(self):
        ctx = self.ctx
        self.load_items()
        records = self.archive("poketool/waza/waza_tbl.narc")
        def use(move):
            self.set32(ctx + 0x3044, move)
            self.cpu.mem_write(ctx + 0x3DE + move * 16, bytes(records[move]))
        self.set32(ctx + 0x6C, 1)
        self.set32(ctx + 0x118, 1)
        self.set32(ctx + 0x2D8C, 100)
        self.set32(ctx + 0x2D8C + 0xC0, 100)
        self.set32(ctx + 0x215C, (-80) & 0xFFFFFFFF)
        self.set32(ctx + 0x216C, 2)  # super effective
        self.cpu.mem_write(ctx + 0x2DB8 + 0xC0, struct.pack("<H", 656))
        use(769)  # Moonblast
        self.assertTrue(self.call("Cfru_RoseliApplies", ctx))
        self.script("sub_seq", 264)
        self.assertEqual(self.step_until({69, 218}), 69)
        self.set32(ctx + 0x216C, 32 | 2)
        self.script("sub_seq", 264)
        self.assertEqual(self.step_until({69, 218}), 218)
        self.set32(ctx + 0x216C, 2)
        self.cpu.mem_write(ctx + 0x2D67, bytes([127]))  # Unnerve
        self.assertFalse(self.call("Cfru_RoseliApplies", ctx))
        self.cpu.mem_write(ctx + 0x2D67, bytes(1))
        use(57)  # Surf
        self.assertFalse(self.call("Cfru_RoseliApplies", ctx))
        self.cpu.mem_write(ctx + 0x2D58 + 0xC0, bytes([6] * 8))
        for item, matching, other, stage in ((657, 33, 57, 16), (658, 57, 33, 19)):
            self.cpu.mem_write(ctx + 0x2DB8 + 0xC0, struct.pack("<H", item))
            use(other)
            self.assertFalse(self.call("Cfru_ReactiveHitItem", ctx, item, 1))
            use(matching)
            for ability, bonus in ((0, 0), (247, 24)):  # Ripen doubles the boost
                self.cpu.mem_write(ctx + 0x2D67 + 0xC0, bytes([ability]))
                self.assertEqual(self.call("Cfru_ReactiveHitItem", ctx, item, 1), 337)
                self.assertEqual(self.u32(ctx + 0x8C), stage + bonus)

    def test_flavor_berries(self):
        items = self.load_items()
        self.assertTrue(all(items[self.call("GetItemIndexMapping", item, 0)][3] == 8 for item in range(289, 295)))  # Power items
        self.assertEqual(tuple(items[self.call("GetItemIndexMapping", i, 0)][7] for i in (149, 212)), (80, 100))  # Cheri, Rowap
        self.set32(self.ctx + 0x2D90, 121)
        # Observe the activation decision and recovery before the display script is loaded from disk.
        with self.intercept({"ov11_022431DC": lambda: None}):
            for item in range(159, 164):
                self.cpu.mem_write(self.ctx + 0x2DB8, struct.pack("<H", item))
                for ability, boundary in ((0, 30), (82, 60)):
                    self.cpu.mem_write(self.ctx + 0x2D67, bytes([ability]))
                    for hp in (boundary, boundary + 1):
                        self.set32(self.ctx + 0x215C, 0)
                        self.set32(self.ctx + 0x2D8C, hp)
                        active = self.call("ov11_02248C0C", 0x02310000, self.ctx, 0)
                        self.assertEqual(active, int(hp == boundary), (item, ability, hp))
                        self.assertEqual(self.u32(self.ctx + 0x215C), 40 if active else 0)

    def test_ev_limits(self):
        for stat, others, change, result in ((100, 0, 10, 110), (245, 100, 10, 252),
                                             (200, 305, 10, 205), (252, 0, 10, -1),
                                             (255, 0, 10, -1), (200, 310, 10, -1),
                                             (3, 0, -10, 0)):
            self.assertEqual(self.call("TryModEV", stat, others, change), result & 0xFFFFFFFF)

    def test_exp_share_holder(self):
        party = 0x02390000
        self.cpu.mem_write(party, bytes(8 + 6 * 236))
        self.set32(party, 6)
        self.set32(party + 4, 2)
        for mon in (party + 8, party + 8 + 236):
            self.cpu.mem_write(mon + 4, struct.pack("<H", 3))
            self.cpu.mem_write(mon + 8, struct.pack("<H", 35))
        holder = party + 8 + 236
        self.assertFalse(self.call("Cfru_PartyHasExpShare", party))
        self.cpu.mem_write(holder + 10, struct.pack("<H", 216))
        self.assertTrue(self.call("Cfru_PartyHasExpShare", party))
        self.set32(holder + 56, 1 << 30)
        self.assertFalse(self.call("Cfru_PartyHasExpShare", party))

    def test_radar_hidden_ability(self):
        party = 0x02395000
        self.cpu.mem_write(party, bytes(8 + 236))
        self.set32(party, 6)
        self.set32(party + 4, 1)
        box = party + 8
        self.cpu.mem_write(box + 4, struct.pack("<H", 2))
        self.cpu.mem_write(box + 8, struct.pack("<H", 1))  # Bulbasaur
        self.cpu.mem_write(box + 21, bytes([65]))  # Overgrow
        self.call("ReleaseBoxMonLock", box, 1)
        for sparkle, roll, expected in ((0, 5, 65), (0, 4, 34), (1, 99, 34)):
            with self.intercept({"LCRandom": lambda: self.cpu.reg_write(UC_ARM_REG_R0, roll)}):
                self.call("Cfru_RadarAbility", party, sparkle)
            self.assertEqual(self.call("GetBoxMonData", box, 10, 0), expected)
            self.assertEqual(self.u32(box + 4) & 15, 8 if expected == 34 else 0)
        # Simulate a save/load by copying the encrypted bytes, then change species as evolution does.
        restored = 0x02396000
        self.cpu.mem_write(restored, bytes(self.cpu.mem_read(box, 136)))
        value = 0x02396100
        self.set32(value, 2)
        self.call("SetBoxMonData", restored, 5, value)
        self.call("sub_0206A1CC", restored)
        self.assertEqual(self.call("GetBoxMonData", restored, 10, 0), 34)  # Ivysaur's Chlorophyll
        self.set32(value, 0)
        self.call("SetBoxMonData", box, 10, value)
        self.set32(value, 132)
        self.call("SetBoxMonData", box, 5, value)
        self.call("Cfru_RadarAbility", party, 1)  # Ditto’s hidden Imposter.
        self.assertEqual(self.call("GetBoxMonData", box, 10, 0), 150)
        self.set32(value, 151)
        self.call("SetBoxMonData", box, 5, value)  # Mew has no hidden ability.
        self.set32(value, 0)
        self.call("SetBoxMonData", box, 10, value)
        self.call("Cfru_RadarAbility", party, 1)
        self.assertEqual(self.call("GetBoxMonData", box, 10, 0), 0)

    def test_shiny_odds(self):
        for ot in (0, 0xABCD0123, 0xFF0000FF):
            for xor in range(32):
                self.assertEqual(self.call("CalcShininessByOtIdAndPersonality", ot, ot ^ xor), xor < 16)
            parities = set()
            for _ in range(256):
                pid = self.call("GenerateShinyPersonality", ot)
                parity = (ot ^ (ot >> 16) ^ pid ^ (pid >> 16)) & 0xFFFF
                parities.add(parity)
            self.assertEqual(parities, set(range(16)))

    def test_hidden_ability_inheritance(self):
        first, second, egg = 0x02397000, 0x02397100, 0x02397200
        value = 0x02397300
        for parent1, sex1, hidden1, parent2, hidden2, roll, expected in (
                (1, 1, True, 1, False, 59, True), (1, 1, True, 1, False, 60, False),
                (1, 1, False, 1, True, 0, False), (1, 0, False, 1, True, 0, True),
                (132, 2, False, 1, True, 0, True), (1, 0, True, 132, False, 0, True),
                (132, 2, True, 1, False, 0, False)):
            for box, species, hidden in ((first, parent1, hidden1), (second, parent2, hidden2), (egg, 1, False)):
                self.cpu.mem_write(box, bytes(236))
                self.cpu.mem_write(box + 4, struct.pack("<H", 2 | (8 if hidden else 0)))
                self.cpu.mem_write(box + 8, struct.pack("<H", species))
            self.set32(value, sex1)
            self.call("SetBoxMonData", first, 111, value)
            with self.intercept({"LCRandom": lambda: self.cpu.reg_write(UC_ARM_REG_R0, roll)}):
                self.call("Cfru_InheritAbility", egg, first, second)
            self.assertEqual(self.call("GetBoxMonData", egg, 10, 0), 34 if expected else 0)


    def test_feint_and_fury_cutter(self):
        for protected in (False, True):
            self.script("be_seq", 223)
            self.set32(self.ctx + 0x1D4, 4 if protected else 0)
            self.step_until({38})
            side_effect = self.call("ov11_0223A444", 0, self.ctx, 3)
            self.assertEqual(self.u32(side_effect), 0x2000004F if protected else 0)
        self.set32(self.ctx + 0x3044, 210)
        self.cpu.mem_write(self.ctx + 0x3DE + 16 * 210, bytes(self.archive("poketool/waza/waza_tbl.narc")[210]))
        for power in (40, 80, 160, 160):
            self.call("ov11_02237078", 0, self.ctx)
            self.assertEqual(self.u32(self.ctx + 0x2154), power)

    def test_burn(self):
        self.set32(self.ctx + 0x2D90, 160)
        for ability, damage in ((0, 10), (85, 5), (98, 0)):
            self.script("sub_seq", 26)
            self.cpu.mem_write(self.ctx + 0x2D67, bytes([ability]))
            self.set32(self.ctx + 0x215C, 0)
            self.step_until({18, 218})
            self.assertEqual(self.u32(self.ctx + 0x215C), (-damage) & 0xFFFFFFFF, ability)

    def test_growth_and_dragon_dance(self):
        self.set32(0x02310044, 2)
        for move, sun, expected in ((74, 0, [15, 18]), (74, 16, [39, 42]), (349, 16, [15, 17])):
            self.script("sub_seq", 152)
            self.set32(self.ctx + 0x3044, move)
            self.set32(self.ctx + 0x180, sun)
            observed = []
            while self.step_until({60, 218}) == 60:
                cursor = self.u32(self.ctx + 0xB4)
                sub = self.u32(self.ctx + 0x2700 + (cursor + 1) * 4)
                if sub == 12:
                    observed.append(self.u32(self.call("ov11_0223A444", 0, self.ctx, 34)))
                self.set32(self.ctx + 0xB4, cursor + 2)
            self.assertEqual(observed, expected)

    def test_cursed_body_and_disable(self):
        mon, target, move, script = self.ctx + 0x2D40, 1, 94, 0x023C0000  # Psychic, non-contact
        self.set32(self.ctx + 0x6C, target)
        self.cpu.mem_write(mon + 0xC0 + 0x27, bytes([130]))
        self.cpu.mem_write(mon + 0x12, struct.pack("<H", move))
        self.set32(mon + 0x4C, 50)
        self.set32(self.ctx + 0x3044, move)
        self.cpu.mem_write(mon + 0x2F, bytes([1]))
        for roll, damage, failed, expected in ((0, 0, 0, 0), (0, 20, 8, 0), (1, 20, 0, 0), (0, 20, 0, 1)):
            self.set32(self.ctx + 0x216C, failed)
            self.set32(self.ctx + 0x2E0 + 0x1C * target, damage)
            self.set32(mon + 0x88, 0xABC0)
            with self.intercept({"LCRandom": lambda: self.cpu.reg_write(UC_ARM_REG_R0, roll)}):
                self.assertEqual(self.call("ov11_02248308", 0x02310000, self.ctx, script), expected)
        self.assertEqual(self.u32(script), 293)
        self.assertEqual(self.u32(mon + 0x88), 0xABC4)  # Neighboring timers are preserved.
        self.assertEqual(self.u32(mon + 0xA8) & 65535, move)
        self.assertEqual(self.u32(self.ctx + 0x124), move)
        self.assertFalse(self.call("Cfru_TryDisableMove", self.ctx, 0, move))
        self.cpu.mem_write(mon + 0xA8, bytes(2))
        self.cpu.mem_write(mon + 0x2F, bytes(1))
        self.assertFalse(self.call("Cfru_TryDisableMove", self.ctx, 0, move))
        self.cpu.mem_write(mon + 0x2F, bytes([1]))
        self.assertFalse(self.call("Cfru_TryDisableMove", self.ctx, 0, 33))  # Called move outside the set
        # The regular Disable script reads the defender's last move and uses the same duration.
        self.script("sub_seq", 70)
        self.set32(self.ctx + 0x6C, 0)
        self.set32(self.ctx + 0x307C, move)
        self.step_until({60, 218})
        self.assertEqual(self.u32(mon + 0xA8) & 65535, move)
        self.assertEqual(self.u32(mon + 0x88), 0xABC4)
        banks = self.archive("msgdata/msg.narc")
        for bank in (552, 553, 554):
            self.assertGreaterEqual(int.from_bytes(banks[bank][:2], "little"), 145)

    def test_regenerator_on_withdrawal(self):
        party_mon = 0x02398000
        self.cpu.mem_write(party_mon, bytes(236))
        self.cpu.mem_write(party_mon + 4, struct.pack("<H", 3))
        self.set32(self.ctx + 0x2D90, 121)
        # Battle UI output and the owning party are the only external services.
        hooks = {"ov11_02230014": lambda: self.cpu.reg_write(UC_ARM_REG_R0, party_mon),
                 "ov11_02254D50": lambda: None, "ov11_02254F60": lambda: None}
        with self.intercept(hooks):
            for command, side, hp, ability, suppressed, result in (
                    (4, 6, 50, 144, False, 90), (5, 1, 110, 144, False, 121),
                    (5, 2, 0, 144, False, 0), (5, 1, 50, 144, True, 50),
                    (5, 1, 50, 1, False, 50), (4, 9, 50, 144, False, 50)):
                self.set32(self.ctx + 0x2700, command)
                self.set32(self.ctx + 0x2704, side)
                self.set32(self.ctx + 0xB4, 0)
                self.set32(self.ctx + 0x2D8C, hp)
                self.cpu.mem_write(party_mon + 0x8E, struct.pack("<H", hp))
                self.cpu.mem_write(self.ctx + 0x2D67, bytes([ability]))
                self.set32(self.ctx + 0x2DC0, (1 << 21) if suppressed else 0)
                self.call(self.u32(self.symbol["ov11_0225DDE4"] + command * 4), 0x02310000, self.ctx)
                self.assertEqual(self.u32(self.ctx + 0x2D8C), result)
                self.assertEqual(self.call("GetMonData", party_mon, 162, 0), result)

    def test_effect_spore(self):
        self.set32(self.ctx + 0x6C, 1)
        self.set32(self.ctx + 0x3044, 33)
        self.set32(self.ctx + 0x2D8C, 100)
        self.set32(self.ctx + 0x2D8 + 0x1C, 10)
        self.cpu.mem_write(self.ctx + 0x2D67 + 0xC0, bytes([27]))
        self.cpu.mem_write(self.ctx + 0x3E9 + 16 * 33, bytes([1]))
        for types, roll, expected in (((12, 0), 0, 0), ((0, 12), 0, 0), ((0, 0), 1, 0), ((0, 0), 0, 1)):
            self.cpu.mem_write(self.ctx + 0x2D64, bytes(types))
            with self.intercept({"LCRandom": lambda: self.cpu.reg_write(UC_ARM_REG_R0, roll)}):
                self.assertEqual(self.call("ov11_02248308", 0x02310000, self.ctx, 0x023C0000), expected)

    def test_powder_and_paralysis(self):
        for move in (77, 78, 79, 147, 178):
            for types in ((12, 3), (3, 12), (3, 3)):
                self.script("waza_seq", move)
                self.set32(self.ctx + 0x6C, 1)
                self.cpu.mem_write(self.ctx + 0x2D64 + 0xC0, bytes(types))
                self.set32(self.ctx + 0x216C, 0)
                self.assertEqual(self.step_until({36, 218}), 218 if 12 in types else 36)
                self.assertEqual(self.u32(self.ctx + 0x216C), 8 if 12 in types else 0)
        for types in ((13, 0), (0, 13), (0, 0)):
            self.script("sub_seq", 31)
            self.set32(self.ctx + 0x94, 1)
            self.cpu.mem_write(self.ctx + 0x2D64 + 0xC0, bytes(types))
            self.assertEqual(self.step_until({161, 218}), 218 if 13 in types else 161)

    def test_evolution_learnsets(self):
        sets = self.archive("poketool/personal/wotbl.narc")
        count = len(self.archive("poketool/waza/waza_tbl.narc"))
        from mega.regional import form_catalog
        self.assertEqual(len(sets), 914 + len(form_catalog()))
        for record in sets:
            words = list(struct.unpack(f"<{len(record)//4}I", record))
            entries = words[:words.index(0xFFFF)]
            levels = [word >> 16 for word in entries]
            self.assertEqual(levels, sorted(levels))
            self.assertTrue(all(0 < (word & 65535) <= 467 or 768 <= (word & 65535) < count for word in entries))
            self.assertLessEqual(len(entries), 50)
        self.assertEqual(struct.unpack_from("<I", sets[3])[0], 80)  # Venusaur learns Petal Dance on evolution.
        self.assertGreater(len(sets[107]) // 4, 22)  # Hitmonchan exceeds Diamond's previous buffer.
        self.assertIn(769, [word & 65535 for (word,) in struct.iter_unpack("<I", sets[35])])

    def test_learning_on_evolution(self):
        records = self.archive("poketool/personal/wotbl.narc")
        mon, scratch, cursor, move = 0x02391000, 0x02391100, 0x02391200, 0x02391204
        def read_member():
            dest = self.cpu.reg_read(UC_ARM_REG_R0)
            number = self.cpu.reg_read(UC_ARM_REG_R2)
            self.cpu.mem_write(dest, bytes(records[number]))
        hooks = {"Heap_Alloc": lambda: self.cpu.reg_write(UC_ARM_REG_R0, scratch),
                 "Heap_Free": lambda: None, "ReadWholeNarcMemberByIdPair": read_member}
        with self.intercept(hooks):
            for after_evolution in (False, True):
                self.cpu.mem_write(mon, bytes(236))
                self.cpu.mem_write(mon + 4, struct.pack("<H", 3))
                self.cpu.mem_write(mon + 8, struct.pack("<H", 3))  # Venusaur
                self.cpu.mem_write(mon + 0x8C, bytes([32]))
                self.set32(cursor, 0)
                self.set32(move, 0)
                self.call("Cfru_LearnNextMove", mon, cursor, move, int(after_evolution))
                self.assertEqual(self.call("GetMonData", mon, 54, 0) == 80, after_evolution)

    def test_old_save_pp(self):
        box = 0x02390000
        self.cpu.mem_write(box, bytes(136))
        self.cpu.mem_write(box + 4, struct.pack("<H", 2))  # An unlocked, unencrypted box record.
        self.cpu.mem_write(box + 40, struct.pack("<HHHH", 141, 141, 141, 141))
        self.cpu.mem_write(box + 48, bytes([15, 20, 8, 0, 0, 3, 1, 0]))
        for slot, expected in enumerate((10, 16, 8, 0)):
            self.assertEqual(self.call("GetBoxMonData", box, 58 + slot, 0), expected)

    def test_fairy_and_steel(self):
        against_fairy = {1: 20, 3: 80, 6: 20, 8: 80, 16: 0, 17: 20}
        fairy_against = {1: 80, 3: 20, 8: 20, 10: 20, 16: 80, 17: 80}
        for type_id in [*range(18), 23]:
            self.assertEqual(self.call("ov11_02246B9C", type_id, 23, 23), against_fairy.get(type_id, 40))
            self.assertEqual(self.call("ov11_02246B9C", 23, type_id, type_id), fairy_against.get(type_id, 40))
        for attack in (7, 17):
            self.assertEqual(self.call("ov11_02246B9C", attack, 8, 8), 40)
        self.assertEqual(self.call("ov11_02246B9C", 3, 12, 23), 160)
        self.assertEqual(self.call("ov11_02246B9C", 16, 16, 23), 0)

    def test_critical_hits(self):
        self.assertEqual(bytes(self.cpu.mem_read(self.symbol["ov11_0225E244"], 5)), bytes([24, 8, 2, 1, 1]))
        for base in (1, 2, 3, 39, 200):
            crit = base * 3 // 2
            for marker, expected in enumerate((base, crit, crit * 3 // 2), 1):
                self.assertEqual(self.call("Cfru_ApplyCriticalDamage", marker, 0, base), expected)

    def test_hidden_power(self):
        handler = self.u32(self.symbol["ov11_0225DDE4"] + 119 * 4)
        self.assertEqual(handler & ~1, self.symbol["ov11_02237584"])
        # Each possible parity pattern, with both low and high IVs for the same type.
        for parity in range(64):
            for even in (0, 30):
                ivs = sum((even + ((parity >> i) & 1)) << (5 * i) for i in range(6))
                self.set32(self.ctx + 0x2D54, ivs)
                self.call(handler, 0, self.ctx)
                expected_type = 1 + 15 * parity // 63
                self.assertEqual(self.u32(self.ctx + 0x2154), 60)
                self.assertEqual(self.u32(self.ctx + 0x2160), expected_type + (expected_type >= 9))

    def test_move_pp(self):
        moves = self.archive("poketool/waza/waza_tbl.narc")
        self.assertEqual((moves[141][3], moves[141][6]), (80, 10))  # Leech Life
        for number, move in enumerate(moves):
            for ups in (0, 1, 2, 3, 4):
                expected = move[6] + move[6] * min(ups, 3) // 5
                self.assertEqual(self.call("WazaGetMaxPp", number, ups), expected, (number, ups))

    def test_expanded_move_bank(self):
        moves = self.archive("poketool/waza/waza_tbl.narc")
        move_scripts = self.archive("battle/skill/waza_seq.narc")
        additions = json.loads(Path("backport/new_moves.json").read_text())
        originals = json.loads(Path("files/poketool/waza/waza_tbl.json").read_text())["waza_tbl"]
        ids = {record["name"][5:]: i for i, record in enumerate(originals)}
        self.assertGreater(len(moves), 1100)
        self.assertEqual(len(move_scripts), len(moves))
        table = self.ctx + 0x3DE
        size = self.u32(self.symbol["gCfruBattleContextSize"])
        self.assertGreaterEqual(size, 0x3DE + 16 * len(moves))
        self.cpu.mem_write(self.ctx, b"\xA5" * (size + 4))
        def read_records():
            dest = self.cpu.reg_read(UC_ARM_REG_R0)
            first = self.cpu.reg_read(UC_ARM_REG_R2)
            length = self.u32(self.cpu.reg_read(UC_ARM_REG_SP))
            self.assertEqual(length % 16, 0)
            self.cpu.mem_write(dest, b"".join(moves[first:first + length // 16]))
        with self.intercept({"ReadFromNarcMemberByIdPair": read_records}):
            self.call("LoadAllWazaTbl", table)
        self.assertEqual(bytes(self.cpu.mem_read(table + 468 * 16, 300 * 16)), b"\xA5" * (300 * 16))
        self.assertEqual(self.u32(self.ctx + size), 0xA5A5A5A5)
        for move, power, pp in ((768, 40, 30), (769, 95, 15), (770, 80, 10), (771, 90, 10), (772, 0, 30)):
            address = table + 16 * move
            self.assertEqual(bytes(self.cpu.mem_read(address, 16)), bytes(moves[move]))
            self.assertEqual((moves[move][3], moves[move][4], moves[move][6]), (power, 23, pp))
            self.assertEqual(move_scripts[move], bytes([36, 0, 0, 0]))
        for entry in additions:
            move = entry["id"]
            self.assertEqual(move_scripts[move], move_scripts[ids[entry["template"]]])
            self.assertEqual(self.call("Cfru_MoveAnimationMember", move), move)
        for roll, expected in ((0, 1), (466, 467), (467, 768), (466 + len(additions), 767 + len(additions)),
                               (467 + len(additions), 1)):
            with self.intercept({"LCRandom": lambda: self.cpu.reg_write(UC_ARM_REG_R0, roll)}):
                self.assertEqual(self.call("Cfru_RandomMove"), expected)
        banks = self.archive("msgdata/msg.narc")
        for index in (587, 588, 589):
            self.assertEqual(int.from_bytes(banks[index][:2], "little"), len(moves))
        self.assertEqual(int.from_bytes(banks[0][:2], "little"), 3 * len(moves))

    def test_fairy_resources(self):
        species = self.archive("poketool/personal/personal.narc")
        self.assertEqual(species[35][6:8], bytes((23, 23)))  # Clefairy
        self.assertEqual(species[183][6:8], bytes((11, 23)))  # Marill
        self.assertEqual(species[25][2:6], bytes((40, 90, 50, 50)))  # Pikachu
        self.assertEqual(species[94][22], 130)  # Gengar's Cursed Body
        for number, ability in ((278, 93), (279, 2), (324, 70), (349, 12)):
            self.assertEqual(species[number][23], ability)
        gfx = self.archive("battle/graphic/batt_obj.narc")
        for slot, member in enumerate((176, 155, 156, 168, 175, 279), 18):
            self.assertEqual(self.call("sub_0206E0F0", slot), member)
        self.assertEqual(self.call("sub_0206E114", 23), 1)
        palette = self.call("ov08_02211E60", 23)
        self.assertEqual(self.u32(palette), 0x7FFF75CD)
        self.assertEqual(lz10.decompress(gfx[279]), Path("backport/graphics/0279_fairy.NCGR").read_bytes())
        types = self.archive("msgdata/msg.narc")[565]
        self.assertEqual(int.from_bytes(types[:2], "little"), 24)

    def test_battle_scripts(self):
        for bank in ("be_seq", "sub_seq"):
            members = self.archive(f"battle/skill/{bank}.narc")
            for script in Path(f"backport/scripts/{bank}").glob("*.s"):
                member = int(script.name.split("_")[0])
                compiled = (BUILD_DIR / "scripts" / bank / f"{script.stem}.bin").read_bytes()
                self.assertEqual(members[member], compiled, script.name)


if __name__ == "__main__":
    unittest.main(verbosity=2)
