"""Check the additional species through Diamond's ROM archives and ARM9 functions."""
import io
import struct
import unittest
import wave
from pathlib import Path
from zipfile import ZipFile

import test_rom
from ndspy import lz10, soundArchive
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2

from species.data import catalog


class ExpandedSpecies(unittest.TestCase):
    setUpClass = classmethod(test_rom.DiamondROM.setUpClass.__func__)
    setUp = test_rom.DiamondROM.setUp
    call = test_rom.DiamondROM.call
    intercept = test_rom.DiamondROM.intercept
    archive = test_rom.DiamondROM.archive
    set32 = test_rom.DiamondROM.set32
    u32 = test_rom.DiamondROM.u32

    def test_battle_records_and_graphics(self):
        personal = self.archive("poketool/personal/personal.narc")
        learnsets = self.archive("poketool/personal/wotbl.narc")
        graphics = self.archive("poketool/pokegra/pokegra.narc")
        icons = self.archive("poketool/icongra/poke_icon.narc")
        evolutions = self.archive("poketool/personal/evo.narc")
        for table in ("poke_yofs", "poke_shadow_ofx"):
            offsets = self.archive(f"poketool/pokegra/{table}.narc")[0]
            self.assertEqual(offsets[502:914], bytes(412))
        names = self.archive("msgdata/msg.narc")
        for bank in (362,363,615,616,619,620,621):
            self.assertEqual(int.from_bytes(names[bank][:2], "little"), 914)
        for entry in catalog():
            species = entry["dex"] + 8
            self.assertEqual(personal[species][:6], bytes(entry[k] for k in ("hp","atk","defense","speed","spatk","spdef")))
            self.assertTrue(self.call("Cfru_HasExpandedSpecies", species))
            self.assertEqual(self.call("ResolveMonForm", species, 0), species)
            self.assertEqual(self.call("Pokedex_ConvertToCurrentDexNo",1,species),entry["dex"])
            self.assertEqual(self.call("SpeciesToSinnohDexNo", species),0)
            icon = self.call("sub_0206B6D4",species,0,0)
            self.assertEqual(icon, 540+entry["dex"]-494)
            self.assertEqual(len(icons[icon]),1072)
            self.assertIn(self.call("sub_0206B7BC",species,0,0),(0,1,2))
            self.assertTrue(all(len(x)==6448 for x in graphics[species*6:species*6+4]))
            self.assertEqual(learnsets[species][-4:], b"\xff\xff\x00\x00")
            self.assertGreaterEqual(len(learnsets[species]),8)
        self.assertEqual(struct.unpack_from("<HHH",evolutions[503]),(4,17,504))
        self.assertEqual(struct.unpack_from("<HHH",evolutions[504]),(4,36,505))
        self.assertEqual(self.call("sub_0206B6D4",503,1,0),501)
        self.assertFalse(self.call("Cfru_HasExpandedSpecies",501))
        self.assertFalse(self.call("Cfru_HasExpandedSpecies",914))

    def test_load_personal_and_learnset(self):
        stats = self.archive("poketool/personal/personal.narc")
        moves = self.archive("poketool/personal/wotbl.narc")
        def read(table):
            def read_record():
                dest = self.cpu.reg_read(UC_ARM_REG_R0)
                species = self.cpu.reg_read(UC_ARM_REG_R2)
                self.cpu.mem_write(dest,bytes(table[species]))
            return read_record
        for species in (502,503,906,913):
            with self.intercept({"ReadWholeNarcMemberByIdPair":read(stats)}):
                self.call("LoadMonBaseStats_HandleAlternateForm",species,0,self.ctx)
            self.assertEqual(bytes(self.cpu.mem_read(self.ctx,44)),bytes(stats[species]))
            with self.intercept({"ReadWholeNarcMemberByIdPair":read(moves)}):
                self.call("LoadLevelUpLearnset_HandleAlternateForm",species,0,self.ctx)
            self.assertEqual(bytes(self.cpu.mem_read(self.ctx,len(moves[species]))),bytes(moves[species]))
        # Preserve Calyrex's species ID across encryption and copy to a new PC slot.
        self.cpu.mem_write(self.ctx,bytes(236))
        self.cpu.mem_write(self.ctx+4,struct.pack("<H",3))
        self.set32(self.ctx+0x100,906)
        self.call("SetBoxMonData",self.ctx,5,self.ctx+0x100)
        self.call("ReleaseBoxMonLock",self.ctx,1)
        self.cpu.mem_write(self.ctx+0x200,bytes(self.cpu.mem_read(self.ctx,136)))
        self.assertEqual(self.call("GetBoxMonData",self.ctx+0x200,5,0),906)

    def test_expanded_footprints_and_fixed_length_names(self):
        footprints = self.archive("poketool/pokefoot/pokefoot.narc")
        masks = Path("backport/species/footprints.bin").read_bytes()
        self.assertEqual(len(footprints), 917)
        for i in range(412):
            graphics = lz10.decompress(footprints[505+i])
            mask = masks[32*i:32*(i+1)]
            for y in range(16):
                row = (y+8) % 16
                for x in range(16):
                    offset = 48 + 32*(4*(row//8) + x//8) + 4*(row%8) + (x%8)//2
                    pixel = (graphics[offset] >> (4*(x%2))) & 15
                    self.assertEqual(pixel, 4*((mask[y*2+x//8] >> (x%8)) & 1))
        source, dest = self.ctx+0x100, self.ctx+0x200
        for length in (5, 10, 12):
            chars = tuple(range(1,length+1))
            self.cpu.mem_write(source, struct.pack("<HHI", length+1, length, 0xB6F8D2EC)
                               + struct.pack(f"<{length+1}H", *chars, 0xffff))
            self.cpu.mem_write(dest, b"\xAA"*26)
            with self.intercept({"GetSpeciesName":lambda:self.cpu.reg_write(UC_ARM_REG_R0,source),
                                 "String_Delete":lambda:None}):
                self.call("GetSpeciesNameIntoArray", 910, 0, dest)
            count = min(10,length)
            self.assertEqual(bytes(self.cpu.mem_read(dest,(count+1)*2)),
                             struct.pack(f"<{count+1}H",*chars[:count],0xffff))
            self.assertEqual(bytes(self.cpu.mem_read(dest+(count+1)*2,2)),b"\xAA\xAA")

    def test_modern_evolution_items_and_conditions(self):
        species = {row["symbol"]: row["dex"] + 8 for row in catalog()}
        species.update(KADABRA=64, ALAKAZAM=65, EEVEE=133, GLACEON=471, FEEBAS=349, MILOTIC=350)
        evolutions = self.archive("poketool/personal/evo.narc")
        items = self.archive("itemtool/itemdata/item_data.narc")
        moves = self.archive("poketool/waza/waza_tbl.narc")
        personal = self.archive("poketool/personal/personal.narc")
        mon, party, scratch = self.ctx + 0x5000, self.ctx + 0x6000, self.ctx + 0x7000
        ids = [0, *range(572, 580), 668, *range(671, 676), 678]
        item_records = {i: items[self.call("GetItemIndexMapping", i, 0)] for i in ids}
        night, weather = [0], [0]

        def prepare(name, level=50, held=0):
            self.cpu.mem_write(mon, bytes(236))
            self.cpu.mem_write(mon+4, struct.pack("<HHH", 3, 0, species[name]))
            self.cpu.mem_write(mon+10, struct.pack("<H", held))
            self.cpu.mem_write(mon+0x8C, bytes([level]))

        def reg(register):
            return self.cpu.reg_read(register)

        def ret(value):
            self.cpu.reg_write(UC_ARM_REG_R0, value)

        def load_item():
            item = reg(UC_ARM_REG_R0)
            address = 0x02330000 + 40 * item
            self.cpu.mem_write(address, bytes(item_records[item]))
            ret(address)

        def evolution(context, item=0):
            self.set32(0x023F0000, 0)
            return self.call("GetMonEvolution", party, mon, context, item)

        handlers = {
            "LoadItemDataOrGfx": load_item,
            "LoadMonEvolutionTable": lambda: self.cpu.mem_write(reg(UC_ARM_REG_R1), bytes(evolutions[reg(UC_ARM_REG_R0)])),
            "GetWazaAttr": lambda: ret(moves[reg(UC_ARM_REG_R0)][4]),
            "GetMonBaseStat_HandleFormConversion": lambda: ret(personal[reg(UC_ARM_REG_R0)][reg(UC_ARM_REG_R2)]),
            "Heap_Alloc": lambda: ret(scratch),
            "Heap_Free": lambda: None,
            "IsNighttime": lambda: ret(night[0]),
            "sub_020225F8": lambda: ret(scratch),
            "Save_LocalFieldData_Get": lambda: ret(scratch),
            "LocalFieldData_GetWeatherType": lambda: ret(weather[0]),
        }
        with self.intercept(handlers):
            prepare("FEEBAS", held=668)
            self.assertEqual(evolution(1), species["MILOTIC"])
            for sweet, form in ((579,0), (672,1), (673,2), (671,3), (678,4), (674,5), (675,6)):
                prepare("MILCERY")
                self.assertEqual(evolution(3, sweet), species["ALCREMIE"])
                self.set32(scratch, species["ALCREMIE"])
                self.call("SetMonData", mon, 5, scratch)
                self.assertEqual(self.call("GetMonData", mon, 112, 0), form)
            for name, item, result in (
                ("KADABRA", 572, "ALAKAZAM"), ("BOLDORE", 572, "GIGALITH"),
                ("SPRITZEE", 573, "AROMATISSE"), ("SWIRLIX", 574, "SLURPUFF"),
                ("CRABRAWLER", 575, "CRABOMINABLE"), ("EEVEE", 575, "GLACEON"),
                ("APPLIN", 576, "FLAPPLE"), ("APPLIN", 577, "APPLETUN"),
                ("SINISTEA", 578, "POLTEAGEIST"), ("MILCERY", 579, "ALCREMIE"),
            ):
                with self.subTest(name=name, item=item):
                    prepare(name)
                    self.assertTrue(self.call("CanUseItemOnPokemon", mon, item, 0, 0))
                    self.assertEqual(evolution(3, item), species[result])
            prepare("APPLIN")
            self.assertFalse(self.call("CanUseItemOnPokemon", mon, 575, 0, 0))
            for name, item, result in (("SPRITZEE", 573, "AROMATISSE"), ("SWIRLIX", 574, "SLURPUFF")):
                prepare(name)
                self.assertEqual(evolution(1), 0)
                prepare(name, held=item)
                self.assertEqual(evolution(1), species[result])
            for name, result, when in (("TYRUNT", "TYRANTRUM", 0), ("AMAURA", "AURORUS", 1)):
                prepare(name, 39)
                night[0] = 1 - when
                self.assertEqual(evolution(0), 0)
                night[0] = when
                self.assertEqual(evolution(0), species[result])
            prepare("EEVEE")
            self.cpu.mem_write(mon+20, bytes([220]))
            self.cpu.mem_write(mon+40, struct.pack("<H", 204))  # Charm
            self.assertEqual(evolution(0), species["SYLVEON"])
            prepare("PANCHAM", 32)
            self.set32(party, 6)
            self.set32(party+4, 1)
            self.cpu.mem_write(party+8, bytes(self.cpu.mem_read(mon,236)))
            self.assertEqual(evolution(0), 0)
            self.cpu.mem_write(party+16, struct.pack("<H", 197))  # Umbreon
            self.assertEqual(evolution(0), species["PANGORO"])
            prepare("SLIGGOO", 50)
            self.assertEqual(evolution(0), 0)
            weather[0] = 2  # WEATHER_RAIN
            self.assertEqual(evolution(0), species["GOODRA"])

    def test_silvally_memories(self):
        mon, value = self.ctx + 0x5000, self.ctx + 0x5200
        self.cpu.mem_write(mon, bytes(236))
        self.cpu.mem_write(mon + 4, struct.pack("<HHH", 3, 0, 781))
        self.cpu.mem_write(mon + 21, bytes([225]))
        self.cpu.mem_write(self.ctx + 0x2D40, struct.pack("<H", 781))
        self.cpu.mem_write(self.ctx + 0x2D67, bytes([225]))
        self.set32(self.ctx + 0x2DC0, 1 << 21)  # Gastro Acid
        for item, kind in zip([0, *range(584, 601), 583], [0, *range(1,9), *range(10,18), 23, 0]):
            with self.subTest(item=item):
                self.set32(value, item)
                self.call("SetBoxMonData", mon, 6, value)
                for key in (112, 176, 177):
                    self.assertEqual(self.call("GetBoxMonData", mon, key, 0), kind)
                self.cpu.mem_write(self.ctx + 0x2DB8, struct.pack("<H", item))
                self.assertEqual(self.call("ov11_02246D1C", self.ctx, 0), 225)
                for key in (27,28):
                    self.assertEqual(self.call("ov11_02243420", self.ctx, 0, key, 0), kind)

    def test_cries(self):
        sdat = soundArchive.SDAT(self.rom.getFileByName("data/sound/sound_data.sdat"))
        with ZipFile(Path(__file__).parent/"species/cries.zip") as assets:
            for entry in catalog():
                i = entry["dex"]+8
                self.assertEqual(sdat.banks[i][1].waveArchiveIDs,[i])
                sample = sdat.waveArchives[i][1].waves[0]
                with wave.open(io.BytesIO(assets.read(f'{entry["dex"]}.wav'))) as source:
                    self.assertEqual(sample.sampleRate,source.getframerate())
                    expected = source.readframes(source.getnframes()).translate(bytes(i^128 for i in range(256)))
                    self.assertEqual(bytes(sample.data[:len(expected)]),expected)

    def test_type_search_including_fairy(self):
        ov = self.rom.loadArm9Overlays([16])[16]
        self.cpu.mem_write(ov.ramAddress,bytes(ov.data))
        sprites = self.archive("resource/eng/zukan/zukan.narc")
        self.assertEqual(self.call("ov16_021E563C",23),18)
        cells = lz10.decompress(sprites[88])
        animations = lz10.decompress(sprites[89])
        self.assertEqual(struct.unpack_from("<H",cells,24)[0],19)
        self.assertEqual(struct.unpack_from("<2H",animations,24),(19,19))
        self.assertIn(b"Fairy\0", cells)
        self.assertIn(b"Fairy\0", animations)
        char_data = lz10.decompress(sprites[90])
        default = Path("files/resource/eng/zukan/zukan/narc_0090.NCGR").read_bytes()
        self.assertEqual(len(char_data),len(default)+384)
        self.assertEqual(char_data[48:len(default)],default[48:])
        members = self.archive("application/zukanlist/zkn_data/zukan_data.narc")
        personal = self.archive("poketool/personal/personal.narc")
        all_species = [species for species, in struct.iter_unpack("<H",members[11])]
        for slot,kind in zip((*range(27,44),58),(*range(9),*range(10,18),23)):
            results = [s for s, in struct.iter_unpack("<H",members[slot])]
            self.assertEqual(results,[s for s in all_species if kind in personal[s][6:8]])
        state, ui, settings = self.ctx+0x1000,self.ctx+0x1200,self.ctx+0x1600
        self.set32(ui+8,ui+0x100)
        self.set32(ui+0x100,settings)
        with self.intercept({"PlaySE": lambda:None}):
            for button, slot, kind in ((8,0,18),(1,1,11)):
                self.set32(state+0x84,button)
                self.call("ov16_021E2B08",state,ui)
                self.assertEqual(self.call("ov16_021DEC14",ui+0x100,slot),kind)
            self.call("ov16_021E081C",state,18)
            self.assertEqual(self.u32(state+0x64),1)
            self.set32(state+0x84,9)
            self.call("ov16_021E2B08",state,ui)
            self.assertEqual(self.call("ov16_021DEC14",ui+0x100,0),0)
            self.assertEqual(self.call("ov16_021DEC14",ui+0x100,1),11)
            self.set32(state+0x84,9)
            self.call("ov16_021E2B08",state,ui)
            self.assertEqual(self.call("ov16_021DEC14",ui+0x100,1),0)
        start, dest, count, scratch = self.ctx+0x2100,self.ctx+0x2300,self.ctx+0x2500,self.ctx+0x3000
        def load():
            file = self.cpu.reg_read(UC_ARM_REG_R1)
            size_out = self.cpu.reg_read(UC_ARM_REG_R2)
            blob = members[file+11]
            self.cpu.mem_write(scratch,bytes(blob))
            self.set32(size_out,len(blob)//2)
            self.cpu.reg_write(UC_ARM_REG_R0,scratch)
        def filtered(kind, candidates):
            self.cpu.mem_write(start,struct.pack("<"+"H"*len(candidates),*candidates))
            self.cpu.mem_write(0x023f0000,struct.pack("<3I",len(candidates),4,0))
            with self.intercept({"ov16_021DA184":load,"Heap_Free":lambda:None,
                                 "Pokedex_CheckMonCaughtFlag":lambda:self.cpu.reg_write(UC_ARM_REG_R0,1)}):
                self.call("ov16_021DA348",kind,dest,count,start)
            return [s for s, in struct.iter_unpack("<H",self.cpu.mem_read(dest,2*self.u32(count)))]
        fairy = filtered(18,[35,39,183,25,184,700+8])
        self.assertEqual(set(fairy),{35,39,183,184,708})
        self.assertEqual(set(filtered(11,fairy)),{183,184})  # Water/Fairy Marill and Azumarill.

    def test_native_dex_browser_full_roster(self):
        ov = self.rom.loadArm9Overlays([16])[16]
        self.cpu.mem_write(ov.ramAddress,bytes(ov.data))
        members = self.archive("application/zukanlist/zkn_data/zukan_data.narc")
        ids = list(struct.unpack("<905H",members[11]))
        self.assertEqual(ids,list(range(1,494))+list(range(502,914)))
        workspace,rows = self.ctx+0x4000, self.ctx+0x8000
        self.set32(self.ctx+4,workspace)
        self.cpu.mem_write(rows,bytes(members[11]))
        with self.intercept({"Pokedex_CheckMonCaughtFlag":lambda:self.cpu.reg_write(UC_ARM_REG_R0,1)}):
            self.call("ov16_021DA080",self.ctx+4,self.ctx+0x3000,rows,905,instruction_limit=500000)
        self.call("ov16_021DA0D8",self.ctx+4,rows,905,instruction_limit=500000)
        for index in (0,492,493,494,897,898,904):
            self.assertEqual(self.call("ov16_021D9EDC",self.ctx,index),index)
            row = self.call("ov16_021D9E08",self.ctx,index)
            self.assertEqual((self.u32(row),self.u32(row+4)),(ids[index],2))
            self.assertEqual(self.call("ov16_021D9D9C",self.ctx,ids[index]),index)
        self.set32(self.ctx+0xF6C,904)
        self.assertEqual(self.call("ov16_021D9DE8",self.ctx),913)
        self.call("ov16_021DA5C4",self.ctx+4,rows+0x1000,rows+0x1004)
        self.assertEqual((self.u32(rows+0x1000),self.u32(rows+0x1004)),(905,905))


if __name__=="__main__":
    unittest.main(verbosity=2)
