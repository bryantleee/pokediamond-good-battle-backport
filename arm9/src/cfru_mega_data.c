#ifdef CFRU
#include "global.h"
#include "cfru_facility.h"
#include "cfru_mega.h"
#include "cfru_gimmick.h"
#include "constants/moves.h"
#include "filesystem.h"
#include "itemtool.h"

static const GmaxForm sGmaxForms[] = {
#define GMAX_FORM(species, base, form, type, move) { species, base, form, type, move },
#include "../../backport/mega/gmax.inc"
#undef GMAX_FORM
};

const GmaxForm *Cfru_GmaxForm(int species, int form, BOOL transformed) {
    int i;
    for (i = 0; i < NELEMS(sGmaxForms); i++) {
        const GmaxForm *entry = &sGmaxForms[i];
        if (entry->species == species && (form == (transformed ? entry->battleForm : entry->baseForm) ||
            (!transformed && ((species == SPECIES_ALCREMIE && form <= 6) || (species == SPECIES_PIKACHU && form <= 15)))))
            return entry;
    }
    return NULL;
}

BOOL Cfru_UseMaxPowder(struct Pokemon *mon, BOOL apply) {
    if (GetMonData(mon,MON_DATA_IS_EGG,NULL)) return FALSE;
    int species = (int)GetMonData(mon,MON_DATA_SPECIES,NULL);
    if (!species || (!mon->box.gigantamax && !Cfru_GmaxForm(species,(int)GetMonData(mon,MON_DATA_FORM,NULL),FALSE))) return FALSE;
    if (apply) mon->box.gigantamax ^= 1;
    return TRUE;
}

static u16 sRaidSpecies;
static u8 sRaidStars;

void Cfru_SetPendingRaid(u16 species, u8 stars) {
    sRaidSpecies = species;
    sRaidStars = stars > 6 ? 6 : stars;
}

u8 Cfru_TakePendingRaid(u16 species) {
    u8 stars = sRaidSpecies == species ? sRaidStars : 0;
    sRaidSpecies = 0;
    sRaidStars = 0;
    return stars;
}

static const CfruMegaForm sMegaForms[] = {
#define MEGA_FORM(species, item, form, a, d, s, sa, sd, t1, t2, ability) \
    { species, item, form, { a, d, s, sa, sd }, { t1, t2 }, ability },
#include "../../backport/mega/forms.inc"
#undef MEGA_FORM
};

static const CfruMegaForm sFusions[] = {
#define MEGA_FORM(species, item, form, a, d, s, sa, sd, t1, t2, ability) \
    { species, item, form, { a, d, s, sa, sd }, { t1, t2 }, ability },
#include "../../backport/mega/fusion.inc"
#undef MEGA_FORM
};

const CfruMegaForm *Cfru_FusedForm(int species, int form) {
    int i;
    if (!form) return NULL;
    for (i = 0; i < NELEMS(sFusions); i++)
        if (sFusions[i].species == species && sFusions[i].form == form)
            return &sFusions[i];
    return NULL;
}

void Cfru_FusionPersonal(int species, int form, struct BaseStats *data) {
    const CfruMegaForm *entry = Cfru_FusedForm(species, form);
    if (!entry) return;
    data->atk = entry->baseStats[0];
    data->def = entry->baseStats[1];
    data->speed = entry->baseStats[2];
    data->spatk = entry->baseStats[3];
    data->spdef = entry->baseStats[4];
    data->types[0] = entry->types[0];
    data->types[1] = entry->types[1];
    data->abilities[0] = data->abilities[1] = entry->ability;
    if (species == SPECIES_CALYREX) {
        // Both riders learn Bulldoze. Ice Rider also learns Frost Breath.
        data->unk28 |= 1u << (ItemToTMHMId(ITEM_TM96) - 96);
        if (form == 1) data->unk28 |= 1u << (ItemToTMHMId(ITEM_TM97) - 96);
    }
}

const CfruMegaForm *Cfru_MegaFormForStone(u16 species, u16 stone, const u16 moves[4]) {
    int i, slot;
    for (i = 0; i < NELEMS(sMegaForms); i++) {
        const CfruMegaForm *form = &sMegaForms[i];
        if (form->species != species)
            continue;
        if (form->stone) {
            if (form->stone == stone)
                return form;
        } else {
            if (Cfru_FacilityMode()==FACILITY_MINE && Cfru_MineRule()!=MINE_SCALEMONS) return NULL;
            if (stone>=ITEM_NORMALIUM_Z && stone<=ITEM_LUNALIUM_Z && stone!=ITEM_DYNAMAX_BAND)
                continue; // A held Z-Crystal precludes Rayquaza's Dragon Ascent Mega.
            for (slot = 0; slot < 4; slot++)
                if (moves[slot] == MOVE_DRAGON_ASCENT)
                    return form;
        }
    }
    return NULL;
}

static const struct {
    u16 species;
    u8 form;
    u16 member;
} sOtherForms[] = {
#define FORM_GRAPHICS(species, form, index) { species, form, index },
#include "../../backport/mega/other_forms.inc"
#undef FORM_GRAPHICS
};

BOOL Cfru_DrawMega(struct SomeDrawPokemonStruct *draw, int species, int facing, int shiny, int form) {
    int i;
    int member = -1;
    if (!form)
        return FALSE;
    for (i = 0; i < NELEMS(sMegaForms); i++) {
        if (sMegaForms[i].species == species && sMegaForms[i].form == form) {
            member = i;
            break;
        }
    }
    for (i = 0; member < 0 && i < NELEMS(sOtherForms); i++)
        if (sOtherForms[i].species == species && sOtherForms[i].form == form)
            member = sOtherForms[i].member;
    if (member < 0) return FALSE;
    draw->unk0 = NARC_POKETOOL_POKEGRA_OTHERPOKE;
    draw->unk2 = (u16)(213 + 4*member + facing/2);
    draw->unk4 = (u16)(213 + 4*member + 2 + shiny);
    return TRUE;
}

int Cfru_StockMegaStones(u16 *stock, int count, int capacity, struct Party *party, Bag *bag) {
    int i;
    if (count < capacity && !Bag_HasItem(bag, ITEM_KEY_STONE, 1, HEAP_ID_FIELD))
        stock[count++] = ITEM_KEY_STONE;
    for (i = 0; i < NELEMS(sMegaForms) && count < capacity; i++) {
        const CfruMegaForm *form = &sMegaForms[i];
        if (form->stone && Party_HasMon(party, form->species))
            stock[count++] = form->stone;
    }
    return count;
}
#endif
