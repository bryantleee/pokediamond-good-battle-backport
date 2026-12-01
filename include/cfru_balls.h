#ifndef POKEDIAMOND_CFRU_BALLS_H
#define POKEDIAMOND_CFRU_BALLS_H
#include "global.h"

int Cfru_CriticalCaptureThreshold(unsigned caught, unsigned rate, BOOL charm);
int Cfru_CaptureChecks(void *system, void *ctx, unsigned rate);
int Cfru_BallGraphic(int item);
int Cfru_BallCatchRate(u8 *ctx, void *system, int multiplier, int *rate);
#endif
