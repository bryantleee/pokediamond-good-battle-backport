#ifndef POKEDIAMOND_CFRU_FOLLOWER_GRAPHICS_H
#define POKEDIAMOND_CFRU_FOLLOWER_GRAPHICS_H
#include "pokemon.h"

enum {
    CFRU_FOLLOWER_SPRITE_BASE = 0x4000,
    CFRU_FIRST_FOLLOWER_TEXTURE = 414
};
int Cfru_FollowerTextureMember(int species, int form, BOOL female, BOOL shiny);
u16 Cfru_FollowerSpriteId(Pokemon *mon);
int Cfru_FieldSpriteTemplate(int sprite);
int Cfru_FieldFollowerTexture(int sprite);
#endif
