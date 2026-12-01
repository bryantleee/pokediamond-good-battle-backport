"""Battle transformation regressions on the linked Diamond ARM9 and NitroFS."""
import struct
from pathlib import Path
from unicorn.arm_const import UC_ARM_REG_R0


class GimmickTests:
    def test_mega_draw_and_forms(self):
        archive = self.archive("poketool/pokegra/otherpoke.narc")
        moves = 0x02320000
        self.cpu.mem_write(moves, bytes(8))
        for species, stone, form, ability in ((448,510,29,91), (6,467,29,181), (6,468,30,70)):
            data = self.call("Cfru_MegaFormForStone", species, stone, moves)
            self.assertTrue(data)
            self.assertEqual(self.cpu.mem_read(data + 4, 1)[0], form)
            self.assertEqual(self.cpu.mem_read(data + 12, 1)[0], ability)
        self.assertFalse(self.call("Cfru_MegaFormForStone", 448, 465, moves))
        self.assertFalse(self.call("Cfru_MegaFormForStone", 384, 0, moves))
        self.cpu.mem_write(moves, struct.pack("<H",850))
        self.assertTrue(self.call("Cfru_MegaFormForStone",384,0,moves))
        # All additional back/front graphics and normal/shiny palettes remain loadable.
        self.assertEqual((len(archive) - 213) % 4, 0)
        for offset in range(213, len(archive), 4):
            for gfx in archive[offset:offset+2]:
                self.assertEqual((gfx[:4], len(gfx)), (b"RGCN", 6448))
            for palette in archive[offset+2:offset+4]:
                self.assertEqual((palette[:4], len(palette)), (b"RLCN", 72))

    def test_generic_z_and_dynamax(self):
        bsys, ctx, party, bag = 0x02310000, self.ctx, 0x02320000, 0x02322000
        self.set32(bsys+0x44,2)
        self.set32(bsys+0x68,party)
        self.set32(bsys+0x6C,party+0x600)
        self.set32(bsys+0x58,bag)
        self.set32(ctx+8,6)
        self.set32(ctx+0x21A8,13)
        mons = ctx+0x2D40
        self.cpu.mem_write(mons,struct.pack("<H", 448))
        self.set32(mons+0x4C,30)
        self.set32(mons+0x50,60)
        self.cpu.mem_write(mons+0x78,struct.pack("<H",517))
        self.cpu.mem_write(mons+0x0C,struct.pack("<H",396))
        table = self.archive("poketool/waza/waza_tbl.narc")
        for move in (396, 1103, 1139, 1172):
            self.cpu.mem_write(ctx+0x3DE+16*move,bytes(table[move]))
        hooks = {"Bag_HasItem": lambda: self.cpu.reg_write(UC_ARM_REG_R0,1),
                 "ov11_022431DC": lambda: None}
        with self.intercept(hooks):
            self.call("Cfru_GimmickInput", ctx, 0, 3, 0x100)
            self.assertEqual(self.call("Cfru_PrepareGimmick",bsys,ctx),1)
            self.assertEqual(self.call("Cfru_ConvertMove",ctx,0,396),1103)
            self.assertEqual(self.cpu.mem_read(ctx+0x3DE+1103*16+3,1)[0],175)
            self.assertEqual(self.call("Cfru_ConvertMove",ctx,0,396),396)
            self.call("Cfru_GimmickInput", ctx, 0, 3, 0x100)
            self.assertFalse(self.call("Cfru_PrepareGimmick",bsys,ctx))
            self.call("Cfru_GimmickInput", ctx, 0, 3, 4)
            self.assertFalse(self.call("Cfru_PrepareGimmick",bsys,ctx))
            self.cpu.mem_write(mons+0x78,b"\x00\x00")
            self.call("Cfru_GimmickInput", ctx, 0, 3, 4)
            self.assertTrue(self.call("Cfru_PrepareGimmick",bsys,ctx))
            self.assertEqual((self.u32(mons+0x4C),self.u32(mons+0x50)),(60,120))
            self.assertEqual(self.call("Cfru_ConvertMove",ctx,0,396),1139)
            packet = 0x02328000
            self.cpu.mem_write(packet+2,struct.pack("<H",31))
            self.call("Cfru_GimmickPartyHP",ctx,0,packet)
            self.assertEqual(self.cpu.mem_read(packet+2,2),b"\x10\0")
            for turn in range(3):
                with self.intercept({"ov11_0223F328": lambda: self.set32(ctx+0x150,turn+1)}):
                    self.call("Cfru_GimmickTurnEnd",bsys,ctx)
            self.assertEqual((self.u32(mons+0x4C),self.u32(mons+0x50)),(30,60))
            self.assertEqual(self.call("Cfru_ConvertMove",ctx,0,396),396)

    def test_raid_boss_multiplier(self):
        bsys, mon = 0x02310000, self.ctx+0x2D40+0xC0
        self.cpu.mem_write(mon,struct.pack("<H",25))
        self.set32(mon+0x4C,75)
        self.set32(mon+0x50,100)
        self.call("Cfru_SetPendingRaid",25,5)
        with self.intercept({"ov11_02230014": lambda: self.cpu.reg_write(UC_ARM_REG_R0,0x02320000)}):
            self.call("Cfru_GimmickOnLoad",bsys,self.ctx,1)
        self.assertEqual((self.u32(mon+0x4C),self.u32(mon+0x50)), (300,400))
        self.assertFalse(self.call("Cfru_TakePendingRaid",25))

    def test_fusion_stats_types_and_persisted_forms(self):
        for species, form, stats, types in (
            (808, 1, (157,127,77,113,109), (14,8)),
            (808, 2, (113,109,77,157,127), (14,7)),
            (808, 29, (167,97,129,167,97), (14,16)),
            (654, 1, (120,90,95,170,100), (16,15)),
            (654, 2, (170,100,95,120,90), (16,15)),
            (906, 1, (165,150,50,85,130), (14,15)),
            (906, 2, (85,80,150,165,100), (14,7)),
        ):
            personal = 0x02320000
            self.cpu.mem_write(personal, bytes(64))
            self.call("Cfru_FusionPersonal", species, form, personal)
            self.assertEqual(tuple(self.cpu.mem_read(personal+1,5)),stats)
            self.assertEqual(tuple(self.cpu.mem_read(personal+6,2)),types)
        self.assertFalse(self.call("Cfru_FusedForm",906,3))

    def test_primal_weather_and_nullification(self):
        mon = self.ctx+0x2D40
        self.set32(mon+0x4C,60)
        for ability, weather, blocked_type in ((189, 2, 10), (190, 32, 11)):
            self.cpu.mem_write(mon+0x27,bytes([ability]))
            self.call("Cfru_SyncPrimalWeather",self.ctx,0)
            self.assertEqual(self.u32(self.ctx+0x180)&0xFF,weather)
            self.assertEqual(self.call("Cfru_PrimalImmunity",self.ctx,blocked_type),299)
            self.set32(mon+0xC0+0x4C,30)
            self.cpu.mem_write(mon+0xC0+0x27,b"\x0d")  # Cloud Nine
            self.assertFalse(self.call("Cfru_PrimalImmunity",self.ctx,blocked_type))
            self.set32(mon+0xC0+0x4C,0)
        self.set32(mon+0x4C,0)
        self.call("Cfru_SyncPrimalWeather",self.ctx,0xFFFFFFFF)
        self.assertFalse(self.u32(self.ctx+0x180)&0xFF)

    def test_raid_shield_and_timeout(self):
        ctx, boss, bsys = self.ctx, self.ctx+0x2E00, 0x02310000
        self.cpu.mem_write(boss,struct.pack("<H",25))
        self.cpu.mem_write(boss+0x34,b"\x1e")  # level 30 means one barrier wave
        self.cpu.mem_write(boss+0x18,bytes([6]*8))
        self.set32(boss+0x4C,60)
        self.set32(boss+0x50,60)
        self.set32(ctx+0x6C,1)
        self.call("Cfru_SetPendingRaid",25,1)
        with self.intercept({"ov11_02230014":lambda:self.cpu.reg_write(UC_ARM_REG_R0,0x02320000)}):
            self.call("Cfru_GimmickOnLoad",bsys,ctx,1)
        self.assertTrue(self.call("Cfru_RaidCatchBlocked",ctx))
        for hp, attack, expected in ((120,-110,-60),(60,-20,-4),(56,-20,-19)):
            self.set32(boss+0x4C,hp)
            self.set32(ctx+0x2144,attack&0xFFFFFFFF)
            self.call("Cfru_RaidDamage",ctx)
            self.assertEqual(self.u32(ctx+0x2144),expected&0xFFFFFFFF)
        self.assertEqual(tuple(self.cpu.mem_read(boss+0x18,6)),(6,6,4,6,6,4))
        scripts, results = [], []
        from unicorn.arm_const import UC_ARM_REG_R1, UC_ARM_REG_R2
        with self.intercept({
            "ov11_022431DC": lambda:scripts.append(self.cpu.reg_read(UC_ARM_REG_R2)),
            "ov11_02231468": lambda:results.append(self.cpu.reg_read(UC_ARM_REG_R1)),
        }):
            self.set32(ctx+0x150,9)
            for _ in range(3): self.call("Cfru_GimmickTurnEnd",bsys,ctx)
        self.assertEqual(scripts,[301,302])
        self.assertEqual(results,[6])

    def test_reactive_held_items(self):
        ctx, records = self.ctx, self.archive("poketool/waza/waza_tbl.narc")
        self.load_items()
        self.set32(ctx+0x2D8C,50)
        self.set32(ctx+0x2D8C+0xC0,50)
        self.cpu.mem_write(ctx+0x2D58,bytes([6]*8))
        self.cpu.mem_write(ctx+0x2D58+0xC0,bytes([6]*8))
        def equip(battler,item):
            self.cpu.mem_write(ctx+0x2DB8+0xC0*battler,struct.pack("<H",item))
        def move(number):
            self.set32(ctx+0x3044,number)
            self.cpu.mem_write(ctx+0x3DE+number*16,bytes(records[number]))
        for item, attack, stage in ((601,57,39),(602,57,18),(603,85,15),(604,58,15),(605,57,19)):
            move(attack)
            equip(1,item)
            self.set32(ctx+0x216C,2)
            self.assertEqual(self.call("Cfru_ReactiveHitItem",ctx,item,1),337)
            self.assertEqual(self.u32(ctx+0x8C),stage)
            self.assertEqual(self.u32(ctx+0x94),1)
        self.set32(ctx+0x216C,0)
        self.assertFalse(self.call("Cfru_ReactiveHitItem",ctx,601,1))
        for item, stage in ((606,16),(607,16),(608,19),(609,19)):
            equip(0,item)
            self.set32(ctx+0x180,1<<(19+item-606))
            self.assertEqual(self.call("Cfru_ReadyReactiveItem",ctx,0),337)
            self.assertEqual(self.u32(ctx+0x8C),stage)
            self.set32(ctx+0x180,0)
            self.assertFalse(self.call("Cfru_ReadyReactiveItem",ctx,0))
        for item,attack,outcome,stage in ((610,304,0,18),(612,33,1,41)):
            equip(0,item)
            move(attack)
            self.set32(ctx+0x216C,outcome)
            self.call("Cfru_RecordMoveItem",ctx)
            self.assertEqual(self.call("Cfru_ReadyReactiveItem",ctx,0),337)
            self.assertEqual(self.u32(ctx+0x8C),stage)
        equip(1,611)
        self.cpu.mem_write(ctx+0x2D67,b"\x16")
        self.set32(ctx+0x88,3)
        self.set32(ctx+0x8C,22)
        self.call("Cfru_RecordIntimidateItem",ctx,1)
        self.assertEqual(self.call("Cfru_ReadyReactiveItem",ctx,1),337)
        self.assertEqual(self.u32(ctx+0x8C),17)

    def test_frontier_nitrofs_and_autobattle(self):
        roster = self.archive("poketool/trainer/trdata.narc")[850]
        sets = list(struct.iter_unpack("<6H16B",roster))
        self.assertEqual(bytes(roster),(Path(__file__).parent / "frontier/0850_spreads.bin").read_bytes())
        self.assertEqual(sum(bool((r[-2] >> 2) & 31) for r in sets),261)
        self.assertEqual(sum(629 <= r[1] <= 646 for r in sets),47)
        self.assertEqual(len(sets),3162)
        self.assertEqual(len({r[0] for r in sets}),896)
        self.assertEqual({r[-1] for r in sets},{0,1,2,3})
        for r in sets:
            self.assertTrue(r[2])
            self.assertTrue(all(m<1100 for m in r[2:6]))  # Ditto and Unown keep their empty slots.
            self.assertTrue(all(iv<=31 for iv in r[6:12]))
            self.assertLessEqual(sum(r[12:18]),510)
        ctx = self.ctx
        table = self.archive("poketool/waza/waza_tbl.narc")
        for move in (33,85):
            self.cpu.mem_write(ctx+0x3DE+16*move,bytes(table[move]))
        self.cpu.mem_write(ctx+0x2D4C,struct.pack("<4H",33,85,0,0))
        self.cpu.mem_write(ctx+0x2D64+0xC0,bytes([11,11])) # a Water opponent
        with self.intercept({"Cfru_FacilityMode": lambda:self.cpu.reg_write(UC_ARM_REG_R0,5),
                             "ov11_0224AD04": lambda:self.cpu.reg_write(UC_ARM_REG_R0,1),
                             "ov11_02245D38": lambda:self.cpu.reg_write(UC_ARM_REG_R0,0)}):
            self.assertTrue(self.call("Cfru_SandsSelect",0x02310000,ctx,0))
            self.assertEqual(self.u32(ctx+0x21A8),13)
            self.assertEqual(self.u32(ctx+0x21AC),1)
            self.assertEqual(bytes(self.cpu.mem_read(ctx+0x30B4,2)),struct.pack("<H",85))
            self.assertFalse(self.call("Cfru_SandsSelect",0x02310000,ctx,1))

    def test_circus_field_and_mine_camomons(self):
        ctx = self.ctx
        with self.intercept({"Cfru_CircusFlags": lambda:self.cpu.reg_write(UC_ARM_REG_R0,(1<<1)|(1<<4)|(1<<10)|(1<<12))}):
            self.call("Cfru_RefreshCircus",ctx)
            self.assertEqual(self.u32(ctx+0x180)&0xFF,2)
            self.assertTrue(self.u32(ctx+0x180)&(1<<20))
            self.assertTrue(self.u32(ctx+0x180)&(7<<12))
            self.assertTrue(self.call("Cfru_MagicRoomActive",ctx))
        table = self.archive("poketool/waza/waza_tbl.narc")
        for m in (57,85):
            self.cpu.mem_write(ctx+0x3DE+16*m,bytes(table[m]))
        self.cpu.mem_write(ctx+0x2D4C,struct.pack("<4H",57,85,0,0))
        with self.intercept({"Cfru_MineRule": lambda:self.cpu.reg_write(UC_ARM_REG_R0,1)}):
            self.call("Cfru_ApplyFacilityRules",0x02310000,ctx,0)
        self.assertEqual(tuple(self.cpu.mem_read(ctx+0x2D64,2)),(11,13))

    def test_regional_records_and_evolutions(self):
        from mega.regional import form_catalog
        import re
        from pathlib import Path
        records = form_catalog()
        personal = self.archive("poketool/personal/personal.narc")
        learnsets = self.archive("poketool/personal/wotbl.narc")
        icons = self.archive("poketool/icongra/poke_icon.narc")
        self.assertEqual(len(personal),914 + len(records))
        self.assertEqual(len(learnsets),len(personal))
        ids = dict(re.findall(r"^#define SPECIES_(\w+)\s+(\d+)", "\n".join(
            Path(f"include/constants/{name}.h").read_text() for name in ("species","cfru_species")),re.M))
        forms = re.findall(r"REGIONAL_FORM\(SPECIES_(\w+), (\d+),",Path("backport/mega/regional.inc").read_text())
        self.assertEqual(len(forms),len(records))
        for index,((base,form),row) in enumerate(zip(forms,records)):
            species,form = int(ids[base]),int(form)
            self.assertEqual(self.call("ResolveMonForm",species,form),914+index)
            self.assertEqual(personal[914+index][:6],bytes(row["personal"][k] for k in ("hp","atk","def","speed","spatk","spdef")))
            self.assertEqual(self.call("sub_0206B6D4",species,0,form),952+index)
            self.assertEqual(len(icons[952+index]),1072)
            self.set32(0x023F0000,form)
            self.assertTrue(self.call("Cfru_DrawMega",self.ctx,species,2,0))
        self.assertEqual(self.call("Cfru_RegionalEvolutionForm",52,2,int(ids["PERRSERKER"])),0)
        self.assertEqual(self.call("Cfru_RegionalEvolutionForm",27,1,28),1)
        self.call("Cfru_RegionalEvolutions",79,1,self.ctx)
        self.assertEqual(struct.unpack("<6H",self.cpu.mem_read(self.ctx,12)),(7,613,80,7,614,199))
        self.call("Cfru_RegionalEvolutions",25,4,self.ctx)
        self.assertEqual(bytes(self.cpu.mem_read(self.ctx,42)),bytes(42))
        self.assertGreater(len(self.archive("msgdata/msg.narc")[624]),80)

    def test_regional_abilities(self):
        mons = self.ctx+0x2D40
        for i in range(4):
            self.set32(mons+0xC0*i+0x4C,60)
            self.set32(mons+0xC0*i+0x50,100)
        self.cpu.mem_write(mons+0x24,bytes((4,8,1,250)))
        self.assertTrue(self.call("Cfru_SetTerrain",self.ctx,13,1))
        self.assertEqual(bytes(self.cpu.mem_read(mons+0x24,2)),bytes((13,13)))
        self.assertTrue(self.call("Cfru_TickTerrain",self.ctx))
        self.assertEqual(bytes(self.cpu.mem_read(mons+0x24,2)),bytes((4,8)))
        self.set32(self.ctx+0x1BC,7)
        self.set32(self.ctx+0x1C0,0x83)
        self.call("Cfru_ClearScreens",self.ctx)
        self.assertEqual((self.u32(self.ctx+0x1BC),self.u32(self.ctx+0x1C0)),(4,0x80))
        self.cpu.mem_write(mons+0x27,bytes((255,)))
        self.assertEqual(self.call("Cfru_GorillaAttack",self.ctx,0,101),151)
        self.assertEqual(self.call("Cfru_ChoiceEffect",self.ctx,0),54)
        self.cpu.mem_write(mons+2*0xC0+0x27,bytes((245,)))
        self.set32(self.ctx+0x64,1)
        self.assertTrue(self.call("Cfru_PastelVeil",self.ctx,0))
        self.cpu.mem_write(mons+0x27,bytes((223,)))
        self.cpu.mem_write(mons+2*0xC0+0x27,bytes((22,)))
        self.set32(mons+2*0xC0+0x4C,0)
        self.assertTrue(self.call("Cfru_InheritPartnerAbility",self.ctx,2))
        self.assertEqual(self.cpu.mem_read(mons+0x27,1),bytes((22,)))
        self.set32(self.ctx+0x64,0)
        self.set32(self.ctx+0x6C,1)
        self.set32(self.ctx+0x3044,33)
        self.set32(self.ctx+0x2D8+0x1C,40)
        self.cpu.mem_write(self.ctx+0x3DE+33*16+11,bytes((1,)))
        self.cpu.mem_write(mons+0xC0+0x27,bytes((254,)))
        self.assertTrue(self.call("Cfru_HitAbility",self.ctx,254,self.ctx+0x8000))
        self.assertEqual((self.cpu.mem_read(mons+0x27,1),self.cpu.mem_read(mons+0xC0+0x27,1)),(bytes((254,)),bytes((22,))))

    def test_automatic_alternate_forms(self):
        import re
        from pathlib import Path
        from unicorn.arm_const import UC_ARM_REG_R1, UC_ARM_REG_R2
        ids = {key:int(value) for key,value in re.findall(r"^#define SPECIES_(\w+)\s+(\d+)",Path("include/constants/cfru_species.h").read_text(),re.M)}
        mons, system = self.ctx+0x2D40, 0x02310000
        personal = self.archive("poketool/personal/personal.narc")
        table = self.archive("poketool/waza/waza_tbl.narc")
        def read_personal():
            self.cpu.mem_write(self.cpu.reg_read(UC_ARM_REG_R0),bytes(personal[self.cpu.reg_read(UC_ARM_REG_R2)]))
        def ret(value):
            self.cpu.reg_write(UC_ARM_REG_R0,value)
        def prepare(name,ability,form=0,hp=60,level=50):
            self.cpu.mem_write(mons,bytes(0xC0*4))
            self.cpu.mem_write(mons,struct.pack("<H",ids[name]))
            self.cpu.mem_write(mons+0x26,bytes((form,ability)))
            self.cpu.mem_write(mons+0x34,bytes((level,)))
            self.set32(mons+0x4C,hp)
            self.set32(mons+0x50,100)
        # The genuine switch initializer stores the engine's active battle-system pointer.
        self.call("Cfru_GimmickOnLoad",system,self.ctx,0)
        handlers = {"ReadWholeNarcMemberByIdPair":read_personal, "GetMonData":lambda:ret(0),
            "GetMonNature":lambda:ret(0), "ov11_02230014":lambda:ret(0x02321000)}
        with self.intercept(handlers):
            prepare("AEGISLASH",176)
            for move in (425,992): self.cpu.mem_write(self.ctx+0x3DE+move*16,bytes(table[move]))
            self.assertEqual(self.call("Cfru_FormBeforeMove",self.ctx,0,425),346)
            self.assertEqual(self.cpu.mem_read(mons+0x26,1),b"\x01")
            self.assertGreater(int.from_bytes(self.cpu.mem_read(mons+2,2),"little"),int.from_bytes(self.cpu.mem_read(mons+4,2),"little"))
            self.assertEqual(self.call("Cfru_FormBeforeMove",self.ctx,0,992),346)
            self.assertEqual(self.cpu.mem_read(mons+0x26,1),b"\x00")
            prepare("WISHIWASHI",208)
            self.assertEqual(self.call("Cfru_FormOnEntry",self.ctx,0,208),346)
            self.set32(mons+0x4C,25)
            self.assertEqual(self.call("Cfru_FormEndTurn",self.ctx,0,208),346)
            self.assertEqual(self.cpu.mem_read(mons+0x26,1),b"\x00")
            prepare("MORPEKO",242)
            for form in (1,0):
                self.assertEqual(self.call("Cfru_FormEndTurn",self.ctx,0,242),346)
                self.assertEqual(self.cpu.mem_read(mons+0x26,1),bytes((form,)))
            prepare("ZYGARDE",211,hp=40)
            self.assertEqual(self.call("Cfru_FormEndTurn",self.ctx,0,211),346)
            self.assertEqual(self.cpu.mem_read(mons+0x26,1),b"\x04")
            self.assertGreater(self.u32(mons+0x50),100)
            packet = 0x02326000
            for value,expected in ((self.u32(mons+0x4C),40),(1,1),(0,0)):
                self.cpu.mem_write(packet+2,struct.pack("<H",value))
                self.call("Cfru_GimmickPartyHP",self.ctx,0,packet)
                self.assertEqual(int.from_bytes(self.cpu.mem_read(packet+2,2),"little"),expected)
            prepare("EISCUE",248)
            self.set32(self.ctx+0x64,1)
            self.set32(self.ctx+0x2144,0xFFFFFFA0)
            self.cpu.mem_write(self.ctx+0x3DE+33*16,bytes(table[33]))
            self.assertEqual(self.call("Cfru_BlockFormDamage",self.ctx,0,33),346)
            self.assertEqual(self.u32(self.ctx+0x2144),0)
            self.assertEqual(self.cpu.mem_read(mons+0x26,1),b"\x01")
            self.set32(self.ctx+0x180,64)
            self.assertEqual(self.call("Cfru_FormEndTurn",self.ctx,0,248),346)
            self.assertEqual(self.cpu.mem_read(mons+0x26,1),b"\x00")
            for form in (1,2):
                prepare("CRAMORANT",241,form)
                self.set32(mons+0xC0+0x4C,80)
                self.set32(mons+0xC0+0x50,80)
                self.assertEqual(self.call("Cfru_GulpHit",self.ctx,0),347)
                self.assertEqual(self.u32(self.ctx+0x215C),0xFFFFFFEC)
                self.assertEqual(self.call("Cfru_GulpParalysis",self.ctx),int(form == 2))
            prepare("DARMANITAN",161,1,hp=40)
            self.assertTrue(self.call("Cfru_UpdateZenMode",self.ctx,0))
            self.assertEqual(bytes(self.cpu.mem_read(mons+0x24,3)),bytes((15,10,3)))
            self.set32(mons+0x4C,70)
            self.assertTrue(self.call("Cfru_UpdateZenMode",self.ctx,0))
            self.assertEqual(bytes(self.cpu.mem_read(mons+0x24,3)),bytes((15,15,1)))
            prepare("GRENINJA",210)
            self.set32(self.ctx+0x64,0)
            self.set32(self.ctx+0x6C,1)
            self.assertTrue(self.call("Cfru_FormOnKnockout",self.ctx,1))
            self.assertEqual(self.cpu.mem_read(mons+0x26,1),b"\x01")
        for species,item,expected in ((487,617,1),(ids["ZACIAN"],615,1),(ids["ZAMAZENTA"],616,1),
                                      (ids["GENESECT"],580,4),(ids["GENESECT"],581,1)):
            self.assertEqual(self.call("Cfru_ItemForm",species,item),expected)
            self.assertEqual(self.call("Cfru_ItemForm",species,0),0)

    def test_form_gear_and_auras(self):
        self.load_items()
        mons = self.ctx + 0x2D40
        for species,item,types in ((487,617,(7,16)),(493,619,(23,)),(35,617,())):
            self.cpu.mem_write(mons,struct.pack('<H',species))
            self.cpu.mem_write(mons+0x78,struct.pack('<H',item))
            for move_type in (0,7,16,23):
                self.set32(0x023F0000,move_type)
                self.assertEqual(self.call('Cfru_FormDamage',self.ctx,0,1,100),120 if move_type in types else 100)
            self.assertEqual(self.call('Cfru_ItemLocked',self.ctx,0),int(species in (487,493)))
        self.cpu.mem_write(mons+0x78,struct.pack('<H',619))
        self.assertEqual(self.call('Cfru_FieldMoveType',self.ctx,449,0,0),23)
        self.assertEqual(self.call('GetItemAttr',619,1,0),250)
        self.cpu.mem_write(mons+0x78,bytes(2))
        for i in (0,1,2): self.set32(mons+0xC0*i+0x4C,100)
        for kind,typ in ((186,17),(187,23)):
            self.cpu.mem_write(mons+0x27,bytes([kind]))
            self.cpu.mem_write(mons+0xC0+0x27,b'\0')
            self.set32(0x023F0000,typ)
            self.assertEqual(self.call('Cfru_FormDamage',self.ctx,0,1,120),160)
            self.cpu.mem_write(mons+0xC0+0x27,bytes([188]))
            self.set32(0x023F0000,typ)
            self.assertEqual(self.call('Cfru_FormDamage',self.ctx,0,1,120),90)
        self.set32(self.ctx+0x64,1)
        self.cpu.mem_write(mons+0x24,bytes([12,12]))
        self.cpu.mem_write(mons+2*0xC0+0x27,bytes([166]))
        self.assertTrue(self.call('Cfru_BlocksMajorStatus',self.ctx,0,False))
        self.assertTrue(self.call('Cfru_FormStatGuard',self.ctx,0))
        self.cpu.mem_write(mons+2*0xC0+0x27,bytes([175]))
        self.assertFalse(self.call('Cfru_BlocksMajorStatus',self.ctx,0,False))
        self.assertTrue(self.call('Cfru_BlocksMajorStatus',self.ctx,0,True))
        self.cpu.mem_write(mons+2*0xC0+0x27,bytes([165]))
        self.set32(self.ctx+0x3044,227) # Encore
        self.assertEqual(self.call('Cfru_AbilityImmunity',self.ctx,1,0,0),318)

    def test_fused_trade_rejections(self):
        local, peer, menu = 0x02322000, 0x02323000, 0x02325000
        self.cpu.mem_write(menu,bytes(0x2220))
        for party in (local,peer):
            self.cpu.mem_write(party,bytes(8+236))
            self.set32(party,6)
            self.set32(party+4,1)
            self.cpu.mem_write(party+8+4,struct.pack('<H',3))
        self.set32(menu+0x2218,local)
        self.set32(menu+0x221C,peer)
        self.set32(menu+0x8C,6)
        mon = local+8
        def species(box,value,form):
            self.cpu.mem_write(box+8,struct.pack('<H',value))
            self.cpu.mem_write(box+0x40,bytes((form<<3,)))
        species(peer+8,35,0)
        with self.intercept({'Cfru_IsBoundFusion':lambda:self.cpu.reg_write(UC_ARM_REG_R0,0)}):
            for host in (654,808,906): # Kyurem, Necrozma, Calyrex
                species(mon,host,0)
                self.assertFalse(self.call('Cfru_TransferBlocked',mon))
                for form in (1,2):
                    species(mon,host,form)
                    self.assertTrue(self.call('Cfru_TransferBlocked',mon))
                    self.assertEqual(self.call('Cfru_TradePrompt',menu),49)
            species(mon,35,1)
            species(peer+8,654,2)
            self.assertEqual(self.call('Cfru_TradePrompt',menu),49)
            species(peer+8,654,0)
            self.assertEqual(self.call('Cfru_TradePrompt',menu),21)
        with self.intercept({'Cfru_IsBoundFusion':lambda:self.cpu.reg_write(UC_ARM_REG_R0,1)}):
            self.assertTrue(self.call('Cfru_TransferBlocked',peer+8))
        gts = self.rom.loadArm9Overlays([80])[80]
        original = bytes(self.cpu.mem_read(gts.ramAddress,len(gts.data)))
        try:
            self.cpu.mem_write(gts.ramAddress,bytes(gts.data))
            species(mon,654,1)
            self.assertEqual(self.call('ov80_02233018',mon),2)
            species(mon,35,0)
            self.assertEqual(self.call('ov80_02233018',mon),0)
        finally:
            self.cpu.mem_write(gts.ramAddress,original)

    def test_dancer_and_item_donations(self):
        from unicorn.arm_const import UC_ARM_REG_R1, UC_ARM_REG_R2
        ctx,system = self.ctx,0x02310000
        self.set32(system+0x44,4)
        mons = ctx+0x2D40
        for i in range(4): self.set32(mons+0xC0*i+0x4C,100)
        for i in (1,2): self.cpu.mem_write(mons+0xC0*i+0x27,bytes([216]))
        self.set32(ctx+0x21F0+4,90)
        self.set32(ctx+0x21F0+8,60)
        self.set32(ctx+0x3044,14)
        self.set32(ctx+0x6C,0)
        with self.intercept({'ov11_022431DC':lambda:None,'ov11_02244248':lambda:None,
                             'ov11_02244C28':lambda:self.cpu.reg_write(UC_ARM_REG_R0,self.cpu.reg_read(UC_ARM_REG_R2))}):
            for battler in (2,1):
                self.assertTrue(self.call('Cfru_TryDancer',system,ctx))
                self.assertEqual(self.u32(ctx+0x64),battler)
                self.assertEqual(self.u32(ctx+0x124),14)
                self.assertEqual(self.u32(ctx+8),21)
                self.assertEqual(self.u32(ctx+0xC),23)
            self.assertFalse(self.call('Cfru_TryDancer',system,ctx))
            self.assertEqual(self.u32(ctx+0x64),0)
            self.assertFalse(self.call('Cfru_IsCopiedDance',ctx))
        self.set32(system+0x2C,2)
        self.set32(ctx+0xAC,1)
        self.set32(ctx+0xB0,290)
        self.cpu.mem_write(mons+0xC0*2+0x27,bytes([180]))
        def held(i,item): self.cpu.mem_write(mons+i*0xC0+0x78,struct.pack('<H',item))
        def read_held(i): return int.from_bytes(self.cpu.mem_read(mons+i*0xC0+0x78,2),'little')
        deliveries=[]
        with self.intercept({'ov11_02245190':lambda:deliveries.append(self.cpu.reg_read(UC_ARM_REG_R2)),
                             'ov11_022431DC':lambda:None}):
            held(2,216)
            self.call('Cfru_Symbiosis',system,ctx,0)
            self.assertEqual((read_held(0),read_held(2),deliveries),(216,0,[2,0]))
            self.cpu.mem_write(mons,struct.pack('<H',448))
            held(0,0)
            held(2,510)
            self.assertFalse(self.call('Cfru_CanGiveHeldItem',ctx,2,0))
            self.cpu.mem_write(mons+0x27,bytes([170]))
            self.set32(ctx+0x3044,33)
            self.set32(ctx+0x6C,1)
            self.set32(ctx+0x2D8+0x1C,60)
            held(1,149)
            self.cpu.mem_write(mons+0xC0+0x27,bytes([60])) # Sticky Hold
            self.assertFalse(self.call('Cfru_Magician',system,ctx))
            self.cpu.mem_write(mons+0xC0+0x27,bytes([0]))
            self.assertTrue(self.call('Cfru_Magician',system,ctx))
            self.assertEqual((read_held(0),read_held(1)),(149,0))

    def test_illusion_packets_and_mirror_armor(self):
        ctx,system,party,packet = self.ctx,0x02310000,0x02324000,0x02328000
        mons = ctx+0x2D40
        self.set32(system+0x30,ctx)
        self.set32(system+0x68,party)
        self.cpu.mem_write(party,bytes(8+236*3))
        self.set32(party,6)
        self.set32(party+4,3)
        for slot,species,hp in ((0,579,80),(1,25,50),(2,150,0)):
            mon = party+8+slot*236
            self.cpu.mem_write(mon+4,struct.pack('<H',3))
            self.cpu.mem_write(mon+8,struct.pack('<H',species))
            self.cpu.mem_write(mon+136+6,struct.pack('<H',hp))
        self.cpu.mem_write(mons,struct.pack('<H',579))
        self.cpu.mem_write(mons+0x27,bytes([149]))
        self.set32(mons+0x4C,80)
        # The fixture has no running Nitro filesystem. Gender reads personal.narc.
        with self.intercept({'GetMonGender': lambda:self.cpu.reg_write(UC_ARM_REG_R0,1)}):
            self.call('Cfru_BeginIllusion',system,ctx,0,0)
        self.assertEqual(self.call('Cfru_IllusionMessageBattler',ctx,0),0x100)
        self.cpu.mem_write(packet,bytes([4])+bytes(115))
        self.call('Cfru_IllusionPacket',system,1,0,packet)
        self.assertEqual(int.from_bytes(self.cpu.mem_read(packet+2,2),'little'),25)
        self.assertEqual(int.from_bytes(self.cpu.mem_read(packet+0x50,2),'little'),25)
        self.assertEqual(int.from_bytes(self.cpu.mem_read(mons,2),'little'),579)
        for command,index in ((14,1),(20,1),(32,1),(33,1),(35,4)):
            self.cpu.mem_write(packet,bytes([command])+bytes(7))
            self.call('Cfru_IllusionPacket',system,1,0,packet)
            self.assertEqual(self.cpu.mem_read(packet+index,1)[0],1)
        self.assertTrue(self.call('Cfru_BreakIllusion',system,ctx,0))
        self.assertEqual(self.call('Cfru_IllusionMessageBattler',ctx,0),0)
        self.assertFalse(self.call('Cfru_BreakIllusion',system,ctx,0))
        self.set32(ctx+0x64,1)
        self.set32(ctx+0x6C,0)
        self.set32(ctx+0x94,0)
        self.set32(ctx+0x8C,22)
        self.set32(mons+0xC0+0x4C,80)
        self.cpu.mem_write(mons+0x27,bytes([240]))
        self.cpu.mem_write(mons+0x19,bytes([6]))
        self.assertTrue(self.call('Cfru_BeginMirror',ctx))
        self.assertEqual((self.u32(ctx+0x64),self.u32(ctx+0x6C),self.u32(ctx+0x94)),(0,1,1))
        self.assertFalse(self.call('Cfru_BeginMirror',ctx))
        self.call('Cfru_EndMirror',ctx)
        self.assertEqual((self.u32(ctx+0x64),self.u32(ctx+0x6C),self.u32(ctx+0x94)),(1,0,0))

    def test_extended_berry_garden_and_tag(self):
        from unicorn.arm_const import UC_ARM_REG_R1

        field, plot, profile = 0x02318000,0x02319000,0x0231A000
        bag, catalog, tag = 0x0231B000,0x0231C000,0x0231D000
        self.cpu.mem_write(plot,bytes(14*128))
        self.cpu.mem_write(bag,bytes(0x800))
        self.cpu.mem_write(tag,bytes(16))
        self.set32(field+4,profile)
        self.set32(profile+0x18,profile+0x20)
        self.set32(profile+0x24,catalog)
        msg = self.archive("msgdata/msg.narc")
        self.assertEqual([struct.unpack_from("<H",msg[i])[0] for i in (372,373)],[67,67])
        nuts = self.archive("itemtool/itemdata/nuts_data.narc")
        self.cpu.mem_write(catalog,b"".join(bytes((n[4],n[5],n[3])) for n in nuts))
        picked = []
        def result(value): self.cpu.reg_write(UC_ARM_REG_R0,value)
        def log_pick(): picked.append(self.cpu.reg_read(UC_ARM_REG_R1))
        with self.intercept({"MapObject_GetParam":lambda:result(7), "sub_02024ECC":lambda:result(plot),
                             "sub_020616A4":log_pick, "sub_0205C374":lambda:None,
                             "Save_Bag_Get":lambda:result(bag), "GetItemAttr":lambda:result(4)}):
            for item,index in ((149,0),(212,63),(656,64),(657,65),(658,66)):
                self.call("sub_0204B5A8",field,0,item)
                self.assertEqual(self.cpu.mem_read(plot+7*14,2),bytes((index+1,1)))
                self.assertEqual(self.call("sub_0204B63C",field,0),item)
                for _ in range(4):
                    self.call("sub_02025308",plot+7*14,catalog)
                amount=self.call("sub_020252E8",plot,7)
                self.assertGreaterEqual(amount,2)
                self.call("sub_0204B4FC",field,0)
                self.assertEqual(self.call("Bag_GetQuantity",bag,item,4),amount)
                self.assertEqual(picked[-1],item)
                self.assertEqual(self.cpu.mem_read(plot+7*14,2),bytes(2))
                self.call("sub_020851DC",tag,item,True)
                self.assertEqual(self.cpu.mem_read(tag+8,1)[0],index)
                self.assertEqual(self.call("sub_02085224",tag,index),1)
        self.assertEqual(self.u32(tag+12),7)
        self.assertEqual(self.call("sub_02085224",tag,67),0)
        # The app runs independently of the battle overlays. Exercise its actual
        # native paging and graphic member calculations with the packed ROM code.
        overlay=self.rom.loadArm9Overlays([68])[68]
        original=bytes(self.cpu.mem_read(overlay.ramAddress,len(overlay.data)))
        try:
            self.cpu.mem_write(overlay.ramAddress,bytes(overlay.data))
            for berry in (63,64,65):
                self.assertEqual(self.call("ov68_021D7F44",tag,berry,1),berry+1)
                self.assertEqual(self.call("ov68_021D7F44",tag,berry+1,0xFFFFFFFF),berry)
            for berry,art in ((0,0),(63,63),(64,51),(65,62),(66,63)):
                self.assertEqual(self.call("ov68_021D7F3C",berry),6+art)
                self.assertEqual(self.call("ov68_021D7F40",berry),70+art)
        finally:
            self.cpu.mem_write(overlay.ramAddress,original)

    def test_gigantamax_factor_and_max_powder(self):
        box, ctx, bsys = 0x02322000,self.ctx,0x02310000
        self.cpu.mem_write(box,bytes(236))
        self.cpu.mem_write(box+4,struct.pack('<H',3)) # Existing unlocked Pokémon, no factor bit.
        self.cpu.mem_write(box+8,struct.pack('<H',25))
        self.assertTrue(self.call("CanUseItemOnPokemon",box,659,0,4))
        self.assertEqual(self.cpu.mem_read(box+4,1)[0],3)
        self.assertTrue(self.call("UseItemOnPokemon",box,659,0,0))
        self.assertEqual(self.cpu.mem_read(box+4,1)[0],35)
        self.assertEqual(self.call("sub_0207550C",659),30)
        self.assertEqual(self.call("GetItemIndexMapping",659,0),454)
        self.assertEqual(self.call("Cfru_GmaxForm",52,1,0),0) # Alolan Meowth
        self.assertTrue(self.call("Cfru_GmaxForm",25,15,0))
        self.cpu.mem_write(box+8,struct.pack('<H',150))
        self.assertTrue(self.call("UseItemOnPokemon",box,659,0,0)) # May remove an old/ineligible factor.
        self.assertFalse(self.call("CanUseItemOnPokemon",box,659,0,4))
        self.cpu.mem_write(box+8,struct.pack('<H',25))
        self.set32(box+8+32+16,1<<30) # An Egg cannot receive it.
        self.assertFalse(self.call("UseItemOnPokemon",box,659,0,0))
        self.set32(box+8+32+16,0)
        flags=[]
        def party_mon(): self.cpu.reg_write(UC_ARM_REG_R0,box)
        for factor in (False,True):
            self.cpu.mem_write(ctx,bytes(self.u32(self.symbol['gCfruBattleContextSize'])))
            self.set32(bsys+0x44,2)
            self.set32(bsys+0x68,0x02320000)
            self.set32(bsys+0x6C,0x02320600)
            self.set32(ctx+0x21A8,13)
            self.cpu.mem_write(ctx+0x2D40,struct.pack('<H',25))
            self.set32(ctx+0x2D8C,40)
            self.set32(ctx+0x2D90,40)
            self.cpu.mem_write(box+4,struct.pack('<H',3+32*factor))
            with self.intercept({'ov11_02230014':party_mon, 'Bag_HasItem':lambda:self.cpu.reg_write(UC_ARM_REG_R0,1),
                                 'ov11_022431DC':lambda:None}):
                self.call("Cfru_GimmickInput",ctx,0,3,0x104)
                self.assertTrue(self.call("Cfru_PrepareGimmick",bsys,ctx))
                flags.append(self.cpu.mem_read(ctx+0x2D66,1)[0]&31)
        self.assertEqual(flags,[26,28])

    def test_circus_selection_and_battle_rules(self):
        # Exercise the actual compiled RNG and check eligibility and exclusivity at each streak.
        union = 0
        for streak, count, allowed in ((0,1,19),(10,1,24),(20,2,24),(30,2,32),(40,3,32),(50,4,32),(71,5,32)):
            for _ in range(80):
                flags = self.call("ChooseCircusEffects",streak)
                self.assertEqual(flags.bit_count(),count)
                self.assertLess(flags,1<<allowed)
                if streak < 30:
                    self.assertFalse(flags & (1<<19))
                for exclusions in (15,0x1F0,3<<29):
                    self.assertLessEqual((flags & exclusions).bit_count(),1)
                union |= flags
        self.assertEqual(union,0xFFFFFFFF)

        ctx, mon = self.ctx,self.ctx+0x2D40
        rules = (1<<13)|(1<<14)|(1<<15)|(1<<16)
        with self.intercept({"Cfru_CircusFlags":lambda:self.cpu.reg_write(UC_ARM_REG_R0,rules),
                             "ov11_0224C12C":lambda:self.cpu.reg_write(UC_ARM_REG_R0,0)}):
            self.set32(mon+0x4C,111)
            self.set32(mon+0x50,120)
            self.cpu.mem_write(mon+0x24,bytes((23,13)))
            self.cpu.mem_write(mon+4,struct.pack("<H",90))
            self.cpu.mem_write(mon+10,struct.pack("<H",100))
            self.cpu.mem_write(mon+0x18,bytes([6]*8))
            self.call("Cfru_ApplyFacilityRules",0x02310000,ctx,0)
            self.assertEqual(self.cpu.mem_read(mon+0x1A,1)[0],7)
            self.assertTrue(self.call("Cfru_CircusMagnetism",ctx,0))
            self.assertFalse(self.call("Cfru_IsGrounded",ctx,0))
            self.set32(ctx+0x180,1<<12)
            self.assertTrue(self.call("Cfru_IsGrounded",ctx,0))
            self.assertTrue(self.call("Cfru_CannotSwitch",ctx,0))
            self.assertEqual(self.call("Cfru_BadThoughts",ctx,0),10)
            self.assertEqual(self.call("Cfru_ResidualMoveScript",ctx,0),335)
            self.cpu.mem_write(mon+0x24,bytes((7,7)))
            self.assertFalse(self.call("Cfru_CannotSwitch",ctx,0))
            self.assertFalse(self.call("Cfru_BadThoughts",ctx,0))
            self.cpu.mem_write(mon+0x24,bytes((0,0)))
            self.cpu.mem_write(mon+0x27,bytes([98])) # Magic Guard
            self.assertFalse(self.call("Cfru_BadThoughts",ctx,0))
            self.set32(0x023F0000,0)
            rules = 1<<30
            self.assertEqual(self.call("ov11_0224BF3C",ctx,0,1,4),1)
            rules = 1<<29
            self.assertEqual(self.call("ov11_0224BF3C",ctx,0,1,0),2)
            self.cpu.mem_write(mon+0xC0+0x27,bytes([4])) # Battle Armor
            self.assertEqual(self.call("ov11_0224BF3C",ctx,0,1,4),1)

    def test_hisui_evolution_progress_and_sharpness(self):
        ctx, mon, box = self.ctx,self.ctx+0x2D40,0x02322000
        self.cpu.mem_write(box,bytes(236))
        self.cpu.mem_write(box+4,struct.pack("<H",3|32))
        self.cpu.mem_write(box+8,struct.pack("<H",558))
        self.cpu.mem_write(mon,struct.pack("<H",558))
        self.cpu.mem_write(mon+0x26,b"\x02")
        self.set32(mon+0x4C,300)
        def progress():
            flags = int.from_bytes(self.cpu.mem_read(box+4,2),"little")
            self.assertEqual(flags & 63,35)
            return flags>>6
        with self.intercept({"ov11_02230014":lambda:self.cpu.reg_write(UC_ARM_REG_R0,box)}):
            self.call("Cfru_HisuiRecoil",ctx,0,170)
            self.assertEqual(progress(),170)
            self.call("Cfru_HisuiRecoil",ctx,0,124)
            self.assertEqual(progress(),294)
            self.assertEqual(self.call("Cfru_HisuiProgressEvolution",558,2,progress()),910)
            self.assertEqual(self.call("Cfru_HisuiProgressEvolution",558,1,progress()),0)
            self.set32(mon+0x4C,50)
            self.call("Cfru_HisuiRecoil",ctx,0,50)
            self.assertEqual(progress(),0)
            for species,form,move,expected in ((234,0,1044,907),(211,1,1054,912)):
                self.cpu.mem_write(box+4,struct.pack("<H",3|32))
                self.cpu.mem_write(box+8,struct.pack("<H",species))
                self.cpu.mem_write(mon,struct.pack("<H",species))
                self.cpu.mem_write(mon+0x26,bytes([form]))
                self.set32(ctx+0x3044,move)
                self.set32(ctx+0x216C,1) # A missed attack does not count.
                self.call("Cfru_FormMoveResult",ctx)
                self.assertEqual(progress(),0)
                self.set32(ctx+0x216C,0)
                for _ in range(21):
                    self.call("Cfru_FormMoveResult",ctx)
                self.assertEqual(progress(),20)
                self.assertEqual(self.call("Cfru_HisuiProgressEvolution",species,form,19),0)
                self.assertEqual(self.call("Cfru_HisuiProgressEvolution",species,form,20),expected)
        self.assertEqual(self.call("Cfru_HisuiStoneEvolution",123,670),908)
        for night in (0,1):
            with self.intercept({"IsNighttime":lambda:self.cpu.reg_write(UC_ARM_REG_R0,night)}):
                self.assertEqual(self.call("Cfru_HisuiStoneEvolution",217,669),909 if night else 0)
        self.assertEqual(self.call("Cfru_HisuiStoneEvolution",156,667),157)
        self.assertEqual(self.call("Cfru_HisuiStoneEvolution",156,669),0)
        for species,form,expected in ((908,0,298),(511,1,298),(511,0,181)):
            self.assertEqual(self.call("Cfru_AbilityMessage",species,181,form),expected)
        self.cpu.mem_write(mon,struct.pack("<H",908))
        self.cpu.mem_write(mon+0x26,bytes([0,181]))
        self.set32(0x023F0000,0)
        self.set32(0x023F0004,0x02310000)
        self.assertEqual(self.call("Cfru_AbilityMovePower",ctx,1046,100,5),150)
        self.assertEqual(self.call("Cfru_AbilityMovePower",ctx,33,100,0),100)

    def test_hisui_evolutions_on_bag_and_level_up(self):
        from unicorn.arm_const import UC_ARM_REG_R1
        mon, scratch, item_ptr = 0x02322000,0x02322400,0x02322800
        evos = self.archive("poketool/personal/evo.narc")
        bag = self.archive("itemtool/itemdata/item_data.narc")
        ids = {value: bytes(bag[self.call("GetItemIndexMapping",value,0)]) for value in (0,82,85,326,667,669,670)}
        def ret(value):
            self.cpu.reg_write(UC_ARM_REG_R0,value)
        def load_item():
            self.cpu.mem_write(item_ptr,ids[self.cpu.reg_read(UC_ARM_REG_R0)])
            ret(item_ptr)
        night, rain = False,False
        def prepare(species,form=0,level=50,progress=0,held=0):
            self.cpu.mem_write(mon,bytes(236))
            self.cpu.mem_write(mon+4,struct.pack("<HHHH",(progress<<6)|3,0,species,held))
            self.cpu.mem_write(mon+0x8C,bytes([level]))
            self.set32(scratch,form)
            self.call("SetMonData",mon,112,scratch)
        def evolve(context,item=0):
            self.set32(0x023F0000,0)
            return self.call("GetMonEvolution",0,mon,context,item)
        with self.intercept({
            "LoadItemDataOrGfx":load_item,
            "LoadMonEvolutionTable":lambda:self.cpu.mem_write(self.cpu.reg_read(UC_ARM_REG_R1),bytes(evos[self.cpu.reg_read(UC_ARM_REG_R0)])),
            "Heap_Alloc":lambda:ret(scratch+16),
            "Heap_Free":lambda:None,
            "IsNighttime":lambda:ret(int(night)),
            "sub_020225F8":lambda:ret(scratch+64),
            "Save_LocalFieldData_Get":lambda:ret(scratch+64),
            "LocalFieldData_GetWeatherType":lambda:ret(2 if rain else 0),
        }):
            for species,item,result in ((123,670,908),(156,667,157)):
                prepare(species)
                self.assertTrue(self.call("CanUseItemOnPokemon",mon,item,0,0))
                self.assertEqual(evolve(3,item),result)
                self.set32(scratch,result)
                self.call("SetMonData",mon,5,scratch)
                self.assertEqual(self.call("GetMonData",mon,112,0),int(item==667))
            prepare(217)
            self.assertFalse(self.call("CanUseItemOnPokemon",mon,669,0,0))
            night=True
            self.assertTrue(self.call("CanUseItemOnPokemon",mon,669,0,0))
            self.assertEqual(evolve(3,669),909)
            for species,form,progress,result in ((234,0,20,907),(211,1,20,912),(558,2,294,910)):
                prepare(species,form,progress=progress)
                self.assertEqual(evolve(0),result)
            self.set32(scratch,0)
            self.call("SetMonData",mon,162,scratch)
            self.assertEqual(evolve(0),0)
            for species,item,result in ((58,82,59),(100,85,101)):
                prepare(species,1)
                self.assertEqual(evolve(3,item),result)
                self.assertEqual(self.call("Cfru_RegionalEvolutionForm",species,1,result),1)
            prepare(215,1,held=326)
            self.assertEqual(evolve(0),0)
            night=False
            self.assertEqual(evolve(0),911)
            prepare(578,1,level=29)
            self.assertEqual(evolve(0),0)
            prepare(578,1,level=30)
            self.assertEqual(evolve(0),579)
            prepare(713,1,level=50)
            self.assertEqual(evolve(0),0)
            rain=True
            self.assertEqual(evolve(0),714)
            prepare(713,1,level=49)
            self.assertEqual(evolve(0),0)

    def test_all_mine_tiers_rounds_and_admission(self):
        ctx=self.ctx
        groups=((0,1,5),(2,3,4),(6,7),(8,9))
        for group,tiers in enumerate(groups):
            for streak in (0,10,11,19,20,39,40,44,45,49,70):
                seen, formats, sizes = set(),set(),set()
                for _ in range(90):
                    self.call("Cfru_RollMineRound",group,streak,ctx)
                    rule,level,size,doubles,rental,inverse,dynamax=self.cpu.mem_read(ctx,7)
                    seen.add(rule)
                    formats.add((doubles,rental))
                    sizes.add(size)
                    self.assertLessEqual(size,6)
                    self.assertGreaterEqual(size,2 if doubles else 1)
                    if streak<10:
                        self.assertEqual(size,4 if doubles else 3)
                    if 11<=streak<=39:
                        self.assertGreaterEqual(size,3 if doubles else 2)
                    if group==2:
                        self.assertEqual(level,5)
                    elif streak<10 or streak==19:
                        self.assertEqual(level,50)
                    elif streak<19:
                        self.assertIn(level,(50,100))
                    elif streak==49:
                        self.assertEqual(level,100)
                    else:
                        self.assertTrue(1<=level<=100)
                    if streak<20: self.assertFalse(dynamax or inverse)
                self.assertEqual(seen,set(tiers))
                self.assertEqual(formats,{(0,0),(1,0)} | ({(0,1)} if streak>=45 else set()))
                if streak>=40: self.assertEqual(sizes,set(range(1,7)))
        def write(species=1,form=0,ability=0,item=0,moves=(33,0,0,0)):
            self.cpu.mem_write(ctx,struct.pack("<6H2B",species,item,*moves,form,ability))
        def admitted(group):
            return bool(self.call("Cfru_MineGroupAllows",ctx,group))
        def allowed(rule,doubles=0):
            return bool(self.call("Cfru_MineAllows",ctx,rule,doubles))
        write()
        self.assertEqual([admitted(i) for i in range(4)],[True,True,True,True])
        write(149) # Dragonite is OU-legal, banned in Camomons.
        self.assertTrue(allowed(0))
        self.assertFalse(allowed(1))
        self.assertFalse(admitted(0))
        write(242) # Blissey is barred from Benjamin Butterfree.
        self.assertTrue(allowed(0))
        self.assertFalse(allowed(5))
        write(63) # Abra is barred from Scalemons.
        self.assertFalse(allowed(2))
        write(635) # Rufflet is barred from 350 Cup.
        self.assertFalse(allowed(3))
        write(235)
        self.assertFalse(allowed(4))
        write(896)
        self.assertFalse(allowed(8))
        self.assertFalse(allowed(9))
        write(3)
        self.assertFalse(allowed(6))
        write(moves=(82,0,0,0)) # Dragon Rage in Little Cup
        self.assertFalse(allowed(7))
        write(moves=(226,0,0,0))
        self.assertFalse(allowed(0))
        self.assertTrue(allowed(0,1))
        write(item=154,moves=(278,105,0,0)) # Leppa Berry, Recycle and Recover
        self.assertFalse(allowed(0,1))
        write(ability=141) # Moody
        self.assertFalse(allowed(8))
        for rule,expected in enumerate(({0,3},{0,3},{0,1,2},{0,2,3},{0,1,2,3},{0},{2},{2},{0,3},{0,3})):
            self.assertEqual({self.call("Cfru_MineRosterPool",rule,roll) for roll in range(100)},expected)

    def test_mine_opponent_teams_fit_every_draw(self):
        from unicorn.arm_const import UC_ARM_REG_R1, UC_ARM_REG_R2
        ctx=self.ctx
        roster=list(struct.iter_unpack("<6H16B",self.archive("poketool/trainer/trdata.narc")[850]))
        personal=self.archive("poketool/personal/personal.narc")
        def base_stat():
            species,form,stat=(self.cpu.reg_read(r) for r in (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2))
            # All species appearing in the low-BST pool use a base or regional personal record.
            self.cpu.reg_write(UC_ARM_REG_R0,personal[personal_ids[(species,form)]][stat])
        personal_ids={}
        base_abilities={}
        for record in roster:
            species=record[0]
            form=(record[-2]>>2)&31
            if (species,form) not in personal_ids:
                index=self.call("ResolveMonForm",species,form)
                personal_ids[species,form]=index
                hidden=self.call("Cfru_HiddenAbility",species,form)
                p=personal[index]
                base_abilities[species,form]=(hidden or p[22],p[22],p[23] or p[22])
        counts={}
        with self.intercept({"GetMonBaseStat_HandleFormConversion":base_stat}):
            for rule in range(10):
                pools={self.call("Cfru_MineRosterPool",rule,i) for i in range(100)}
                for doubles in (0,1):
                    for pool in pools:
                        accepted=set()
                        for record in roster:
                            species,item=record[:2]
                            flags=record[-2]
                            if record[-1]!=pool or not flags&(1<<doubles) or species in accepted: continue
                            form=(flags>>2)&31
                            slot=record[-3]
                            self.cpu.mem_write(ctx,struct.pack("<6H2B",*record[:6],form,base_abilities[species,form][slot]))
                            if self.call("Cfru_MineAllows",ctx,rule,doubles) and self.call("Cfru_MineRosterAllows",ctx,rule,pool):
                                accepted.add(species)
                            if len(accepted)==6: break
                        self.assertEqual(len(accepted),6,(rule,pool,doubles))
                        counts[rule,doubles,pool]=len(accepted)
        self.assertEqual(len(counts),42)
        self.assertEqual(self.call("Cfru_MineCamo",1),1)
        self.assertEqual(self.call("Cfru_MineCamo",7),1)
        self.assertEqual(self.call("Cfru_MineCamo",9),1)
        for rule,base,hp,total,expected in ((2,60,40,300,129),(2,210,40,300,255),(3,60,40,300,120),(3,60,40,450,60),(4,60,40,300,100)):
            self.set32(0x023F0000,hp)
            self.set32(0x023F0004,total)
            self.assertEqual(self.call("Cfru_MineBaseStat",rule,1,1,base),expected)
