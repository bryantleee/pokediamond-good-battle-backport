"""Run Diamond's storage, save and field code from the enhanced ROM."""
import struct
import unittest
from pathlib import Path

import test_rom as support
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3


class FieldTests(unittest.TestCase):
    setUpClass = classmethod(support.DiamondROM.setUpClass.__func__)
    call = support.DiamondROM.call
    intercept = support.DiamondROM.intercept
    archive = support.DiamondROM.archive
    set32 = support.DiamondROM.set32
    u32 = support.DiamondROM.u32
    save = 0x02300000

    def setUp(self):
        self.cpu.mem_write(self.save, bytes(0x204A8))
        self.call("SaveData_InitSubstructs", self.save + 0x20224)
        self.call("sub_02023160", self.save + 0x20464, self.save + 0x20224)
        import binascii
        self.cpu.mem_write(self.save + 0x14, struct.pack("<256H", *(
            binascii.crc_hqx(bytes([n]), 0) for n in range(256))))
        self.set32(self.symbol["sSaveDataPtr"], self.save)
        self.region = self.save + 0x214
        self.pc = self.call("SaveArray_Get", self.save, 35)

    def set_mon_value(self, box, attr, value):
        ptr = self.save + 0x50000
        self.set32(ptr, value)
        self.call("SetMonData", box, attr, ptr)

    def mon(self, address, species, ability=0):
        self.cpu.mem_write(address, bytes(236))
        self.cpu.mem_write(address + 4, struct.pack("<H", 3))
        for attr, value in [(5, species), (7, 0x12345678), (10, ability)]:
            self.set_mon_value(address, attr, value)

    def test_trainer_species_and_script_battle_music(self):
        setup, party, mon = (self.save + offset for offset in (0x30000, 0x31000, 0x32000))
        self.cpu.mem_write(setup, bytes(0x190))
        self.assertEqual(self.u32(self.symbol["gScriptCmdTable"] + 0x2E0 * 4) & ~1,
                         self.symbol["ScrCmd_CfruBattleMusic"])
        self.call("Party_InitWithMaxSize", party, 6)
        self.set32(setup + 8, party)
        self.assertEqual(self.call("Cfru_BattleMusic", 1116, setup), 1116)
        self.mon(mon, 906)  # Calyrex
        self.call("Party_AddMon", party, mon)
        self.assertEqual(self.call("Cfru_BattleMusic", 1116, setup), 1121)
        self.assertEqual(self.call("Cfru_BattleMusic", 1118, setup), 1118)

        self.set32(setup, 3)  # trainer double battle
        self.set32(setup + 0x24, 23)
        self.cpu.mem_write(setup + 0xC5, bytes([72]))  # second opponent is Mars
        self.assertEqual(self.call("Cfru_BattleMusic", 1119, setup), 1134)
        self.set32(setup + 0x1C, 45)
        self.cpu.mem_write(setup + 0x5D, bytes([86]))  # Cyrus has priority
        self.assertEqual(self.call("Cfru_BattleMusic", 1119, setup), 1120)
        script, args = self.save + 0x33000, self.save + 0x33200
        self.cpu.mem_write(script, bytes(0x84))
        self.set32(script + 8, args)
        self.set32(script + 0x80, args + 0x100)
        self.set32(args + 0x10C, self.save)
        self.cpu.mem_write(args, struct.pack("<H", 1124))
        with self.intercept({"Save_VarsFlags_Get": lambda: None}):
            self.assertFalse(self.call("ScrCmd_CfruBattleMusic", script))
        self.set32(setup, 5)  # link battles retain their existing sequence
        self.assertEqual(self.call("Cfru_BattleMusic", 1119, setup), 1119)
        self.set32(setup, 1)
        self.assertEqual(self.call("Cfru_BattleMusic", 1119, setup), 1124)
        self.assertEqual(self.call("Cfru_BattleMusic", 1119, setup), 1120)

    def test_scripted_wild_pair_and_trainer_facing(self):
        script, args, field = (self.save + n for n in (0x31000,0x32000,0x33000))
        setup, party, mon = (self.save + n for n in (0x34000,0x35000,0x36000))
        self.cpu.mem_write(setup, bytes(0x190))
        self.set32(script + 0x80, field)
        self.set32(field + 12, self.save)
        self.set32(setup + 8, party)
        self.call("Party_InitWithMaxSize", party, 6)
        self.mon(mon, 25, 9)
        self.set_mon_value(mon, 6, 216)
        self.set_mon_value(mon, 54, 85)
        self.call("Party_AddMon", party, mon)
        self.call("Party_AddMon", party, mon)
        self.assertEqual(self.u32(self.symbol["gScriptCmdTable"] + 0x2E1 * 4) & ~1,
                         self.symbol["ScrCmd_CfruWildPreset"])
        for data in ((0, 0xffff, 2, 0xffff, 769, 0, 0xffff), (1, 635, 1, 141, 0xffff, 0xffff, 0xffff)):
            self.set32(script + 8, args)
            self.cpu.mem_write(args, struct.pack("<7H", *data))
            self.assertFalse(self.call("ScrCmd_CfruWildPreset", script))
        self.set32(setup, 1)
        self.call("ApplyWildPresets", setup)
        self.set32(setup, 2)
        self.call("ApplyWildPresets", setup)
        first = self.call("Party_GetMonByIndex", party, 0)
        second = self.call("Party_GetMonByIndex", party, 1)
        self.assertTrue(self.cpu.mem_read(first+4,1)[0] & 0x20)  # Gigantamax factor
        self.assertTrue(self.cpu.mem_read(second+4,1)[0] & 0x08)  # hidden Lightning Rod
        for owner, attr, expected in ((first,54,85),(first,55,769),(first,59,15),(first,6,216),
                                      (second,54,141),(second,6,635)):
            self.assertEqual(self.call("GetMonData", owner, attr, 0), expected)
        self.set_mon_value(first,55,57)
        self.call("ApplyWildPresets", setup)
        self.assertEqual(self.call("GetMonData", first, 55, 0),57)

        player, obj, trainer = (self.save + n for n in (0x37000,0x38000,0x39000))
        self.cpu.mem_write(obj, bytes(0x180))
        self.call("PlayerAvatar_SetMapObject", player, obj)
        self.call("MapObject_SetCurrentX", obj, 10)
        self.call("MapObject_SetCurrentZ", obj, 10)
        for x,z,expected in ((10,5,0),(10,14,1),(4,10,2),(11,10,3),(11,11,3)):
            self.call("MapObject_SetCurrentX", trainer, x)
            self.call("MapObject_SetCurrentZ", trainer, z)
            self.call("FaceTrainer", player, trainer)
            self.assertEqual(self.call("PlayerAvatar_GetFacingDirection",player),expected)

    def test_regional_den_encounters_and_reward_cursor(self):
        data = self.archive("poketool/trainer/trdata.narc")[851]
        rows = list(struct.iter_unpack("<HBB12H", data))
        self.assertEqual(len(rows), 999)
        self.assertTrue(all(species and ability in (0, 3, 4) for species, _, ability, *drops in rows))
        reads = []
        def read_den():
            address = self.cpu.reg_read(UC_ARM_REG_R0)
            offset = self.cpu.reg_read(UC_ARM_REG_R3)
            self.assertEqual(self.cpu.reg_read(UC_ARM_REG_R2), 851)
            self.cpu.mem_write(address, bytes(data[offset:offset + 28]))
            reads.append(offset // 28)
        mon, item_out, qty_out = (self.save + offset for offset in (0x34000,0x35000,0x35004))
        def rng_zero():
            self.cpu.reg_write(UC_ARM_REG_R0, 0)
        with self.intercept({"ReadFromNarcMemberByIdPair": read_den, "LCRandom": rng_zero}):
            for stars, first in enumerate((0,45,163,381,685,990),1):
                self.assertEqual(self.call("Cfru_SelectRaidDen", stars, 0, 0), rows[first][0])
                self.assertEqual(reads[-1], first)
                self.assertEqual(self.call("Cfru_RaidWantsGmax"), int(stars == 6))
            self.assertEqual(self.call("Cfru_SelectRaidDen", 3, 0, 1), rows[164][0])
            self.assertEqual(reads[-1], 164)
            self.mon(mon, rows[164][0])
            with self.intercept({"CalcMonStats": lambda: None, "Cfru_GiveRaidEggMove": lambda: None,
                                 "Cfru_SetHiddenAbility": lambda: None}):
                self.call("Cfru_ConfigureRaidPokemon", mon)
            self.assertEqual(sum(self.call("GetMonData", mon, 70+i, 0) == 31 for i in range(6)), 2)
            self.call("Cfru_SnapshotRaid", mon, 3)
            delivered = []
            def accept():
                delivered.append((self.cpu.reg_read(UC_ARM_REG_R1), self.cpu.reg_read(UC_ARM_REG_R2)))
                self.cpu.reg_write(UC_ARM_REG_R0, 1)
            with self.intercept({"Bag_AddItem": accept, "GetItemAttr": rng_zero}):
                for _ in range(14):
                    self.set32(item_out, 0)
                    self.set32(qty_out, 0)
                    self.call("NextDenReward", self.save, item_out, qty_out)
                    if self.u32(item_out):
                        self.assertEqual((self.u32(item_out), self.u32(qty_out)), delivered[-1])
            self.assertEqual([item for item, qty in delivered], [item for item in rows[164][3:] if item])
            self.assertTrue(all(qty >= 1 for item, qty in delivered))
            self.assertEqual(self.call("Cfru_SelectRaidDen", 0, 0, 0), 0)

    def test_ability_medicines_and_stat_wings(self):
        mon, scratch = self.save + 0x30000, self.save + 0x31000
        self.mon(mon, 36, 56)  # Cute Charm Clefable
        data = self.archive("poketool/personal/personal.narc")

        def read_personal():
            address = self.cpu.reg_read(UC_ARM_REG_R0)
            species = self.cpu.reg_read(UC_ARM_REG_R2)
            self.cpu.mem_write(address, bytes(data[species]))

        with self.intercept({"Heap_Alloc": lambda: self.cpu.reg_write(UC_ARM_REG_R0, scratch),
                             "ReadWholeNarcMemberByIdPair": read_personal, "Heap_Free": lambda: None}):
            self.assertTrue(self.call("CanUseItemOnPokemon", mon, 627, 0, 0))
            self.assertEqual(self.call("GetMonData", mon, 10, 0), 56)
            self.assertTrue(self.call("UseItemOnPokemon", mon, 627, 0, 0))
            self.assertEqual(self.call("GetMonData", mon, 10, 0), 98)  # Magic Guard
            self.call("sub_0206A1CC", mon)
            self.assertEqual(self.call("GetMonData", mon, 10, 0), 98)
            self.assertEqual(self.u32(mon), 0)
            self.assertTrue(self.call("UseItemOnPokemon", mon, 628, 0, 0))
            self.assertEqual(self.call("GetMonData", mon, 10, 0), 109)  # Unaware
            for item in (627, 628):
                self.assertFalse(self.call("CanUseItemOnPokemon", mon, item, 0, 0))
            self.mon(mon, 36, 56)
            self.set_mon_value(mon, 76, 1)
            self.assertFalse(self.call("UseItemOnPokemon", mon, 628, 0, 0))
            self.assertFalse(self.call("UseItemOnPokemon", mon, 627, 0, 0))

        items = self.archive("itemtool/itemdata/item_data.narc")
        for item, stat in enumerate((0, 1, 2, 4, 5, 3), start=620):
            member = self.call("GetItemIndexMapping", item, 0)
            self.cpu.mem_write(scratch, bytes(items[member]))
            for index in range(6):
                self.assertEqual(self.call("GetItemAttr_PreloadedItemData", scratch, 48 + index),
                                 int(stat == index))
        self.assertEqual(self.call("sub_0207550C", 627), 29)
        self.assertEqual(self.call("sub_0207550C", 628), 29)

    def test_fusions_preserve_original_partners(self):
        party = self.save + 0x30000
        origin = self.save + 0x31000
        host = self.save + 0x32000
        cases = [(808,799), (808,800), (654,651), (654,652), (906,904), (906,905)]
        for choice, (primary, secondary) in enumerate(cases):
            self.call("PCStorage_ReadExtension", self.save, self.region, 0, 1)
            self.call("Party_InitWithMaxSize", party, 6)
            self.mon(origin, secondary, 42)
            self.set_mon_value(origin, 6, 289)
            self.set_mon_value(origin, 54, 768)
            self.mon(host, primary, 46)
            original = bytes(self.cpu.mem_read(origin, 236))
            self.call("Party_AddMon",party,origin)
            self.call("Party_AddMon",party,host)
            with self.intercept({"CalcMonStats": lambda: None}):
                self.assertEqual(self.call("Cfru_FuseParty", party, choice), 1)
                survivor = self.call("Party_GetMonByIndex", party, 0)
                self.assertEqual(self.call("GetMonData", survivor, 112, 0), 1+choice%2)
                form = self.call("Cfru_FusedForm", primary, 1+choice%2)
                self.assertEqual(self.call("GetMonData",survivor,10,0), self.cpu.mem_read(form+12,1)[0])
                self.set_mon_value(survivor, 7, 9)
                self.assertEqual(self.call("Cfru_FuseParty",party,choice),5)
                self.set_mon_value(survivor,7,0x12345678)
                self.set32(party,1)
                self.assertEqual(self.call("Cfru_FuseParty",party,choice),4)
                self.set32(party,6)
                self.assertEqual(self.call("Cfru_FuseParty",party,choice),2)
            self.assertEqual(self.call("GetMonData",survivor,112,0),0)
            self.assertEqual(self.call("GetMonData",survivor,10,0),46)
            partner = self.call("Party_GetMonByIndex",party,1)
            self.assertEqual(bytes(self.cpu.mem_read(partner,236)), original)

    def test_donor_items_and_inherited_ivs(self):
        dc = self.save + 0x33000
        egg = self.save + 0x34000
        parents = [self.call("Save_Daycare_GetMonX",dc,i) for i in range(2)]
        for i, box in enumerate(parents):
            self.mon(box,1)
            for stat in range(6):
                self.set_mon_value(box, 70+stat, 15+stat+i)
        self.mon(egg,1)
        for items, count, forced in [((0,0),3,None), ((280,0),5,None), ((280,289),5,1), ((294,0),3,0)]:
            for parent, item in zip(parents,items):
                self.set_mon_value(parent,6,item)
            for stat in range(6):
                self.set_mon_value(egg,70+stat,0)
            self.call("Cfru_InheritIVs",egg,dc)
            ivs=[self.call("GetMonData",egg,70+i,0) for i in range(6)]
            self.assertEqual(sum(iv>0 for iv in ivs),count)
            if forced is not None:
                self.assertEqual(ivs[forced],15+forced+int(items[1]==289))
        for a,b,which in [(0,0,-1),(229,0,0),(0,229,1)]:
            self.set_mon_value(parents[0],6,a)
            self.set_mon_value(parents[1],6,b)
            self.assertEqual(self.call("Cfru_EverstoneParent",dc),which & 0xffffffff)

    def test_coins_large_balance_and_minigame_settlement(self):
        ptr=self.call("Save_PlayerData_GetCoinsAddr",self.save)
        self.cpu.mem_write(ptr+2,b"IGT!")
        self.call("Coins_SetValue",ptr,65530)
        self.call("Coins_Add",ptr,30)
        self.assertEqual(self.call("Coins_GetValue",ptr),65560)
        self.assertEqual(self.call("Cfru_GameCornerStart",ptr),10000)
        self.call("Cfru_GameCornerSettle",ptr,9000)
        self.assertEqual(self.call("Coins_GetValue",ptr),64560)
        self.call("Coins_SetValue",ptr,999999996)
        self.assertFalse(self.call("Coins_CanAdd",ptr,4))
        self.call("Coins_Add",ptr,10)
        self.assertEqual(self.call("Coins_GetValue",ptr),999999999)
        self.assertEqual(bytes(self.cpu.mem_read(ptr+2,4)),b"IGT!")

    def test_party_held_item_transfer(self):
        party, mon = self.save + 0x30000, self.save + 0x31000
        self.call("Party_InitWithMaxSize", party, 6)
        for species, item in [(25, 92), (133, 0)]:
            self.mon(mon, species)
            self.set_mon_value(mon, 6, item)
            self.call("Party_AddMon", party, mon)
        a, b = (self.call("Party_GetMonByIndex", party, n) for n in range(2))
        self.assertEqual(self.call("Cfru_SwapPartyItems",party,0,1), 3)
        self.assertEqual(self.call("GetMonData", b, 6, 0), 92)
        self.assertEqual(self.call("Cfru_SwapPartyItems",party,0,1), 1)
        self.set_mon_value(a, 6, 137)
        self.assertEqual(self.call("Cfru_SwapPartyItems",party,1,0), 2)
        self.assertEqual(self.call("GetMonData", a, 6, 0), 137)
        self.set_mon_value(a, 6, 510)
        self.assertEqual(self.call("Cfru_SwapPartyItems",party,1,0), 4)
        self.assertEqual(self.call("GetMonData", b, 6, 0), 510)
        self.assertEqual(self.call("GetMonData", a, 6, 0), 92)
        self.assertEqual(self.call("Cfru_SwapPartyItems",party,0,0), 0)

    def test_regional_foods_oricorio_nectars_and_relics(self):
        mon, scratch = self.save + 0x31000, self.save + 0x34000
        records = self.archive("itemtool/itemdata/item_data.narc")
        self.mon(mon, 741 + 8)  # Oricorio
        with self.intercept({"CalcMonStats":lambda:None, "sub_0206A1C4":lambda:None}):
            for item, form in ((680,1),(681,2),(682,3),(679,0)):
                self.assertTrue(self.call("CanUseItemOnPokemon",mon,item,0,0))
                self.assertTrue(self.call("UseItemOnPokemon",mon,item,0,0))
                self.assertEqual(self.call("GetMonData",mon,112,0),form)
                self.assertFalse(self.call("CanUseItemOnPokemon",mon,item,0,0))
                self.assertFalse(self.call("UseItemOnPokemon",mon,item,0,0))
                record = self.call("GetItemIndexMapping",item,0)
                self.assertEqual(int.from_bytes(records[record][:2],"little"),300)
            self.set_mon_value(mon,76,1)
            self.assertFalse(self.call("CanUseItemOnPokemon",mon,680,0,0))
            self.mon(mon,25)
            self.assertFalse(self.call("CanUseItemOnPokemon",mon,680,0,0))
        for item, status in zip(range(687,692), (2,8,16,32,64)):
            record = self.call("GetItemIndexMapping",item,0)
            self.assertEqual(record,self.call("GetItemIndexMapping",54,0))
            self.cpu.mem_write(scratch,bytes(records[record]))
            self.set_mon_value(mon,159,status)
            with self.intercept({"LoadItemDataOrGfx":lambda:self.cpu.reg_write(UC_ARM_REG_R0,scratch),
                                 "Heap_Free":lambda:None}):
                self.assertTrue(self.call("CanUseItemOnPokemon",mon,item,0,0))
                self.assertTrue(self.call("UseItemOnPokemon",mon,item,0,0))
                self.assertEqual(self.call("GetMonData",mon,159,0),0)
                self.assertFalse(self.call("CanUseItemOnPokemon",mon,item,0,0))
        for item, sale in enumerate((50000,100000,200000,300000),693):
            self.assertEqual(self.call("GetItemAttr",item,0,0)//2,sale)
        self.assertEqual(int.from_bytes(records[self.call("GetItemIndexMapping",692,0)][:2],"little")//2,1000)

    def test_oreburgh_museum_fossil_selection_and_revival(self):
        script = self.archive("fielddata/script/scr_seq_release.narc")[63]
        stock = Path("files/fielddata/script/scr_seq_release/narc_0063.bin").read_bytes()
        self.assertEqual(script[:0xa9],stock[:0xa9])
        self.assertEqual(script[0xaf:len(stock)],stock[0xaf:])
        self.assertEqual(script[0x2af:0x2b5],struct.pack("<3H",0x1f4,0x40b4,0x8002))
        fossils = (103,101,102,99,100,104,105,683,684,685,686)
        species = (142,138,140,345,347,410,408,564+8,566+8,696+8,698+8)
        script_context, output = self.save+0x30000, self.save+0x34000
        for item, expected in zip(fossils,species):
            self.set32(script_context+8,script_context+0x100)
            self.cpu.mem_write(script_context+0x100,struct.pack("<2H",0x4000,item))
            with self.intercept({"GetVarPointer":lambda:self.cpu.reg_write(UC_ARM_REG_R0,output if self.cpu.reg_read(UC_ARM_REG_R1)==0x4000 else 0)}):
                self.call("ScrCmd_GetFossilPokemon",script_context)
            self.assertEqual(int.from_bytes(self.cpu.mem_read(output, 2), "little"), expected)

        # Execute the compiled field instructions up to their reentry into the
        # stock scientist's handover or cancel dialogue.
        def select(bag, choice):
            pc, variables, options = 0xa9, {}, []
            for _ in range(180):
                if pc == 0x2af: return options, variables[0x8002]
                if pc == 0x3db: return options, None
                code, = struct.unpack_from("<H",script,pc)
                pc += 2
                if code == 0x16:
                    delta, = struct.unpack_from("<i",script,pc)
                    pc += 4 + delta
                elif code == 0x2c: pc += 1
                elif code == 0x45: pc += 6
                elif code == 0x46:
                    text_id, _, value = struct.unpack_from("<3H",script,pc)
                    self.assertEqual(text_id,24+value)
                    options.append(value)
                    pc += 6
                elif code == 0x7e:
                    item, count, var = struct.unpack_from("<3H",script,pc)
                    variables[var] = int(bag.count(item) >= count)
                    pc += 6
                elif code == 0x11:
                    var, value, jump, cond, delta = struct.unpack_from("<3HBi",script,pc)
                    self.assertEqual((jump,cond),(0x1c,1))
                    pc += 11
                    if variables[var] == value: pc += delta
                elif code == 0x47: variables[0x8002] = choice
                elif code == 0x28:
                    var, value = struct.unpack_from("<2H",script,pc)
                    variables[var] = value
                    pc += 4
                else: self.fail(f"Unexpected field opcode {code:#x}")
            self.fail("Fossil menu never returned to the scientist")
        for choice, item in enumerate(fossils):
            self.assertEqual(select(fossils,choice),(list(range(12)),item))
        for choice in (11,0xfffe):
            self.assertEqual(select((103,683,686),choice),([0,7,10,11],None))

    def test_ball_catch_modifiers(self):
        c, target, rate = self.ctx, self.ctx+0x2d40+0xc0, self.save+0x33000
        self.set32(c+0x64,0)
        self.set32(c+0x6c,1)
        def bonus(ball, base=10):
            self.set32(c+0x128, ball)
            return self.call("Cfru_BallCatchRate",c,0,base,rate)
        with self.intercept({"GetMonBaseStat":lambda: self.cpu.reg_write(UC_ARM_REG_R0,100)}):
            self.assertEqual(bonus(562),40)
        self.set32(target+0x20,3000)
        self.set32(rate,240)
        self.assertEqual(bonus(565),10)
        self.assertEqual(self.u32(rate),255)
        self.set32(target+0x20,90)
        self.set32(rate,4)
        bonus(565)
        self.assertEqual(self.u32(rate),1)
        self.set32(target+0x6c,2)
        self.assertEqual(bonus(570),40)
        self.set32(target+0x6c,0)
        self.assertEqual(bonus(570),10)
        self.cpu.mem_write(target,struct.pack("<H",793+8))
        self.assertEqual(bonus(571),50)
        self.cpu.mem_write(target,struct.pack("<H",25))
        self.assertEqual(bonus(571),1)
        self.set32(rate,3)
        self.assertEqual(bonus(697),40)
        self.assertEqual(self.u32(rate),255)
        self.assertEqual(self.call("Cfru_BallGraphic",697),2)
        # A full-health target with a base catch rate of three is still caught.
        battle, system = self.save+0x36000,self.save+0x45000
        self.set32(battle+0x6c,1)
        self.set32(battle+0x128,697)
        self.set32(battle+0x2d8c+0xc0,100)
        self.set32(battle+0x2d90+0xc0,100)
        def returns(value):
            return lambda: self.cpu.reg_write(UC_ARM_REG_R0,value)
        with self.intercept({"GetMonBaseStat":returns(3),"ov11_0222FF74":returns(0)}):
            self.assertEqual(self.call("CalcBallShakesOnMonCatch",system,battle),4)
        self.mon(target,25)
        self.set_mon_value(target,154,12)
        caught = []
        with self.intercept({"ov11_022301D4":returns(0),"ov11_022302B0":returns(0),
                             "ov11_02230294":returns(0),"ov11_0222FF74":returns(0),
                             "sub_0206A014":lambda:caught.append(self.cpu.reg_read(UC_ARM_REG_R2))}):
            self.call("ov11_0224AD38",system,battle,target)
            self.set32(battle+0x128,4)
            self.call("ov11_0224AD38",system,battle,target)
        self.assertEqual(caught,[12,4])

    def test_hall_of_fame_records_mega_form(self):
        party, mon, hall, date = (self.save+n for n in (0x30000,0x31000,0x34000,0x37000))
        self.call("Party_InitWithMaxSize",party,6)
        self.mon(mon,448)
        self.set_mon_value(mon,6,510)
        self.set_mon_value(mon,54,396)
        self.call("Party_AddMon",party,mon)
        self.call("Save_HOF_Init",hall)
        with self.intercept({"String_New":lambda: self.cpu.reg_write(UC_ARM_REG_R0,0)}):
            self.call("Save_HOF_RecordParty",hall,party,date)
        self.assertEqual(int.from_bytes(self.cpu.mem_read(hall,2),"little"),448)
        self.assertEqual(self.cpu.mem_read(hall+3,1)[0],29)
        self.assertEqual(int.from_bytes(self.cpu.mem_read(hall+0x32,2),"little"),396)
        self.assertEqual(self.call("GetMonData",self.call("Party_GetMonByIndex",party,0),112,0),0)

    def test_dex_base_stats_use_native_personal_data(self):
        dests = iter([self.save+0x30000,self.save+0x31000])
        personal = self.archive("poketool/personal/personal.narc")
        def read():
            self.cpu.mem_write(self.cpu.reg_read(UC_ARM_REG_R0),bytes(personal[self.cpu.reg_read(UC_ARM_REG_R2)]))
        with self.intercept({"Heap_Alloc":lambda: self.cpu.reg_write(UC_ARM_REG_R0,next(dests)),
                             "ReadWholeNarcMemberByIdPair":read,"Heap_Free":lambda: None}):
            string = self.call("Cfru_DexBaseStats",448,0)
        size = int.from_bytes(self.cpu.mem_read(string+2,2),"little")
        chars = struct.unpack(f"<{size}H",self.cpu.mem_read(string+8,2*size))
        stats = bytes(personal[448])[:6]
        numbers = []
        digits = ""
        for char in (*chars,0):
            if 289 <= char <= 298:
                digits += str(char-289)
            elif digits:
                numbers.append(int(digits))
                digits = ""
        self.assertEqual(chars.count(0xe000),2)
        self.assertEqual(numbers,[stats[i] for i in (0,1,2,4,5,3)])

    def test_marsh_counters_and_three_map_layers(self):
        counter = self.save + 0x31000
        self.set32(counter, 30)
        for op, amount, expected in ((2, 65535, 65535), (3, 65534, 1), (3, 3, 0), (1, 800, 800)):
            self.assertEqual(self.call("Cfru_MarshCounter",counter,0,op,amount),expected)
        self.set32(counter, 10)
        for op, amount, expected in ((0, 0, 590), (3, 300, 290), (2, 500, 600), (1, 0, 0)):
            self.assertEqual(self.call("Cfru_MarshCounter",counter,1,op,amount),expected)
        self.assertEqual(self.u32(self.symbol["gScriptCmdTable"] + 0x2df*4) & ~1,
                         self.symbol["ScrCmd_CfruMarshCounter"])

        import json
        from field.map_layers import compile_layers
        layout = json.loads(Path("backport/field/0305_layers.json").read_text())
        base = Path("files/fielddata/land_data/land_data_release/narc_0305.bin").read_bytes()
        packed = bytes(self.archive("fielddata/land_data/land_data_release.narc")[305])
        self.assertEqual(packed, compile_layers(base,layout))
        self.assertEqual(packed,base)  # Existing Sinnoh placement is reproduced exactly.
        step = 48
        start = 16 + struct.unpack_from("<I",base)[0]
        cell = layout["blocks"][0]
        original = cell["layers"]["middle"]
        original["height"] += 4096
        index = original["slot"]
        changed = compile_layers(base,layout)
        self.assertEqual(changed[:start + index*step],base[:start + index*step])
        self.assertEqual(changed[start + (index+1)*step:],base[start + (index+1)*step:])
        self.assertEqual(struct.unpack_from("<i",changed,start + index*step + 8)[0],original["height"])
        del original["slot"]
        added = compile_layers(base,layout)
        self.assertEqual(len(added),len(base)+step)
        self.assertEqual(struct.unpack_from("<I",added,4)[0],struct.unpack_from("<I",base,4)[0]+step)

    def test_cartridge_capacity_and_added_item_art(self):
        import binascii
        path=support.BUILD_DIR / "pokediamond.us.nds"
        with path.open("rb") as stream: header=stream.read(512)
        self.assertEqual(128*1024 << header[0x14],path.stat().st_size)
        self.assertEqual(header[12:16],b"ADAE")
        self.assertLessEqual(int.from_bytes(header[0x80:0x84],"little"),path.stat().st_size)
        icons=self.archive("itemtool/itemdata/item_icon.narc")
        last=(len(icons)-703)//2+464
        self.assertGreaterEqual(last,561)
        for item in range(465,last+1):
            graphic=self.call("GetItemIndexMapping",item,1)
            palette=self.call("GetItemIndexMapping",item,2)
            self.assertEqual(graphic,703+(item-465)*2)
            self.assertEqual(len(icons[graphic]),560)
            self.assertEqual(len(icons[palette]),552)
            self.assertNotEqual(icons[graphic][48:],bytes(512))

    def test_storage_round_trip_and_corrupt_copy(self):
        legacy = self.call("PCStorage_sizeof")
        self.assertEqual(legacy, 0x121c8)
        self.assertTrue(self.call("PCStorage_ReadExtension", self.save, self.region, 0, 1))
        self.assertEqual(self.call("PCStorage_GetMonByIndexPair", self.pc, 17, 29),
                         self.pc + 4 + (17 * 30 + 29) * 136)
        slot = self.call("PCStorage_GetMonByIndexPair", self.pc, 24, 29)
        self.assertEqual(self.call("GetBoxMonData", slot, 5, 0), 0)
        self.call("PCStorage_SetActiveBox", self.pc, 24)
        self.call("PCStorage_SetBoxWallpaper", self.pc, 24, 15)
        self.cpu.mem_write(0x02350000, struct.pack("<I", 25))
        self.call("SetBoxMonData", slot, 5, 0x02350000)
        self.assertEqual(self.call("PCStorage_CountMonsInBox", self.pc, 24, instruction_limit=500000), 1)
        self.assertEqual(self.call("GetBoxMonData", slot, 5, 0), 25)

        chunks = {}
        def flash(write):
            offset, addr, length = [self.cpu.reg_read(reg) for reg in
                                    (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2)]
            if write:
                chunks[offset] = bytes(self.cpu.mem_read(addr, length))
            else:
                self.cpu.mem_write(addr, chunks[offset])
            self.cpu.reg_write(UC_ARM_REG_R0, 1)

        with self.intercept({"FlashWriteChunk": lambda: flash(True), "FlashLoadChunk": lambda: flash(False)}):
            footer = self.call("sub_020228B8", self.save, self.region, 1)
            def epoch(n):
                self.set32(self.save + 0x20214, n)
                self.set32(self.save + 0x20218 + 4, n * 2)
                self.set32(footer, n)
                self.set32(footer + 4, n * 2)
            epoch(6)
            self.assertTrue(self.call("Cfru_LeadFollowerEnabled"))
            self.assertTrue(self.call("Cfru_DexFlag", 913, 1, 1))
            self.assertTrue(self.call("Cfru_DexFlag", 907, 0, 1))
            self.assertEqual(self.call("Cfru_RadarSearchLevel", 913, 1), 1)
            self.assertTrue(self.call("PCStorage_WriteExtension", self.save, 0, instruction_limit=1500000))
            epoch(7)
            self.call("Cfru_SetLeadFollowerEnabled", 0)
            self.call("PCStorage_SetBoxWallpaper", self.pc, 24, 4)
            self.assertTrue(self.call("PCStorage_WriteExtension", self.save, 1, instruction_limit=1500000))
            self.assertEqual(set(chunks), {0x30000, 0x70000})
            self.assertLessEqual(len(chunks[0x30000]), 0x8000)
            self.assertFalse(self.call("PCStorage_ReadExtension", self.save, self.region, 0, 1))
            self.assertTrue(self.call("PCStorage_ReadExtension", self.save, self.region, 1, 1, instruction_limit=1500000))
            self.assertEqual(self.call("PCStorage_GetBoxWallpaper", self.pc, 24), 4)
            self.assertFalse(self.call("Cfru_LeadFollowerEnabled"))
            broken = bytearray(chunks[0x70000])
            broken[1234] ^= 1
            chunks[0x70000] = bytes(broken)
            self.assertFalse(self.call("PCStorage_ReadExtension", self.save, self.region, 1, 1, instruction_limit=1500000))
            epoch(6)
            self.assertTrue(self.call("PCStorage_ReadExtension", self.save, self.region, 0, 1, instruction_limit=1500000))
            self.assertEqual(self.call("PCStorage_GetBoxWallpaper", self.pc, 24), 15)
            self.assertTrue(self.call("Cfru_LeadFollowerEnabled"))
            self.assertEqual(self.call("GetBoxMonData", slot, 5, 0), 25)
            self.assertTrue(self.call("Cfru_DexFlag", 913, 1, 0))
            self.assertTrue(self.call("Cfru_DexFlag", 907, 0, 0))
            self.assertFalse(self.call("Cfru_DexFlag", 908, 0, 0))
            self.assertEqual(self.call("Cfru_RadarSearchLevel", 913, 0), 1)

    def test_storage_extension_versions_and_mine_streaks(self):
        import binascii
        self.call("PCStorage_ReadExtension", self.save,self.region,0,1)
        self.set32(self.save+0x20214,9)
        self.set32(self.save+0x2021c,4)
        footer = self.call("sub_020228B8",self.save,self.region,1)
        self.cpu.mem_write(footer,struct.pack("<II",9,4))
        self.call("PCStorage_SetBoxWallpaper",self.pc,24,12)
        self.call("Cfru_SetBlackoutSpawn",10)
        self.call("Cfru_FacilityStreak",7,1,1)
        for index in (8,9,10):
            self.call("Cfru_FacilityStreak",index,1,1)
        self.call("Cfru_FacilityStreak",9,1,1)
        self.call("Cfru_FacilityStreak",10,1,0)
        self.call("Cfru_ItemDescriptionSeen", 628, 1)
        self.call("Cfru_DexFlag", 906, 1, 1)
        self.call("Cfru_RadarSearchLevel", 906, 1)
        self.call("Cfru_DexFlag", 913, 1, 1)
        self.call("Cfru_RadarSearchLevel", 913, 1)
        image = []
        def write():
            base, n = (self.cpu.reg_read(r) for r in (UC_ARM_REG_R1,UC_ARM_REG_R2))
            image.append(bytearray(self.cpu.mem_read(base,n)))
            self.cpu.reg_write(UC_ARM_REG_R0,1)
        with self.intercept({"FlashWriteChunk":write}):
            self.call("PCStorage_WriteExtension",self.save,0,instruction_limit=1500000)
        buf = image[0]
        self.assertEqual(struct.unpack_from("<I",buf,4)[0],5)
        def load():
            self.cpu.mem_write(self.cpu.reg_read(UC_ARM_REG_R1),bytes(buf))
            self.cpu.reg_write(UC_ARM_REG_R0,1)
        with self.intercept({"FlashLoadChunk":load}):
            self.assertTrue(self.call("PCStorage_ReadExtension",self.save,self.region,0,1,instruction_limit=1500000))
            self.assertEqual(self.call("Cfru_BlackoutSpawn",2),10)
            self.assertEqual(self.call("Cfru_FacilityStreak",7,0,0),1)
            self.assertEqual([self.call("Cfru_FacilityStreak",i,0,0) for i in (8,9,10)], [1,2,0])
            self.assertTrue(self.call("Cfru_ItemDescriptionSeen", 628, 0))
            struct.pack_into("<I",buf,4,4)
            struct.pack_into("<H",buf,30774,binascii.crc_hqx(buf[:30774],65535))
            buf[30776:] = bytes([255]) * (len(buf)-30776)
            self.assertTrue(self.call("PCStorage_ReadExtension",self.save,self.region,0,1,instruction_limit=1500000))
            self.assertTrue(self.call("Cfru_DexFlag", 913, 1, 0))
            self.assertEqual(self.call("Cfru_RadarSearchLevel", 913, 0),1)
            self.assertEqual([self.call("Cfru_FacilityStreak",i,0,0) for i in (7,8,9,10)], [1,0,0,0])
            struct.pack_into("<I",buf,4,3)
            struct.pack_into("<H",buf,30762,binascii.crc_hqx(buf[:30762],65535))
            buf[30764:] = bytes([255]) * (len(buf)-30764)
            self.assertTrue(self.call("PCStorage_ReadExtension",self.save,self.region,0,1,instruction_limit=1500000))
            self.assertFalse(self.call("Cfru_DexFlag", 913, 1, 0))
            self.assertEqual(self.call("Cfru_RadarSearchLevel", 913, 0), 0)
            self.assertTrue(self.call("Cfru_DexFlag", 906, 1, 0))
            self.assertEqual(self.call("Cfru_RadarSearchLevel", 906, 0), 1)
            self.assertTrue(self.call("Cfru_ItemDescriptionSeen", 628, 0))
            struct.pack_into("<I",buf,4,2)
            struct.pack_into("<H",buf,30632,binascii.crc_hqx(buf[:30632],65535))
            buf[30634:] = bytes([255]) * (len(buf)-30634)
            self.assertTrue(self.call("PCStorage_ReadExtension",self.save,self.region,0,1,instruction_limit=1500000))
            self.assertFalse(self.call("Cfru_ItemDescriptionSeen", 628, 0))
            self.assertEqual(self.call("Cfru_BlackoutSpawn",2),10)
            struct.pack_into("<I",buf,4,1)
            # The v1 fixture ends at byte 30624. Flash beyond the footer is erased.
            struct.pack_into("<H",buf,30622,binascii.crc_hqx(buf[:30622],65535))
            buf[30624:] = bytes([255])*(len(buf)-30624)
            self.assertTrue(self.call("PCStorage_ReadExtension",self.save,self.region,0,1,instruction_limit=1500000))
            self.assertEqual(self.call("PCStorage_GetBoxWallpaper",self.pc,24),12)
            self.assertEqual(self.call("Cfru_BlackoutSpawn",2),2)
            self.assertEqual(self.call("Cfru_FacilityStreak",7,0,0),0)

    def test_summary_wraps_and_skips_empty_slots_and_eggs(self):
        screen, settings, mons = (self.save+n for n in (0x30000,0x34000,0x35000))
        self.set32(screen + 0x24c, settings)
        self.set32(settings, mons)
        self.cpu.mem_write(settings + 0x11, bytes((0,0,3,2)))
        for slot, species in enumerate((25,0,133)):
            self.mon(mons+slot*236, species)
        self.assertEqual(self.call("Cfru_NextSummaryMon",screen,1),0)
        self.cpu.mem_write(settings+0x14,bytes((0,)))
        self.assertEqual(self.call("Cfru_NextSummaryMon",screen,-1),2)
        self.set_mon_value(mons+2*236,76,1)
        self.assertEqual(self.call("Cfru_NextSummaryMon",screen,-1),0xffffffff)
        self.cpu.mem_write(screen+0x68c,bytes((1,)))
        self.assertEqual(self.call("Cfru_NextSummaryMon",screen,-1),2)
        self.assertEqual(self.cpu.mem_read(settings+0x14,1)[0],0)

    def test_native_enhancements_are_linked(self):
        # The DS linker can silently resolve an object omitted from arm9.lsf to address zero.
        for name, address in self.symbol.items():
            if name.startswith(("Cfru_", "ScrCmd_Cfru")):
                self.assertGreaterEqual(address, 0x02000000, name)
                self.assertLess(address, 0x02400000, name)

    def test_lead_follower_actor_and_party_changes(self):
        field,location,manager,avatar,objects,saved=(self.save+n for n in
            (0x30000,0x30100,0x30200,0x30400,0x30600,0x31000))
        self.cpu.mem_write(field,bytes(0x1300))
        party=self.call("SaveArray_Party_Get",self.save)
        self.call("Party_InitWithMaxSize",party,6)
        self.set32(field+0x0C,self.save)
        self.set32(field+0x1C,location)
        self.set32(location,1)
        self.set32(field+0x34,manager)
        self.set32(field+0x38,avatar)
        self.set32(manager+4,3)
        self.set32(manager+0x124,objects)
        self.set32(manager+0x128,field)
        player=objects
        self.set32(player,1)
        self.set32(player+8,255)
        self.set32(player+0x14,1)
        self.call("MapObject_SetPreviousX",player,7)
        self.call("MapObject_SetPreviousZ",player,8)
        self.call("MapObject_SetCurrentX",player,8)
        self.call("MapObject_SetCurrentZ",player,8)
        self.set32(player+0xB4,manager)
        self.set32(avatar+0x2C,player)
        self.set32(avatar+0x34,avatar+0x60)
        self.call("Cfru_SetLeadFollowerEnabled",1)
        self.call("Cfru_SetTravelPartner",0)
        self.assertEqual(self.call("Cfru_GetLeadFollowerMon",party),0)
        for slot,(species,hp,egg) in enumerate(((4,10,1),(7,0,0),(25,11,0))):
            mon=party+8+slot*236
            self.mon(mon,species)
            self.set_mon_value(mon,162,hp)
            self.set_mon_value(mon,76,egg)
            self.call("ReleaseMonLock",mon,1)
        self.set32(party+4,3)
        second,third=party+244,party+480
        self.assertEqual(self.call("Cfru_GetLeadFollowerMon",party),third)
        flags=self.call("Save_VarsFlags_Get",self.save)
        def lead():
            return self.call("MapObjectManager_GetFirstActiveObjectByID",manager,0xEC)
        def update():
            self.call("Cfru_UpdateTravelPartner",field)
        # Run the native map object allocator and movement initializers without scheduling a VBlank task.
        stubs={"SysTask_CreateOnMainQueue":lambda:self.cpu.reg_write(UC_ARM_REG_R0,avatar+0x80),
               "SysTask_Destroy":lambda:None,
               "sub_02059EC8":lambda:self.cpu.reg_write(UC_ARM_REG_R0,0),
               "GetGenderBySpeciesAndPersonality":lambda:self.cpu.reg_write(UC_ARM_REG_R0,0)}
        with self.intercept(stubs):
            update()
            actor=lead()
            self.assertTrue(actor)
            self.assertEqual(self.u32(actor+0x10),self.call("Cfru_FollowerSpriteId",third))
            self.assertEqual((self.u32(actor+0x14),self.u32(actor+0x20)),(48,2051))
            self.assertEqual((self.call("MapObject_GetXCoord",actor),self.call("MapObject_GetZCoord",actor)),(7,8))
            self.assertTrue(self.u32(actor)&(1<<18))
            self.assertEqual(self.call("Cfru_BattlePartnerTrainer",field),0)
            self.assertEqual(self.call("MapObjectManager_GetFirstActiveObjectWithMovement",manager,48),0)
            self.assertEqual(self.call("MapObjectManager_GetFirstObjectWithXAndZ",manager,7,8),actor)
            # A script-spawned NPC on the same tile takes priority for interaction.
            npc=objects+2*0x128
            self.set32(npc,1); self.set32(npc+8,3)
            self.call("MapObject_SetCurrentX",npc,7); self.call("MapObject_SetCurrentZ",npc,8)
            self.assertEqual(self.call("MapObjectManager_GetFirstObjectWithXAndZ",manager,7,8),npc)
            self.set32(npc,0)
            self.call("FieldSystem_SyncMapObjectsToSaveEx",field,manager,saved,3)
            self.assertEqual(self.cpu.mem_read(saved+8,1),bytes((255,)))
            self.assertEqual(self.u32(saved+0x50),0)
            # Returning from a battle/party menu changes the follower as soon as an earlier slot recovers.
            self.set_mon_value(second,162,12)
            update()
            self.assertEqual(self.u32(lead()+0x10),self.call("Cfru_FollowerSpriteId",second))
            self.set32(location,3)
            update()
            self.assertEqual(self.u32(lead()+0x0C),3)
            self.call("Cfru_SetTravelPartner",1)
            update()
            self.assertFalse(lead())
            self.assertEqual(self.call("Cfru_BattlePartnerTrainer",field),608)
            self.call("Cfru_SetTravelPartner",0)
            update()
            self.assertTrue(lead())
            self.call("sub_0205ED1C",flags)
            update()
            self.assertFalse(lead())
            self.call("sub_0205ED2C",flags)
            for map_id in (2,118,253,330,332,466):
                self.set32(location,map_id)
                update()
                self.assertFalse(lead(),map_id)
            self.set32(location,1)
            update()
            for transport in (1,2):
                self.call("PlayerAvatar_SetState",avatar,transport)
                self.assertFalse(lead())
                update()
                self.assertFalse(lead())
                self.call("PlayerAvatar_SetState",avatar,0)
                update()
                self.assertTrue(lead())
            self.call("Cfru_SetLeadFollowerEnabled",0)
            update()
            self.assertFalse(lead())
            self.call("Cfru_SetLeadFollowerEnabled",1)
            self.set_mon_value(second,162,0)
            self.set_mon_value(third,162,0)
            update()
            self.assertFalse(lead())

    def test_wild_result_with_lead_and_human_partner(self):
        field,task,encounter,setup=(self.save+n for n in (0x34000,0x34200,0x34400,0x34600))
        self.cpu.mem_write(field,bytes(0x900))
        self.set32(field+0x0C,self.save)
        self.set32(task+0x0C,encounter)
        self.set32(task+0x18,field)
        self.set32(encounter+0x10,setup)
        self.set32(setup+0x14,1)
        self.call("Cfru_SetLeadFollowerEnabled",1)
        flags=self.call("Save_VarsFlags_Get",self.save)
        healed=[]
        restored=[]
        stubs={name:lambda:None for name in ("sub_020465E4","sub_02061080","sub_020472F4","sub_020473CC")}
        stubs.update({"HealParty":lambda:healed.append(True),
                      "CallTask_RestoreOverworld":lambda:restored.append(True),
                      "sub_0205E128":lambda:self.cpu.reg_write(UC_ARM_REG_R0,0)})
        with self.intercept(stubs):
            for battle,partner,trainer,story,expect_heal in (
                    (0,0,0,False,False),(2,0,0,False,False),(8,1,608,False,True),(0,0,0,True,True)):
                self.set32(encounter,3)
                self.set32(setup,battle)
                self.set32(setup+0x20,trainer)
                self.call("Cfru_SetTravelPartner",partner)
                self.call("sub_0205ED1C" if story else "sub_0205ED2C",flags)
                healed.clear(); restored.clear()
                self.call("Task_WildEncounter",task)
                self.assertEqual(bool(healed),expect_heal)
                self.assertEqual(restored,[True])
                self.assertEqual(self.u32(encounter),4)
        self.call("sub_0205ED2C",flags)
        self.call("Cfru_SetTravelPartner",0)

    def test_travel_partner_and_battle_appearance(self):
        from ndspy import lz10
        self.call("PCStorage_ReadExtension", self.save, self.region, 0, 1)
        field, location, avatar = (self.save + n for n in (0x33000, 0x34000, 0x35000))
        self.set32(field + 0x0c, self.save)
        self.set32(field + 0x1c, location)
        self.set32(field + 0x38, avatar)
        self.set32(location, 1)
        flags = self.call("Save_VarsFlags_Get", self.save)
        for partner in range(6):
            self.call("Cfru_SetTravelPartner", partner)
            self.assertEqual(self.call("Cfru_BattlePartnerTrainer", field), 607 + partner if partner else 0)
        self.call("sub_0205ED1C", flags)
        with self.intercept({"sub_0205F368": lambda: self.cpu.reg_write(UC_ARM_REG_R0, 401)}):
            self.assertEqual(self.call("Cfru_BattlePartnerTrainer", field),401)
        self.call("sub_0205ED2C", flags)
        self.call("Cfru_SetWardrobe", 4)
        for appearance in range(1, 11):
            self.call("Cfru_SetTrainerAppearance", appearance)
            self.assertEqual(self.call("sub_0206AA30",0), appearance-1)
            self.assertEqual(self.call("sub_0206AA30",90), 3)
            self.assertEqual(self.call("Cfru_Wardrobe"),4)
        self.call("Cfru_SetTrainerAppearance", 0)
        self.assertEqual(self.call("sub_0206AA30", 1),1)
        self.assertEqual(self.call("Cfru_HideMoveHpBars"),0)
        self.call("Cfru_SetHideMoveHpBars",1)
        self.assertEqual(self.call("Cfru_TravelPartner"),5)
        self.assertTrue(self.call("Cfru_HideMoveHpBars"))
        self.call("Cfru_SetHideMoveHpBars",0)
        self.call("Cfru_SetTravelPartner",0)
        poses = self.archive("poketool/trgra/trbgra.narc")
        throws = self.archive("battle/graphic/batt_obj.narc")
        for i in range(2):
            self.assertEqual(len(poses[16+i*2]),len(poses[0]))
            self.assertNotEqual(poses[16+i*2],poses[0])
            frames = lz10.decompress(throws[280+i])[48:]
            self.assertEqual(len(frames),5*3200)
            self.assertEqual(len({frames[j:j+3200] for j in range(0,len(frames),3200)}),4)
            self.assertEqual(throws[282+i][40:72],poses[17+i*2][40:72])

    def test_field_commands_registered(self):
        count = self.u32(self.symbol["sNumScriptCmds"])
        for idx, name in enumerate(("ScrCmd_CfruReuseRepel","ScrCmd_CfruBattleShop","ScrCmd_CfruRadarTarget",
                "ScrCmd_CfruRaid","ScrCmd_CfruFacilityBattle","ScrCmd_CfruFacilityResult","ScrCmd_CfruFusion",
                "ScrCmd_CfruFieldOptions","ScrCmd_CfruRaidResult","ScrCmd_CfruTotem","ScrCmd_CfruMoveItem",
                "ScrCmd_CfruBoxSelection"),0x2d1):
            self.assertLess(idx,count,name)
            entry = self.u32(self.symbol["gScriptCmdTable"]+4*idx)
            self.assertEqual(entry & ~1,self.symbol[name] & ~1)

    def test_following_pokemon_greeting_uses_party_condition(self):
        self.assertEqual(self.u32(self.symbol["gScriptCmdTable"] + 4 * 0x2e2) & ~1,
                         self.symbol["ScrCmd_CfruFollowerGreeting"])
        script, args, field, output = [self.save + n for n in (0x31000, 0x32000, 0x33000, 0x34000)]
        self.set32(script + 0x80, field)
        self.set32(field + 12, self.save)
        self.cpu.mem_write(args, struct.pack("<HH", 0x8000, 0x8001))
        party = self.call("SaveArray_Party_Get", self.save)
        self.call("Party_InitWithMaxSize", party, 6)
        nickname = []

        def result(addr):
            self.cpu.reg_write(UC_ARM_REG_R0, addr)

        def greeting():
            self.set32(script + 8, args)
            with self.intercept({
                "GetVarPointer": lambda: result(output + 2 * (self.cpu.reg_read(UC_ARM_REG_R1) - 0x8000)),
                "FieldSysGetAttrAddr": lambda: result(output + 8),
                "BufferBoxMonNickname": lambda: nickname.append(self.cpu.reg_read(UC_ARM_REG_R2)),
            }):
                self.call("ScrCmd_CfruFollowerGreeting", script)
            return struct.unpack("<HH", self.cpu.mem_read(output, 4))

        self.assertEqual(greeting(), (0, 0))
        mon = self.save + 0x35000
        self.mon(mon, 25)
        self.set_mon_value(mon, 162, 60)
        self.set_mon_value(mon, 163, 100)
        self.call("Party_AddMon", party, mon)
        lead = self.call("Party_GetMonByIndex", party, 0)
        for attr, value, messages in ((9, 70, range(336, 339)), (9, 255, [335]),
                                      (162, 25, [334]), (159, 8, [333])):
            self.set_mon_value(lead, attr, value)
            species, message = greeting()
            self.assertEqual(species, 25)
            self.assertIn(message, messages)
            self.assertEqual(nickname[-1], lead)

    def test_seasonal_lighting_keeps_directions_and_indoor_maps(self):
        field, location, light, frames = [self.save+x for x in (0x31000,0x32000,0x33000,0x34000)]
        self.set32(field+0x1c,location)
        self.set32(light,1)
        self.set32(light+4,frames)
        native = bytearray(48)
        struct.pack_into("<IH4H",native,0,3000,1,0x5294,0x1111,0x2222,0x3333)
        struct.pack_into("<4H",native,38,0x5294,0x5294,0x5294,0x5294)
        def run(outdoor,month):
            self.cpu.mem_write(frames,bytes(native))
            with self.intercept({"MapHeader_IsOutdoor":lambda: self.cpu.reg_write(UC_ARM_REG_R0,outdoor),
                                 "GF_RTC_CopyDate":lambda: self.set32(self.cpu.reg_read(UC_ARM_REG_R0)+4,month),
                                 "ov05_021DB5D4":lambda: None}):
                self.call("Cfru_SeasonalMapLighting",light,field)
            return bytes(self.cpu.mem_read(frames,48))
        self.assertEqual(run(0,3),native)
        self.assertEqual(run(1,13),native)
        self.assertEqual(run(1,1),run(1,5))
        self.assertEqual(len({run(1,m)[6:8] for m in (1,2,3,4)}),4)
        self.assertEqual(run(1,2)[8:38],native[8:38])

    def test_field_scripts_preserve_existing_entries(self):
        packed = self.archive("fielddata/script/scr_seq_release.narc")
        for bank, index in [(980, 2), (205, 32)]:
            stock = Path(f"files/fielddata/script/scr_seq_release/narc_{bank:04}.bin").read_bytes()
            ptr = index * 4
            extra = 8 if bank == 205 else 0
            end = next(i for i in range(0, len(stock), 4) if stock[i:i+2] == b"\x13\xfd")
            for pos in range(0, end, 4):
                offset = struct.unpack_from("<I", packed[bank], pos)[0]
                if pos == ptr:
                    self.assertEqual(offset + pos + 4, len(stock) + extra)
                else:
                    self.assertEqual(offset, struct.unpack_from("<I", stock, pos)[0] + extra)
            self.assertEqual(stock[end:], packed[bank][end+extra:len(stock)+extra])


if __name__ == "__main__":
    unittest.main()
