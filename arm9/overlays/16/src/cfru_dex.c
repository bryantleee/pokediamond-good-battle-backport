#ifdef CFRU
#include "global.h"
#include "heap.h"
#include "pokedex.h"

#include "constants/species.h"

#define NATIONAL_TOTAL CFRU_NATIONAL_DEX_COUNT
#define UNSEEN_ROW 0xFFFF

typedef struct {
    int species;
    int seenOrCaught;
} DexRow;

typedef struct {
    DexRow rows[NATIONAL_TOTAL];
    int displayOrder[NATIONAL_TOTAL];
} DexLists;

// The retail cursor and counter offsets are shared with the rest of overlay 16.
// The two variable-length lists share one allocation owned by the browser.
typedef struct {
    struct Pokedex *save;
    DexLists *lists;
    u8 legacyRows[0xF6C - 8];
    int current;
    int count;
    u8 legacyOrder[0x1728 - 0xF74];
    int displayCursor;
    int displayCount;
} DexBrowser;

void Cfru_DexListsInit(DexBrowser *browser, enum HeapID heap);
void Cfru_DexListsFree(DexBrowser *browser);
void Cfru_DexFillRows(DexLists **listSlot, struct Pokedex *save, const u16 *species, int count);
void Cfru_DexDisplayOrder(DexLists **listSlot, const u16 *species, int count);
void Cfru_DexFilteredOrder(DexLists **listSlot);
void Cfru_DexTotals(DexLists **listSlot, int *seen, int *caught);
int Cfru_DexFind(DexBrowser *browser, int species);
DexRow *Cfru_DexRow(DexBrowser *browser, int i);
int Cfru_DexSelectedSpecies(DexBrowser *browser);
int Cfru_DexSelectedStatus(DexBrowser *browser);
int Cfru_DexDisplayIndex(DexBrowser *browser, int i);

static DexBrowser *BrowserFromSlot(DexLists **listSlot) {
    return (DexBrowser *)((u8 *)listSlot - 4);
}

void Cfru_DexListsInit(DexBrowser *browser, enum HeapID heap) {
    browser->lists = Heap_Alloc(heap, sizeof(DexLists));
    GF_ASSERT(browser->lists != NULL);
}

void Cfru_DexListsFree(DexBrowser *browser) {
    Heap_Free(browser->lists);
}

int Cfru_DexFind(DexBrowser *browser, int species) {
    int i;
    for (i = 0; i < browser->count; i++)
        if (browser->lists->rows[i].species == species) break;
    return i;
}

DexRow *Cfru_DexRow(DexBrowser *browser, int i) {
    return (i >= 0 && i < browser->count) ? &browser->lists->rows[i] : NULL;
}

int Cfru_DexSelectedSpecies(DexBrowser *browser) {
    return browser->lists->rows[browser->current].species;
}

int Cfru_DexSelectedStatus(DexBrowser *browser) {
    return browser->lists->rows[browser->current].seenOrCaught;
}

int Cfru_DexDisplayIndex(DexBrowser *browser, int i) {
    return browser->lists->displayOrder[i];
}

void Cfru_DexFillRows(DexLists **listSlot, struct Pokedex *save, const u16 *species, int count) {
    DexBrowser *browser = BrowserFromSlot(listSlot);
    GF_ASSERT(count <= NATIONAL_TOTAL);
    browser->count = count;
    for (int i = 0; i < count; i++) {
        browser->lists->rows[i].species = species[i];
        browser->lists->rows[i].seenOrCaught = Pokedex_CheckMonCaughtFlag(save, species[i]) ? 2 : 1;
    }
}

void Cfru_DexDisplayOrder(DexLists **listSlot, const u16 *species, int count) {
    DexBrowser *browser = BrowserFromSlot(listSlot);
    int next = 0;
    browser->displayCount = 0;
    for (int i = 0; i < count && next < browser->count; i++) {
        browser->lists->displayOrder[i] = (browser->lists->rows[next].species == species[i]) ? next++ : UNSEEN_ROW;
        browser->displayCount++;
    }
}

void Cfru_DexFilteredOrder(DexLists **listSlot) {
    DexBrowser *browser = BrowserFromSlot(listSlot);
    browser->displayCount = browser->count;
    for (int i = 0; i < browser->count; i++) browser->lists->displayOrder[i] = i;
}

void Cfru_DexTotals(DexLists **listSlot, int *seen, int *caught) {
    DexBrowser *browser = BrowserFromSlot(listSlot);
    *seen = browser->count;
    *caught = 0;
    for (int i = 0; i < browser->count; i++) *caught += browser->lists->rows[i].seenOrCaught == 2;
}
#endif
