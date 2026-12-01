#ifdef CFRU
#include "global.h"
#include "cfru_regional.h"
#include "constants/abilities.h"
#include "constants/items.h"
#include "constants/moves.h"
#include "msgdata.h"
#include "gf_rtc.h"
#include "party.h"
#include "scrcmd.h"

// Battle graphics packets contain species, form and personality. Preserve the original
// form for generic Dynamax, which shares a display flag across every species.
static struct {
    u32 personality;
    u16 species, form;
} sMaxArtwork[4];

void Cfru_SetMaxArtwork(int battler, int species, int form, u32 personality) {
    sMaxArtwork[battler].species = (u16)species;
    sMaxArtwork[battler].form = (u16)form;
    sMaxArtwork[battler].personality = personality;
}
int Cfru_MaxArtwork(int species, u32 personality) {
    for (int i = 0; i < 4; ++i)
        if (sMaxArtwork[i].species == species && sMaxArtwork[i].personality == personality)
            return sMaxArtwork[i].form;
    return -1;
}

static const struct FormEntry {
    u16 species;
    u8 form;
    u8 group;
    u8 hidden, baseLabel, formLabel;
} sForms[] = {
#define REGIONAL_FORM(species, form, group, hidden, baseLabel, formLabel) {species, form, group, hidden, baseLabel, formLabel},
#include "../../backport/mega/regional.inc"
#undef REGIONAL_FORM
};

static const struct FormEvolution {
    u16 species, form;
    struct Evolution evolution;
    u16 resultForm;
} sEvolutions[] = {
#define REGIONAL_EVOLUTION(species, form, method, param, target, newForm) {species,form,{method,param,target},newForm},
#include "../../backport/mega/regional_evolutions.inc"
#include "../../backport/hisui/evolutions.inc"
#undef REGIONAL_EVOLUTION
};

int Cfru_RegionalIndex(int species, int form) {
    int i;
    if (!form) return -1;
    for (i = 0; i < NELEMS(sForms); i++)
        if (sForms[i].species == species && sForms[i].form == form) return i;
    return -1;
}

int Cfru_RegionalHidden(int index) {
    return (u32)index < NELEMS(sForms) ? sForms[index].hidden : ABILITY_NONE;
}

int Cfru_RegionalEvolutionForm(int species, int form, int target) {
    int i;
    for (i = 0; i < NELEMS(sEvolutions); i++) {
        const struct FormEvolution *entry = &sEvolutions[i];
        if (entry->species == species && entry->form == form && entry->evolution.target == target)
            return entry->resultForm;
    }
    return form;
}

void Cfru_RegionalEvolutions(int species, int form, struct Evolution *entries) {
    int i, count = 0;
    if (Cfru_RegionalIndex(species, form) < 0) return;
    memset(entries, 0, 7 * sizeof(*entries));
    for (i = 0; i < NELEMS(sEvolutions); i++) {
        const struct FormEvolution *entry = &sEvolutions[i];
        if (entry->species == species && entry->form == form)
            entries[count++] = entry->evolution;
    }
}

u16 Cfru_HisuiStoneEvolution(int species, int item) {
    if (item==ITEM_BLACK_AUGURITE && species==SPECIES_SCYTHER) return SPECIES_KLEAVOR;
    if (item==ITEM_PEAT_BLOCK && species==SPECIES_URSARING && IsNighttime()) return SPECIES_URSALUNA;
    if (item!=ITEM_HISUI_ROCK) return SPECIES_NONE;
    switch (species) {
    case SPECIES_QUILAVA: return SPECIES_TYPHLOSION;
    case SPECIES_DEWOTT: return SPECIES_SAMUROTT;
    case SPECIES_PETILIL: return SPECIES_LILLIGANT;
    case SPECIES_RUFFLET: return SPECIES_BRAVIARY;
    case SPECIES_GOOMY: return SPECIES_SLIGGOO;
    case SPECIES_BERGMITE: return SPECIES_AVALUGG;
    case SPECIES_DARTRIX: return SPECIES_DECIDUEYE;
    }
    return SPECIES_NONE;
}

u16 Cfru_HisuiProgressEvolution(int species, int form, int progress) {
    if (species==SPECIES_STANTLER && progress>=20) return SPECIES_WYRDEER;
    if (species==SPECIES_QWILFISH && form==1 && progress>=20) return SPECIES_OVERQWIL;
    if (species==SPECIES_BASCULIN && form==2 && progress>=294) return SPECIES_BASCULEGION;
    return SPECIES_NONE;
}

// Diamond previews evolution without modifying the Pokémon. Remember the chosen evolution item
// until the evolution actually replaces that same Pokémon's species.
static struct BoxPokemon *sEvolvingBox;
static u32 sEvolutionPid;
static u8 sEvolutionForm;
void Cfru_RecordEvolutionItem(struct Pokemon *mon, int item) {
    sEvolvingBox = &mon->box;
    sEvolutionPid = mon->box.pid;
    switch (item) {
    case ITEM_HISUI_ROCK: case ITEM_WATER_STONE: case ITEM_BERRY_SWEET: sEvolutionForm = 1; break;
    case ITEM_CLOVER_SWEET: sEvolutionForm = 2; break;
    case ITEM_FLOWER_SWEET: sEvolutionForm = 3; break;
    case ITEM_LOVE_SWEET: sEvolutionForm = 4; break;
    case ITEM_RIBBON_SWEET: sEvolutionForm = 5; break;
    case ITEM_STAR_SWEET: sEvolutionForm = 6; break;
    default: sEvolutionForm = 0;
    }
}
u8 Cfru_TakeEvolutionForm(struct BoxPokemon *mon) {
    if (mon != sEvolvingBox || mon->pid != sEvolutionPid) return 0;
    sEvolvingBox = NULL;
    return sEvolutionForm;
}

static int FormGroup(int species) {
    int i;
    for (i = 0; i < NELEMS(sForms); i++)
        if (sForms[i].species == species && sForms[i].group) return sForms[i].group;
    return 0;
}

extern void *FieldSysGetAttrAddr(FieldSystem *system, enum ScriptEnvField id);
extern void ov05_021E1F58(u32 menu, u16 message, u8 help, u8 value);
static void AddFormOptions(ScriptContext *ctx, int species) {
    u32 menu = *(u32 *)FieldSysGetAttrAddr(ctx->fieldSystem, SCRIPTENV_MENU_WINDOW);
    BOOL addedDefault = FALSE;
    for (int i = 0; i < NELEMS(sForms); ++i) {
        const struct FormEntry *entry = &sForms[i];
        if (entry->species != species || !entry->group) continue;
        if (!addedDefault) {
            ov05_021E1F58(menu,entry->baseLabel,255,0);
            addedDefault=TRUE;
        }
        ov05_021E1F58(menu,entry->formLabel,255,entry->form);
    }
}

int Cfru_ItemForm(int species, int item) {
    switch (species) {
    case SPECIES_ARCEUS:
        if (item == ITEM_PIXIE_PLATE) return TYPE_FAIRY;
        if (item >= ITEM_FLAME_PLATE && item <= ITEM_IRON_PLATE)
            return (int)GetArceusTypeByHeldItemEffect((u16)(HOLD_EFFECT_ARCEUS_FIRE + item - ITEM_FLAME_PLATE));
        return TYPE_NORMAL;
    case SPECIES_GIRATINA: return item == ITEM_GRISEOUS_ORB;
    case SPECIES_ZACIAN: return item == ITEM_RUSTED_SWORD;
    case SPECIES_ZAMAZENTA: return item == ITEM_RUSTED_SHIELD;
    case SPECIES_GENESECT:
        switch (item) {
        case ITEM_SHOCK_DRIVE: return 1;
        case ITEM_BURN_DRIVE: return 2;
        case ITEM_CHILL_DRIVE: return 3;
        case ITEM_DOUSE_DRIVE: return 4;
        }
        return 0;
    }
    return -1;
}

BOOL Cfru_GenderForm(int species) {
    switch (species) {
    case SPECIES_UNFEZANT: case SPECIES_FRILLISH: case SPECIES_JELLICENT:
    case SPECIES_PYROAR: case SPECIES_MEOWSTIC: case SPECIES_INDEEDEE: case SPECIES_BASCULEGION: return TRUE;
    }
    return FALSE;
}

void Cfru_SetPartyForm(Pokemon *mon, int species, int form) {
    u8 newForm = (u8)form;
    if (species == SPECIES_ROTOM) {
        static const u16 applianceMoves[] = { MOVE_NONE, MOVE_OVERHEAT, MOVE_HYDRO_PUMP, MOVE_BLIZZARD, MOVE_AIR_SLASH, MOVE_LEAF_STORM };
        int oldForm = GetMonData(mon,MON_DATA_FORM,NULL);
        u16 old = oldForm < NELEMS(applianceMoves) ? applianceMoves[oldForm] : MOVE_NONE;
        u16 move = form ? applianceMoves[form] : MOVE_THUNDER_SHOCK;
        int slot = -1;
        for (int i = 0; i < MAX_MON_MOVES; ++i) {
            u16 known = (u16)GetMonData(mon,MON_DATA_MOVE1+i,NULL);
            if (known == old && old) { slot=i; break; }
            if (!known && slot < 0) slot=i;
        }
        if (slot >= 0 && (old || form)) MonSetMoveInSlot(mon,move,(u8)slot);
    }
    if (species == SPECIES_URSHIFU) {
        int i;
        u16 from = form ? MOVE_WICKED_BLOW : MOVE_SURGING_STRIKES;
        u16 to = form ? MOVE_SURGING_STRIKES : MOVE_WICKED_BLOW;
        for (i = 0; i < MAX_MON_MOVES; i++) {
            if (GetMonData(mon, MON_DATA_MOVE1 + i, NULL) == from)
                SetMonData(mon, MON_DATA_MOVE1 + i, &to);
        }
    }
    SetMonData(mon, MON_DATA_FORM, &newForm);
    sub_0206A1C4(mon);
    CalcMonStats(mon);
}

BOOL ScrCmd_CfruRegionalForm(ScriptContext *ctx) {
    int mode = ScriptGetVar(ctx);
    int slot = ScriptGetVar(ctx);
    int form = ScriptGetVar(ctx);
    u16 *result = ScriptGetVarPointer(ctx);
    Party *party;
    Pokemon *mon;
    int species;
    *result = 0;
    if (!mode) {
        MsgData *old = ctx->msgData;
        MsgData *bank = NewMsgDataFromNarc(MSGDATA_LOAD_LAZY, NARC_MSGDATA_MSG, 624, (enum HeapID)old->heapID);
        if (bank) {
            ctx->msgData = bank;
            DestroyMsgData(old);
            *result = 1;
        }
        return FALSE;
    }
    party = SaveArray_Party_Get(ctx->fieldSystem->saveData);
    if ((u32)slot >= (u32)Party_GetCount(party)) return FALSE;
    mon = Party_GetMonByIndex(party, slot);
    species = GetMonData(mon, MON_DATA_SPECIES_OR_EGG, NULL);
    if (mode == 1) {
        *result = (u16)FormGroup(species);
    } else if (mode == 3) {
        AddFormOptions(ctx,species);
    } else if (mode == 2 && FormGroup(species) && (!form || (Cfru_RegionalIndex(species,form) >= 0 &&
               sForms[Cfru_RegionalIndex(species,form)].group))) {
        Cfru_SetPartyForm(mon,species,form);
        *result = 1;
    }
    return FALSE;
}
#endif
