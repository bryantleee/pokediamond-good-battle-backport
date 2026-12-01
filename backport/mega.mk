$(NITROFS_ROOT)poketool/pokegra/otherpoke.narc: files/poketool/pokegra/otherpoke.narc backport/mega/graphics.py backport/mega/sprites.zip | tools
	@mkdir -p $(dir $@)
	python3 backport/mega/graphics.py $(KNARC) $< $@

CFRU_STONE_BANKS := $(addprefix $(BUILD_DIR)/messages/,$(addsuffix .bin,0344 0345 0346 0347))
CFRU_MESSAGES += $(CFRU_STONE_BANKS)
$(NITROFS_ROOT)msgdata/msg.narc: $(CFRU_STONE_BANKS)
$(addprefix $(BUILD_DIR)/messages/,$(addsuffix .gmm,0324 0343 0344 0345 0346 0347)): backport/mega/messages.py backport/mega/items.inc

$(BUILD_DIR)/waza_tbl.json $(NITROFS_ROOT)battle/skill/waza_seq.narc: backport/gimmicks/moves.py backport/gimmicks/gmax.json backport/gimmicks/signatures.csv
$(addprefix $(BUILD_DIR)/messages/,$(addsuffix .gmm,0000 0587 0588 0589)): backport/gimmicks/moves.py backport/gimmicks/gmax.json backport/gimmicks/signatures.csv

CFRU_MESSAGES += $(BUILD_DIR)/messages/0624.bin
$(NITROFS_ROOT)msgdata/msg.narc: $(BUILD_DIR)/messages/0624.bin
$(BUILD_DIR)/messages/0624.gmm: backport/mega/0624.gmm
	@mkdir -p $(dir $@)
	cp $< $@
$(BUILD_DIR)/personal.json $(BUILD_DIR)/wotbl.json: backport/mega/regional.py backport/mega/alternate.py backport/mega/regional.jsonl
$(NITROFS_ROOT)poketool/icongra/poke_icon.narc: backport/mega/regional_icons.zip

CFRU_TRADE_BANKS := $(addprefix $(BUILD_DIR)/messages/,$(addsuffix .bin,0316 0591))
CFRU_MESSAGES += $(CFRU_TRADE_BANKS)
$(NITROFS_ROOT)msgdata/msg.narc: $(CFRU_TRADE_BANKS)
$(BUILD_DIR)/messages/0316.gmm: backport/messages/0316_trade.json
$(BUILD_DIR)/messages/0591.gmm: backport/messages/0591_trade.json
