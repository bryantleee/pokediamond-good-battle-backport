#ifdef CFRU
#include "global.h"
#include "bg_window.h"
#include "cfru_ability_popup.h"
#include "cfru_mega.h"
#include "font.h"
#include "msgdata.h"
#include "text.h"

extern const u32 gCfruBattleContextSize;
extern BgConfig *ov11_0222FF68(void *system);
extern Window *ov11_0222FF6C(void *system, int slot);

static CfruAbilityPopup *Popup(void *ctx) {
    CfruMegaState *state = (CfruMegaState *)((u8 *)ctx + gCfruBattleContextSize - sizeof(CfruMegaState));
    return &state->abilityPopup;
}

void Cfru_QueueScriptAbility(void *context, int archive, int script) {
    if (archive != NARC_BATTLE_SKILL_SUB_SEQ) return;
    const u8 *ctx = context;
    int battler;
    switch (script) {
    case 177: case 183: case 184: case 185: case 186: case 187:
    case 190: case 194: case 195: case 196: case 197: case 252:
        battler = *(const int *)(ctx + 0x118);
        break;
    case 178: case 179: case 181: case 182: case 188: case 189: case 193:
        battler = *(const int *)(ctx + 0x6C);
        break;
    default: return;
    }
    if ((unsigned)battler < 4) {
        Cfru_QueueAbilityPopup(context, battler, ctx[0x2D67 + 0xC0 * battler]);
    }
}

void Cfru_QueueAbilityPopup(void *context, int battler, int ability) {
    if ((unsigned)battler >= 4 || !ability) return;
    const u8 *mon = (const u8 *)context + 0x2D40 + 0xC0 * battler;
    u16 species = *(u16 *)mon;
    if (!species) return;
    int message = Cfru_BattleAbilityName(context,battler,ability);
    CfruAbilityPopup *popup = Popup(context);
    if ((popup->frames || popup->cooldown) && popup->active.battler == battler
        && popup->active.species == species && popup->active.ability == message) return;
    for (int i = 0; i < popup->count; ++i) {
        if (popup->entries[i].battler == battler && popup->entries[i].ability == message) return;
    }
    if (popup->count == NELEMS(popup->entries)) return;
    CfruAbilityNotice *entry = &popup->entries[popup->count++];
    entry->battler = (u8)battler;
    entry->ability = (u16)message;
    entry->species = species;
    MI_CpuCopy16(mon + 0x36, entry->name, sizeof(entry->name));
    entry->name[10] = 0xFFFF;
}

int Cfru_BattleAbilityName(void *context, int battler, int ability) {
    if ((unsigned)battler < 4) {
        const u8 *mon = (const u8 *)context + 0x2D40 + 0xC0 * battler;
        if (mon[0x27] == ability) return Cfru_RawBattleAbility(context,battler);
    }
    return ability;
}

static void CopyBackground(CfruAbilityPopup *popup, BgConfig *bg, BOOL restore) {
    u16 *tilemap = GetBgTilemapBuffer(bg, 1);
    for (int row = 0; row < 4; ++row) {
        u16 *map = tilemap + (popup->y + row) * 32 + popup->x;
        u16 *saved = &popup->background[16 * row];
        if (restore) MI_CpuCopy16(saved, map, 2 * popup->width);
        else MI_CpuCopy16(map, saved, 2 * popup->width);
    }
    if (restore) ScheduleBgTilemapBufferTransfer(bg, 1);
}

void Cfru_UpdateAbilityPopup(void *system, void *context) {
    CfruAbilityPopup *popup = Popup(context);
    if (popup->cooldown) --popup->cooldown;
    if (!popup->frames && !popup->count) return;
    BgConfig *bg = ov11_0222FF68(system);
    if (!bg || !GetBgTilemapBuffer(bg, 1)) return;
    if (popup->frames && --popup->frames) return;
    if (popup->width) {
        CopyBackground(popup, bg, TRUE);
        popup->width = 0;
        popup->cooldown = 100;
    }
    if (!popup->count || *(int *)((u8 *)context + 8) >= 41) return;
    popup->active = popup->entries[0];
    for (int i = 1; i < popup->count; ++i) popup->entries[i-1] = popup->entries[i];
    --popup->count;

    Window *chat = ov11_0222FF6C(system, 0);
    if (!chat || !WindowIsInUse(chat)) return;
    String *name = String_New(12, HEAP_ID_5);
    CopyU16ArrayToStringN(name, popup->active.name, 11);
    if (!StringGetLength(name) || !popup->active.name[0]) {
        String_Delete(name);
        name = GetSpeciesName(popup->active.species, HEAP_ID_5);
    }
    String *ability = ReadMsgData_NewNarc_NewString(NARC_MSGDATA_MSG, 552, popup->active.ability, HEAP_ID_5);
    int nameWidth = (int)FontID_String_GetWidthMultiline(0, name, 0);
    int abilityWidth = (int)FontID_String_GetWidthMultiline(0, ability, 0);
    int width = ((nameWidth > abilityWidth ? nameWidth : abilityWidth) + 19) / 8;
    if (width > 16) width = 16;
    if (width < 8) width = 8;
    popup->width = (u8)width;
    popup->x = (u8)((popup->active.battler & 1) ? 0 : 32 - width);
    popup->y = (u8)((popup->active.battler & 1) ? 8 : 7);
    CopyBackground(popup, bg, FALSE);

    // BG1 tiles 31–138 hold the retail dialogue. The panel uses the following
    // 64 tiles and the same fixed font palette. The transient Window owns only
    // the CPU pixel buffer; the VRAM tiles remain until the tilemap is restored.
    Window panel;
    InitWindow(&panel);
    AddWindowParameterized(bg, &panel, 1, popup->x, popup->y, (u8)width, 4, chat->paletteNum, 139);
    FillWindowPixelBuffer(&panel, 1);
    FillWindowPixelRect(&panel, 15, 1, 1, (u16)(width * 8 - 2), 29);
    FillWindowPixelRect(&panel, 2, 1, 30, (u16)(width * 8 - 2), 1);
    AddTextPrinterParameterized2(&panel, 0, name, 5, 0, TEXT_SPEED_NOTRANSFER, MAKE_TEXT_COLOR(3, 2, 15), NULL);
    AddTextPrinterParameterized2(&panel, 0, ability, 5, 14, TEXT_SPEED_NOTRANSFER, MAKE_TEXT_COLOR(1, 2, 15), NULL);
    CopyWindowToVram(&panel);
    RemoveWindow(&panel);
    String_Delete(ability);
    String_Delete(name);
    popup->frames = 72;
}
#endif
