#ifdef CFRU
#include "global.h"
#include "party.h"
#include "scrcmd.h"
#include "cfru_totem.h"

extern void *FieldSysGetAttrAddr(FieldSystem *, enum ScriptEnvField);
extern void Cfru_StartWildPair(TaskManager *, u16, u8, u16, u8, u32 *);

typedef struct {
    u16 species, ally;
    u8 level, allyLevel, stats, bonus;
} Totem;
static const Totem sTotems[] = {
    { SPECIES_GUMSHOOS, SPECIES_YUNGOOS, 12, 10, 1<<2, 1 },
    { SPECIES_LURANTIS, SPECIES_CASTFORM, 24, 22, 1<<3, 2 },
    { SPECIES_MIMIKYU, SPECIES_HAUNTER, 35, 32, 0x3E, 1 },
    { SPECIES_KOMMO_O, SPECIES_HAKAMO_O, 48, 44, 0x3E, 1 },
    { SPECIES_RIBOMBEE, SPECIES_PELIPPER, 56, 53, 0x3E, 2 }
};
static const Totem *sNextTotem;
static u8 *sActiveContext;

BOOL ScrCmd_CfruTotem(ScriptContext *ctx) {
    int choice = ScriptGetVar(ctx);
    u16 *ready = ScriptGetVarPointer(ctx);
    struct Party *party = SaveArray_Party_Get(ctx->fieldSystem->saveData);
    int i, count = 0;
    *ready = 0;
    if (choice >= NELEMS(sTotems)) return FALSE;
    for (i = 0; i < Party_GetCount(party); i++) {
        struct Pokemon *mon = Party_GetMonByIndex(party,i);
        if (!GetMonData(mon,MON_DATA_IS_EGG,NULL) && GetMonData(mon,MON_DATA_HP,NULL)) count++;
    }
    if (count < 2) return FALSE;
    *ready = 1;
    sNextTotem = &sTotems[choice];
    sActiveContext = NULL;
    Cfru_StartWildPair(ctx->taskManager,sNextTotem->species,sNextTotem->level,sNextTotem->ally,
                       sNextTotem->allyLevel,FieldSysGetAttrAddr(ctx->fieldSystem,SCRIPTENV_BATTLE_WIN_FLAG));
    return TRUE;
}

void Cfru_TotemOnLoad(u8 *ctx, int battler) {
    int stat;
    u8 *mon = ctx+0x2D40+0xC0*battler;
    if (battler != 1 || !sNextTotem) return;
    if (*(u16 *)mon == sNextTotem->species) {
        for (stat = 1; stat <= 5; stat++)
            if (sNextTotem->stats & (1<<stat)) mon[0x18+stat] = (u8)(6+sNextTotem->bonus);
        sActiveContext = ctx;
    }
    sNextTotem = NULL;
}

BOOL Cfru_TotemAnnounce(u8 *ctx) {
    if (ctx != sActiveContext) return FALSE;
    sActiveContext = NULL;
    return TRUE;
}
#endif
