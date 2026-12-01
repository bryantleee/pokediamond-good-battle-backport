#ifdef CFRU
#include "cfru_field_icon.h"
#include "MI_memory.h"
#include "NNS_g2d.h"
#include "gf_gfx_loader.h"
#include "itemtool.h"
#include "pokemon_storage_system.h"
#include "constants/charcode.h"
#include "mmap.h"

/* Tile space immediately before the native field dialogue at tile 813. */
enum { BG = 3, TILE = 797, X = 2, Y = 13 };
static struct {
    BgConfig *bg;
    int paletteSlot;
    u16 tiles[16];
    u16 palette[16];
    u32 pixels[128];
} sIcon;
static u16 sFormattedItem[2];

void Cfru_BufferFieldItem(u32 slot, u16 item) {
    if (slot < NELEMS(sFormattedItem)) sFormattedItem[slot] = item;
}

void Cfru_CloseFieldItem(FieldSystem *field) {
    if (!sIcon.bg) return;
    if (sIcon.bg == field->bgConfig) {
        u16 *map = GetBgTilemapBuffer(sIcon.bg, BG);
        for (int row = 0; row < 4; ++row)
            MI_CpuCopy16(&sIcon.tiles[row * 4], &map[(Y + row) * 32 + X], 8);
        BG_LoadCharTilesData(sIcon.bg, BG, sIcon.pixels, sizeof(sIcon.pixels), TILE);
        BG_LoadPlttData(GF_PAL_LOCATION_MAIN_BG, sIcon.palette, 32, (enum GFPalSlotOffset)(sIcon.paletteSlot * 32));
        BgCommitTilemapBufferToVram(sIcon.bg, BG);
    }
    sIcon.bg = NULL;
}

static u16 ObtainedItem(u16 bank, unsigned message) {
    if (bank != 199) return 0;
    switch (message) {
    case 25: case 80: case 81: return sFormattedItem[0];
    case 28: case 29: case 30: return sFormattedItem[1];
    case 210: return ITEM_RARE_CANDY;
    case 287: return sFormattedItem[0];
    default: return 0;
    }
}

void Cfru_AppendFieldItemDescription(String *text, MsgData *bank, unsigned message) {
    u16 item = ObtainedItem(bank->file_id, message);
    if (!item || Cfru_ItemDescriptionSeen(item, FALSE)) return;
    String *desc = String_New(256, HEAP_ID_FIELD);
    if (!desc) return;
    GetItemDescIntoString(desc, item, HEAP_ID_FIELD);
    if (desc->size && text->size + desc->size + 1 < text->maxsize) {
        const u16 waitAndClear = 0x25bc;
        int line = 0;
        StrAddChar(text, waitAndClear);
        for (unsigned i = 0; i < desc->size; ++i) {
            u16 glyph = desc->data[i];
            if (glyph == CHAR_LF && (++line % 2) == 0) glyph = waitAndClear;
            StrAddChar(text, glyph);
        }
        Cfru_ItemDescriptionSeen(item, TRUE);
    }
    String_Delete(desc);
}

static int AvailablePalette(const BgConfig *config) {
    // Dialogue frames and text reserve the high slots, even before the next page is drawn.
    u16 used = 0xfc01;
    for (int layer = 0; layer < GF_BG_LYR_MAIN_CNT; ++layer) {
        const Background *bg = &config->bgs[layer];
        const u16 *tiles = bg->tilemapBuffer;
        if (!tiles || bg->mode != GF_BG_TYPE_TEXT || bg->colorMode != GF_BG_CLR_4BPP) continue;
        for (unsigned i = 0; i < bg->bufferSize / sizeof(*tiles); ++i) used |= 1 << (tiles[i] >> 12);
    }
    for (int slot = 9; slot >= 1; --slot) if (!(used & (1 << slot))) return slot;
    return -1;
}

void Cfru_ShowFieldItem(ScriptContext *ctx, u16 bank, u16 message) {
    FieldSystem *field = ctx->fieldSystem;
    Cfru_CloseFieldItem(field);
    u16 item = ObtainedItem(bank, message);
    if (!item) return;
    int slot = AvailablePalette(field->bgConfig);
    if (slot < 0) return;
    NNSG2dCharacterData *graphic = NULL;
    NNSG2dPaletteData *palette = NULL;
    void *chars = GfGfxLoader_GetCharData(NARC_ITEMTOOL_ITEMDATA_ITEM_ICON,
        GetItemIndexMapping(item, 1), FALSE, &graphic, HEAP_ID_FIELD);
    void *colors = GfGfxLoader_GetPlttData(NARC_ITEMTOOL_ITEMDATA_ITEM_ICON,
        GetItemIndexMapping(item, 2), &palette, HEAP_ID_FIELD);
    if (chars && graphic && graphic->szByte >= 512 && colors && palette && palette->szByte >= 32) {
        sIcon.bg = field->bgConfig;
        sIcon.paletteSlot = slot;
        MI_CpuCopy16((u8 *)BgGetCharPtr(BG) + TILE * 32, sIcon.pixels, sizeof(sIcon.pixels));
        MI_CpuCopy16((const u8 *)HW_BG_PLTT + slot * 32, sIcon.palette, 32);
        u16 *map = GetBgTilemapBuffer(sIcon.bg, BG);
        for (int row = 0; row < 4; ++row) {
            u16 *line = &map[(Y + row) * 32 + X];
            MI_CpuCopy16(line, &sIcon.tiles[row * 4], 8);
            for (int col = 0; col < 4; ++col)
                line[col] = (u16)((slot << 12) | (TILE + row * 4 + col));
        }
        BG_LoadCharTilesData(sIcon.bg, BG, graphic->pRawData, 512, TILE);
        BG_LoadPlttData(GF_PAL_LOCATION_MAIN_BG, palette->pRawData, 32, (enum GFPalSlotOffset)(slot * 32));
        BgCommitTilemapBufferToVram(sIcon.bg, BG);
    }
    if (colors) Heap_Free(colors);
    if (chars) Heap_Free(chars);
}
#endif
