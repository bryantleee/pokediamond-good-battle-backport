#ifdef CFRU
#include "global.h"
#include "cfru_mugshot.h"
#include "scrcmd.h"
#include "constants/battle.h"
#include "constants/trainer_classes.h"

typedef struct {
    u8 style, palette, portrait;
} MugshotRequest;

static MugshotRequest sNext;
static u8 sStyle, sColor;
static struct { s32 x; u16 portrait, crop; } sPortrait;
static struct { s32 speed; u8 hold, portrait, palette, padding; } sVersus;

extern BOOL ov05_021EB764(void *work, int heap, const void *parameters);
extern BOOL ov05_021EBCD8(void *work, int heap, const void *parameters);

BOOL ScrCmd_CfruMugshot(ScriptContext *ctx) {
    unsigned mode = ScriptGetVar(ctx);
    unsigned color = ScriptGetVar(ctx);
    unsigned art = ScriptGetVar(ctx);
    sNext.style = mode <= MUGSHOT_STOCK ? (u8)mode : MUGSHOT_DEFAULT;
    sNext.palette = color <= 5 ? (u8)color : 0;
    sNext.portrait = art <= TRAINER_CLASS_TOWER_TYCOON + 1 ? (u8)art : 0;
    return FALSE;
}

int Cfru_MugshotEffect(int stock, const BattleSetup *setup) {
    sStyle = MUGSHOT_DEFAULT;
    if (!(setup->flags & BATTLE_TYPE_TRAINER) || (setup->flags & BATTLE_TYPE_LINK)) return stock;
    MugshotRequest request = sNext;
    MI_CpuClear8(&sNext, sizeof(sNext));
    if (request.style == MUGSHOT_STOCK || (setup->flags & (BATTLE_TYPE_MULTI | BATTLE_TYPE_INGAME_PARTNER))) return stock;
    int opponent = setup->trainers[1].data.trainerClass;
    if (request.portrait) opponent = request.portrait - 1;
    if ((unsigned)opponent > TRAINER_CLASS_TOWER_TYCOON) return stock;
    if (request.style == MUGSHOT_DEFAULT) {
        if (stock >= 12 && stock <= 24) return stock; // existing leader/League portraits
        switch (opponent) {
        case TRAINER_CLASS_ACE_TRAINER_M: case TRAINER_CLASS_ACE_TRAINER_F:
        case TRAINER_CLASS_ACE_TRAINER_SNOW_M: case TRAINER_CLASS_ACE_TRAINER_SNOW_F:
        case TRAINER_CLASS_PKMN_TRAINER_BARRY: case TRAINER_CLASS_GALACTIC_BOSS:
        case TRAINER_CLASS_TOWER_TYCOON: request.style = MUGSHOT_VERSUS; break;
        default: request.style = MUGSHOT_PORTRAIT; break;
        }
    }
    sStyle = request.style;
    sColor = request.palette ? request.palette : (u8)(1 + opponent % 5);
    // The portrait runner crops a 64x64 head-and-shoulders region from the
    // standard 80x80 trainer front. The versus runner also loads the player.
    sPortrait.x = 11 << 16;
    sPortrait.portrait = (u16)opponent;
    sPortrait.crop = 1;
    static const u8 versusPalettes[] = {14, 18, 19, 20, 21};
    sVersus.speed = 1500;
    sVersus.hold = 15;
    sVersus.portrait = (u8)opponent;
    sVersus.palette = versusPalettes[sColor - 1];
    return 31;
}

int Cfru_MugshotPalette(void) {
    return sStyle == MUGSHOT_PORTRAIT ? 25 + sColor : 11;
}

void Cfru_RunMugshot(SysTask *task, void *work) {
    BOOL done = sStyle == MUGSHOT_VERSUS ? ov05_021EBCD8(work, HEAP_ID_4, &sVersus)
        : ov05_021EB764(work, HEAP_ID_4, &sPortrait);
    if (done) {
        sStyle = MUGSHOT_DEFAULT;
        sub_0200621C(task);
    }
}
#endif
