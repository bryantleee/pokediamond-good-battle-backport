#include "coins.h"

#include "global.h"

#ifdef CFRU
#include "player_data.h"


static PlayerData *CoinOwner(u16 *balance) {
    return (PlayerData *)((u8 *)balance - (u32)&((PlayerData *)0)->coins);
}
#endif

void Coins_Init(u16 *coins) {
    *coins = 0;
#ifdef CFRU
    CoinOwner(coins)->coinsHigh = 0;
#endif
}

void Coins_SetValue(u16 *coins, u32 value) {
    GF_ASSERT(value <= MAX_COINS);
    *coins = value;
#ifdef CFRU
    CoinOwner(coins)->coinsHigh = (u16)(value >> 16);
#endif
}

CoinBalance Coins_GetValue(u16 *coins) {
#ifdef CFRU
    return *coins | ((u32)CoinOwner(coins)->coinsHigh << 16);
#else
    return *coins;
#endif
}

BOOL Coins_Add(u16 *coins, u16 amount) {
#ifdef CFRU
    u32 balance = Coins_GetValue(coins);
    if (balance >= MAX_COINS) return FALSE;
    Coins_SetValue(coins, balance + amount > MAX_COINS ? MAX_COINS : balance + amount);
#else
    if (*coins >= MAX_COINS) {
        return FALSE;
    }

    *coins += amount;

    if (*coins > MAX_COINS) {
        *coins = MAX_COINS;
    }

#endif
    return TRUE;
}

BOOL Coins_CanAdd(u16 *coins, u16 amount) {
#ifdef CFRU
    return (u32)(amount + Coins_GetValue(coins)) <= MAX_COINS;
#else
    return (u32)(amount + *coins) <= MAX_COINS;
#endif
}

BOOL Coins_Subtract(u16 *coins, u16 amount) {
#ifdef CFRU
    u32 balance = Coins_GetValue(coins);
    if (balance < amount) return FALSE;
    Coins_SetValue(coins, balance - amount);
#else
    if (*coins < amount) {
        return FALSE;
    }

    *coins -= amount;
#endif
    return TRUE;
}

#ifdef CFRU
/* Slot machines have five digit sprites. Keep larger savings in the Coin Case. */
static u32 sGameCornerBuyIn;

u32 Cfru_GameCornerStart(u16 *coins) {
    u32 total = Coins_GetValue(coins);
    sGameCornerBuyIn = total > 10000 ? 10000 : total;
    return sGameCornerBuyIn;
}

u32 Cfru_GameCornerWallet(u16 *coins) {
#pragma unused(coins)
    return sGameCornerBuyIn;
}

void Cfru_GameCornerSettle(u16 *coins, u32 balance) {
    u32 total = Coins_GetValue(coins) - sGameCornerBuyIn + balance;
    Coins_SetValue(coins, total > MAX_COINS ? MAX_COINS : total);
}
#endif
