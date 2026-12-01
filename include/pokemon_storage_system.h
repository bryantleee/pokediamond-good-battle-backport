#ifndef POKEDIAMOND_POKEMON_STORAGE_SYSTEM_H
#define POKEDIAMOND_POKEMON_STORAGE_SYSTEM_H

#include "pokemon.h"

#define NUM_LEGACY_BOXES       18u
#ifdef CFRU
#define NUM_BOXES              25u
#else
#define NUM_BOXES              NUM_LEGACY_BOXES
#endif
#define MONS_PER_BOX           30u
#define BOX_NAME_LENGTH        20u
#define NUM_DEFAULT_WALLPAPERS 16u
#define NUM_BONUS_WALLPAPERS   8u
#define NUM_WALLPAPERS         ((u32)(NUM_DEFAULT_WALLPAPERS + NUM_BONUS_WALLPAPERS))

typedef struct PCStorage {
    /* 0x00000 */ u32 curBox;
    /* 0x00004 */ struct BoxPokemon boxes[NUM_LEGACY_BOXES][MONS_PER_BOX];
    /* 0x11EE4 */ u16 names[NUM_LEGACY_BOXES][BOX_NAME_LENGTH];
    /* 0x121B4 */ u8 wallpapers[NUM_LEGACY_BOXES];
    /* 0x121C6 */ u8 unlockedWallpapers;
    /* 0x121C7 */ u8 pad_byte; // suppresses mwcc warning
} PCStorage;

#ifdef CFRU
struct SaveData;
unsigned int Cfru_Wardrobe(void);
void Cfru_SetWardrobe(unsigned int style);
unsigned int Cfru_TrainerAppearance(void);
void Cfru_SetTrainerAppearance(unsigned int appearance);
unsigned int Cfru_TravelPartner(void);
void Cfru_SetTravelPartner(unsigned int partner);
BOOL Cfru_LeadFollowerEnabled(void);
void Cfru_SetLeadFollowerEnabled(BOOL enabled);
BOOL Cfru_HideMoveHpBars(void);
void Cfru_SetHideMoveHpBars(BOOL hide);
BOOL Cfru_WildDoublesEnabled(void);
void Cfru_SetWildDoubles(BOOL value);
u16 Cfru_BlackoutSpawn(u16 last);
void Cfru_SetBlackoutSpawn(u16 spawn);
BOOL Cfru_ItemDescriptionSeen(u16 item, BOOL mark);
BOOL Cfru_DexStatsMode(void);
void Cfru_SetDexStatsMode(BOOL value);
BOOL Cfru_OpenTools(u32 held);
void Cfru_SetToolsFirst(BOOL value);
BOOL Cfru_TransferBlocked(BoxPokemon *mon);
int Cfru_TradePrompt(const void *screen);
BOOL Cfru_IsBoundFusion(u32 pid, u32 ot, u16 species);
int Cfru_FuseParty(Party *party, int choice);
u16 Cfru_RadarTarget(void);
void Cfru_SetRadarTarget(u16 species);
u8 Cfru_RadarSearchLevel(u16 species, BOOL increment);
u16 Cfru_RadarSearchSpecies(u16 original, const void *table);
BOOL Cfru_DexFlag(u16 species, BOOL caught, BOOL set);
BOOL PCStorage_ReadExtension(struct SaveData *save, u8 *region, unsigned int slot, BOOL initialize);
BOOL PCStorage_WriteExtension(struct SaveData *save, unsigned int slot);
#endif

void PCStorage_Init(struct PCStorage *pc);
u32 PCStorage_sizeof(void);
void PCStorage_InitializeBoxes(struct PCStorage *pc);
BOOL PCStorage_PlaceMonInFirstEmptySlotInAnyBox(struct PCStorage *pc, struct BoxPokemon *boxmon);
BOOL PCStorage_PlaceMonInBoxFirstEmptySlot(struct PCStorage *pc, int boxno, struct BoxPokemon *boxmon);
BOOL PCStorage_PlaceMonInBoxByIndexPair(struct PCStorage *pc, int boxno, int slotno, struct BoxPokemon *boxmon);
void PCStorage_DeleteBoxMonByIndexPair(struct PCStorage *pc, int boxno, int slotno);
int PCStorage_GetActiveBox(struct PCStorage *pc);
int PCStorage_FindFirstBoxWithEmptySlot(struct PCStorage *pc);
BOOL PCStorage_FindFirstEmptySlot(struct PCStorage *pc, int *boxno, int *slotno);
int PCStorage_CountMonsAndEggsInAllBoxes(struct PCStorage *pc);
void PCStorage_SetActiveBox(struct PCStorage *pc, int boxno);
u8 PCStorage_GetBoxWallpaper(struct PCStorage *pc, int boxno);
void PCStorage_SetBoxWallpaper(struct PCStorage *pc, int boxno, u8 wallpaper);
void PCStorage_GetBoxName(struct PCStorage *pc, int boxno, struct String *ret);
void PCStorage_SetBoxName(struct PCStorage *pc, int boxno, struct String *src);
int PCStorage_CountMonsAndEggsInBox(struct PCStorage *pc, int boxno);
int PCStorage_CountMonsInBox(struct PCStorage *pc, int boxno);
int PCStorage_CountMonsInAllBoxes(struct PCStorage *pc);
void PCStorage_SetBoxMonDataByIndexPair(struct PCStorage *pc, int boxno, int slotno, u32 attr, void *value);
struct BoxPokemon *PCStorage_GetMonByIndexPair(struct PCStorage *pc, int boxno, int slotno);
void PCStorage_UnlockBonusWallpaper(struct PCStorage *pc, int wallpaper);
BOOL PCStorage_IsBonusWallpaperUnlocked(struct PCStorage *pc, int wallpaper);
int PCStorage_CountUnlockedBonusWallpapers(struct PCStorage *pc);

#endif // POKEDIAMOND_POKEMON_STORAGE_SYSTEM_H
