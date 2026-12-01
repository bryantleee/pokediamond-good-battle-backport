CFRU_SPECIES_DATA := backport/species/shapes.csv backport/species/species.jsonl backport/species/data.py backport/species/hisui_moves.py backport/species/hisui_moves.json
$(BUILD_DIR)/personal.json $(BUILD_DIR)/wotbl.json $(BUILD_DIR)/messages/0362.gmm $(BUILD_DIR)/messages/0363.gmm $(addprefix $(BUILD_DIR)/messages/,$(addsuffix .gmm,0615 0616 0619 0620 0621)): $(CFRU_SPECIES_DATA)

$(BUILD_DIR)/personal.json: include/constants/abilities.h include/constants/items.h
$(BUILD_DIR)/wotbl.json: backport/new_moves.py backport/new_moves.json

CFRU_SPECIES_RESOURCES := application/zukanlist/zkn_data/zukan_data.narc poketool/pokefoot/pokefoot.narc poketool/personal/evo.narc poketool/personal/pms.narc poketool/icongra/poke_icon.narc poketool/pokegra/pokegra.narc poketool/pokegra/height.narc poketool/pokeanm/pokeanm.narc poketool/pokegra/poke_shadow.narc poketool/pokegra/poke_shadow_ofx.narc poketool/pokegra/poke_yofs.narc
$(NITROFS_ROOT)application/zukanlist/zkn_data/zukan_data.narc: $(BUILD_DIR)/personal.json
$(NITROFS_ROOT)poketool/pokefoot/pokefoot.narc: backport/species/footprints.bin files/poketool/pokefoot/pokefoot/narc_0003.NCGR
$(addprefix $(NITROFS_ROOT),$(CFRU_SPECIES_RESOURCES)): $(NITROFS_ROOT)%: files/% backport/species/resources.py $(CFRU_SPECIES_DATA) backport/mega/graphics.py backport/species/sprites.zip backport/new_moves.json backport/battle_items.inc include/constants/items.h include/constants/pokemon.h
	@mkdir -p $(dir $@)
	python3 backport/species/resources.py $(@F:.narc=) $< $@ $(filter %/personal.json,$^)
$(NITROFS_ROOT)data/sound/sound_data.sdat: files/data/sound/sound_data.sdat backport/species/sound.py backport/species/cries.zip
	@mkdir -p $(dir $@)
	python3 backport/species/sound.py $< $@

CFRU_DEX_SPRITES := $(addprefix $(BUILD_DIR)/dex_badge/,0088.NCER 0089.NANR 0090.NCGR)
$(CFRU_DEX_SPRITES) &: backport/species/dex_badge.py backport/graphics/0279_fairy.NCGR $(addprefix files/resource/eng/zukan/zukan/narc_,0013.NCLR 0088.NCER 0089.NANR 0090.NCGR)
	python3 backport/species/dex_badge.py files/resource/eng/zukan/zukan backport/graphics/0279_fairy.NCGR $(dir $@)
$(BUILD_DIR)/dex_badge/0088.bin: $(BUILD_DIR)/dex_badge/0088.NCER
	$(NTRCOMP) -l2 -s -A4 -o $@ $<
$(BUILD_DIR)/dex_badge/0089.bin: $(BUILD_DIR)/dex_badge/0089.NANR
	$(NTRCOMP) -l2 -s -A4 -o $@ $<
$(BUILD_DIR)/dex_badge/0090.bin: $(BUILD_DIR)/dex_badge/0090.NCGR
	$(NTRCOMP) -l2 -s -A4 -o $@ $<
$(NITROFS_ROOT)resource/eng/zukan/zukan.narc: files/resource/eng/zukan/zukan.narc $(addprefix $(BUILD_DIR)/dex_badge/,0088.bin 0089.bin 0090.bin) backport/archive.py
	@mkdir -p $(dir $@)
	python3 backport/archive.py $(KNARC) $< $@ $(filter %.bin,$^)
