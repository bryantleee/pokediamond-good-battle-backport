#ifndef POKEDIAMOND_CFRU_PARTY_ITEMS_H
#define POKEDIAMOND_CFRU_PARTY_ITEMS_H

#include "party.h"

int Cfru_SwapPartyItems(Party *party, int from, int to);
void Cfru_AddMoveItemChoice(u8 *menu);
int Cfru_ConfirmPartySwitch(u8 *menu);
void Cfru_CancelPartySwitch(void);

#endif
