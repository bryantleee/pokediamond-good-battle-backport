#include "daycare.h"

#include "global.h"

#include "mail.h"
#include "pokemon.h"
#include "save.h"

u32 Save_Daycare_sizeof(void) {
    return sizeof(Daycare);
}

void Save_Daycare_Init(Daycare *daycare) {
    memset(daycare, 0, sizeof(Daycare));
    ZeroBoxMonData(&daycare->mons[0].mon);
    ZeroBoxMonData(&daycare->mons[1].mon);
    daycare->egg_pid = 0;
    daycare->egg_cycles = 0;
}

DaycareMon *Save_Daycare_GetMonX(Daycare *daycare, s32 i) {
    return &daycare->mons[i];
}

BoxPokemon *DaycareMon_GetBoxMon(DaycareMon *dcmon) {
    return &dcmon->mon;
}

DaycareMail *DaycareMon_GetExtras(DaycareMon *dcmon) {
    return &dcmon->mail;
}

u32 DaycareMon_GetSteps(DaycareMon *dcmon) {
    return dcmon->steps;
}

Mail *DayCareMail_GetMailPtr(DaycareMail *dcmail) {
    return &dcmail->mail;
}

u32 Save_Daycare_GetEggPID(Daycare *daycare) {
    return daycare->egg_pid;
}

u8 Save_Daycare_GetEggCycleCounter(Daycare *daycare) {
    return daycare->egg_cycles;
}

void DaycareMon_SetSteps(DaycareMon *dcmon, u32 steps) {
    dcmon->steps = steps;
}

void DaycareMon_AddSteps(DaycareMon *dcmon, u32 steps) {
    dcmon->steps += steps;
}

void Save_Daycare_SetEggPID(Daycare *daycare, u32 pid) {
    daycare->egg_pid = pid;
}

void Save_Daycare_SetEggCycleCounter(Daycare *daycare, u8 count) {
    daycare->egg_cycles = count;
}

BOOL Save_Daycare_MasudaCheck(Daycare *daycare) {
    // Checks if the pokemon come from different countries.
    // Uses language as a proxy for country, even though it
    // only accounts for European languages and Japanese.
    // If true, shiny odds are increased.
    return GetBoxMonData(&daycare->mons[0].mon, MON_DATA_LANGUAGE, NULL) != GetBoxMonData(&daycare->mons[1].mon, MON_DATA_LANGUAGE, NULL);
}

void DaycareMon_Copy(DaycareMon *dest, const DaycareMon *src) {
    *dest = *src;
}

void DaycareMon_Extras_Init(DaycareMail *mail) {
    int i;

    for (i = 0; i < PLAYER_NAME_LENGTH + 1; i++) {
        mail->ot_name[i] = 0;
    }

    for (i = 0; i < POKEMON_NAME_LENGTH + 1; i++) {
        mail->nickname[i] = 0;
    }

    mail->ot_name[0] = EOS;
    mail->nickname[0] = EOS;
}

void DaycareMon_Init(DaycareMon *mon) {
    ZeroBoxMonData(&mon->mon);
    mon->steps = 0;
    DaycareMon_Extras_Init(&mon->mail);
}

Daycare *Save_Daycare_Get(SaveData *savedata) {
    return SaveArray_Get(savedata, SAVE_DAYCARE);
}

#ifdef CFRU
#include "bag.h"
#include "itemtool.h"
#include "math_util.h"
#include "party.h"
#include "cfru_egg_moves.inc"

int Cfru_OvalCharmScore(int chance) {
    if (!chance || !Bag_HasItem(Save_Bag_Get(sub_020225F8()), ITEM_OVAL_CHARM, 1, HEAP_ID_FIELD)) return chance;
    switch (chance) {
    case 20: return 40;
    case 50: return 80;
    case 70: return 88;
    default: return chance;
    }
}

void Cfru_InheritIVs(Pokemon *egg, Daycare *daycare) {
    static const u8 powerStat[] = {1, 2, 4, 5, 3, 0}; /* Bracer through Weight */
    u8 available[] = {0, 1, 2, 3, 4, 5};
    int forcedParent[2], forced = 0, count = 3;
    for (int i = 0; i < 2; ++i) {
        int item = GetBoxMonData(&daycare->mons[i].mon, MON_DATA_HELD_ITEM, NULL);
        if (item == ITEM_DESTINY_KNOT) count = 5;
        if (item >= ITEM_POWER_BRACER && item <= ITEM_POWER_WEIGHT) forcedParent[forced++] = i;
    }
    for (int i = 0; i < count; ++i) {
        int index, parent;
        if (i == 0 && forced) {
            parent = forcedParent[forced == 2 ? LCRandom() % 2 : 0];
            u32 item = GetBoxMonData(&daycare->mons[parent].mon, MON_DATA_HELD_ITEM, NULL);
            index = powerStat[item - ITEM_POWER_BRACER];
        } else {
            index = LCRandom() % (6 - i);
            parent = LCRandom() % 2;
        }
        int attr = MON_DATA_HP_IV + available[index];
        u32 value = GetBoxMonData(&daycare->mons[parent].mon, attr, NULL);
        SetMonData(egg, attr, &value);
        available[index] = available[5 - i];
    }
}

int Cfru_EverstoneParent(Daycare *daycare) {
    BOOL first = GetBoxMonData(&daycare->mons[0].mon, MON_DATA_HELD_ITEM, NULL) == ITEM_EVERSTONE;
    BOOL second = GetBoxMonData(&daycare->mons[1].mon, MON_DATA_HELD_ITEM, NULL) == ITEM_EVERSTONE;
    if (first && second) return LCRandom() % 2;
    return first ? 0 : second ? 1 : -1;
}

u32 Cfru_EggPersonality(Daycare *daycare, u32 pid, u32 ot) {
    if (CalcShininessByOtIdAndPersonality(ot, pid)) return pid;
    BOOL differentTrainer = GetBoxMonData(&daycare->mons[0].mon, MON_DATA_OT_ID, NULL) !=
                            GetBoxMonData(&daycare->mons[1].mon, MON_DATA_OT_ID, NULL);
    int extra = (differentTrainer || Save_Daycare_MasudaCheck(daycare)) ? 5 : 0;
    if (Bag_HasItem(Save_Bag_Get(sub_020225F8()), ITEM_SHINY_CHARM, 1, HEAP_ID_FIELD)) extra += 2;
    for (int i = 0; i < extra; ++i) {
        if (CalcShininessByOtIdAndPersonality(ot, MTRandom())) {
            u32 shiny;
            do {
                shiny = GenerateShinyPersonality(ot);
            } while (GetNatureFromPersonality(pid) != GetNatureFromPersonality(shiny) || (pid & 1) != (shiny & 1));
            return shiny;
        }
    }
    return pid;
}

static BOOL HasMove(const u16 *list, int count, u16 move) {
    for (int i = 0; i < count; ++i) if (list[i] == move) return TRUE;
    return FALSE;
}

static void GiveInheritedMove(Pokemon *egg, u16 move) {
    if (sub_02069698(egg, move) == 0xffff) sub_02069708(egg, move);
}

int ResolveMonForm(int species, int form);

void Cfru_GiveRaidEggMove(Pokemon *mon, int species, int stars) {
    static const u8 chances[] = {0, 0, 10, 30, 50, 70, 70};
    species = ResolveMonForm(species, GetMonData(mon, MON_DATA_FORM, NULL));
    if (species <= 0 || species + 1 >= NELEMS(sEggOffsets) || (unsigned)stars >= NELEMS(chances)) return;
    unsigned first = sEggOffsets[species], count = sEggOffsets[species + 1] - first;
    if (count && LCRandom() % 100 < chances[stars]) {
        u16 move = sEggMoves[first + LCRandom() % count];
        for (int i = 0; i < MAX_MON_MOVES; ++i) {
            if (GetMonData(mon, MON_DATA_MOVE1 + i, NULL) == move) {
                move = sEggMoves[first + LCRandom() % count];
                break;
            }
        }
        GiveInheritedMove(mon, move);
    }
}

void Cfru_InheritMovesAndBall(Pokemon *egg, BoxPokemon *father, BoxPokemon *mother) {
    int species = GetMonData(egg, MON_DATA_SPECIES, NULL);
    u16 levelMoves[MAX_LEARNED_MOVES];
    u16 moves[2][4];
    int count = Species_LoadLearnsetTable((u16)species, GetMonData(egg, MON_DATA_FORM, NULL), levelMoves);
    BoxPokemon *parents[2] = {father, mother};
    for (int parent = 0; parent < 2; ++parent)
        for (int slot = 0; slot < 4; ++slot)
            moves[parent][slot] = (u16)GetBoxMonData(parents[parent], MON_DATA_MOVE1 + slot, NULL);
    for (int i = 0; i < 4; ++i) {
        u16 move = moves[0][i];
        if (move && HasMove(moves[1], 4, move) && HasMove(levelMoves, count, move)) GiveInheritedMove(egg, move);
    }
    species = ResolveMonForm(species, GetMonData(egg, MON_DATA_FORM, NULL));
    if (species > 0 && species + 1 < NELEMS(sEggOffsets)) {
        int start = sEggOffsets[species];
        int length = sEggOffsets[species + 1] - start;
        for (int parent = 0; parent < 2; ++parent)
            for (int slot = 0; slot < 4; ++slot) {
                u16 move = moves[parent][slot];
                if (move && HasMove(sEggMoves + start, length, move)) GiveInheritedMove(egg, move);
            }
    }
    int first = GetBoxMonData(father, MON_DATA_SPECIES, NULL);
    int second = GetBoxMonData(mother, MON_DATA_SPECIES, NULL);
    BoxPokemon *donor = second == SPECIES_DITTO || (first == second && LCRandom() % 2) ? father : mother;
    u8 ball = (u8)GetBoxMonData(donor, MON_DATA_POKEBALL, NULL);
    if (!ball || ball == ITEM_MASTER_BALL || ball == ITEM_CHERISH_BALL) ball = ITEM_POKE_BALL;
    u16 extraBall = (u16)GetBoxMonData(donor, MON_DATA_RESERVED_158, NULL);
    if (extraBall == ITEM_PARK_BALL) ball = ITEM_POKE_BALL;
    if (extraBall >= ITEM_FAST_BALL && extraBall <= ITEM_BEAST_BALL)
        SetMonData(egg, MON_DATA_RESERVED_158, &extraBall);
    SetMonData(egg, MON_DATA_POKEBALL, &ball);
}
#endif
