#ifdef CFRU
#include "cfru_party_items.h"
#include "itemtool.h"
#include "list_menu_items.h"
#include "msgdata.h"

extern void sub_02074480(u8 *menu, int *state);
extern void sub_02074538(u8 *menu);
extern void sub_02074584(u8 *menu);
extern void sub_020731C0(u8 *menu, int message, int draw);
extern void sub_02073A78(u8 *menu, int slot, u16 item);

/* Both slots come from the native party screen. Moving mail requires the mailbox
 * dialogue because the message is stored separately from its held-item ID. */
int Cfru_SwapPartyItems(Party *party, int from, int to) {
    if ((unsigned int)from >= Party_GetCount(party) || (unsigned int)to >= Party_GetCount(party) || from == to) return 0;
    Pokemon *source = Party_GetMonByIndex(party, from);
    Pokemon *dest = Party_GetMonByIndex(party, to);
    if (GetMonData(source, MON_DATA_IS_EGG, NULL) || GetMonData(dest, MON_DATA_IS_EGG, NULL)) return 0;
    u16 held = (u16)GetMonData(source, MON_DATA_HELD_ITEM, NULL);
    u16 other = (u16)GetMonData(dest, MON_DATA_HELD_ITEM, NULL);
    if (!held) return 1;
    if (ItemIdIsMail(held) || ItemIdIsMail(other)) return 2;
    SetMonData(source, MON_DATA_HELD_ITEM, &other);
    SetMonData(dest, MON_DATA_HELD_ITEM, &held);
    return other ? 4 : 3;
}

/* Use the party screen's native two-slot picker for item transfers. */
static u8 *sChoosingItemRecipient;

static void BeginItemMove(u8 *menu, int *state) {
    sub_02074480(menu, state);
    sChoosingItemRecipient = menu;
    sub_020731C0(menu, 198, TRUE);
}

void Cfru_AddMoveItemChoice(u8 *menu) {
    struct ListMenuItem *items = *(struct ListMenuItem **)(menu + 0x6f8);
    MsgData *text = *(MsgData **)(menu + 0x69c);
    ListMenuItems_AppendFromMsgData(items, text, 197, (s32)BeginItemMove);
}

void Cfru_CancelPartySwitch(void) {
    sChoosingItemRecipient = NULL;
}

static void RefreshHeldItem(u8 *menu, Party *party, int slot) {
    Pokemon *mon = Party_GetMonByIndex(party, slot);
    u16 held = (u16)GetMonData(mon, MON_DATA_HELD_ITEM, NULL);
    *(u16 *)(menu + 0x70c + slot * 0x2c) = held;
    sub_02073A78(menu, slot, held);
}

int Cfru_ConfirmPartySwitch(u8 *menu) {
    if (sChoosingItemRecipient != menu) {
        sub_02074584(menu);
        return 0;
    }
    int from = menu[0xb23] & 0x3f, to = menu[0xb25];
    Party *party = **(Party ***)(menu + 0x5a4);
    int result = Cfru_SwapPartyItems(party, from, to);
    sub_02074538(menu);
    if (result >= 3) {
        RefreshHeldItem(menu, party, from);
        RefreshHeldItem(menu, party, to);
    }
    sub_020731C0(menu, 199 + result, TRUE);
    return 3;
}
#endif
