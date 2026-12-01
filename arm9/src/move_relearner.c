#include "move_relearner.h"

#include "global.h"

#include "pokemon.h"

#ifdef CFRU
#include "cfru_tutors.inc"
int ResolveMonForm(int species, int form);
#endif

MoveRelearner *MoveRelearner_New(enum HeapID heapID) {
    MoveRelearner *ret = Heap_Alloc(heapID, sizeof(MoveRelearner));
    memset(ret, 0, sizeof(MoveRelearner));
    return ret;
}

void MoveRelearner_Delete(MoveRelearner *moveRelearner) {
#ifdef CFRU
    // Overlay 76 reads the move list throughout the reminder dialogue.
    Heap_Free(moveRelearner->eligibleMoves);
#endif
    Heap_Free(moveRelearner);
}

#ifdef CFRU
static BOOL MoveListContains(const u16 *moves, int count, u16 candidate) {
    for (int i = 0; i < count; i++) {
        if (moves[i] == candidate) return TRUE;
    }
    return FALSE;
}
#endif

u16 *MoveRelearner_GetEligibleLevelUpMoves(Pokemon *mon, enum HeapID heapID) {
    u16 species = GetMonData(mon, MON_DATA_SPECIES, NULL);
    u8 form = GetMonData(mon, MON_DATA_FORM, NULL);
    u8 level = GetMonData(mon, MON_DATA_LEVEL, NULL);
    u16 moves[MAX_MON_MOVES];

    for (u8 i = 0; i < MAX_MON_MOVES; ++i) {
        moves[i] = GetMonData(mon, MON_DATA_MOVE1 + i, NULL);
    }

    LevelUpEntry *tableFromFile = Heap_Alloc(heapID, LEVEL_UP_LEARNSET_MAX * sizeof(LevelUpEntry));
#ifdef CFRU
    int record = ResolveMonForm(species, form);
    u16 firstTutor = 0, endTutor = 0;
    if (record >= 0 && record + 1 < (int)NELEMS(sTutorOffsets)) {
        firstTutor = sTutorOffsets[record];
        endTutor = sTutorOffsets[record + 1];
    }
    u16 *returnTable = Heap_Alloc(heapID, (LEVEL_UP_LEARNSET_MAX + endTutor - firstTutor) * sizeof(u16));
    u16 count = 0;
    LoadLevelUpLearnset_HandleAlternateForm(species, form, tableFromFile);
    for (int i = 0; i < LEVEL_UP_LEARNSET_MAX && tableFromFile[i] != LEVEL_UP_LEARNSET_END; i++) {
        if (LEVEL_UP_LEARNSET_LVL(tableFromFile[i]) <= level) {
            u16 candidate = LEVEL_UP_LEARNSET_MOVE(tableFromFile[i]);
            if (!MoveListContains(moves, MAX_MON_MOVES, candidate) && !MoveListContains(returnTable, count, candidate)) {
                returnTable[count++] = candidate;
            }
        }
    }
    for (int i = firstTutor; i < endTutor; i++) {
        u16 candidate = sTutorMoves[i];
        if (!MoveListContains(moves, MAX_MON_MOVES, candidate) && !MoveListContains(returnTable, count, candidate)) {
            returnTable[count++] = candidate;
        }
    }
    returnTable[count] = LEVEL_UP_LEARNSET_END;
#else
    u16 *returnTable = Heap_Alloc(heapID, LEVEL_UP_LEARNSET_MAX * 2);

    LoadLevelUpLearnset_HandleAlternateForm(species, form, tableFromFile);

    for (u8 i = 0, j, k = 0; i < LEVEL_UP_LEARNSET_MAX; i++) {
        if (tableFromFile[i] == LEVEL_UP_LEARNSET_END) {
            returnTable[k] = LEVEL_UP_LEARNSET_END;
            break;
        } else if (LEVEL_UP_LEARNSET_LVL(tableFromFile[i]) > level) {
            continue;
        } else {
            tableFromFile[i] = LEVEL_UP_LEARNSET_MOVE(tableFromFile[i]);
            for (j = 0; j < MAX_MON_MOVES; j++) {
                if (tableFromFile[i] == moves[j]) {
                    break;
                }
            }
            if (j == MAX_MON_MOVES) {
                for (j = 0; j < k; j++) {
                    if (returnTable[j] == tableFromFile[i]) {
                        break;
                    }
                }
                if (j == k) {
                    returnTable[k] = (u16)tableFromFile[i];
                    k++;
                }
            }
        }
    }
#endif
    Heap_Free(tableFromFile);
    return returnTable;
}

BOOL MoveRelearner_IsValidMove(const u16 *ptr) {
    return *ptr != LEVEL_UP_LEARNSET_END;
}
