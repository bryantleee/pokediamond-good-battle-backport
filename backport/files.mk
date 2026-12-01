# Keep NitroFS paths and file IDs identical across builds. Stage the archives
# under a separate host root so the stock and enhanced data can coexist.
ROM_CAPACITY := 1G
NITROFS_ROOT := $(BUILD_DIR)/files/
CFRU_FILES := $(addprefix $(NITROFS_ROOT),$(NITROFS_FILES))
CFRU_PERSONAL := $(NITROFS_ROOT)poketool/personal/personal.narc
CFRU_MOVES := $(NITROFS_ROOT)poketool/waza/waza_tbl.narc

$(ROM): $(CFRU_FILES)

$(NITROFS_ROOT)%: files/%
	@mkdir -p $(dir $@)
	@cp $< $@

$(BUILD_DIR)/waza_tbl.json: files/poketool/waza/waza_tbl.json backport/moves.csv backport/records.py backport/new_moves.json backport/new_moves.py
	@mkdir -p $(dir $@)
	python3 backport/records.py $< backport/moves.csv $@

$(BUILD_DIR)/personal.json: files/poketool/personal/personal.json backport/species.csv backport/records.py
	@mkdir -p $(dir $@)
	python3 backport/records.py $< backport/species.csv $@

CFRU_LEARNSETS := $(NITROFS_ROOT)poketool/personal/wotbl.narc
$(BUILD_DIR)/wotbl.json: files/poketool/personal/wotbl.json backport/hisui_learnsets.csv backport/learnsets.csv backport/learnsets.py
	@mkdir -p $(dir $@)
	python3 backport/learnsets.py $@

$(CFRU_LEARNSETS): $(BUILD_DIR)/wotbl.json backport/learnsets.json.txt include/pokemon.h
$(CFRU_MOVES): $(BUILD_DIR)/waza_tbl.json files/poketool/waza/waza_tbl.json.txt include/move_data.h
$(CFRU_PERSONAL): $(BUILD_DIR)/personal.json files/poketool/personal/personal.json.txt include/pokemon.h include/constants/abilities.h include/constants/items.h
CFRU_ITEMS := $(NITROFS_ROOT)itemtool/itemdata/item_data.narc
$(BUILD_DIR)/item_data.json: files/itemtool/itemdata/item_data.json backport/items.csv backport/records.py
	@mkdir -p $(dir $@)
	python3 backport/records.py $< backport/items.csv $@
$(CFRU_ITEMS): $(BUILD_DIR)/item_data.json files/itemtool/itemdata/item_data.json.txt include/itemtool.h include/constants/items.h
CFRU_BERRIES := $(NITROFS_ROOT)itemtool/itemdata/nuts_data.narc
$(BUILD_DIR)/nuts_data.json: files/itemtool/itemdata/nuts_data.json backport/records.py
	@mkdir -p $(dir $@)
	python3 backport/records.py $< /dev/null $@
$(CFRU_BERRIES): $(BUILD_DIR)/nuts_data.json files/itemtool/itemdata/nuts_data.json.txt include/nutdata.h include/constants/items.h

$(CFRU_MOVES) $(CFRU_PERSONAL) $(CFRU_LEARNSETS) $(CFRU_ITEMS) $(CFRU_BERRIES): include/constants/battle.h include/constants/moves.h include/constants/pokemon.h | tools
	@mkdir -p $(dir $@)
	$(JSONPROC) $(filter %.json,$^) $(filter %.txt,$^) $(BUILD_DIR)/$(@F:.narc=.c)
	$(CC) $(MWCFLAGS) -DCFRU -c -o $(BUILD_DIR)/$(@F:.narc=.o) $(BUILD_DIR)/$(@F:.narc=.c)
	$(O2NARC) -i $(BUILD_DIR)/$(@F:.narc=.o) $@

# Override individual battle scripts using Diamond's native 32-bit VM words.
CFRU_SCRIPT_SOURCES := $(wildcard backport/scripts/*/*.s)
CFRU_SCRIPTS := $(patsubst backport/scripts/%.s,$(BUILD_DIR)/scripts/%.bin,$(CFRU_SCRIPT_SOURCES))

$(BUILD_DIR)/scripts/move_ids.inc: backport/new_moves.py backport/new_moves.json
	@mkdir -p $(dir $@)
	python3 $< $@ --asm-ids

$(BUILD_DIR)/scripts/%.o: backport/scripts/%.s $(BUILD_DIR)/scripts/move_ids.inc
	@mkdir -p $(dir $@)
	$(CROSS)as -I $(BUILD_DIR)/scripts --MD $(@:.o=.d) -o $@ $<

$(BUILD_DIR)/scripts/%.bin: $(BUILD_DIR)/scripts/%.o
	$(OBJCOPY) -O binary -j .data $< $@

CFRU_POWDER := $(addprefix $(BUILD_DIR)/scripts/waza_seq/,$(addsuffix _powder.bin,0077 0078 0079 0147 0178))
$(CFRU_POWDER): $(BUILD_DIR)/scripts/powder.bin
	@mkdir -p $(dir $@)
	@cp $< $@

-include $(CFRU_SCRIPTS:.bin=.d) $(BUILD_DIR)/scripts/powder.d
$(NITROFS_ROOT)battle/skill/waza_seq.narc: $(CFRU_POWDER) $(filter $(BUILD_DIR)/scripts/waza_seq/%,$(CFRU_SCRIPTS)) backport/new_moves.json backport/new_moves.py files/poketool/waza/waza_tbl.json

$(NITROFS_ROOT)battle/skill/be_seq.narc: $(filter $(BUILD_DIR)/scripts/be_seq/%,$(CFRU_SCRIPTS))
$(NITROFS_ROOT)battle/skill/sub_seq.narc: $(filter $(BUILD_DIR)/scripts/sub_seq/%,$(CFRU_SCRIPTS))

$(addprefix $(NITROFS_ROOT)battle/skill/,be_seq.narc sub_seq.narc waza_seq.narc): $(NITROFS_ROOT)%: files/% backport/archive.py
	@mkdir -p $(dir $@)
	python3 backport/archive.py $(KNARC) $< $@ $(filter %.bin,$^)

$(NITROFS_ROOT)wazaeffect/we.arc: files/wazaeffect/we.arc backport/animations.py backport/animations/sequences.json backport/new_moves.json backport/gimmicks/moves.py backport/gimmicks/gmax.json
	@mkdir -p $(dir $@)
	python3 backport/animations.py moves $(KNARC) $< $@

$(NITROFS_ROOT)battle/graphic/batt_bg.narc: files/battle/graphic/batt_bg.narc backport/terrain_graphics.py $(wildcard backport/graphics/terrain/*.png)
	@mkdir -p $(dir $@)
	python3 backport/terrain_graphics.py $(KNARC) $< $@

$(NITROFS_ROOT)wazaeffect/effectdata/waza_particle.narc: files/wazaeffect/effectdata/waza_particle.narc backport/animations.py $(wildcard backport/animations/particles/*.spa)
	@mkdir -p $(dir $@)
	python3 backport/animations.py particles $(KNARC) $< $@

CFRU_BADGE := $(BUILD_DIR)/graphics/0279_fairy.bin
$(CFRU_BADGE): backport/graphics/0279_fairy.NCGR
	@mkdir -p $(dir $@)
	$(NTRCOMP) -l2 -s -A4 -o $@ $<

CFRU_TRAINER_DIR := $(BUILD_DIR)/graphics/trainers
CFRU_TRAINER_STATIC := $(addprefix $(CFRU_TRAINER_DIR)/,0016_Brendan.bin 0017_Brendan.bin 0018_May.bin 0019_May.bin)
CFRU_TRAINER_THROW := $(addprefix $(CFRU_TRAINER_DIR)/,0280_Brendan.bin 0281_May.bin 0282_Brendan.bin 0283_May.bin)
CFRU_TRAINER_TILES := $(addprefix $(CFRU_TRAINER_DIR)/,0280_Brendan.NCGR 0281_May.NCGR)
$(CFRU_TRAINER_STATIC) $(filter %82_Brendan.bin %83_May.bin,$(CFRU_TRAINER_THROW)) $(CFRU_TRAINER_TILES) &: backport/trainer_sprites.py backport/mega/graphics.py $(wildcard backport/graphics/trainers/*.png) files/poketool/trgra/trbgra.narc files/battle/graphic/batt_obj.narc
	@mkdir -p $(CFRU_TRAINER_DIR)
	python3 backport/trainer_sprites.py backport/graphics/trainers $(CFRU_TRAINER_DIR)

$(filter %80_Brendan.bin %81_May.bin,$(CFRU_TRAINER_THROW)): %.bin: %.NCGR
	$(NTRCOMP) -l2 -s -A4 -o $@ $<

$(NITROFS_ROOT)poketool/trgra/trbgra.narc: files/poketool/trgra/trbgra.narc $(CFRU_TRAINER_STATIC) backport/archive.py
	@mkdir -p $(dir $@)
	python3 backport/archive.py $(KNARC) $< $@ $(CFRU_TRAINER_STATIC)

$(NITROFS_ROOT)battle/graphic/batt_obj.narc: files/battle/graphic/batt_obj.narc $(CFRU_BADGE) $(CFRU_TRAINER_THROW) backport/archive.py
	@mkdir -p $(dir $@)
	python3 backport/archive.py $(KNARC) $< $@ $(CFRU_BADGE) $(CFRU_TRAINER_THROW)

CFRU_MESSAGES := $(addprefix $(BUILD_DIR)/messages/,$(addsuffix .bin,0000 0015 0072 0128 0199 0402 0500 0324 0343 0362 0363 0372 0373 0552 0553 0554 0558 0565 0587 0588 0589 0614 0615 0616 0619 0620 0621))
$(addprefix $(BUILD_DIR)/messages/,$(addsuffix .gmm,0042 0058 0060 0419)): $(BUILD_DIR)/messages/%.gmm: backport/messages/%_tms.json
$(BUILD_DIR)/messages/0015.gmm: backport/messages/0015_storage.json
$(BUILD_DIR)/messages/0072.gmm: backport/messages/0072_fossils.json
$(BUILD_DIR)/messages/0128.gmm: backport/messages/0128_marsh.json
$(BUILD_DIR)/messages/0199.gmm: backport/messages/0199_repel.json
$(BUILD_DIR)/messages/0372.gmm: backport/messages/0372_berry_desc.json
$(BUILD_DIR)/messages/0373.gmm: backport/messages/0373_berry_names.json
$(BUILD_DIR)/messages/0402.gmm: backport/messages/0402_party.json
$(BUILD_DIR)/messages/0500.gmm: backport/messages/0500_pc.json
$(BUILD_DIR)/messages/0324.gmm: backport/messages/0324_battle.json
$(BUILD_DIR)/messages/0343.gmm: backport/messages/0343_items.json
$(BUILD_DIR)/messages/0552.gmm: backport/messages/0552_abilities.json
$(BUILD_DIR)/messages/0553.gmm: backport/messages/0553_abilities_upper.json
$(BUILD_DIR)/messages/0554.gmm: backport/messages/0554_ability_descriptions.json
$(BUILD_DIR)/messages/0558.gmm: backport/messages/0558_trainer_slides.json
$(BUILD_DIR)/messages/0565.gmm: backport/messages/0565_types.json
$(BUILD_DIR)/messages/0614.gmm: backport/messages/0614_dex.json
$(BUILD_DIR)/messages/0587.gmm: backport/messages/0587_moves.json
$(BUILD_DIR)/messages/%.gmm: files/msgdata/msg/narc_%.gmm backport/messages.py backport/new_moves.py backport/new_moves.json
	@mkdir -p $(dir $@)
	python3 backport/messages.py $< $@ $(filter backport/messages/%.json,$^)

$(BUILD_DIR)/messages/%.bin: $(BUILD_DIR)/messages/%.gmm charmap.txt | tools
	$(MSGENC) -e -c charmap.txt --gmm $< $@

$(NITROFS_ROOT)msgdata/msg.narc: files/msgdata/msg.narc $(CFRU_MESSAGES) backport/archive.py
	@mkdir -p $(dir $@)
	python3 backport/archive.py $(KNARC) $< $@ $(CFRU_MESSAGES)

$(BUILD_DIR)/personal.json: backport/machines.py backport/machines.csv backport/machines.inc backport/species/hisui_moves.json
$(BUILD_DIR)/wotbl.json: backport/species/hisui_moves.py backport/species/hisui_moves.json
$(addprefix $(BUILD_DIR)/messages/,$(addsuffix .gmm,0343 0344 0345 0346 0347)): backport/machines.py backport/machines.inc

include backport/mega.mk

include backport/field.mk

include backport/species.mk
