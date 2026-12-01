#ifdef CFRU
#include "global.h"

#include "gx.h"
#include "GX_bgcnt.h"
#include "MI_memory.h"
#include "PAD_pad.h"
#include "field_system.h"
#include "game_init.h"
#include "gf_gfx_loader.h"
#include "gf_gfx_planes.h"
#include "heap.h"
#include "main.h"
#include "overlay_manager.h"
#include "poke_overlay.h"
#include "pokemon.h"
#include "script.h"
#include "task.h"
#include "unk_0204AF24.h"
#include "../../backport/creator/creator.h"

// Keep the two drawing buffers in unused LCDC banks B and D. Banks A and C
// remain visible until the next completed frame is presented.
#define CREATOR_MAIN_BITMAP ((u16 *)0x06820000)
#define CREATOR_SUB_BITMAP ((u16 *)0x06860000)
#define CREATOR_BITMAP_BYTES (256 * 192 * sizeof(u16))
#define CREATOR_DIRECTIONS (PAD_KEY_UP | PAD_KEY_DOWN | PAD_KEY_LEFT | PAD_KEY_RIGHT)

BOOL ScrCmd_CfruCreator(ScriptContext *ctx);
static volatile BOOL sFrameReady;

static void DrawCreator(void *ui) {
    sFrameReady = FALSE;
    CrUiDraw(ui, CREATOR_MAIN_BITMAP, CREATOR_SUB_BITMAP);
    sFrameReady = TRUE;
}

static void PresentCreator(void *data) {
#pragma unused(data)
    if (sFrameReady) {
        GX_LoadBG2Scr(CREATOR_MAIN_BITMAP, 0, CREATOR_BITMAP_BYTES);
        GXS_LoadBG2Scr(CREATOR_SUB_BITMAP, 0, CREATOR_BITMAP_BYTES);
        sFrameReady = FALSE;
    }
}

static void CreatorDisplays(void) {
    const GraphicsBanks banks = {
        .bg = GX_VRAM_BG_128_A,
        .subbg = GX_VRAM_SUB_BG_128_C
    };
    Main_SetVBlankIntrCB(NULL, NULL);
    Main_SetHBlankIntrCB(NULL, NULL);
    GfGfx_DisableEngineAPlanes();
    GfGfx_DisableEngineBPlanes();
    GfGfx_SetBanks(&banks);
    GX_SetBankForLCDC(GX_VRAM_LCDC_B | GX_VRAM_LCDC_D);
    GX_SetGraphicsMode(GX_DISPMODE_GRAPHICS, GX_BGMODE_5, GX_BG0_AS_2D);
    GXS_SetGraphicsMode(GX_BGMODE_5);
    G2_SetBG2ControlDCBmp(GX_BG_SCRSIZE_DCBMP_256x256, GX_BG_AREAOVER_XLU, GX_BG_BMPSCRBASE_0x00000);
    G2S_SetBG2ControlDCBmp(GX_BG_SCRSIZE_DCBMP_256x256, GX_BG_AREAOVER_XLU, GX_BG_BMPSCRBASE_0x00000);
    // Affine registers are write-only: do not chain their assignments.
    reg_G2_BG2PA = 0x100;
    reg_G2_BG2PD = 0x100;
    reg_G2_BG2PB = 0;
    reg_G2_BG2PC = 0;
    reg_G2_BG2X = 0;
    reg_G2_BG2Y = 0;
    reg_G2S_DB_BG2PA = 0x100;
    reg_G2S_DB_BG2PD = 0x100;
    reg_G2S_DB_BG2PB = 0;
    reg_G2S_DB_BG2PC = 0;
    reg_G2S_DB_BG2X = 0;
    reg_G2S_DB_BG2Y = 0;
    reg_G2_BLDCNT = 0;
    reg_G2S_DB_BLDCNT = 0;
    GX_SetDispSelect(GX_DISP_SELECT_MAIN_SUB);
    GX_SetMasterBrightness(0);
    GXx_SetMasterBrightness_(&reg_GXS_DB_MASTER_BRIGHT, 0);
}

static BOOL CreatorInit(struct OverlayManager *manager, u32 *state) {
#pragma unused(state)
    void *ui = OverlayManager_CreateAndGetData(manager, CrUiSize(), HEAP_ID_MAIN);
    if (!ui) return TRUE;
    CreatorDisplays();
    CrUiInit(ui, OverlayManager_GetField18(manager));
    DrawCreator(ui);
    PresentCreator(NULL);
    Main_SetVBlankIntrCB(PresentCreator, NULL);
    GfGfx_EngineATogglePlanes(GX_PLANEMASK_BG2, GX_PLANE_TOGGLE_ON);
    GfGfx_EngineBTogglePlanes(GX_PLANEMASK_BG2, GX_PLANE_TOGGLE_ON);
    GfGfx_BothDispOn();
    return TRUE;
}

static BOOL CreatorMain(struct OverlayManager *manager, u32 *state) {
#pragma unused(state)
    void *ui = OverlayManager_GetData(manager);
    if (!ui) return TRUE;
    u32 keys = gSystem.newKeysRaw | (gSystem.newAndRepeatedKeysRaw & CREATOR_DIRECTIONS);
    int result = CrUiInput(ui, keys, gSystem.touchNew, gSystem.touchX, gSystem.touchY);
    if (result == 1) DrawCreator(ui);
    return result == 2;
}

static BOOL CreatorExit(struct OverlayManager *manager, u32 *state) {
#pragma unused(state)
    if (OverlayManager_GetData(manager)) {
        Main_SetVBlankIntrCB(NULL, NULL);
        GfGfx_DisableEngineAPlanes();
        GfGfx_DisableEngineBPlanes();
        GX_DisableBankForLCDC();
        GfGfx_SwapDisplay();
        OverlayManager_FreeData(manager);
    }
    return TRUE;
}

static const struct OverlayManagerTemplate sCreatorApp = {
    CreatorInit, CreatorMain, CreatorExit, 72
};

static BOOL Task_OpenCreator(TaskManager *manager) {
    u32 *stage = TaskManager_GetStatePtr(manager);
    switch ((*stage)++) {
    case 0:
        sub_0204B090(manager); // Fade out, release the field renderer and its VRAM.
        break;
    case 1:
        sub_02046500(manager, (u32)&sCreatorApp, (u32)TaskManager_GetFieldSystem(manager)->saveData);
        break;
    case 2:
        sub_0204B0E8(manager); // Reload the field renderer and fade back in.
        break;
    default:
        return TRUE;
    }
    return FALSE;
}

BOOL ScrCmd_CfruCreator(ScriptContext *ctx) {
    TaskManager_Call(ctx->taskManager, Task_OpenCreator, NULL);
    return TRUE;
}

void CrPortrait(void *context, const CrMon *mon, u16 *pixels) {
#pragma unused(context)
    struct SomeDrawPokemonStruct sprite;
    NNSG2dCharacterData *character = NULL;
    NNSG2dPaletteData *palette = NULL;
    MI_CpuClear16(pixels, 80 * 80 * sizeof(*pixels));
    sub_02068C00(&sprite, mon->species, mon->gender, 2, mon->shiny, mon->form, 0);
    void *art = GfGfxLoader_GetCharData((NarcId)sprite.unk0, sprite.unk2, FALSE, &character, HEAP_ID_MAIN);
    if (!art) return;
    void *colors = GfGfxLoader_GetPlttData((NarcId)sprite.unk0, sprite.unk4, &palette, HEAP_ID_MAIN);
    if (colors && character->szByte >= 6400 && palette->szByte >= 32) {
        // Diamond stores the two 80x80 frames side by side and encrypts them backwards.
        u16 *words = character->pRawData;
        u32 key = words[3199];
        for (int i = 3199; i >= 0; --i) {
            words[i] ^= key;
            key = key * 1103515245u + 24691u;
        }
        const u8 *indices = character->pRawData;
        const u16 *rgb = palette->pRawData;
        for (int y = 0; y < 80; ++y) {
            for (int x = 0; x < 80; ++x) {
                u8 pair = indices[y * 80 + x / 2];
                int index = (x & 1) ? (pair >> 4) : (pair & 15);
                if (index) pixels[y * 80 + x] = rgb[index] | 0x8000;
            }
        }
    }
    if (colors) Heap_Free(colors);
    Heap_Free(art);
}
#endif
