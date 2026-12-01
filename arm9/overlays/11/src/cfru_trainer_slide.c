#ifdef CFRU
#include "global.h"
#include "cfru_mega.h"
#include "cfru_trainer_slide.h"
#include "constants/battle.h"
#include "constants/trainers.h"
#include "msgdata.h"
#include "pokemon.h"

extern int ov11_0222FF74(void *system);
extern int ov11_02230140(void *system, int battler);
extern Party *ov11_0222FF88(void *system, int battler);
extern const u32 gCfruBattleContextSize;

// The controller transports the trainer-message key in one byte. Retail uses
// small keys for trainer dialogue and 100/101 for win/loss messages.
enum { SLIDE_KEY = 192, FIRST_SLIDE_MESSAGE = 2386 };

static int FirstLossLine(int trainer, BOOL tower) {
    static const struct { u16 trainer; u8 line; } speech[] = {
        {TRAINER_LEADER_ROARK_ROARK, 0}, {TRAINER_LEADER_GARDENIA_GARDENIA, 1},
        {TRAINER_LEADER_MAYLENE_MAYLENE, 2}, {TRAINER_LEADER_WAKE_WAKE, 3},
        {TRAINER_LEADER_FANTINA_FANTINA, 4}, {TRAINER_LEADER_BYRON_BYRON, 5},
        {TRAINER_LEADER_CANDICE_CANDICE, 6}, {TRAINER_LEADER_VOLKNER_VOLKNER, 7},
        {TRAINER_ELITE_FOUR_AARON_AARON, 8}, {TRAINER_ELITE_FOUR_BERTHA_BERTHA, 9},
        {TRAINER_ELITE_FOUR_FLINT_FLINT, 10}, {TRAINER_ELITE_FOUR_LUCIEN_LUCIAN, 11},
        {TRAINER_CHAMPION_CYNTHIA, 12}, {TRAINER_GALACTIC_BOSS_CYRUS, 13},
        {TRAINER_GALACTIC_BOSS_CYRUS_2, 13}
    };
    if (tower) return 14;
    for (int i = 0; i < NELEMS(speech); ++i)
        if (speech[i].trainer == trainer) return speech[i].line;
    return -1;
}

BOOL Cfru_TrainerSlide(void *system, u8 *ctx, int battler, BOOL dynamax) {
    int type = ov11_0222FF74(system);
    if (!(type & BATTLE_TYPE_TRAINER) || (type & (BATTLE_TYPE_LINK | BATTLE_TYPE_MULTI | BATTLE_TYPE_INGAME_PARTNER))
        || !(battler & 1) || (unsigned)battler >= 4) return FALSE;
    CfruMegaState *state = (CfruMegaState *)(ctx + gCfruBattleContextSize - sizeof(CfruMegaState));
    int flag = dynamax ? 2 : 1;
    if (state->trainerSlides & flag) return FALSE;
    int trainer = ov11_02230140(system, battler);
    int line;
    if (dynamax) {
        line = trainer == TRAINER_CHAMPION_CYNTHIA ? 16 : 15;
    } else {
        line = FirstLossLine(trainer, (type & BATTLE_TYPE_TOWER) != 0);
        if (line < 0) return FALSE;
        Party *party = ov11_0222FF88(system, battler);
        int count = Party_GetCount(party), alive = 0;
        for (int i = 0; i < count; ++i) {
            if (i == ctx[0x219C + battler]) continue;
            Pokemon *mon = Party_GetMonByIndex(party, i);
            if (GetMonData(mon, MON_DATA_HP, NULL)) ++alive;
        }
        if (!alive || alive != count - 1) return FALSE;
    }
    state->trainerSlides |= (u8)flag;
    *(int *)(ctx + 0x130) = SLIDE_KEY + line;
    return TRUE;
}

void Cfru_ReadSlideMessage(int key, String *dest) {
    ReadMsgData_NewNarc_ExistingString(NARC_MSGDATA_MSG, 558, FIRST_SLIDE_MESSAGE + key - SLIDE_KEY, HEAP_ID_5, dest);
}
#endif
