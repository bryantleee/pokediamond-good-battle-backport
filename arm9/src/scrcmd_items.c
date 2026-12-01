#include "global.h"

#include "bag.h"
#include "scrcmd.h"

extern BOOL sub_02054CB0(u16 item_id);

BOOL ScrCmd_GiveItem(struct ScriptContext *ctx) // 007B
{
    struct FieldSystem *fieldSystem = ctx->fieldSystem;

    u16 item_id = ScriptGetVar(ctx);
    u16 quantity = ScriptGetVar(ctx);
    u16 *item_was_added = ScriptGetVarPointer(ctx);
    struct Bag *bag = Save_Bag_Get(fieldSystem->saveData);

    *item_was_added = (u16)Bag_AddItem(bag, item_id, quantity, HEAP_ID_4);

    return FALSE;
}

BOOL ScrCmd_TakeItem(struct ScriptContext *ctx) // 007C
{
    struct FieldSystem *fieldSystem = ctx->fieldSystem;

    u16 item_id = ScriptGetVar(ctx);
    u16 quantity = ScriptGetVar(ctx);
    u16 *item_was_taken = ScriptGetVarPointer(ctx);
    struct Bag *bag = Save_Bag_Get(fieldSystem->saveData);

    *item_was_taken = (u16)Bag_TakeItem(bag, item_id, quantity, HEAP_ID_4);

    return FALSE;
}

BOOL ScrCmd_HasSpaceForItem(struct ScriptContext *ctx) // 007D
{
    struct FieldSystem *fieldSystem = ctx->fieldSystem;

    u16 item_id = ScriptGetVar(ctx);
    u16 quantity = ScriptGetVar(ctx);
    u16 *has_space = ScriptGetVarPointer(ctx);
    struct Bag *bag = Save_Bag_Get(fieldSystem->saveData);

    *has_space = (u16)Bag_HasSpaceForItem(bag, item_id, quantity, HEAP_ID_4);

    return FALSE;
}

BOOL ScrCmd_HasItem(struct ScriptContext *ctx) // 007E
{
    struct FieldSystem *fieldSystem = ctx->fieldSystem;

    u16 item_id = ScriptGetVar(ctx);
    u16 quantity = ScriptGetVar(ctx);
    u16 *has_item = ScriptGetVarPointer(ctx);
    struct Bag *bag = Save_Bag_Get(fieldSystem->saveData);

    *has_item = (u16)Bag_HasItem(bag, item_id, quantity, HEAP_ID_FIELD);

    return FALSE;
}

BOOL ScrCmd_ItemIdIsTMOrHM(struct ScriptContext *ctx) // 007F
{
    struct FieldSystem *fieldSystem = ctx->fieldSystem;

    u16 item_id = ScriptGetVar(ctx);
    u16 *is_tm_or_hm = ScriptGetVarPointer(ctx);

    *is_tm_or_hm = (u16)sub_02054CB0(item_id);

    return FALSE;
}

BOOL ScrCmd_GetItemPocketId(struct ScriptContext *ctx) // 0080
{
    struct FieldSystem *fieldSystem = ctx->fieldSystem;

    u16 item_id = ScriptGetVar(ctx);
    u16 *pocket = ScriptGetVarPointer(ctx);

    *pocket = (u16)GetItemAttr(item_id, ITEMATTR_POCKET, HEAP_ID_FIELD);

    return FALSE;
}

BOOL ScrCmd_Unk0081(struct ScriptContext *ctx) // 0081 - todo: DummyGiveItem?
{
#pragma unused(ctx)
    return FALSE;
}

BOOL ScrCmd_Unk0082(struct ScriptContext *ctx) // 0082 - todo: DummyHasItem?
{
#pragma unused(ctx)
    return FALSE;
}

#ifdef CFRU
#include "save_vars_flags.h"
#include "save_local_field_data.h"
#include "map_object.h"
#include "pokedex.h"
#include "pokemon_storage_system.h"
#include "cfru_partner.h"
#include "message_format.h"
#include "cfru_gimmick.h"
#include "cfru_party_items.h"
#include "script_pokemon_util.h"
#include "gf_rtc.h"
#include "math_util.h"
#include "itemtool.h"
#include "unk_02022504.h"

extern void *Save_Roamers_Get(SaveData *save);
extern void *FieldSysGetAttrAddr(FieldSystem *fieldSystem, int idx);
extern u8 *sub_0202AB4C(void *roamers);

void Cfru_RememberRepel(u8 steps) {
    SaveVarsFlags *vars = Save_VarsFlags_Get(sub_020225F8());
    u16 *item = Save_VarsFlags_GetVarAddr(vars, VAR_LAST_REPEL);
    switch (steps) {
    case 100: *item = ITEM_REPEL; break;
    case 200: *item = ITEM_SUPER_REPEL; break;
    case 250: *item = ITEM_MAX_REPEL; break;
    default: *item = ITEM_NONE; break;
    }
}

BOOL ScrCmd_CfruReuseRepel(ScriptContext *ctx) {
    SaveData *save = ctx->fieldSystem->saveData;
    u16 item = ScriptGetVar(ctx);
    u16 *applied = ScriptGetVarPointer(ctx);
    *applied = FALSE;
    if (item == ITEM_REPEL || item == ITEM_SUPER_REPEL || item == ITEM_MAX_REPEL) {
        u8 *steps = sub_0202AB4C(Save_Roamers_Get(save));
        if (*steps == 0 && Bag_TakeItem(Save_Bag_Get(save), item, 1, HEAP_ID_FIELD)) {
            *steps = (u8)GetItemAttr(item, ITEMATTR_HOLD_EFFECT_PARAM, HEAP_ID_FIELD);
            *applied = TRUE;
        }
    }
    return FALSE;
}

BOOL ScrCmd_CfruRadarTarget(ScriptContext *ctx) {
    u16 hundreds = ScriptGetVar(ctx);
    u16 tens = ScriptGetVar(ctx);
    u16 units = ScriptGetVar(ctx);
    u16 *species = ScriptGetVarPointer(ctx);
    u16 *level = ScriptGetVarPointer(ctx);
    u16 dex = (u16)(100 * hundreds + 10 * tens + units);
    *species = dex > 493 ? dex + 8 : dex;
    if (!Pokedex_GetNatDexFlag(Save_Pokedex_Get(ctx->fieldSystem->saveData))
        || dex > CFRU_NATIONAL_DEX_COUNT || (dex > 493 && !Cfru_HasExpandedSpecies(*species))) {
        *species = 0xffff;
        *level = 0;
    } else {
        Cfru_SetRadarTarget(*species);
        *level = Cfru_RadarSearchLevel(*species, FALSE);
    }
    return FALSE;
}

BOOL ScrCmd_CfruRaid(ScriptContext *ctx) {
    static const u16 bosses[][4] = {
        {SPECIES_SHINX, SPECIES_MACHOP, SPECIES_PSYDUCK, SPECIES_STUNKY},
        {SPECIES_LUXIO, SPECIES_HAUNTER, SPECIES_SNEASEL, SPECIES_GRAVELER},
        {SPECIES_ROSERADE, SPECIES_TOXICROAK, SPECIES_DRIFBLIM, SPECIES_BRONZONG},
        {SPECIES_LUCARIO, SPECIES_DRAPION, SPECIES_WEAVILE, SPECIES_MAGNEZONE},
        {SPECIES_GARCHOMP, SPECIES_TYRANITAR, SPECIES_GYARADOS, SPECIES_SNORLAX}
    };
    u16 stars = ScriptGetVar(ctx);
    u16 *boss = ScriptGetVarPointer(ctx);
    u16 *level = ScriptGetVarPointer(ctx);
    *boss = 0;
    BOOL regional = stars >= 10, reroll = stars >= 20;
    if (regional) stars -= reroll ? 20 : 10;
    Cfru_SelectRaidDen(0, 0, FALSE);
    if (stars < 1 || stars > (regional ? 6 : 5) || CountAlivePokemon(SaveArray_Party_Get(ctx->fieldSystem->saveData)) == 0) {
        Cfru_SetPendingRaid(0, 0);
        return FALSE;
    }
    RTCDate date;
    GF_RTC_CopyDate(&date);
    unsigned day = (unsigned)GF_RTC_GetDayOfYear(&date);
    if (regional) {
        if (reroll && !Bag_TakeItem(Save_Bag_Get(ctx->fieldSystem->saveData), ITEM_WISHING_PIECE, 1, HEAP_ID_FIELD)) {
            *boss = 0xffff;
            Cfru_SetPendingRaid(0, 0);
            return FALSE;
        }
        unsigned seed = day + 367u * ctx->fieldSystem->location->mapId + 131u * date.year;
        *boss = Cfru_SelectRaidDen(stars, seed, reroll);
        static const u8 levels[][2] = {{15,20}, {25,30}, {36,40}, {50,55}, {55,62}, {75,90}};
        *level = (u16)(levels[stars-1][0] + LCRandom() % (1 + levels[stars-1][1] - levels[stars-1][0]));
    } else {
        *boss = bosses[stars - 1][day % 4];
        *level = (u16)(stars * 10 + 5);
    }
    Cfru_SetPendingRaid(*boss, (u8)stars);
    return FALSE;
}
extern u16 LocalFieldData_GetBlackoutSpawn(LocalFieldData *localFieldData);
extern LocalFieldData *Save_LocalFieldData_Get(SaveData *save);

BOOL ScrCmd_CfruFieldOptions(ScriptContext *ctx) {
    int option = ScriptGetVar(ctx);
    if (option == 9) {
        *ScriptGetVarPointer(ctx) = (u16)Cfru_LeadFollowerEnabled();
        return FALSE;
    }
    int value = ScriptGetVar(ctx);
    if (option == 0) {
        PlayerAvatar *avatar = ctx->fieldSystem->playerAvatar;
        Cfru_SetWardrobe((unsigned int)value);
        u32 sprite = PlayerAvatar_GetSpriteByStateAndGender(PlayerAvatar_GetState(avatar), PlayerAvatar_GetGender(avatar));
        sub_02057634(PlayerAvatar_GetMapObject(avatar), sprite);
    } else if (option == 1) {
        Cfru_SetToolsFirst(value != 0);
    } else if (option == 2) {
        Cfru_SetDexStatsMode(value != 0);
    } else if (option == 3) {
        Cfru_SetWildDoubles(value != 0);
    } else if (option == 4) {
        Cfru_SetBlackoutSpawn(value ? LocalFieldData_GetBlackoutSpawn(Save_LocalFieldData_Get(ctx->fieldSystem->saveData)) : 0);
    } else if (option == 5) {
        Cfru_SetTravelPartner((unsigned int)value);
    } else if (option == 6) {
        Cfru_SetHideMoveHpBars(value != 0);
    } else if (option == 7) {
        Cfru_SetTrainerAppearance((unsigned int)value);
    } else if (option == 8) {
        Cfru_SetLeadFollowerEnabled(value != 0);
    }
    return FALSE;
}

BOOL ScrCmd_CfruFollowerGreeting(ScriptContext *ctx) {
    u16 *species = ScriptGetVarPointer(ctx);
    u16 *message = ScriptGetVarPointer(ctx);
    FieldSystem *field = ctx->fieldSystem;
    Pokemon *mon = Cfru_GetLeadFollowerMon(SaveArray_Party_Get(field->saveData));
    *species = SPECIES_NONE;
    *message = 0;
    if (!mon) return FALSE;

    MessageFormat **format = FieldSysGetAttrAddr(field, SCRIPTENV_MESSAGE_FORMAT);
    BufferBoxMonNickname(*format, 0, &mon->box);
    *species = (u16)GetMonData(mon, MON_DATA_SPECIES, NULL);
    if (GetMonData(mon, MON_DATA_STATUS, NULL))
        *message = 333;  /* unwell */
    else if (GetMonData(mon, MON_DATA_HP, NULL) * 4 <= GetMonData(mon, MON_DATA_MAX_HP, NULL))
        *message = 334;  /* tired */
    else if (GetMonData(mon, MON_DATA_FRIENDSHIP, NULL) >= 200)
        *message = 335;  /* affectionate */
    else
        *message = (u16)(336 + LCRandom() % 3);
    return FALSE;
}

BOOL ScrCmd_CfruMoveItem(ScriptContext *ctx) {
    int from = ScriptGetVar(ctx);
    int to = ScriptGetVar(ctx);
    u16 *result = ScriptGetVarPointer(ctx);
    *result = (u16)Cfru_SwapPartyItems(SaveArray_Party_Get(ctx->fieldSystem->saveData), from, to);
    return FALSE;
}

static BOOL sChoosingBoxMon;
static u16 sChosenBox, sChosenSlot;

int Cfru_SelectStorageCursor(u8 *ui, u32 buttons);
int Cfru_SelectStorageCursor(u8 *ui, u32 buttons) {
    if (!sChoosingBoxMon) return 0;
    if (buttons & 2) return 1;
    if (!(buttons & 1) || ui[0x0c] != 0) return 0;
    struct BoxPokemon *mon = *(struct BoxPokemon **)(ui + 8);
    if (!mon || !GetBoxMonData(mon, MON_DATA_SPECIES, NULL)) return 2;
    sChosenBox = (u16)PCStorage_GetActiveBox(*(struct PCStorage **)(ui + 0x120));
    sChosenSlot = ui[0x0f];
    return 1;
}

BOOL ScrCmd_CfruBoxSelection(ScriptContext *ctx) {
    int operation = ScriptGetVar(ctx);
    u16 *box = ScriptGetVarPointer(ctx);
    u16 *slot = ScriptGetVarPointer(ctx);
    u16 *species = ScriptGetVarPointer(ctx);
    u16 *level = ScriptGetVarPointer(ctx);
    if (operation == 0) {
        sChoosingBoxMon = TRUE;
        sChosenBox = sChosenSlot = 0xffff;
        return FALSE;
    }
    sChoosingBoxMon = FALSE;
    *box = sChosenBox;
    *slot = sChosenSlot;
    *species = *level = 0;
    if (*box >= NUM_BOXES || *slot >= MONS_PER_BOX) return FALSE;
    struct PCStorage *pc = SaveArray_PCStorage_Get(ctx->fieldSystem->saveData);
    struct BoxPokemon *mon = PCStorage_GetMonByIndexPair(pc, *box, *slot);
    if (GetBoxMonData(mon, MON_DATA_IS_EGG, NULL)) return FALSE;
    *species = (u16)GetBoxMonData(mon, MON_DATA_SPECIES, NULL);
    *level = (u16)GetBoxMonData(mon, MON_DATA_LEVEL, NULL);
    if (operation == 2 && *species && Pokedex_GetNatDexFlag(Save_Pokedex_Get(ctx->fieldSystem->saveData))) {
        Cfru_SetRadarTarget(*species);
        *level = Cfru_RadarSearchLevel(*species, FALSE);
    } else if (operation == 2) *species = 0;
    return FALSE;
}

BOOL ScrCmd_CfruFusion(ScriptContext *ctx) {
    u16 choice = ScriptGetVar(ctx);
    u16 *result = ScriptGetVarPointer(ctx);
    *result = (u16)Cfru_FuseParty(SaveArray_Party_Get(ctx->fieldSystem->saveData), choice);
    return FALSE;
}
#endif
