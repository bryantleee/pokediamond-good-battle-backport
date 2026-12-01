#ifdef CFRU
#include "global.h"

struct SummaryList {
    u8 padding[0x13];
    u8 count;
    u8 selected;
};

struct SummaryScreen {
    u8 padding[0x24c];
    struct SummaryList *list;
};

/* Diamond has separate searches for an array of Pokémon, a party, and a PC
 * box. Each applies the current page's rules for selecting Eggs. */
extern int sub_0207B4A4(struct SummaryScreen *screen, int step);
int Cfru_NextSummaryMon(struct SummaryScreen *screen, int step);

int Cfru_NextSummaryMon(struct SummaryScreen *screen, int step) {
    struct SummaryList *list = screen->list;
    if (list->count <= 1 || (step != 1 && step != -1)) return -1;
    int next = sub_0207B4A4(screen, step);
    if (next >= 0) return next;
    u8 original = list->selected;
    list->selected = step > 0 ? 0xff : list->count;
    next = sub_0207B4A4(screen, step);
    list->selected = original;
    return next == original ? -1 : next;
}
#endif
