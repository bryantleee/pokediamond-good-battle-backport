#ifndef POKEDIAMOND_CFRU_PARTNER_H
#define POKEDIAMOND_CFRU_PARTNER_H

#include "field_system.h"
#include "party.h"

#define CFRU_LEAD_FOLLOWER_OBJECT 0xec

Pokemon *Cfru_GetLeadFollowerMon(Party *party);
BOOL Cfru_IsLeadFollower(LocalMapObject *object);
void Cfru_RecallLeadFollower(PlayerAvatar *avatar);

void Cfru_UpdateTravelPartner(FieldSystem *field);
int Cfru_BattlePartnerTrainer(FieldSystem *field);

#endif
