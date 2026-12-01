#include "pokemon_storage_system.h"

#include "global.h"

#include "msgdata/msg.naix"

#include "msgdata.h"
#include "pokemon.h"
#include "save.h"
#include "string16.h"

#ifdef CFRU
#include "constants/charcode.h"
#include "pokedex.h"
#include "cfru_facility.h"
#include "cfru_mega.h"
#include "MI_memory.h"


#define EXTRA_BOXES (NUM_BOXES - NUM_LEGACY_BOXES)
#define STORAGE_TAG 0xA7
struct FusionRecord {
    u32 personality;
    u32 trainerId;
    u16 hostSpecies;
    u8 originalAbility;
    u8 form;
    Pokemon partner;
};

#define STORAGE_MAGIC 0x584F4244 /* DBOX */
#define STORAGE_FLASH(slot) (0x30000u + (slot) * 0x40000u)

/* Written before the matching PC sector is committed in each flash slot. */
static struct StorageExtension {
    u32 magic;
    u32 version;
    u32 epoch;
    u32 generation;
    struct BoxPokemon boxes[EXTRA_BOXES][MONS_PER_BOX];
    u16 names[EXTRA_BOXES][BOX_NAME_LENGTH];
    u8 wallpapers[EXTRA_BOXES];
    u8 wardrobe;
    u8 seen[51];
    u8 caught[51];
    struct FusionRecord fusions[3];
    u16 streaks[4]; /* Save version 1. */
    u16 radarTarget;
    u8 searchLevels[899];
    u8 toolsFirst : 1;
    u8 dexShowsStats : 1;
    u8 wildDoubles : 1;
    u8 partner : 3;
    u8 hideMoveHpBars : 1;
    u8 hideLeadFollower : 1; /* Previously zero. Existing saves start with followers enabled. */
    u16 checksumV1;
    u16 extraStreaks[3];
    u16 blackoutSpawn;
    u16 checksumV2;
    u8 itemDescriptions[128];
    u16 checksumV3;
    u8 hisuiSeen, hisuiCaught;
    u8 hisuiSearchLevels[CFRU_LAST_BASE_SPECIES - SPECIES_CALYREX];
    u16 checksumV4;
    u16 mineStreaks[3]; /* The first Mine format retains its original streak. */
    u16 checksum;
} sExtra;
typedef char CheckFlashExtensionFits[(sizeof(sExtra) <= 0x8000) ? 1 : -1];

#define BOX_AT(pc, i) ((i) < NUM_LEGACY_BOXES ? (pc)->boxes[i] : sExtra.boxes[(i) - NUM_LEGACY_BOXES])
#define NAME_AT(pc, i) ((i) < NUM_LEGACY_BOXES ? (pc)->names[i] : sExtra.names[(i) - NUM_LEGACY_BOXES])
#define WALLPAPER_AT(pc, i) (*((i) < NUM_LEGACY_BOXES ? &(pc)->wallpapers[i] : &sExtra.wallpapers[(i) - NUM_LEGACY_BOXES]))

unsigned int Cfru_Wardrobe(void) {
    return sExtra.wardrobe & 15;
}

void Cfru_SetWardrobe(unsigned int style) {
    if (style > 5) return;
    sExtra.wardrobe = (u8)((sExtra.wardrobe & 0xf0) | style);
    Save_SetDirtyBit();
}

BOOL Cfru_OpenTools(u32 held) {
    return ((held & 0x200) != 0) != sExtra.toolsFirst;
}

void Cfru_SetToolsFirst(BOOL value) {
    sExtra.toolsFirst = value != 0;
    Save_SetDirtyBit();
}

BOOL Cfru_ItemDescriptionSeen(u16 item, BOOL mark) {
    if (!item || item / 8 >= sizeof(sExtra.itemDescriptions)) return TRUE;
    u8 *entry = &sExtra.itemDescriptions[item / 8];
    u8 mask = (u8)(1 << (item % 8));
    if (*entry & mask) return TRUE;
    if (mark) {
        *entry |= mask;
        Save_SetDirtyBit();
    }
    return FALSE;
}

BOOL Cfru_DexStatsMode(void) {
    return sExtra.dexShowsStats;
}

void Cfru_SetDexStatsMode(BOOL value) {
    sExtra.dexShowsStats = value != 0;
    Save_SetDirtyBit();
}

unsigned int Cfru_TrainerAppearance(void) {
    unsigned int appearance = sExtra.wardrobe >> 4;
    return appearance <= 10 ? appearance : 0;
}

void Cfru_SetTrainerAppearance(unsigned int appearance) {
    if (appearance > 10) return;
    sExtra.wardrobe = (u8)((appearance << 4) | Cfru_Wardrobe());
    Save_SetDirtyBit();
}

unsigned int Cfru_TravelPartner(void) {
    return sExtra.partner <= 5 ? sExtra.partner : 0;
}

void Cfru_SetTravelPartner(unsigned int partner) {
    if (partner > 5) return;
    sExtra.partner = partner;
    Save_SetDirtyBit();
}

BOOL Cfru_LeadFollowerEnabled(void) {
    return !sExtra.hideLeadFollower;
}

void Cfru_SetLeadFollowerEnabled(BOOL enabled) {
    sExtra.hideLeadFollower = !enabled;
    Save_SetDirtyBit();
}

BOOL Cfru_HideMoveHpBars(void) {
    return sExtra.hideMoveHpBars;
}

void Cfru_SetHideMoveHpBars(BOOL hide) {
    sExtra.hideMoveHpBars = hide != 0;
    Save_SetDirtyBit();
}

BOOL Cfru_WildDoublesEnabled(void) {
    return sExtra.wildDoubles;
}

void Cfru_SetWildDoubles(BOOL value) {
    sExtra.wildDoubles = value != 0;
    Save_SetDirtyBit();
}

BOOL Cfru_IsBoundFusion(u32 pid, u32 ot, u16 species) {
    for (int i = 0; i < NELEMS(sExtra.fusions); ++i) {
        struct FusionRecord *record = &sExtra.fusions[i];
        if (record->hostSpecies && record->hostSpecies == species &&
            record->personality == pid && record->trainerId == ot) return TRUE;
    }
    return FALSE;
}

BOOL Cfru_TransferBlocked(BoxPokemon *mon) {
    if (!mon) return FALSE;
    int species = (int)GetBoxMonData(mon,MON_DATA_SPECIES_OR_EGG,NULL);
    if (species != SPECIES_NECROZMA && species != SPECIES_KYUREM && species != SPECIES_CALYREX)
        return FALSE;
    int form = (int)GetBoxMonData(mon,MON_DATA_FORM,NULL);
    return form == 1 || form == 2 || Cfru_IsBoundFusion(mon->pid,GetBoxMonData(mon,MON_DATA_OT_ID,NULL),(u16)species);
}

int Cfru_TradePrompt(const void *screen) {
    const u8 *trade = screen;
    Party *ours = *(Party **)(trade+0x2218);
    Party *theirs = *(Party **)(trade+0x221C);
    int first = *(int *)(trade+0x88), second = *(int *)(trade+0x8C)-6;
    if (ours && (u32)first < Party_GetCount(ours) && Cfru_TransferBlocked(&Party_GetMonByIndex(ours,first)->box)) return 49;
    if (theirs && (u32)second < Party_GetCount(theirs) && Cfru_TransferBlocked(&Party_GetMonByIndex(theirs,second)->box)) return 49;
    return 21;
}

int Cfru_FuseParty(Party *party, int choice) {
    static const u16 pairs[][3] = {
        {SPECIES_NECROZMA, SPECIES_SOLGALEO, SPECIES_LUNALA},
        {SPECIES_KYUREM, SPECIES_RESHIRAM, SPECIES_ZEKROM},
        {SPECIES_CALYREX, SPECIES_GLASTRIER, SPECIES_SPECTRIER}
    };
    if (choice < 0 || choice >= 6) return 3;
    int host = choice / 2;
    u8 form = (u8)(1 + choice % 2);
    struct FusionRecord *record = &sExtra.fusions[host];
    if (record->hostSpecies && record->form != form) return 6;
    int partnerSlot = -1;
    Pokemon *primary = NULL;
    for (int i = 0; i < Party_GetCount(party); ++i) {
        Pokemon *mon = Party_GetMonByIndex(party, i);
        if (GetMonData(mon, MON_DATA_IS_EGG, NULL)) continue;
        int species = GetMonData(mon, MON_DATA_SPECIES, NULL);
        if (species == pairs[host][form] && partnerSlot < 0) partnerSlot = i;
        if (species != pairs[host][0] || primary) continue;
        if (record->hostSpecies) {
            if (record->personality != GetMonData(mon, MON_DATA_PERSONALITY, NULL) || record->trainerId != GetMonData(mon, MON_DATA_OT_ID, NULL)) continue;
        } else if (GetMonData(mon, MON_DATA_FORM, NULL)) continue;
        primary = mon;
    }
    if (!primary) return record->hostSpecies ? 5 : 3;
    if (record->hostSpecies) {
        if (!Party_AddMon(party, &record->partner)) return 4;
        form = 0;
        SetMonData(primary, MON_DATA_FORM, &form);
        SetMonData(primary, MON_DATA_ABILITY, &record->originalAbility);
        CalcMonStats(primary);
        MI_CpuClearFast(record, sizeof(*record));
        Save_SetDirtyBit();
        return 2;
    }
    if (partnerSlot < 0) return 3;
    record->partner = *Party_GetMonByIndex(party, partnerSlot);
    record->personality = primary->box.pid;
    record->trainerId = GetMonData(primary, MON_DATA_OT_ID, NULL);
    record->hostSpecies = pairs[host][0];
    record->form = form;
    record->originalAbility = (u8)GetMonData(primary, MON_DATA_ABILITY, NULL);
    SetMonData(primary, MON_DATA_FORM, &form);
    u8 ability = Cfru_FusedForm(pairs[host][0], form)->ability;
    SetMonData(primary, MON_DATA_ABILITY, &ability);
    CalcMonStats(primary);
    Party_RemoveMon(party, partnerSlot);
    Save_SetDirtyBit();
    return 1;
}

u16 Cfru_BlackoutSpawn(u16 last) {
    return sExtra.blackoutSpawn ? sExtra.blackoutSpawn : last;
}

void Cfru_SetBlackoutSpawn(u16 spawn) {
    sExtra.blackoutSpawn = spawn;
    Save_SetDirtyBit();
}

u16 Cfru_FacilityStreak(unsigned int format, BOOL finish, BOOL win) {
    u16 *streak;
    if (format >= 1 && format <= 4) streak = &sExtra.streaks[format - 1];
    else if (format >= 5 && format <= 7) streak = &sExtra.extraStreaks[format - 5];
    else if (format >= 8 && format <= 10) streak = &sExtra.mineStreaks[format - 8];
    else return 0;
    if (finish) {
        if (!win) *streak = 0;
        else if (*streak < 9999) ++*streak;
        Save_SetDirtyBit();
    }
    return *streak;
}

u16 Cfru_RadarTarget(void) {
    return sExtra.radarTarget;
}

void Cfru_SetRadarTarget(u16 species) {
    sExtra.radarTarget = species;
    Save_SetDirtyBit();
}

u8 Cfru_RadarSearchLevel(u16 species, BOOL increment) {
    int dex = species > 493 ? species - 8 : species;
    if (!species || (species > 493 && !Cfru_HasExpandedSpecies(species))) return 0;
    u8 *level = species > SPECIES_CALYREX ? &sExtra.hisuiSearchLevels[species - SPECIES_WYRDEER] : &sExtra.searchLevels[dex];
    if (increment && *level < 255) {
        ++*level;
        Save_SetDirtyBit();
    }
    return *level;
}

u16 Cfru_RadarSearchSpecies(u16 original, const void *table) {
    struct GrassSlot { u32 species; u16 minLevel, maxLevel; };
    const struct GrassSlot *slots = table;
    u16 target = sExtra.radarTarget;
    if (!target || !Pokedex_GetNatDexFlag(Save_Pokedex_Get(sub_020225F8()))) return original;
    if (Cfru_HasExpandedSpecies(target)) return target;
    for (int i = 0; i < 12; ++i) {
        if (slots[i].species == target) return target;
    }
    return original;
}

BOOL Cfru_DexFlag(u16 species, BOOL caught, BOOL set) {
    if (!Cfru_HasExpandedSpecies(species)) return FALSE;
    unsigned int index = species > SPECIES_CALYREX ? species - SPECIES_WYRDEER : species - SPECIES_VICTINI;
    u8 mask = (u8)(1u << (index % 8));
    u8 *flag = species > SPECIES_CALYREX ? (caught ? &sExtra.hisuiCaught : &sExtra.hisuiSeen)
        : &(caught ? sExtra.caught : sExtra.seen)[index / 8];
    if (set && !(*flag & mask)) {
        *flag |= mask;
        Save_SetDirtyBit();
    }
    return (*flag & mask) != 0;
}

static void InitializeExtraBoxes(void) {
    struct BoxPokemon empty;
    MI_CpuClearFast(&sExtra, sizeof(sExtra));
    ZeroBoxMonData(&empty);
    for (int i = 0; i < EXTRA_BOXES; ++i) {
        int number = NUM_LEGACY_BOXES + i + 1;
        u16 *name = sExtra.names[i];
        name[0] = CHAR_B;
        name[1] = CHAR_O;
        name[2] = CHAR_X;
        name[3] = CHAR_SPACE;
        name[4] = CHAR_0 + number / 10;
        name[5] = CHAR_0 + number % 10;
        name[6] = EOS;
        sExtra.wallpapers[i] = (number - 1) % NUM_DEFAULT_WALLPAPERS;
        for (int slot = 0; slot < MONS_PER_BOX; ++slot) {
            sExtra.boxes[i][slot] = empty;
        }
    }
}

BOOL PCStorage_ReadExtension(struct SaveData *save, u8 *region, unsigned int slot, BOOL initialize) {
    struct PCStorage *pc = (struct PCStorage *)(region + save->arrayHeaders[35].offset);
    struct SaveChunkFooter *footer = sub_020228B8(save, region, 1);
    if (pc->pad_byte != STORAGE_TAG) {
        if (initialize) {
            InitializeExtraBoxes();
            save->largeSectorChanged = TRUE;
        }
        return pc->curBox < NUM_LEGACY_BOXES;
    }
    if (pc->curBox >= NUM_BOXES || !FlashLoadChunk(STORAGE_FLASH(slot), &sExtra, sizeof(sExtra))) {
        return FALSE;
    }
    if (sExtra.magic != STORAGE_MAGIC || sExtra.epoch != footer->unk_0 ||
        sExtra.generation != footer->offset) return FALSE;
    static u16 *const checksums[] = {
        &sExtra.checksumV1, &sExtra.checksumV2, &sExtra.checksumV3,
        &sExtra.checksumV4, &sExtra.checksum
    };
    if (!sExtra.version || sExtra.version > NELEMS(checksums)) return FALSE;
    u16 *checksum = checksums[sExtra.version - 1];
    u32 size = (u32)((u8 *)checksum - (u8 *)&sExtra);
    if (*checksum != MATH_CalcCRC16CCITT(&save->crcTable, &sExtra, size)) return FALSE;
    if (sExtra.version < NELEMS(checksums)) {
        // Every extension is append-only. Flash following an older checksum can
        // contain erased bytes or a previous transaction.
        size += sizeof(*checksum);
        memset((u8 *)&sExtra + size, 0, sizeof(sExtra) - size);
        if (initialize) save->largeSectorChanged = TRUE;
    }
    return TRUE;
}

BOOL PCStorage_WriteExtension(struct SaveData *save, unsigned int slot) {
    struct PCStorage *pc = SaveArray_Get(save, 35);
    sExtra.magic = STORAGE_MAGIC;
    sExtra.version = 5;
    sExtra.epoch = save->unk_20214;
    sExtra.generation = save->unk_20218[1];
    sExtra.checksum = MATH_CalcCRC16CCITT(&save->crcTable, &sExtra, (u32)((u8 *)&sExtra.checksum - (u8 *)&sExtra));
    if (!FlashWriteChunk(STORAGE_FLASH(slot), (u8 *)&sExtra, sizeof(sExtra))) {
        return FALSE;
    }
    pc->pad_byte = STORAGE_TAG;
    return TRUE;
}
#else
#define BOX_AT(pc, i) ((pc)->boxes[i])
#define NAME_AT(pc, i) ((pc)->names[i])
#define WALLPAPER_AT(pc, i) ((pc)->wallpapers[i])
#endif

void PCStorage_Init(struct PCStorage *pc) {
    PCStorage_InitializeBoxes(pc);
    Save_SetDirtyBit();
}

u32 PCStorage_sizeof(void) {
    return sizeof(struct PCStorage);
}

void PCStorage_InitializeBoxes(struct PCStorage *pc) {
    int i, j;
#ifdef CFRU
    InitializeExtraBoxes();
#endif
    for (i = 0; i < NUM_LEGACY_BOXES; i++) {
        for (j = 0; j < MONS_PER_BOX; j++) {
            ZeroBoxMonData(&pc->boxes[i][j]);
        }
    }
    for (i = 0, j = 0; i < NUM_LEGACY_BOXES; i++) {
        pc->wallpapers[i] = (u8)j;
        j++;
        if (j >= NUM_DEFAULT_WALLPAPERS) {
            j = 0;
        }
    }
    pc->unlockedWallpapers = 0;
    struct MsgData *msgData = NewMsgDataFromNarc(MSGDATA_LOAD_LAZY, NARC_MSGDATA_MSG, NARC_msg_narc_0014_bin, HEAP_ID_DEFAULT);
    if (msgData != NULL) {
        for (i = 0; i < NUM_LEGACY_BOXES; i++) {
            ReadMsgDataIntoU16Array(msgData, (u32)(i + 6), pc->names[i]);
        }
        DestroyMsgData(msgData);
    }
    pc->curBox = 0;
}

BOOL PCStorage_PlaceMonInFirstEmptySlotInAnyBox(struct PCStorage *pc, struct BoxPokemon *boxmon) {
    int i = (int)pc->curBox;
    do {
        RestoreBoxMonPP(boxmon);
        if (PCStorage_PlaceMonInBoxFirstEmptySlot(pc, i, boxmon)) {
            Save_SetDirtyBit();
            return TRUE;
        }
        i++;
        if (i >= NUM_BOXES) {
            i = 0;
        }
    } while (i != pc->curBox);
    return FALSE;
}

BOOL PCStorage_PlaceMonInBoxFirstEmptySlot(struct PCStorage *pc, int boxno, struct BoxPokemon *boxmon) {
    RestoreBoxMonPP(boxmon);
    if (boxno == -1) {
        boxno = (int)pc->curBox;
    }
    for (int i = 0; i < MONS_PER_BOX; i++) {
        if (GetBoxMonData(&BOX_AT(pc, boxno)[i], MON_DATA_SPECIES, NULL) == SPECIES_NONE) {
            BOX_AT(pc, boxno)[i] = *boxmon;
            Save_SetDirtyBit();
            return TRUE;
        }
    }
    return FALSE;
}

BOOL PCStorage_PlaceMonInBoxByIndexPair(struct PCStorage *pc, int boxno, int slotno, struct BoxPokemon *boxmon) {
    RestoreBoxMonPP(boxmon);
    if (boxno == -1) {
        boxno = (int)pc->curBox;
    }
    if (boxno < NUM_BOXES && slotno < MONS_PER_BOX) {
        BOX_AT(pc, boxno)[slotno] = *boxmon;
        Save_SetDirtyBit();
        return TRUE;
    }
    GF_ASSERT(0);
    return FALSE;
}

void PCStorage_DeleteBoxMonByIndexPair(struct PCStorage *pc, int boxno, int slotno) {
    if (boxno == -1) {
        boxno = (int)pc->curBox;
    }
    if (slotno < MONS_PER_BOX && boxno < NUM_BOXES) {
        ZeroBoxMonData(&BOX_AT(pc, boxno)[slotno]);
        Save_SetDirtyBit();
        return;
    }
    GF_ASSERT(0);
}

int PCStorage_GetActiveBox(struct PCStorage *pc) {
    return (int)pc->curBox;
}

int PCStorage_FindFirstBoxWithEmptySlot(struct PCStorage *pc) {
    int i, j;
    i = (int)pc->curBox;
    do {
        for (j = 0; j < (int)MONS_PER_BOX; j++) {
            if (!GetBoxMonData(&BOX_AT(pc, i)[j], MON_DATA_SPECIES_EXISTS, NULL)) {
                return i;
            }
        }
        i++;
        if (i >= (int)NUM_BOXES) {
            i = 0;
        }
    } while (i != pc->curBox);
    return (int)NUM_BOXES;
}

BOOL PCStorage_FindFirstEmptySlot(struct PCStorage *pc, int *boxno, int *slotno) {
    if (*boxno == -1) {
        *boxno = (int)pc->curBox;
    }
    int i = *boxno, j = *slotno;
    do {
        while (j < (int)MONS_PER_BOX) {
            if (!GetBoxMonData(&BOX_AT(pc, i)[j], MON_DATA_SPECIES_EXISTS, NULL)) {
                *boxno = i;
                *slotno = j;
                return TRUE;
            }
            j++;
        }
        i++;
        if (i >= (int)NUM_BOXES) {
            i = 0;
        }
        if (i == *boxno) {
            break;
        }
        j = 0;
    } while (1);
#ifdef CFRU
    return FALSE;
#else
    return (int)NUM_BOXES; // bug: should return FALSE if reached
#endif
}

int PCStorage_CountMonsAndEggsInAllBoxes(struct PCStorage *pc) {
    int i, j, count = 0;
    for (i = 0; i < (int)NUM_BOXES; i++) {
        for (j = 0; j < (int)MONS_PER_BOX; j++) {
            if (GetBoxMonData(&BOX_AT(pc, i)[j], MON_DATA_SPECIES_EXISTS, NULL)) {
                count++;
            }
        }
    }
    return count;
}

void PCStorage_SetActiveBox(struct PCStorage *pc, int boxno) {
    if (boxno < NUM_BOXES) {
        pc->curBox = (u32)boxno;
        Save_SetDirtyBit();
        return;
    }
    GF_ASSERT(0);
}

u8 PCStorage_GetBoxWallpaper(struct PCStorage *pc, int boxno) {
    if (boxno < NUM_BOXES) {
        return WALLPAPER_AT(pc, boxno);
    }
    GF_ASSERT(0);
    return 0;
}

void PCStorage_SetBoxWallpaper(struct PCStorage *pc, int boxno, u8 wallpaper) {
    if (boxno == -1) {
        boxno = (int)pc->curBox;
    }
    if (boxno < NUM_BOXES && wallpaper < NUM_WALLPAPERS) {
        WALLPAPER_AT(pc, boxno) = wallpaper;
        Save_SetDirtyBit();
        return;
    }
    GF_ASSERT(0);
}

void PCStorage_GetBoxName(struct PCStorage *pc, int boxno, struct String *ret) {
    if (boxno == -1) {
        boxno = (int)pc->curBox;
    }
    if (boxno < NUM_BOXES) {
        CopyU16ArrayToString(ret, NAME_AT(pc, boxno));
        return;
    }
    GF_ASSERT(0);
}

void PCStorage_SetBoxName(struct PCStorage *pc, int boxno, struct String *src) {
    if (boxno == -1) {
        boxno = (int)pc->curBox;
    }
    if (boxno < NUM_BOXES) {
        CopyStringToU16Array(src, NAME_AT(pc, boxno), BOX_NAME_LENGTH);
        Save_SetDirtyBit();
    }
}

int PCStorage_CountMonsAndEggsInBox(struct PCStorage *pc, int boxno) {
    if (boxno == -1) {
        boxno = (int)pc->curBox;
    }
    if (boxno < NUM_BOXES) {
        int i, count = 0;
        for (i = 0; i < (int)MONS_PER_BOX; i++) {
            if (GetBoxMonData(&BOX_AT(pc, boxno)[i], MON_DATA_SPECIES_EXISTS, NULL)) {
                count++;
            }
        }
        return count;
    }
    GF_ASSERT(0);
    return 0;
}

int PCStorage_CountMonsInBox(struct PCStorage *pc, int boxno) {
    if (boxno == -1) {
        boxno = (int)pc->curBox;
    }
    if (boxno < NUM_BOXES) {
        int i, count = 0;
        for (i = 0; i < (int)MONS_PER_BOX; i++) {
            if (GetBoxMonData(&BOX_AT(pc, boxno)[i], MON_DATA_SPECIES_EXISTS, NULL) && !GetBoxMonData(&BOX_AT(pc, boxno)[i], MON_DATA_IS_EGG, NULL)) {
                count++;
            }
        }
        return count;
    }
    GF_ASSERT(0);
    return 0;
}

int PCStorage_CountMonsInAllBoxes(struct PCStorage *pc) {
    int count, i;
    for (i = 0, count = 0; i < NUM_BOXES; i++) {
        count += PCStorage_CountMonsInBox(pc, i);
    }
    return count;
}

void PCStorage_SetBoxMonDataByIndexPair(struct PCStorage *pc, int boxno, int slotno, u32 attr, void *value) {
    if (boxno >= NUM_BOXES) {
        GF_ASSERT(boxno == -1);
    }
    GF_ASSERT(slotno < MONS_PER_BOX);
    if (boxno == -1) {
        boxno = (int)pc->curBox;
    }
    SetBoxMonData(&BOX_AT(pc, boxno)[slotno], (int)attr, value);
    Save_SetDirtyBit();
}

struct BoxPokemon *PCStorage_GetMonByIndexPair(struct PCStorage *pc, int boxno, int slotno) {
    if (boxno >= NUM_BOXES) {
        GF_ASSERT(boxno == -1);
    }
    GF_ASSERT(slotno < MONS_PER_BOX);
    if (boxno == -1) {
        boxno = (int)pc->curBox;
    }
    return &BOX_AT(pc, boxno)[slotno];
}

void PCStorage_UnlockBonusWallpaper(struct PCStorage *pc, int wallpaper) {
    GF_ASSERT(wallpaper < NUM_BONUS_WALLPAPERS);
    pc->unlockedWallpapers |= (1u << wallpaper);
    Save_SetDirtyBit();
}

BOOL PCStorage_IsBonusWallpaperUnlocked(struct PCStorage *pc, int wallpaper) {
    GF_ASSERT(wallpaper < NUM_BONUS_WALLPAPERS);
    return (pc->unlockedWallpapers & (1u << wallpaper)) != 0;
}

int PCStorage_CountUnlockedBonusWallpapers(struct PCStorage *pc) {
    int i, count;
    for (i = 0, count = 0; i < NUM_BONUS_WALLPAPERS; i++) {
        if (PCStorage_IsBonusWallpaperUnlocked(pc, i)) {
            count++;
        }
    }
    return count;
}
