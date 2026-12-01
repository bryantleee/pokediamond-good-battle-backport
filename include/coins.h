#ifndef POKEDIAMOND_COINS_H
#define POKEDIAMOND_COINS_H

#include "nitro/types.h"

#ifdef CFRU
typedef u32 CoinBalance;
#define MAX_COINS 999999999u
#define COIN_DIGITS 9
u32 Cfru_GameCornerStart(u16 *coins);
u32 Cfru_GameCornerWallet(u16 *coins);
void Cfru_GameCornerSettle(u16 *coins, u32 balance);
#else
typedef u16 CoinBalance;
#define MAX_COINS 50000
#define COIN_DIGITS 5
#endif

void Coins_Init(u16 *coins);
void Coins_SetValue(u16 *coins, u32 value);
CoinBalance Coins_GetValue(u16 *coins);
BOOL Coins_Add(u16 *coins, u16 amount);
BOOL Coins_CanAdd(u16 *coins, u16 amount);
BOOL Coins_Subtract(u16 *coins, u16 amount);

#endif // POKEDIAMOND_COINS_H
