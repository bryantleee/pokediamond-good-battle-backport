#include <nitro.h>
#include <string.h>
#include "pokemon.h"
#include "party.h"
#include "pokedex.h"
#include "pokemon_storage_system.h"
#include "player_data.h"
#include "save.h"
#include "unk_02022504.h"
#include "map_header.h"
#include "gf_rtc.h"
#include "math_util.h"
#include "cfru_regional.h"
#include "cfru_gimmick.h"

#define CR_GAME 10
#define CrParty SaveArray_Party_Get
#define CrCountParty Party_GetCount
#define CrGetPartyMon Party_GetMonByIndex
#define CrAddParty Party_AddMon
#define CrReplaceParty ReplacePartySlotWithMon
#define CrStore(ctx, box) PCStorage_PlaceMonInFirstEmptySlotInAnyBox(SaveArray_PCStorage_Get(ctx), box)
#define CrCaught(ctx, mon) Pokedex_SetMonCaughtFlag(Save_Pokedex_Get(ctx), mon)
#define CrProfile Save_PlayerData_GetProfile
#define CrNameOT PlayerProfile_GetNamePtr
#define CrIdOT PlayerProfile_GetTrainerID
#define CrSexOT PlayerProfile_GetTrainerGender
#define CrLang PlayerProfile_GetLanguage
#define CrDate GF_RTC_CopyDate
#define CrRoll LCRandom
#define CrPersonal GetMonBaseStat_HandleFormConversion
#define CrRatio BASE_GENDER_RATIO
#define CrFriend BASE_FRIENDSHIP
#define CrAbility1 BASE_ABILITY_1
#define CrAbility2 BASE_ABILITY_2
#define CrHPBase BASE_HP
#define CrCreate(mon,sp,lv,pid,ot) CreateMon(mon,sp,lv,0,TRUE,pid,OT_ID_PRESET,ot)
#define CrSet SetMonData
#define CrGet GetMonData
#define CrCaptureData(mon,p,ball,loc,terrain) sub_0206A014(mon,p,ball,loc,terrain,HEAP_ID_FIELD)
#define CrRecalc CalcMonLevelAndStats
#define CrLearnset LoadLevelUpLearnset_HandleAlternateForm
#define CrNickname MON_DATA_NICKNAME_FLAT_COMPARE
#define CrBoxLock AcquireMonLock
#define CrBoxUnlock ReleaseMonLock
// Diamond's local-field save begins with its player's current Location.
#define CrMap(ctx) MapHeader_GetMapSec(*(const int *)SaveArray_Get(ctx, 6))
#define CrSaveChanged() ((void)0)

#include "constants/items.h"
#include "constants/cfru_species.h"
int Cfru_MemoryType(unsigned item);
