CFRU_FIELD_BANKS := $(addprefix $(BUILD_DIR)/field/,0063.bin 0205.bin 0980.bin)
$(BUILD_DIR)/field/%.o: backport/field/%.s backport/field/common.inc
	@mkdir -p $(dir $@)
	$(CROSS)as -o $@ $<

$(BUILD_DIR)/field/%.code: $(BUILD_DIR)/field/%.o
	$(OBJCOPY) -O binary -j .data $< $@

$(BUILD_DIR)/field/0063.o: files/fielddata/script/scr_seq_release/narc_0063.bin
$(BUILD_DIR)/field/0063.bin: $(BUILD_DIR)/field/0063.code
	cp $< $@

$(BUILD_DIR)/field/0205_repel.bank: files/fielddata/script/scr_seq_release/narc_0205.bin $(BUILD_DIR)/field/0205_repel.code backport/field_script.py
	python3 backport/field_script.py $< $(word 2,$^) 32 $@

$(BUILD_DIR)/field/0205_tools.bank: $(BUILD_DIR)/field/0205_repel.bank $(BUILD_DIR)/field/0205_tools.code backport/field_script.py
	python3 backport/field_script.py $< $(word 2,$^) 50 $@ --append

$(BUILD_DIR)/field/0205.bin: $(BUILD_DIR)/field/0205_tools.bank $(BUILD_DIR)/field/0205_follower.code backport/field_script.py
	python3 backport/field_script.py $< $(word 2,$^) 51 $@ --append

$(BUILD_DIR)/field/0980.bin: files/fielddata/script/scr_seq_release/narc_0980.bin $(BUILD_DIR)/field/0980_pc.code backport/field_script.py
	python3 backport/field_script.py $< $(word 2,$^) 2 $@

$(NITROFS_ROOT)fielddata/script/scr_seq_release.narc: files/fielddata/script/scr_seq_release.narc $(CFRU_FIELD_BANKS) backport/archive.py
	@mkdir -p $(dir $@)
	python3 backport/archive.py $(KNARC) $< $@ $(CFRU_FIELD_BANKS)

$(addprefix $(BUILD_DIR)/messages/,$(addsuffix .gmm,0343 0344 0345 0346 0347)): backport/battle_items.inc backport/battle_items.py

$(NITROFS_ROOT)itemtool/itemdata/item_icon.narc: files/itemtool/itemdata/item_icon.narc backport/item_icons.py backport/graphics/item_icons.zip
	@mkdir -p $(dir $@)
	python3 backport/item_icons.py $(KNARC) $< $@

$(NITROFS_ROOT)poketool/trainer/trdata.narc: files/poketool/trainer/trdata.narc backport/frontier/0850_spreads.bin backport/raids/0851_dens.bin backport/archive.py
	@mkdir -p $(dir $@)
	python3 backport/archive.py $(KNARC) $< $@ $(filter %.bin,$^)

CFRU_MUGSHOT_PALETTES := $(addprefix $(BUILD_DIR)/mugshots/,$(addsuffix _mugshot.bin,0026 0027 0028 0029 0030))
$(CFRU_MUGSHOT_PALETTES) &: files/graphic/field_encounteffect/narc_0011.NCLR backport/field/mugshots.py
	@mkdir -p $(dir $@)
	python3 backport/field/mugshots.py $< $(dir $@)
$(NITROFS_ROOT)graphic/field_encounteffect.narc: files/graphic/field_encounteffect.narc $(CFRU_MUGSHOT_PALETTES) backport/archive.py
	@mkdir -p $(dir $@)
	python3 backport/archive.py $(KNARC) $< $@ $(CFRU_MUGSHOT_PALETTES)

CFRU_LAYER_MAPS := $(patsubst backport/field/%_layers.json,$(BUILD_DIR)/field/%_layers.bin,$(wildcard backport/field/*_layers.json))
$(BUILD_DIR)/field/%_layers.bin: files/fielddata/land_data/land_data_release/narc_%.bin backport/field/%_layers.json backport/field/map_layers.py
	@mkdir -p $(dir $@)
	python3 backport/field/map_layers.py $< $(word 2,$^) $@

$(NITROFS_ROOT)fielddata/land_data/land_data_release.narc: files/fielddata/land_data/land_data_release.narc $(CFRU_LAYER_MAPS) backport/archive.py
	@mkdir -p $(dir $@)
	python3 backport/archive.py $(KNARC) $< $@ $(CFRU_LAYER_MAPS)

$(NITROFS_ROOT)data/mmodel/mmodel.narc: files/data/mmodel/mmodel.narc backport/followers/resources.py backport/followers/walk_cycles.zip
	python3 backport/followers/resources.py $< $@
