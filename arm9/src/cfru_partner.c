#ifdef CFRU
#include "cfru_partner.h"
#include "constants/global_fieldmap.h"
#include "constants/sprites.h"
#include "constants/trainers.h"
#include "map_header.h"
#include "map_object.h"
#include "pokemon_storage_system.h"
#include "unk_0205EC84.h"

#define TRAVEL_PARTNER_OBJECT 0xed
#define PARTNER_MOVEMENT 0x30
#define POKETOOLS_SCRIPT 2050

extern int sub_0205F368(SaveVarsFlags *flags);

static int AvailablePartner(FieldSystem *field, SaveVarsFlags *flags) {
    unsigned int partner = Cfru_TravelPartner();
    if (!partner || !field->playerAvatar || !field->location) return 0;
    u32 map = field->location->mapId;
    if (MapHeader_MapIsUnionRoom(map) || MapHeader_MapIsPokemonCenterSecondFloor(map) ||
        MapHeader_MapIsAmitySquare(map) || Save_VarsFlags_CheckSafariSysFlag(flags) ||
        Save_VarsFlags_CheckPalParkSysFlag(flags)) return 0;
    int state = PlayerAvatar_GetState(field->playerAvatar);
    return state == PLAYER_STATE_WALKING || state == PLAYER_STATE_CYCLING ? (int)partner : 0;
}

int Cfru_BattlePartnerTrainer(FieldSystem *field) {
    SaveVarsFlags *flags = Save_VarsFlags_Get(field->saveData);
    if (Save_VarsFlags_CheckHaveFollower(flags)) return sub_0205F368(flags);
    int partner = AvailablePartner(field, flags);
    return partner ? TRAINER_PKMN_TRAINER_AROMA_LADY_CHERYL + partner - 1 : 0;
}

void Cfru_UpdateTravelPartner(FieldSystem *field) {
    MapObjectManager *manager = field->mapObjectManager;
    if (!manager) return;
    LocalMapObject *object = MapObjectManager_GetFirstActiveObjectByID(manager, TRAVEL_PARTNER_OBJECT);
    if (!object && !Cfru_TravelPartner()) return;
    SaveVarsFlags *flags = Save_VarsFlags_Get(field->saveData);
    int partner = Save_VarsFlags_CheckHaveFollower(flags) ? 0 : AvailablePartner(field, flags);
    u16 sprite = (u16)(SPRITE_SEVEN1 + partner - 1);
    if (object && (!partner || MapObject_GetSpriteID(object) != sprite ||
                   MapObject_GetMapID(object) != field->location->mapId)) {
        MapObject_Remove(object);
        object = NULL;
    }
    if (!partner || object) return;

    PlayerAvatar *avatar = field->playerAvatar;
    int x = PlayerAvatar_GetXCoord(avatar), z = PlayerAvatar_GetZCoord(avatar);
    int previousX = PlayerAvatar_GetPreviousXCoord(avatar), previousZ = PlayerAvatar_GetPreviousZCoord(avatar);
    ObjectEvent event = {0};
    event.id = TRAVEL_PARTNER_OBJECT;
    event.spriteId = sprite;
    event.movement = PARTNER_MOVEMENT;
    event.scriptId = POKETOOLS_SCRIPT;
    event.facingDirection = (s16)PlayerAvatar_GetFacingDirection(avatar);
    event.x = (u16)x;
    event.z = (u16)z;
    if ((previousX == x && (previousZ == z - 1 || previousZ == z + 1)) ||
        (previousZ == z && (previousX == x - 1 || previousX == x + 1))) {
        event.x = (u16)previousX;
        event.z = (u16)previousZ;
    }
    event.y = MapObject_GetPositionVectorYCoord(PlayerAvatar_GetMapObject(avatar));
    MapObject_CreateFromObjectEventWithId(manager, event.id, 1, field->location->mapId, &event);
}
#endif
