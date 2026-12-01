#ifndef POKEDIAMOND_CFRU_MUGSHOT_H
#define POKEDIAMOND_CFRU_MUGSHOT_H

#include "battle_setup.h"
#include "script.h"
#include "unk_020061E8.h"

enum CfruMugshotStyle { MUGSHOT_DEFAULT, MUGSHOT_PORTRAIT, MUGSHOT_VERSUS, MUGSHOT_STOCK };
int Cfru_MugshotEffect(int stock, const BattleSetup *setup);
int Cfru_MugshotPalette(void);
void Cfru_RunMugshot(SysTask *task, void *work);
BOOL ScrCmd_CfruMugshot(ScriptContext *ctx);

#endif
