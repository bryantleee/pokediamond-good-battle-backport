"""Battle Mine's faint replacement, exercised in the packaged ARM9 and battle overlay."""
import struct
import unittest
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2
import test_rom


class BenjaminButterfree(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.game = test_rom.DiamondROM()
        cls.game.setUpClass()
        cls.personal = cls.game.archive("poketool/personal/personal.narc")
        cls.scripts = cls.game.archive("battle/skill/sub_seq.narc")

    def setUp(self):
        g = self.game
        g.setUp()
        self.system = 0x02310000
        g.set32(self.system+0x2C, 3)
        g.set32(self.system+0x44, 2)
        for battler in range(2):
            team = 0x02320000 + 0x1000*battler
            g.cpu.mem_write(team,bytes(1500))
            g.set32(team,6)
            g.set32(team+4,1)
            g.set32(self.system+0x68+4*battler,team)
        g.cpu.mem_write(g.ctx+0x21EC,b'\0\1\2\3')
        g.set32(g.symbol["sFormat"],7)
        g.cpu.mem_write(g.symbol["sMine"],b'\x05')

    def tearDown(self):
        self.game.set32(self.game.symbol["sFormat"],0)

    def put_mon(self, battler, species, moves):
        g = self.game
        mon = g.call("ov11_02230014",self.system,battler,0)
        g.cpu.mem_write(mon+4,struct.pack("<HHH",3,0,species))
        g.cpu.mem_write(mon+0x8C,b'\x32')
        g.cpu.mem_write(mon+40,struct.pack("<4H",*moves))
        g.cpu.mem_write(mon+48,bytes((4,2,3,5,3,2,1,0)))
        battle = g.ctx+0x2D40+0xC0*battler
        g.cpu.mem_write(battle,struct.pack("<H",species))
        g.cpu.mem_write(battle+0x18,bytes((0,1,2,3,8,9,10,11)))
        g.set32(battle+0x6C,0x40)
        g.set32(battle+0x70,0x02002007)
        return mon,battle

    def io(self):
        g = self.game
        def reg(r): return g.cpu.reg_read(r)
        def ret(n): g.cpu.reg_write(UC_ARM_REG_R0,n)
        def member():
            archive, index = reg(UC_ARM_REG_R1), reg(UC_ARM_REG_R2)
            data = self.personal if archive == 2 else self.scripts
            self.assertIn(archive,(1,2))
            g.cpu.mem_write(reg(UC_ARM_REG_R0),bytes(data[index]))
        def name():
            g.cpu.mem_write(reg(UC_ARM_REG_R2),struct.pack("<11H",reg(UC_ARM_REG_R0),*([0xFFFF]*10)))
        return {"Heap_Alloc":lambda:ret(0x02358000),"Heap_Free":lambda:None,
                "ReadWholeNarcMemberByIdPair":member,"GetSpeciesNameIntoArray":name,
                "GetNarcMemberSizeByIdPair":lambda:ret(len(self.scripts[reg(UC_ARM_REG_R1)])),
                "sub_02087A6C":lambda:ret(0x02359000),"sub_02087A98":lambda:None,
                "sub_02087B78":lambda:ret(35),"sub_02087B0C":lambda:None,"sub_02087A84":lambda:None,
                "ov11_02230270":lambda:ret(reg(UC_ARM_REG_R1)&1)}

    def faint(self,battler):
        g=self.game
        g.set32(g.ctx+0x118,battler)
        g.cpu.mem_write(g.ctx+0x2700,struct.pack("<3I",28,255,218))
        g.set32(g.ctx+0xB4,0)
        return g.call("ov11_022334D4",self.system,g.ctx,instruction_limit=300000)

    def test_one_stage_regional_and_hisui_ancestry(self):
        g=self.game
        from species.hisui_moves import personal_records
        ids=personal_records()
        for child,form,parent,parent_form in (
            ("BUTTERFREE",0,"METAPOD",0), ("METAPOD",0,"CATERPIE",0), ("CATERPIE",0,"NONE",0),
            ("PIKACHU",7,"PICHU",0), ("VIVILLON",16,"SPEWPA",0), ("SHEDINJA",0,"NINCADA",0),
            ("PERRSERKER",0,"MEOWTH",2), ("RATICATE",1,"RATTATA",1), ("RATICATE",0,"RATTATA",0),
            ("GOODRA",1,"SLIGGOO",1), ("WORMADAM",2,"BURMY",2), ("BASCULEGION",1,"BASCULIN",2),
            ("URSALUNA",0,"URSARING",0), ("WYRDEER",0,"STANTLER",0), ("SNEASLER",0,"SNEASEL",1),
            ("DITTO",0,"NONE",0)):
            self.assertEqual(g.call("Cfru_PreviousBattleStage",ids[child],form),32*ids[parent]+parent_form,child)

    def test_both_teams_devolve_then_basic_stage_faints(self):
        g=self.game
        for side in (0,1):
            with self.subTest(side=side):
                self.setUp()
                mon,battle=self.put_mon(side,6,(19,187,7,52)) # Fly, egg Belly Drum, tutor Fire Punch, level-up Ember
                copy=bytes(g.cpu.mem_read(mon,236))
                g.cpu.mem_write(0x02332000,copy)
                g.set32(g.ctx+0x21A8+16*side,13)
                g.cpu.mem_write(g.ctx+0x30B4+2*side,struct.pack("<H",52))
                g.cpu.mem_write(g.ctx+0x30BC+2*side,struct.pack("<H",3))
                g.set32(g.ctx+0x64,1-side)
                g.set32(g.ctx+0x6C,side)
                getter=lambda field:g.call("GetMonData",mon,field,0)
                with g.intercept(self.io()):
                    self.faint(side)
                    self.assertEqual(getter(5),5)
                    self.assertEqual(g.u32(battle+0x4c),118)
                    self.assertEqual(getter(162),getter(163))
                    self.assertEqual(getter(159),0)
                    self.assertEqual(getter(164),69)
                    self.assertEqual(getter(10),66)
                    self.assertEqual(bytes(g.cpu.mem_read(battle+0x18,8)),bytes([6])*8)
                    self.assertEqual(g.u32(battle+0x70),0x02002000)
                    self.assertEqual(bytes(g.cpu.mem_read(battle+0x2c,8)),bytes((2,3,5,0,2,1,0,0)))
                    self.assertEqual(struct.unpack("<4H",g.cpu.mem_read(battle+12,8)),(187,7,52,0))
                    self.assertEqual(g.u32(g.ctx+0x21B0+16*side),3)
                    self.assertEqual(int.from_bytes(g.cpu.mem_read(g.ctx+0x30BC+side*2,2),"little"),2)
                    self.assertEqual(g.u32(g.ctx+0x213c),0)
                    self.assertEqual(g.u32(g.ctx+0x154+4*side),0)
                    self.assertEqual(g.call("ov11_0224246C",g.ctx,18,23,1),1)
                    self.assertEqual(g.u32(g.ctx+0xb0),373)
                    self.assertEqual(g.u32(g.ctx+0xc),18)
                    with g.intercept({"ov11_022476DC":lambda:g.cpu.reg_write(UC_ARM_REG_R0,0)}):
                        self.assertEqual(g.call("Cfru_DevolutionAbility",self.system,g.ctx),0)
                    g.set32(battle+0x4c,0)
                    self.faint(side)
                    self.assertEqual(getter(5),4)
                    g.set32(battle+0x4c,0)
                    with g.intercept({"ov11_0223D0EC":lambda:None}): self.faint(side)
                    self.assertEqual(getter(5),4)
                    self.assertEqual(g.u32(g.ctx+0x213c),1<<(24+side))
                    self.assertEqual(g.u32(g.ctx+0x154+4*side),1)
                self.assertEqual(bytes(g.cpu.mem_read(0x02332000,236)),copy)

    def test_sacrifice_command_and_entry_ability(self):
        g=self.game
        mon,battle=self.put_mon(0,12,(153,106,0,0))
        g.set32(g.ctx+0x213c,1<<28)
        g.set32(g.ctx+0x118,1)
        with g.intercept(self.io()):
            # Explosion's controller calls subscript 277 after damaging all targets.
            g.call("ov11_022419FC",self.system,g.ctx)
            self.assertEqual(g.u32(g.ctx+0xb0),277)
            self.assertEqual(g.step_until({60}),60)
            cursor=g.u32(g.ctx+0xb4)
            self.assertEqual(g.u32(g.ctx+0x2700+4*(cursor+1)),373)
            self.assertEqual(g.u32(g.ctx+0x74),255)
            self.assertEqual(g.call("GetMonData",mon,5,0),11)
            self.assertGreater(g.u32(battle+0x4c),0)
            self.assertEqual(g.u32(g.ctx+0x154),0)
            # Drive the actual three-word native opcode and its VM subroutine return.
            g.script("sub_seq",373)
            g.set32(g.ctx+0xb0,373)
            script=self.scripts[373]
            words=struct.unpack(f"<{len(script)//4}I",script)
            g.set32(g.ctx+0xb4,words.index(219))
            effects=iter((12,0))
            with g.intercept({"ov11_022476DC":lambda:g.cpu.reg_write(UC_ARM_REG_R0,next(effects))}):
                g.call("Cfru_MoveScriptCommand",self.system,g.ctx)
                self.assertEqual(g.u32(g.ctx+0xb0),12)
                self.assertEqual(g.u32(g.ctx+0xb8),1)
                g.call("ov11_022432B4",g.ctx)
                self.assertEqual(g.step_until({218}),218)
            self.assertEqual(g.u32(g.ctx+0x118),1)

    def test_transformed_ordinary_and_forgotten_move(self):
        g=self.game
        mon,battle=self.put_mon(0,12,(94,106,0,0)) # Psychic, Harden
        g.set32(g.ctx+0x21A8,13)
        g.cpu.mem_write(g.ctx+0x30b4,struct.pack("<H",94))
        with g.intercept(self.io()):
            g.set32(g.symbol["sFormat"],0)
            self.assertEqual(g.call("Cfru_TryDevolve",self.system,g.ctx,0),0)
            g.set32(g.symbol["sFormat"],7)
            g.set32(battle+0x70,1<<21)
            self.assertEqual(g.call("Cfru_TryDevolve",self.system,g.ctx,0),0)
            g.set32(battle+0x70,0)
            self.faint(0)
            self.assertEqual(g.call("GetMonData",mon,5,0),11)
            self.assertEqual(g.u32(g.ctx+0x21A8),39)
            self.assertEqual(struct.unpack("<4H",g.cpu.mem_read(battle+12,8)),(106,0,0,0))
            g.set32(battle+0x4c,0)
            self.faint(0)
            self.assertEqual(g.call("GetMonData",mon,5,0),10)
            self.assertEqual(struct.unpack("<4H",g.cpu.mem_read(battle+12,8)),(0,0,0,0))
