"""Exercise modern abilities in the linked Diamond battle overlay."""
import struct
from pathlib import Path
import unittest

import test_rom


class AbilityBattles(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        test_rom.DiamondROM.setUpClass()
        cls.game = test_rom.DiamondROM()
        cls.moves = cls.game.archive("poketool/waza/waza_tbl.narc")

    def setUp(self):
        self.game.setUp()
        self.ctx = self.game.ctx

    def ability(self, battler, ability):
        self.game.cpu.mem_write(self.ctx + 0x2D67 + battler * 0xC0, bytes([ability]))

    def move(self, move):
        self.game.set32(self.ctx + 0x3044, move)
        self.game.cpu.mem_write(self.ctx + 0x3DE + move * 16, bytes(self.moves[move]))

    def optional_rules(self):
        stamps = list(test_rom.ARM9_BUILD_DIR.glob("unbound-*-portal-*.stamp"))
        self.assertEqual(len(stamps), 1)
        _, abilities, _, portal = stamps[0].stem.split("-")
        return abilities == "1", portal == "1"

    def test_unbound_slots_names_and_copy(self):
        g, ctx = self.game, self.ctx
        optional, portal = self.optional_rules()
        for species, raw, form, name, enabled in (
                (219,114,0,299,optional), (21,196,0,300,optional), (22,196,0,300,optional),
                (192,177,0,301,optional), (336,177,0,302,optional), (728,111,1,303,portal),
                (728,111,0,111,False), (1,177,0,177,False)):
            with self.subTest(species=species,form=form):
                g.setUp()
                expected = name if enabled else raw
                g.cpu.mem_write(ctx+0x2E00,struct.pack("<H",species))
                g.cpu.mem_write(ctx+0x2E26,bytes((form,raw)))
                g.set32(ctx+0x6C,1)
                g.set32(ctx+0x2E4C,100)
                self.assertEqual(g.call("Cfru_AbilityMessage",species,raw,form),expected)
                self.assertEqual(g.call("ov11_02246D1C",ctx,1),expected)
                self.assertEqual(g.call("Cfru_TraceTarget",ctx,1,255),1)
                self.assertTrue(g.call("Cfru_CanCopyAbility",ctx,True))
                g.call("Cfru_TransformAbility",ctx)
                self.assertEqual(g.call("Cfru_BattleAbilityName",ctx,0,raw),expected)
                self.assertEqual(g.call("ov11_02246D1C",ctx,0),expected)
        for species,original,alternate in ((21,97,196),(22,97,196),(192,48,177),(336,151,177)):
            self.assertEqual(g.call("Cfru_HiddenAbility",species,0),alternate if optional else original)
        self.assertEqual(g.call("Cfru_HiddenAbility",728,1),111 if portal else 0)
        self.assertEqual(g.call("Cfru_HiddenAbility",728,0),0)
        personal = g.archive("poketool/personal/personal.narc")
        result = 0x02388000
        def read_member():
            dest = g.cpu.reg_read(test_rom.UC_ARM_REG_R0)
            member = g.cpu.reg_read(test_rom.UC_ARM_REG_R2)
            g.cpu.mem_write(dest,bytes(personal[member]))
        with g.intercept({"ReadWholeNarcMemberByIdPair":read_member}):
            for entry,args in (("LoadMonPersonal",(219,result)),("LoadMonBaseStats_HandleAlternateForm",(219,0,result))):
                g.call(entry,*args)
                self.assertEqual(g.cpu.mem_read(result+22,2),bytes((114 if optional else personal[219][22],personal[219][23])))

    def test_unbound_priority_and_criticals(self):
        g,ctx = self.game,self.ctx
        optional,_ = self.optional_rules()
        mon = ctx+0x2D40
        g.set32(mon+0x4C,1)
        g.set32(mon+0x50,100)
        for species,raw,move,boost in ((192,177,75,1),(192,177,33,0),(336,177,39,1),
                                       (336,177,231,1),(336,177,294,1),(336,177,342,1),
                                       (336,177,401,1),(336,177,905,1),(336,177,801,1),(336,177,45,0)):
            self.move(move)
            g.cpu.mem_write(mon,struct.pack("<H",species))
            self.ability(0,raw)
            priority = struct.unpack("b",bytes(self.moves[move][10:11]))[0]
            self.assertEqual(g.call("Cfru_MovePriority",ctx,0,move)&255,(priority+(boost if optional else 0))&255)
        g.cpu.mem_write(mon,struct.pack("<H",192)); self.ability(0,177)
        g.set32(mon+0x14,(1<<5)|(1<<15)|(1<<25))  # The IV parity pattern for Hidden Power Grass.
        self.move(237)
        self.assertEqual(g.call("Cfru_MovePriority",ctx,0,237),int(optional))
        g.load_items()
        self.item(0,301); self.move(449)  # Meadow Plate Judgment.
        self.assertEqual(g.call("Cfru_MovePriority",ctx,0,449),int(optional))
        self.item(0,0)
        g.cpu.mem_write(mon,struct.pack("<H",22)); self.ability(0,196)
        for move,drill in ((65,True),(32,True),(777,True),(33,False)):
            self.move(move)
            self.assertEqual(bool(g.call("Cfru_Merciless",ctx,0,1)),optional and drill)
        g.set32(mon+0xC0+0x6C,8)
        self.assertEqual(bool(g.call("Cfru_Merciless",ctx,0,1)),not optional)

    def test_evaporate_weather_immunity_and_doubles_target(self):
        g,ctx=self.game,self.ctx
        optional,_=self.optional_rules()
        system,mon=0x02310000,ctx+0x2E00
        g.load_items()
        g.set32(system+0x44,4); g.set32(ctx+0x6C,1)
        g.cpu.mem_write(mon,struct.pack("<H",219)); self.ability(1,114)
        g.set32(mon+0x4C,100); g.cpu.mem_write(mon+0x1C,bytes((6,)))
        ability=g.call("ov11_02246D1C",ctx,1)
        self.stack_args(114)
        self.assertTrue(g.call("Cfru_StormDrainScan",system,ctx,9,0))
        self.assertEqual(g.call("Cfru_StormDrainAbility",ctx,1),114)
        self.move(55)
        # Water Gun was selected against the second opponent in a double battle.
        g.set32(system+0x34,system+0x600)
        g.cpu.mem_write(ctx+0x21EC,bytes((0,1,2,3)))
        g.set32(ctx+0x6C,3)
        g.call("ov11_02244F68",system,ctx,0,55)
        self.assertEqual(g.u32(ctx+0x6C),1)
        self.assertEqual(g.call("ov11_02247418",ctx,0,1),304)
        self.stack_args(8)
        self.assertEqual(g.call("Cfru_AIAbilityScore",ctx,0,1,55),0)
        self.ability(0,104)
        self.assertEqual(g.call("ov11_02247418",ctx,0,1),0)
        self.ability(0,0)
        g.set32(ctx+0x180,(1<<20)|1); g.set32(ctx+0x184,5)
        self.assertEqual(g.call("Cfru_SwitchTerrain",ctx,1,ability),374 if optional else 0)
        self.assertEqual(g.u32(ctx+0x180),(1<<20)|(0 if optional else 1))
        self.assertEqual(g.u32(ctx+0x184),0 if optional else 5)
        self.assertEqual(g.cpu.mem_read(mon+0x1C,1),bytes((7 if optional else 6,)))
        g.set32(ctx+0x180,2); g.cpu.mem_write(mon+0x1C,bytes((12,)))
        self.assertEqual(g.call("Cfru_EndTurnAbility",ctx,1,ability),375 if optional else 0)
        g.set32(ctx+0x180,1)
        self.item(1,651)
        self.assertEqual(g.call("Cfru_EndTurnAbility",ctx,1,ability),0)
        self.item(1,0)
        for kind,index,normal_op in (("sub_seq",183,69),("be_seq",136,32)):
            g.script(kind,index); g.set32(ctx+0x180,8); g.set32(ctx+0x184,5)
            opcode=g.step_until({18,32,69})
            self.assertEqual(opcode,18 if optional else normal_op)
            if optional:
                pos=g.u32(ctx+0xB4)
                self.assertEqual(g.u32(ctx+0x2700+pos*4+4),1477)
                self.assertEqual(g.u32(ctx+0x180),0)
                self.assertEqual(g.u32(ctx+0x184),0)
                self.assertEqual(g.cpu.mem_read(mon+0x1C,1),bytes((12,)))

    def test_portal_power_contact_and_protective_pads(self):
        g,ctx=self.game,self.ctx
        _,portal=self.optional_rules()
        g.load_items()
        g.cpu.mem_write(ctx+0x2E00,struct.pack("<H",728))
        g.cpu.mem_write(ctx+0x2E26,bytes((1,111)))
        frame=0x02390000
        g.set32(frame+0x20,1); g.set32(frame+0x24,0)
        for move,ability,item,reduced in ((55,0,0,True),(33,0,0,False),(33,203,0,True),
                                          (33,0,555,True),(55,104,0,False)):
            self.ability(0,ability); self.item(0,item); self.move(move)
            g.set32(frame+0x7C,101); g.set32(frame+0x74,119)
            g.call("Cfru_PortalOffenses",ctx,move,frame)
            self.assertEqual((g.u32(frame+0x7C),g.u32(frame+0x74)),(75,89) if reduced and portal else (101,119))

    def test_immunity_script_and_mold_breaker(self):
        for move, ability, script in ((85, 31, 304), (57, 114, 304), (75, 157, 305),
                                      (80, 171, 0), (247, 171, 181), (79, 142, 181),
                                      (304, 43, 181), (57, 11, 178), (86, 10, 178)):
            with self.subTest(move=move, ability=ability):
                self.move(move)
                self.ability(0, 0)
                self.ability(1, ability)
                self.assertEqual(self.game.call("ov11_02247418", self.ctx, 0, 1), script)
                self.ability(0, 104)
                self.assertEqual(self.game.call("ov11_02247418", self.ctx, 0, 1), 0)
        self.ability(0, 0)
        self.ability(2, 140)
        self.move(57)
        self.assertEqual(self.game.call("ov11_02247418", self.ctx, 0, 2), 181)

    def test_converted_types_and_exceptions(self):
        for ability, converted in ((174, 15), (182, 23), (184, 2), (206, 13)):
            self.move(33)
            self.ability(0, ability)
            self.assertEqual(self.game.call("Cfru_ActiveMoveType", self.ctx, 0), converted)
            self.move(237)  # Hidden Power keeps its dynamic type.
            self.game.set32(self.ctx + 0x2160, 11)
            self.assertEqual(self.game.call("Cfru_ActiveMoveType", self.ctx, 0), 11)
            self.game.set32(self.ctx + 0x2160, 0)
        self.move(33)
        self.ability(0, 206)
        self.ability(1, 31)
        self.assertEqual(self.game.call("ov11_02247418", self.ctx, 0, 1), 304)

    def test_move_power_properties(self):
        for ability, move, expected in ((173, 44, 150), (173, 33, 100), (178, 352, 150),
                                        (181, 33, 130), (181, 57, 100), (200, 232, 150),
                                        (182, 33, 120), (182, 237, 100)):
            with self.subTest(ability=ability, move=move):
                self.move(move)
                self.ability(0, ability)
                self.game.cpu.mem_write(0x023F0000, struct.pack("<II", 0, 0x02310000))
                self.assertEqual(self.game.call("Cfru_AbilityMovePower", self.ctx, move, 100, self.moves[move][4]), expected)

    def test_crown_tundra_and_galar_ability_storage(self):
        game, ctx = self.game, self.ctx
        mon = ctx + 0x2D40
        for species, raw, form, ability in ((902,31,0,270),(903,46,0,271),(900,39,1,272),
                                             (80,82,1,273),(199,82,1,274),(80,82,0,82),(199,20,1,20)):
            game.cpu.mem_write(mon,struct.pack("<H",species))
            game.cpu.mem_write(mon+0x26,bytes((form,raw)))
            self.assertEqual(game.call("Cfru_AbilityMessage",species,raw,form), ability)
            self.assertEqual(game.call("ov11_02246D1C",ctx,0), ability)
            if ability in (270,271):
                self.move(85)
                self.stack_args(0,0x02310000)
                self.assertEqual(game.call("Cfru_AbilityMovePower",ctx,85,60,13 if ability==270 else 16),90)
            if ability == 272:
                self.move(33)
                self.move(85)
                self.assertEqual(game.call("Cfru_ShieldRule",ctx,0,1,33),2)
                self.assertEqual(game.call("Cfru_ShieldRule",ctx,0,1,85),0)
            if ability == 273:
                game.set32(mon+0x4C,50)
                self.move(33)
                self.move(14)
                for roll,move,result in ((29<<3,33,1),(30<<3,33,0),(0,14,0)):
                    game.cpu.mem_write(ctx+0x310C,struct.pack("<H",roll))
                    self.assertEqual(game.call("Cfru_QuickDraw",ctx,0,move),result)
            if ability == 274:
                game.set32(mon+2*0xC0+0x4C,50)
                game.cpu.mem_write(mon+2*0xC0+0x19,bytes((3,12,9,5,6,2,1)))
                self.assertEqual(game.call("Cfru_SwitchTerrain",ctx,0,274),345)
                self.assertEqual(game.cpu.mem_read(mon+2*0xC0+0x19,7),bytes([6])*7)
            game.set32(mon+0x80,1<<21)
            self.assertEqual(game.call("ov11_02246D1C",ctx,0),0)
            game.set32(mon+0x80,0)

    def test_trace_and_skill_swap_preserve_extended_identities(self):
        g, ctx = self.game, self.ctx
        system=0x02310000
        receiver,source=ctx+0x2D40,ctx+0x2D40+0xC0
        g.cpu.mem_write(receiver,struct.pack("<H",65))
        g.cpu.mem_write(source,struct.pack("<H",902))
        self.ability(0,36)
        self.ability(1,31)
        g.set32(ctx+0x64,0)
        g.set32(ctx+0x6C,1)
        # Run Diamond’s actual four Skill Swap VM operations, including both
        # reads before either setter changes the donor.
        g.script("sub_seq",143)
        g.set32(ctx+0xB4,64)
        with g.intercept({"ov11_02245190":lambda:None}):
            for _ in range(4): g.call("ov11_022348FC",system,ctx)
        self.assertEqual(g.call("ov11_02246D1C",ctx,0),270)
        self.assertEqual(g.call("Cfru_BattleAbilityName",ctx,0,31),270)
        self.assertEqual(g.call("ov11_02246D1C",ctx,1),36)
        # Trace a regular Lightning Rod back onto Regieleki, whose own raw
        # ability byte would otherwise be interpreted as Transistor.
        g.cpu.mem_write(receiver,struct.pack("<H",25))
        g.cpu.mem_write(source,struct.pack("<H",902))
        g.cpu.mem_write(ctx+0x8500,struct.pack("<I",31))
        g.call("Cfru_WriteScriptMonData",ctx,0,26,ctx+0x8500)
        g.set32(ctx+0x118,1)
        g.script("sub_seq",187)
        g.set32(ctx+0xB4,2)
        with g.intercept({"ov11_02245190":lambda:None}):
            for _ in range(2): g.call("ov11_022348FC",system,ctx)
        self.assertEqual(g.call("ov11_02246D1C",ctx,1),31)
        self.assertEqual(g.call("Cfru_BattleAbilityName",ctx,1,31),31)
        self.assertEqual(g.call("Cfru_AbilityMessage",902,31,0),270)

    def test_modern_gift_fling_and_soul_dew(self):
        g, ctx = self.game, self.ctx
        articles=g.load_items()
        self.assertEqual(articles[g.call("GetItemIndexMapping",225,0)][2],0)
        for species, kind, expected in ((380,14,120),(381,16,120),(380,10,100),(25,14,100)):
            self.item(0,225)
            self.move(94)
            g.cpu.mem_write(ctx+0x2d40,struct.pack("<H",species))
            self.stack_args(0,0x02310000)
            self.assertEqual(g.call("Cfru_AbilityMovePower",ctx,94,100,kind),expected)
        for item,power in ((0,0),(4,0),(149,10),(553,40),(554,80),(604,30),(629,0),(627,0),(259,60)):
            self.item(0,item)
            self.assertEqual(g.call("ov11_02249E58",ctx,0),power,item)
        from unicorn.arm_const import UC_ARM_REG_R0
        self.item(0,259)
        self.stack_args(0)
        with g.intercept({"LCRandom":lambda:g.cpu.reg_write(UC_ARM_REG_R0,2)}):
            for species,expected in ((25,1),(83,2),(873,2)):
                g.cpu.mem_write(ctx+0x2d40,struct.pack("<H",species))
                self.assertEqual(g.call("ov11_0224BF3C",ctx,0,1,0),expected)
        self.item(0,277)  # Metronome
        g.set32(ctx+0x3040,33)
        for expected in (0,1,2,3,4,5,5,5):
            g.call("ov11_0224AB44",0x02310000,ctx)
            self.assertEqual((g.u32(ctx+0x2DCC)>>23)&15,expected)
        g.set32(ctx+0x216c,1)
        g.call("ov11_0224ABF8",0x02310000,ctx)
        self.assertEqual((g.u32(ctx+0x2dcc)>>23)&15,0)
        g.set32(ctx+0x216c,0)
        self.item(0,149)
        self.ability(1,127)
        g.set32(ctx+0x2d8c+0xc0,50)
        self.assertEqual(g.call("ov11_02249E58",ctx,0),0)
        self.ability(1,0)
        self.item(0,656)
        self.assertEqual(g.call("ov11_02249DF0",ctx,0),100)
        self.item(0,604)
        g.set32(ctx+0x6c,1)
        frozen = (test_rom.ARM9_BUILD_DIR / "snowball-1.stamp").exists()
        self.assertEqual(g.call("ov11_0224A4E0",0x02310000,ctx,0),1)
        self.assertEqual(g.u32(ctx+0x3118),27 if frozen else 0)
        if frozen: self.assertEqual(g.u32(ctx+0x94),1)

    def test_sturdy_and_multiscale(self):
        mon = self.ctx + 0x2D40 + 0xC0
        self.game.set32(self.ctx + 0x6C, 1)
        for hp, delta, attacker, sturdy, output in ((50, -50, 0, 1, -49), (49, -50, 0, 0, -50),
                                                    (50, -49, 0, 0, -49), (50, -65, 104, 0, -65)):
            self.ability(0, attacker)
            self.ability(1, 5)
            self.game.set32(mon + 0x4C, hp)
            self.game.set32(mon + 0x50, 50)
            self.game.set32(self.ctx + 0x2144, delta & 0xFFFFFFFF)
            self.game.set32(self.ctx + 0x216C, 0)
            self.assertEqual(self.game.call("Cfru_TrySturdy", self.ctx), sturdy)
            self.assertEqual(self.game.u32(self.ctx + 0x2144), output & 0xFFFFFFFF)
            self.assertEqual(self.game.u32(self.ctx + 0x216C), sturdy << 7)
            self.ability(1, 136)
            expected = 7 if hp == 50 and attacker == 0 else 15
            self.assertEqual(self.game.call("Cfru_AbilityDamage", self.ctx, 0, 1, 15), expected)

    def item(self, battler, item):
        self.game.cpu.mem_write(self.ctx + 0x2DB8 + battler * 0xC0, struct.pack("<H", item))

    def stack_args(self, *values):
        self.game.cpu.mem_write(0x023F0000, struct.pack(f"<{len(values)}I", *values))

    def test_held_defense_and_move_selection(self):
        self.game.load_items()
        for item, species, category, ability, stat in (
            (553, 1, 0, 0, 150), (553, 1, 1, 0, 150), (553, 3, 0, 0, 100),
            (553, 503, 0, 0, 150), (553, 505, 0, 0, 100), (553, 1, 0, 169, 300),
            (554, 25, 0, 0, 100), (554, 25, 1, 0, 150), (554, 25, 1, 103, 100)):
            self.item(1, item)
            self.ability(1, ability)
            self.game.cpu.mem_write(self.ctx + 0x2D40 + 0xC0, struct.pack("<H", species))
            self.stack_args(category)
            self.assertEqual(self.game.call("Cfru_DefensiveStat", self.ctx, 0, 1, 100), stat)
        self.move(14)
        self.move(33)
        self.game.cpu.mem_write(self.ctx + 0x2D4C, struct.pack("<4H", 14, 33, 14, 33))
        self.item(0, 554)
        self.game.set32(0x02310034, 0x02311000)
        self.stack_args(16)
        self.assertEqual(self.game.call("ov11_02245D38", 0x02310000, self.ctx, 0, 0), 5)
        self.ability(0, 103)
        self.stack_args(16)
        self.assertEqual(self.game.call("ov11_02245D38", 0x02310000, self.ctx, 0, 0), 0)

    def test_item_immunities_and_hazards(self):
        self.game.load_items()
        self.item(1, 556)
        self.move(79)
        self.assertEqual(self.game.call("ov11_02247418", self.ctx, 0, 1), 315)
        self.ability(1, 103)
        self.assertEqual(self.game.call("ov11_02247418", self.ctx, 0, 1), 0)
        self.ability(1, 0)
        self.item(1, 558)
        self.move(89)
        self.assertEqual(self.game.call("ov11_02247418", self.ctx, 0, 1), 315)
        self.game.set32(self.ctx + 0x180, 1 << 12)
        self.assertEqual(self.game.call("ov11_02247418", self.ctx, 0, 1), 0)
        for item, gravity, expected in ((559,0,218),(558,0,180),(558,0x1000,55),(0,0,55)):
            self.game.script("sub_seq", 99)
            self.game.set32(self.ctx + 0x78, 1)
            self.item(1, item)
            self.game.set32(self.ctx + 0x180, gravity)
            self.assertEqual(self.game.step_until({55,180,218}), expected)

    def test_contact_item_and_recoil_script(self):
        self.game.load_items()
        self.game.set32(self.ctx + 0x6C, 1)
        self.game.set32(self.ctx + 0x2D8C, 60)
        self.game.set32(self.ctx + 0x2D90, 60)
        self.game.set32(self.ctx + 0x2D8 + 0x1C, 10)
        out = self.ctx + 0x400
        for move, held, pads, active, script in (
            (33,557,0,1,306),(33,557,555,0,0),(57,557,0,0,0),(57,558,0,1,307)):
            self.move(move)
            self.item(0, pads)
            self.item(1, held)
            self.game.set32(out, 0)
            self.assertEqual(self.game.call("Cfru_HeldItemAfterHit", self.ctx, out, 0), active)
            self.assertEqual(self.game.u32(out), script)
            if script == 306:
                self.assertEqual(self.game.u32(self.ctx+0x215C), 0xFFFFFFF6)
        self.item(0, 555)
        self.assertEqual(self.game.call("Cfru_ContactAbility", self.ctx, 160), 0)
        self.assertEqual(self.game.call("Cfru_ContactAbility", self.ctx, 130), 130)
        self.item(0, 0)
        self.assertEqual(self.game.call("Cfru_ContactAbility", self.ctx, 160), 24)

    def test_priority_reflection_and_secondary(self):
        for ability, move, expected in ((158,14,1),(158,33,0),(177,16,1),(205,71,3),(205,33,0)):
            self.move(move)
            self.ability(0, ability)
            self.game.set32(self.ctx+0x2D8C, 60)
            self.game.set32(self.ctx+0x2D90, 60)
            self.assertEqual(self.game.call("Cfru_MovePriority", self.ctx, 0, move), expected)
        self.move(39)
        self.game.set32(self.ctx+0x6C, 1)
        self.ability(0, 158)
        self.game.cpu.mem_write(self.ctx+0x2D64+0xC0, bytes([17,17]))
        self.assertEqual(self.game.call("ov11_02247418", self.ctx, 0, 1), 318)
        self.ability(1, 156)
        self.assertEqual(self.game.call("Cfru_TryMagicBounce", self.ctx), 1)
        self.ability(0, 163)
        self.assertEqual(self.game.call("Cfru_TryMagicBounce", self.ctx), 0)
        self.ability(0, 125)
        self.move(44)
        self.game.set32(self.ctx+0x2174, 0x80000001)
        self.assertEqual(self.game.call("ov11_022449EC", 0x02310000, self.ctx, self.ctx+0x300), 0)
        self.assertEqual(self.game.u32(self.ctx+0x2174), 0)

    def test_switch_terrain(self):
        for ability, field in ((227,19),(228,22),(229,21),(230,20)):
            self.game.set32(self.ctx+0x180, 0)
            self.item(0, 552)
            self.assertEqual(self.game.call("Cfru_SwitchTerrain", self.ctx, 0, ability), 317)
            self.assertEqual(self.game.u32(self.ctx+0x180), (1<<field) | (8<<23))
            self.assertEqual(self.game.call("Cfru_SwitchTerrain", self.ctx, 0, ability), 0)
        self.game.set32(self.ctx+0x180,0)
        self.ability(0,103)
        self.assertEqual(self.game.call("Cfru_SwitchTerrain", self.ctx, 0,227),317)
        self.assertEqual(self.game.u32(self.ctx+0x180), (1<<19)|(5<<23))

    def test_switch_abilities_and_gas(self):
        self.move(57)
        self.ability(0, 168)
        self.assertEqual(self.game.call("Cfru_ChangeMoveUserType", self.ctx), 332)
        self.assertEqual(self.game.cpu.mem_read(self.ctx+0x2D64,2), bytes([11,11]))
        self.assertEqual(self.game.call("Cfru_ChangeMoveUserType", self.ctx), 0)
        self.game.cpu.mem_write(self.ctx+0x2D40, struct.pack("<H",823))  # Cinderace
        self.move(85)
        self.assertEqual(self.game.call("Cfru_ChangeMoveUserType", self.ctx), 333)
        self.assertEqual(self.game.call("Cfru_AbilityMessage",823,168,0),256)
        for species, form, text in ((906,1,266),(906,2,267),(906,0,127)):
            self.assertEqual(self.game.call("Cfru_AbilityMessage",species,127,form),text)
        self.game.set32(self.ctx+0x2D8C+0xC0,100)
        self.ability(1,236)
        self.assertEqual(self.game.call("ov11_02246D1C", self.ctx, 0), 0)
        self.assertEqual(self.game.call("ov11_02246D1C", self.ctx, 1), 236)
        for immune in (121,209,225):
            self.ability(0,immune)
            self.assertEqual(self.game.call("ov11_02246D1C",self.ctx,0),immune)
        self.ability(0,168)
        self.game.set32(self.ctx+0x2DC0+0xC0,1<<21)
        self.assertEqual(self.game.call("ov11_02246D1C",self.ctx,0),168)
        self.game.set32(self.ctx+0x2DC0+0xC0,0)
        self.game.set32(self.ctx+0x2D8C+0xC0,0)
        self.assertEqual(self.game.call("ov11_02246D1C",self.ctx,0),168)
        for ability, change in ((234,15),(235,16)):
            self.assertEqual(self.game.call("Cfru_SwitchTerrain",self.ctx,0,ability),320)
            self.assertEqual(self.game.u32(self.ctx+0x8C),change)
        self.assertEqual(self.game.call("Cfru_SwitchTerrain",self.ctx,0,236),334)

    def test_disguise_and_ally_protection(self):
        from unicorn.arm_const import UC_ARM_REG_R0
        mon, party_mon = self.ctx+0x2D40+0xC0, self.ctx+0x9000
        self.game.set32(self.ctx+0x6C,1)
        self.game.cpu.mem_write(mon,struct.pack("<H",786))  # Mimikyu
        self.ability(1,209)
        self.game.set32(mon+0x4C,64)
        self.game.set32(self.ctx+0x2144,(-62)&0xFFFFFFFF)
        with self.game.intercept({"ov11_02230014": lambda: self.game.cpu.reg_write(UC_ARM_REG_R0,party_mon)}):
            self.ability(0,104)
            self.assertEqual(self.game.call("Cfru_DamageScript",0x02310000,self.ctx),2)
            self.ability(0,0)
            self.game.set32(mon+0x70,1<<24)
            self.assertEqual(self.game.call("Cfru_DamageScript",0x02310000,self.ctx),2)
            self.game.set32(mon+0x70,0)
            self.assertEqual(self.game.call("Cfru_DamageScript",0x02310000,self.ctx),331)
            self.assertEqual(self.game.u32(self.ctx+0x2144),(-8)&0xFFFFFFFF)
            self.assertEqual(self.game.call("Cfru_DamageNotice",self.ctx),331)
            self.assertEqual(self.game.call("Cfru_DamageNotice",self.ctx),2)
            self.assertEqual(self.game.call("Cfru_DamageScript",0x02310000,self.ctx),2)
            self.game.cpu.mem_write(mon+0x26,bytes([0]))
            self.game.call("Cfru_RestoreDisguise",self.ctx,1,party_mon)
            self.assertEqual(self.game.cpu.mem_read(mon+0x26,1),bytes([1]))
        self.move(57)
        self.ability(0,199)
        self.ability(2,217)
        self.game.set32(self.ctx+0x2D8C+2*0xC0,50)
        self.stack_args(0,0x02310000)
        self.assertEqual(self.game.call("Cfru_AbilityMovePower",self.ctx,57,100,11),260)
        self.ability(1,199)
        self.ability(3,132)
        self.game.set32(self.ctx+0x2D8C+3*0xC0,50)
        self.stack_args(53,10)
        self.assertEqual(self.game.call("Cfru_AbilityDamage",self.ctx,0,1,80),30)

    def test_berry_inhibition_and_knockout_abilities(self):
        self.game.load_items()
        self.item(0, 159)
        self.ability(1, 127)
        self.game.set32(self.ctx + 0x2D8C + 0xC0, 50)
        self.assertEqual(self.game.call("ov11_02249D90", self.ctx, 0), 0)
        self.assertEqual(self.game.call("ov11_02249B4C", self.ctx, 0), 159)
        self.game.set32(self.ctx + 0x2D8C + 0xC0, 0)
        self.assertNotEqual(self.game.call("ov11_02249D90", self.ctx, 0), 0)

        mon = self.ctx + 0x2D40
        self.game.set32(self.ctx + 0x6C, 1)
        self.game.set32(mon + 0x4C, 50)
        self.game.set32(self.ctx + 0x2D8 + 0x1C, 0xFFFFFFFE)
        self.game.cpu.mem_write(mon + 2, struct.pack("<5H", 5, 5, 25, 35, 35))
        for ability, species, form, change in (
            (153, 130, 0, 15), (153, 904, 0, 15), (153, 905, 0, 18),
            (127, 906, 1, 15), (127, 906, 2, 18), (224, 800, 0, 18)):
            with self.subTest(ability=ability, species=species, form=form):
                self.game.cpu.mem_write(mon, struct.pack("<H", species))
                self.game.cpu.mem_write(mon + 0x26, bytes([form, ability]))
                self.assertEqual(self.game.call("Cfru_KnockoutAbility", self.ctx, 1, 0), 1)
                self.assertEqual(self.game.u32(self.ctx + 0x8C), change)
        self.game.set32(self.ctx + 0x2D8 + 0x1C + 4, 2)
        self.assertEqual(self.game.call("Cfru_KnockoutAbility", self.ctx, 1, 0), 0)
        self.game.set32(mon + 2 * 0xC0 + 0x4C, 50)
        self.ability(2, 220)
        self.assertEqual(self.game.call("Cfru_KnockoutAbility", self.ctx, 1, 2), 1)
        self.assertEqual(self.game.u32(self.ctx + 0x8C), 18)

    def test_end_turn_abilities_and_revealed_ai(self):
        from unicorn.arm_const import UC_ARM_REG_R0
        mon = self.ctx + 0x2D40
        ally = mon + 2 * 0xC0
        self.game.set32(mon + 0x4C, 50)
        self.game.set32(ally + 0x4C, 50)
        self.game.set32(ally + 0x6C, 16)
        self.game.cpu.mem_write(mon + 0x18, bytes([6] * 8))
        random_zero = lambda: self.game.cpu.reg_write(UC_ARM_REG_R0, 0)
        with self.game.intercept({"LCRandom": random_zero, "ov11_02245190": lambda: None}):
            self.assertEqual(self.game.call("Cfru_EndTurnAbility", self.ctx, 0, 131), 338)
            self.assertEqual(self.game.u32(self.ctx + 0x118), 2)
            self.game.script("sub_seq", 338)
            self.assertEqual(self.game.step_until({18}), 18)
            self.assertEqual(self.game.u32(ally + 0x6C), 0)
            self.game.cpu.mem_write(self.ctx + 0x3124, struct.pack("<H", 159))
            self.game.set32(self.ctx + 0x180, 16)
            self.assertEqual(self.game.call("Cfru_EndTurnAbility", self.ctx, 0, 139), 339)
            self.assertEqual(self.game.u32(self.ctx + 0x128), 159)
            self.assertEqual(self.game.u32(self.ctx + 0x3124), 0)
            self.game.script("sub_seq", 339)
            self.assertEqual(self.game.step_until({18}), 18)
            self.assertEqual(self.game.u32(mon + 0x78), 159)
            self.assertEqual(self.game.call("Cfru_EndTurnAbility", self.ctx, 0, 141), 340)
            self.assertEqual(self.game.u32(self.ctx + 0x8C), 39)
            self.assertEqual(self.game.call("Cfru_LowerMoodyStat", self.ctx), 1)
            self.assertEqual(self.game.u32(self.ctx + 0x8C), 26)
            self.assertEqual(self.game.call("Cfru_LowerMoodyStat", self.ctx), 0)
        self.move(85)
        self.ability(1, 31)
        for known, attacker_ability, score in ((0, 0, 100), (31, 0, 0), (31, 104, 100)):
            self.game.cpu.mem_write(self.ctx + 0x391, bytes([known]))
            self.ability(0, attacker_ability)
            self.stack_args(100)
            self.assertEqual(self.game.call("Cfru_AIAbilityScore", self.ctx, 0, 1, 85), score)

    def test_native_parental_bond_and_contrary(self):
        self.game.set32(self.ctx+0x6C,1)
        self.game.set32(self.ctx+0x2D8C,50)
        self.game.set32(self.ctx+0x2D8C+0xC0,50)
        self.game.set32(self.ctx+0x2D8+0x1C,10)
        self.ability(0,185)
        for move, expected in ((33,2),(153,0),(31,0),(19,0)):
            self.move(move)
            self.game.set32(self.ctx+0x217C,0)
            self.game.call("Cfru_ParentalBond",self.ctx)
            self.assertEqual(self.game.cpu.mem_read(self.ctx+0x217C,2),bytes([expected,expected]))
        self.move(33)
        self.game.cpu.mem_write(self.ctx+0x217C,b"\x01\x02")
        self.stack_args(33,0)
        self.assertEqual(self.game.call("Cfru_AbilityDamage",self.ctx,0,1,100),25)
        self.game.set32(self.ctx+0x94,1)
        self.ability(1,126)
        for change,reversed_change in ((15,22),(23,16),(39,46),(47,40)):
            self.assertEqual(self.game.call("Cfru_ReverseStat",self.ctx,change),reversed_change)
        self.ability(0,104)
        self.assertEqual(self.game.call("Cfru_ReverseStat",self.ctx,15),15)

    def test_trainer_slides_use_native_faint_and_transform_paths(self):
        from unicorn.arm_const import UC_ARM_REG_R0
        system = 0x02310000
        self.game.cpu.mem_write(system + 0xA2, struct.pack("<H", 246))  # Roark
        fn = "Cfru_TrainerSlide"
        for battle_type in (0, 5, 9):
            self.game.set32(system + 0x2C, battle_type)
            self.assertEqual(self.game.call(fn, system, self.ctx, 1, 0), 0)
        self.game.set32(system + 0x2C, 1)
        self.assertEqual(self.game.call(fn, system, self.ctx, 0, 0), 0)
        ret = lambda n: self.game.cpu.reg_write(UC_ARM_REG_R0, n)
        with self.game.intercept({"Party_GetCount": lambda: ret(3), "Party_GetMonByIndex": lambda: ret(0x02315000),
                                  "GetMonData": lambda: ret(35)}):
            self.assertEqual(self.game.call(fn, system, self.ctx, 1, 0), 1)
            self.assertEqual(self.game.u32(self.ctx + 0x130), 192)
            self.assertEqual(self.game.call(fn, system, self.ctx, 1, 0), 0)
        self.assertEqual(self.game.call(fn, system, self.ctx, 1, 1), 1)
        self.assertEqual(self.game.u32(self.ctx + 0x130), 207)
        self.assertEqual(self.game.call(fn, system, self.ctx, 1, 1), 0)

    def test_gas_dispersion_reactivates_switch_in_abilities(self):
        from unicorn.arm_const import UC_ARM_REG_R2
        system = 0x02310000
        self.game.set32(system + 0x44, 2)
        self.game.set32(self.ctx + 8, 8)
        self.game.set32(self.ctx + 0x58, 2)
        self.game.cpu.mem_write(self.ctx + 0x21EC, bytes([0, 1]))
        self.game.set32(self.ctx + 0x2D8C, 50)
        self.game.set32(self.ctx + 0x2D8C + 0xC0, 50)
        self.ability(0, 234)
        self.ability(1, 236)
        self.game.set32(self.ctx + 0x2D68, 1)
        scripts = []
        def capture():
            scripts.append(self.game.cpu.reg_read(UC_ARM_REG_R2))
        with self.game.intercept({"ov11_022431DC": capture}):
            self.assertEqual(self.game.call("Cfru_SwitchTerrain", self.ctx, 1, 236), 334)
            self.game.call("Cfru_UpdateGas", system, self.ctx)
            self.assertFalse(scripts)
            self.game.set32(self.ctx + 0x2D8C + 0xC0, 0)
            self.game.call("Cfru_UpdateGas", system, self.ctx)
            self.assertEqual(scripts, [344])
            self.assertEqual(self.game.u32(self.ctx + 0x2D68), 0)
            self.game.set32(self.ctx + 8, 8)
            self.game.call("Cfru_UpdateGas", system, self.ctx)
            self.assertEqual(scripts, [344, 320])
            self.assertEqual(self.game.u32(self.ctx + 0x8C), 15)

    def test_contact_health_and_stat_reactions(self):
        from unicorn.arm_const import UC_ARM_REG_R0
        self.move(33)
        self.game.set32(self.ctx + 0x6C, 1)
        self.game.set32(self.ctx + 0x94, 1)
        self.game.set32(self.ctx + 0x2D8C, 30)
        self.game.set32(self.ctx + 0x2D8C + 0xC0, 23)
        self.game.set32(self.ctx + 0x2D90 + 0xC0, 80)
        self.game.set32(self.ctx + 0x2D8 + 0x1C, 0xFFFFFFD0)
        self.game.cpu.mem_write(self.ctx + 0x2D58, bytes([6] * 8))
        self.game.cpu.mem_write(self.ctx + 0x2D58 + 0xC0, bytes([6] * 8))
        out = self.ctx + 0x400
        for ability, script, change in ((201, 320, 18), (221, 343, 24), (183, 343, 24)):
            self.assertEqual(self.game.call("Cfru_HitAbility", self.ctx, ability, out), 1)
            self.assertEqual((self.game.u32(out), self.game.u32(self.ctx + 0x8C)), (script, change))
        self.item(0, 555)
        self.assertEqual(self.game.call("Cfru_HitAbility", self.ctx, 221, out), 0)
        self.item(0, 0)
        for ability, change in ((128, 39), (172, 42)):
            self.ability(1, ability)
            self.game.set32(self.ctx + 0x88, 1)
            self.game.set32(self.ctx + 0x8C, 23)
            self.game.set32(self.ctx + 0x94, 1)
            self.game.call("Cfru_QueueStatResponse", self.ctx, 1)
            self.assertEqual(self.game.call("Cfru_StatResponse", self.ctx, 0), 1)
            self.assertEqual(self.game.u32(self.ctx + 0x8C), change)
            self.assertEqual(self.game.call("Cfru_StatResponse", self.ctx, 0), 0)
            self.game.call("Cfru_StatResponse", self.ctx, 1)
            self.assertEqual(self.game.u32(self.ctx + 0x8C), 23)
        self.ability(0, 143)
        self.ability(1, 19)
        self.assertEqual(self.game.call("Cfru_PoisonTouch", self.ctx), 0)
        self.ability(1, 0)
        with self.game.intercept({"LCRandom": lambda: self.game.cpu.reg_write(UC_ARM_REG_R0, 0),
                                  "ov11_022431DC": lambda: None}):
            self.assertEqual(self.game.call("Cfru_PoisonTouch", self.ctx), 1)
            self.assertEqual(self.game.u32(self.ctx + 0x94), 1)
            self.assertEqual(self.game.call("Cfru_PoisonTouch", self.ctx), 0)

    def test_native_damage_defense_and_substitute_bypass(self):
        from unicorn.arm_const import UC_ARM_REG_R2
        game, ctx, system = self.game, self.ctx, 0x02310000
        self.move(33)
        game.load_items()
        game.set32(ctx + 0x2158, 10)  # native neutral power multiplier
        game.set32(ctx + 0x6C, 1)
        game.set32(system + 0x44, 2)
        game.set32(system + 0x34, 0x02315000)
        game.set32(system + 0x38, 0x02316000)
        for i in range(2):
            mon = ctx + 0x2D40 + i * 0xC0
            game.cpu.mem_write(mon, struct.pack("<6H", 1, 100, 100, 100, 100, 100))
            game.cpu.mem_write(mon + 0x18, bytes([6] * 8))
            game.cpu.mem_write(mon + 0x34, bytes([50]))
            game.set32(mon + 0x4C, 100)
            game.set32(mon + 0x50, 100)
        for ability, screens, defense, damage in (
            (0, 0, 50, 37), (0, 0, 100, 19), (0, 1, 100, 10), (151, 1, 100, 19)):
            self.ability(0, ability)
            game.cpu.mem_write(ctx + 0x2D44 + 0xC0, struct.pack("<H", defense))
            self.stack_args(0, 40, 0, 0, 1, 1)
            self.assertEqual(game.call("ov11_0224B310", system, ctx, 33, screens), damage)
        scripts = []
        def capture():
            scripts.append(game.cpu.reg_read(UC_ARM_REG_R2))
        for move, ability, bypass in ((33,0,False),(33,151,True),(304,0,True),
                                      (144,151,False),(1037,151,False),(961,0,True)):
            self.move(move)
            self.ability(0, ability)
            game.set32(ctx + 0x2DB0 + 0xC0, 1 << 24)
            game.set32(ctx + 0x2DE0 + 0xC0, 50)
            game.set32(ctx + 0x2144, 0xFFFFFFF6)
            game.set32(ctx + 0x216C, 0)
            game.set32(ctx + 0x213C, 0)
            game.cpu.mem_write(ctx + 0x2700, struct.pack("<5I", 210, 2, 1, 218, 218))
            game.set32(ctx + 0xB4, 0)
            game.call("ov11_0223A214", system, ctx)
            self.assertEqual(game.u32(ctx + 0xB4), 3 if bypass else 4)
            with game.intercept({"ov11_022431DC": capture, "ov11_022564A8": lambda: None}):
                game.call("ov11_02240EF8", system, ctx)
            self.assertEqual(scripts[-1], 2 if bypass else 90)
            self.assertEqual(game.u32(ctx + 0x2DE0 + 0xC0), 50 if bypass else 40)

    def test_health_threshold_blind_to_damage_source(self):
        from unicorn.arm_const import UC_ARM_REG_R0,UC_ARM_REG_R2
        g,ctx=self.game,self.ctx
        system=0x02310000
        hp=ctx+0x2d8c
        g.set32(hp+4,100)
        queued=[]
        switches=[1]
        def record():queued.append(g.cpu.reg_read(UC_ARM_REG_R2))
        def can_switch():g.cpu.reg_write(UC_ARM_REG_R0,switches[0])
        with g.intercept({"ov11_022431DC":record,"ov11_02246DE0":can_switch}):
            for ability,before,delta,trainer,bench,expected in ((193,60,-10,1,1,362),(194,60,-20,0,0,363),
                    (194,60,-5,1,1,0),(193,45,-5,1,1,0),(194,60,-60,1,1,0),(193,60,-11,1,0,0),(0,60,-20,1,1,0)):
                queued.clear()
                switches[0]=bench
                self.ability(0,ability)
                g.set32(system+0x2c,trainer)
                g.set32(hp,before)
                g.set32(ctx+0x215c,delta&0xffffffff)
                g.call("Cfru_CheckHealthThreshold",ctx,0)
                g.set32(hp,max(0,before+delta))
                g.set32(ctx+8,4)
                g.call("Cfru_UpdateGas",system,ctx)
                self.assertEqual(queued,[expected] if expected else [])
        personal=g.archive("poketool/personal/personal.narc")
        self.assertEqual((personal[775][22],personal[776][22],personal[808][22]),(193,194,232))

    def test_reactive_switch_items_and_parting_override(self):
        from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R2
        g, ctx = self.game, self.ctx
        g.load_items()
        self.move(33)
        g.set32(ctx+0x64,1)
        g.set32(ctx+0x6C,0)
        g.set32(ctx+0x2D8C,100)
        g.set32(ctx+0x2D8C+0xC0,80)
        g.set32(ctx+0x2D8,15)
        system=0x02310000
        bank=ctx+0x8100
        queued=[]
        def record(): queued.append(g.cpu.reg_read(UC_ARM_REG_R2))
        def trainer(): g.cpu.reg_write(UC_ARM_REG_R0,1)
        bench=[1]
        def can_switch(): g.cpu.reg_write(UC_ARM_REG_R0,bench[0])
        with g.intercept({"ov11_022431DC":record,"ov11_0222FF74":trainer,"ov11_02246DE0":can_switch}):
            for item,substitute,available,result in ((653,0,1,372),(654,0,1,371),(655,0,1,371),
                                                     (654,1,1,0),(654,0,0,0),(0,0,1,0)):
                self.item(0,item)
                queued.clear()
                bench[0]=available
                if item == 655:
                    g.call("Cfru_RecordStatDrop",ctx,0)
                else:
                    g.call("Cfru_HeldItemAfterHit",ctx,bank,substitute)
                if not substitute:
                    self.assertEqual(g.call("Cfru_SwitchItemAction",system,ctx,125),int(bool(result)))
                g.set32(ctx+8,4)
                g.call("Cfru_UpdateGas",system,ctx)
                self.assertEqual(queued,[result] if result else [])
                if result:
                    self.assertEqual(g.u32(ctx+0x118),0)
                    self.assertEqual(g.call("Cfru_SwitchItemAction",system,ctx,128),int(item==655))
                if item == 653:
                    self.ability(1,21)
                    self.assertEqual(g.call("Cfru_SwitchItemAction",system,ctx,126),0)
                    self.ability(1,0)
        packed=g.archive("battle/skill/sub_seq.narc")
        self.assertEqual(packed[175][114*4:173*4],Path("files/battle/skill/sub_seq/narc_0175.bin").read_bytes()[114*4:173*4])

    def test_berry_modifiers_and_failed_ball(self):
        from unicorn.arm_const import UC_ARM_REG_R2
        g,ctx=self.game,self.ctx
        g.load_items()
        self.ability(0,247)
        self.item(0,158)
        for script,start,expected in ((198,23,46),(264,-17,-4),(266,-12,-24)):
            g.set32(ctx+0xb0,script)
            g.set32(ctx+0x215c,start&0xffffffff)
            g.call("Cfru_RipenBerry",0,ctx)
            self.assertEqual(g.u32(ctx+0x215c),expected&0xffffffff)
        self.ability(0,167)
        g.set32(ctx+0xb0,290)
        g.set32(ctx+0x2d8c,20)
        g.set32(ctx+0x2d90,90)
        g.set32(ctx+8,4)
        g.call("Cfru_RecordBerry",ctx,0)
        queued=[]
        with g.intercept({"ov11_022431DC":lambda:queued.append(g.cpu.reg_read(UC_ARM_REG_R2))}):
            g.call("Cfru_UpdateGas",0,ctx)
        self.assertEqual(queued,[355])
        self.assertEqual(g.u32(ctx+0x215c),30)
        self.ability(0,237)
        self.item(0,0)
        for ball,shakes in ((2,4),(4,1),(3,0)):
            g.set32(ctx+0x128,ball)
            g.call("Cfru_FirstFailedBall",ctx,shakes)
        self.assertEqual(g.call("Cfru_EndTurnAbility",ctx,0,237),356)
        self.assertEqual(g.u32(ctx+0x128),4)
        self.assertEqual(g.call("Cfru_EndTurnAbility",ctx,0,237),0)
        self.ability(0,239)
        self.assertEqual(g.call("Cfru_AllowRedirect",ctx,0,33,1),0)
        self.assertEqual(g.call("Cfru_AbilityMessage",854,239,0),269)
        self.ability(0,213)
        g.script("sub_seq",55)
        self.assertEqual(g.step_until({50,17}),50)
        g.step_until({218})
        self.assertTrue(g.u32(ctx+0x216c)&64)
        self.assertEqual(g.archive("battle/skill/sub_seq.narc")[9],
                         test_rom.Path("files/battle/skill/sub_seq/narc_0009.bin").read_bytes())

    def test_modern_contact_and_partner_abilities(self):
        g,ctx=self.game,self.ctx
        g.load_items()
        mon=ctx+0x2d40
        out=0x02311300
        self.move(33)
        g.set32(ctx+0x6c,1)
        for i in range(4):
            g.set32(mon+0x4c+0xc0*i,90)
            g.cpu.mem_write(mon+0x18+0xc0*i,bytes([6]*8))
        g.set32(ctx+0x2d8+0x1c,30)
        def reaction(ability):
            self.ability(1,ability)
            g.set32(out,0)
            if not g.call("Cfru_HitAbility",ctx,ability,out):return 0
            return g.u32(out)
        self.item(0,234)
        from unicorn.arm_const import UC_ARM_REG_R0
        with g.intercept({"ov11_0222FF74":lambda:g.cpu.reg_write(UC_ARM_REG_R0,0),"ov11_02245190":lambda:None}):
            self.assertEqual(reaction(124),350)
        self.assertEqual(struct.unpack("<H",g.cpu.mem_read(mon+0x78,2))[0],0)
        self.assertEqual(struct.unpack("<H",g.cpu.mem_read(mon+0x78+0xc0,2))[0],234)
        self.ability(0,22)
        self.assertEqual(reaction(152),345)
        self.assertEqual(g.cpu.mem_read(mon+0x27,1),bytes([152]))
        self.assertEqual(reaction(238),352)
        self.assertTrue(g.call("Cfru_AbilityScriptTarget",ctx,118))
        self.assertEqual((g.u32(ctx+0x64),g.u32(ctx+0x6c),g.u32(ctx+0x94)),(1,2,2))
        self.assertTrue(g.call("Cfru_AbilityScriptTarget",ctx,115))
        self.assertEqual((g.u32(ctx+0x64),g.u32(ctx+0x6c)),(0,1))
        self.assertEqual(reaction(226),184)
        self.assertEqual(reaction(253),351)
        g.script("sub_seq",351)
        with g.intercept({"ov11_02245190": lambda: None}):
            self.assertEqual(g.step_until({18}),18)
        for i in (0,1):
            self.assertTrue(g.call("ov11_02243420",ctx,i,59,0)&32)
            self.assertEqual(g.call("ov11_02243420",ctx,i,66,0),3)
        g.set32(mon+0x4c+0xc0,0)
        g.set32(g.call("ov11_0223A444",0,ctx,54),0xffffffe2)
        self.assertEqual(reaction(215),189)
        self.assertEqual(g.u32(ctx+0x215c),0xffffffe2)
        g.set32(mon+0x4c+3*0xc0,0)
        self.ability(3,22)
        g.set32(mon+0x4c+0xc0,90)
        self.ability(1,222)
        self.assertTrue(g.call("Cfru_InheritPartnerAbility",ctx,3))
        self.assertEqual(g.cpu.mem_read(mon+0x27+0xc0,1),bytes([22]))
        self.stack_args(0,0x02310000)
        self.ability(0,252)
        for ally,want in ((0,150),(249,195),(252,225)):
            self.ability(2,ally)
            self.assertEqual(g.call("Cfru_AbilityMovePower",ctx,33,100,8),want)

    def test_imposter_copies_native_battle_mon(self):
        g,ctx=self.game,self.ctx
        mon=ctx+0x2d40
        self.ability(0,150)
        self.ability(1,22)
        self.move(33)
        g.set32(mon+0x4c+0xc0,92)
        g.cpu.mem_write(mon+0xc0,struct.pack("<H",130))
        g.cpu.mem_write(mon+0xc0+0xc,struct.pack("<4H",33,33,33,33))
        g.set32(ctx+0x64,2)
        g.set32(ctx+0x6c,3)
        self.assertEqual(g.call("Cfru_SwitchTerrain",ctx,0,150),349)
        self.assertEqual((g.u32(ctx+0x64),g.u32(ctx+0x6c)),(0,1))
        g.script("sub_seq",349)
        self.assertEqual(g.step_until({185}),185)
        self.assertEqual(bytes(g.cpu.mem_read(mon,2)),struct.pack("<H",130))
        self.assertEqual(bytes(g.cpu.mem_read(mon+0x2c,4)),bytes([5]*4))
        self.assertTrue(g.u32(mon+0x70)&(1<<21))
        self.assertTrue(g.call("Cfru_AbilityScriptTarget",ctx,115))
        self.assertEqual((g.u32(ctx+0x64),g.u32(ctx+0x6c)),(2,3))
        self.assertEqual(g.call("Cfru_SwitchTerrain",ctx,0,150),0)

    def test_weight_accuracy_and_critical_abilities(self):
        from unicorn.arm_const import UC_ARM_REG_R0
        g,ctx=self.game,self.ctx
        g.load_items()
        target = ctx + 0x2D40 + 0xC0
        g.set32(ctx+0x6c,1)
        g.set32(target+0x20,750)
        for ability,weight,power in ((0,750,80),(134,1500,100),(135,375,60)):
            self.ability(1,ability)
            self.assertEqual(g.call("Cfru_BattleWeight",ctx,1),weight)
            g.call("ov11_022383C4",0,ctx)
            self.assertEqual(g.u32(ctx+0x2154),power)
        self.move(79)
        self.ability(1,147)
        self.stack_args(79)
        self.assertEqual(g.call("Cfru_WonderSkin",ctx,0,1,75),50)
        self.ability(0,104)
        self.assertEqual(g.call("Cfru_WonderSkin",ctx,0,1,75),75)
        self.ability(0,162)
        self.ability(2,162)
        self.assertEqual(g.call("Cfru_VictoryStar",ctx,0,80),88)
        g.set32(ctx+0x2D8C+2*0xC0,20)
        self.assertEqual(g.call("Cfru_VictoryStar",ctx,0,80),96)
        self.ability(0,148)
        self.stack_args(0,0x02310000)
        g.set32(0x02310034,0x02311000)
        g.set32(0x02310044,2)
        for order,want in (([0,1],100),([1,0],130)):
            g.cpu.mem_write(ctx+0x21E8,bytes(order))
            self.assertEqual(g.call("Cfru_AbilityMovePower",ctx,79,100,12),want)
        self.ability(0,196)
        self.ability(1,0)
        self.stack_args(0)
        with g.intercept({"LCRandom":lambda:g.cpu.reg_write(UC_ARM_REG_R0,1)}):
            for status,ability,crit in ((0,0,1),(8,0,2),(128,0,2),(128,4,1),(8,75,1)):
                g.set32(target+0x6c,status)
                self.ability(1,ability)
                self.assertEqual(g.call("ov11_0224BF3C",ctx,0,1,0),crit)

    def test_corrode_and_virtual_sleep(self):
        g,ctx=self.game,self.ctx
        mon=ctx+0x2D40
        g.set32(ctx+0x6C,1)
        g.set32(ctx+0x94,1)
        g.cpu.mem_write(mon+0xC0+0x24,bytes([8,3]))
        self.ability(0,212)
        for bank,effect,expected in ((1,22,0),(1,47,0),(1,25,8),(30,22,8)):
            g.set32(ctx+0xac,bank)
            g.set32(ctx+0xb0,effect)
            self.assertEqual(g.call("Cfru_ComparedMonField",ctx,1,27,0),expected)
        self.ability(0,213)
        g.set32(ctx+0xac,30)
        for script in (8,92,97,107,217):
            g.set32(ctx+0xb0,script)
            self.assertEqual(g.call("Cfru_ComparedMonField",ctx,0,52,0),1)
        self.assertEqual(g.call("ov11_02243420",ctx,0,52,0),0)
        self.ability(1,213)
        for index in (18,22,25,27,31,47):
            g.script("sub_seq",index)
            g.set32(ctx+0x88,2)
            self.assertEqual(g.step_until({60,218,17,69,52,58}),60,index)
            self.assertEqual(g.u32(ctx+0x2704+g.u32(ctx+0xB4)*4),348,index)
        g.script("be_seq",97)
        g.set32(ctx+0xac,30)
        g.set32(ctx+0xb0,97)
        self.assertEqual(g.step_until({60,50}),60)  # Sleep Talk reaches its animation and move choice.
        self.ability(0,0)
        g.script("be_seq",97)
        self.assertEqual(g.step_until({60,50}),50)
        data=g.archive("poketool/personal/personal.narc")
        for dex,ability in ((494,162),(747,196),(757,212),(775,213)):
            self.assertEqual(data[dex+8][22],ability)

    def test_trainer_mugshot_and_script_override(self):
        from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2
        game = self.game
        setup, script, field, args = 0x02310000, 0x02310800, 0x02310C00, 0x02310D00
        game.set32(script + 8, args)
        game.set32(script + 0x80, field)
        game.set32(field + 12, setup)
        def configure(style, color, portrait):
            game.cpu.mem_write(args, struct.pack("<3H", style, color, portrait))
            game.set32(script + 8, args)
            with game.intercept({"Save_VarsFlags_Get": lambda: None}):
                self.assertEqual(game.call("ScrCmd_CfruMugshot", script), 0)
        def select(trainer, flags=1, stock=2):
            game.set32(setup, flags)
            game.cpu.mem_write(setup + 0x5D, bytes([trainer]))
            return game.call("Cfru_MugshotEffect", stock, setup)
        captured = []
        def record():
            self.assertEqual(game.cpu.reg_read(UC_ARM_REG_R1), 4)
            captured.append(bytes(game.cpu.mem_read(game.cpu.reg_read(UC_ARM_REG_R2), 8)))
            game.cpu.reg_write(UC_ARM_REG_R0, 0)
        self.assertEqual(game.u32(game.symbol["gScriptCmdTable"] + 0x2DE * 4) & ~1,
                         game.symbol["ScrCmd_CfruMugshot"])
        self.assertEqual(select(62, stock=12), 12)
        self.assertEqual(select(2), 31)
        self.assertEqual(game.call("Cfru_MugshotPalette"), 28)
        with game.intercept({"ov05_021EB764": record}):
            game.call("Cfru_RunMugshot", 0, setup)
        self.assertEqual(struct.unpack("<IHH",captured[-1]), (11 << 16, 2, 1))
        self.assertEqual(select(24), 31)
        with game.intercept({"ov05_021EBCD8": record}):
            game.call("Cfru_RunMugshot", 0, setup)
        self.assertEqual(struct.unpack("<IBBBB",captured[-1]), (1500, 15, 24, 21, 0))
        configure(2, 4, 10)
        self.assertEqual(select(2, flags=0), 2)
        self.assertEqual(select(2), 31)
        with game.intercept({"ov05_021EBCD8": record}):
            game.call("Cfru_RunMugshot", 0, setup)
        self.assertEqual(struct.unpack("<IBBBB",captured[-1]), (1500, 15, 9, 20, 0))
        configure(3, 0, 0)
        self.assertEqual(select(2), 2)
        self.assertEqual(select(2), 31)
        for flags in (5, 9, 17):
            self.assertEqual(select(2, flags), 2)
        bank = game.archive("graphic/field_encounteffect.narc")
        self.assertEqual(len(bank),31)
        self.assertEqual(len({bytes(p) for p in bank[26:31]}),5)
        self.assertTrue(all(p[:4] == b"RLCN" for p in bank[26:31]))


if __name__ == "__main__":
    unittest.main(verbosity=2)
