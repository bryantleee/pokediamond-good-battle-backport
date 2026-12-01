#ifndef POKEDIAMOND_CFRU_TRAINER_SLIDE_H
#define POKEDIAMOND_CFRU_TRAINER_SLIDE_H

#include "global.h"

struct String;

BOOL Cfru_TrainerSlide(void *system, u8 *ctx, int battler, BOOL dynamax);
void Cfru_ReadSlideMessage(int key, struct String *dest);

#endif
