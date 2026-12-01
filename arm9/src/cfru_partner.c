#ifdef CFRU
#include "cfru_partner.h"
#include "cfru_follower_graphics.h"
#include "constants/global_fieldmap.h"
#include "constants/maps.h"
#include "constants/sprites.h"
#include "constants/trainers.h"
#include "map_header.h"
#include "map_object.h"
#include "pokemon_storage_system.h"
#include "script_pokemon_util.h"
#include "unk_0205EC84.h"

#define TRAVEL_PARTNER_OBJECT 0xed
#define PARTNER_MOVEMENT 0x30
#define POKETOOLS_SCRIPT 2050
#define LEAD_FOLLOWER_SCRIPT 2051

extern int sub_0205F368(SaveVarsFlags *flags);

static BOOL CompanionMap(FieldSystem *field, SaveVarsFlags *flags) {
    if (!field->playerAvatar || !field->location) return FALSE;
    u32 map = field->location->mapId;
    return !MapHeader_MapIsUnionRoom(map) && !MapHeader_MapIsPokemonCenterSecondFloor(map)
        && !MapHeader_MapIsAmitySquare(map) && !Save_VarsFlags_CheckSafariSysFlag(flags)
        && !Save_VarsFlags_CheckPalParkSysFlag(flags);
}

static int AvailablePartner(FieldSystem *field, SaveVarsFlags *flags) {
    unsigned int partner = Cfru_TravelPartner();
    if (!partner || !CompanionMap(field,flags)) return 0;
    int state = PlayerAvatar_GetState(field->playerAvatar);
    return state == PLAYER_STATE_WALKING || state == PLAYER_STATE_CYCLING ? (int)partner : 0;
}

int Cfru_BattlePartnerTrainer(FieldSystem *field) {
    SaveVarsFlags *flags = Save_VarsFlags_Get(field->saveData);
    if (Save_VarsFlags_CheckHaveFollower(flags)) return sub_0205F368(flags);
    int partner = AvailablePartner(field, flags);
    return partner ? TRAINER_PKMN_TRAINER_AROMA_LADY_CHERYL + partner - 1 : 0;
}

Pokemon *Cfru_GetLeadFollowerMon(Party *party) {
    for (int slot = 0; slot < Party_GetCount(party); ++slot) {
        Pokemon *mon = Party_GetMonByIndex(party,slot);
        BOOL lock = AcquireMonLock(mon);
        BOOL eligible = MonNotFaintedOrEgg(mon) && GetMonData(mon,MON_DATA_SPECIES,NULL) != SPECIES_NONE;
        ReleaseMonLock(mon,lock);
        if (eligible) return mon;
    }
    return NULL;
}

BOOL Cfru_IsLeadFollower(LocalMapObject *object) {
    return object && MapObject_GetID(object) == CFRU_LEAD_FOLLOWER_OBJECT
        && MapObject_GetScriptID(object) == LEAD_FOLLOWER_SCRIPT;
}

static LocalMapObject *LeadObject(MapObjectManager *manager) {
    LocalMapObject *object = MapObjectManager_GetFirstActiveObjectByID(manager,CFRU_LEAD_FOLLOWER_OBJECT);
    return Cfru_IsLeadFollower(object) ? object : NULL;
}

void Cfru_RecallLeadFollower(PlayerAvatar *avatar) {
    LocalMapObject *player = PlayerAvatar_GetMapObject(avatar);
    if (!player) return;
    LocalMapObject *lead = LeadObject(MapObject_GetManager(player));
    if (lead) MapObject_Remove(lead);
}

static LocalMapObject *CreateCompanion(FieldSystem *field, int id, int script, u16 sprite) {
    PlayerAvatar *avatar = field->playerAvatar;
    int x = PlayerAvatar_GetXCoord(avatar), z = PlayerAvatar_GetZCoord(avatar);
    int previousX = PlayerAvatar_GetPreviousXCoord(avatar), previousZ = PlayerAvatar_GetPreviousZCoord(avatar);
    ObjectEvent event = {0};
    event.id = (u16)id;
    event.spriteId = sprite;
    event.movement = PARTNER_MOVEMENT;
    event.scriptId = (u16)script;
    event.facingDirection = (s16)PlayerAvatar_GetFacingDirection(avatar);
    event.x = (u16)x;
    event.z = (u16)z;
    if ((previousX == x && (previousZ == z - 1 || previousZ == z + 1)) ||
        (previousZ == z && (previousX == x - 1 || previousX == x + 1))) {
        event.x = (u16)previousX;
        event.z = (u16)previousZ;
    }
    event.y = MapObject_GetPositionVectorYCoord(PlayerAvatar_GetMapObject(avatar));
    if (id == CFRU_LEAD_FOLLOWER_OBJECT) event.xRange = event.yRange = -1;
    return MapObject_CreateFromObjectEventWithId(field->mapObjectManager,event.id,1,field->location->mapId,&event);
}

static u16 LeadSprite(FieldSystem *field, SaveVarsFlags *flags) {
    if (!Cfru_LeadFollowerEnabled() || Cfru_TravelPartner() || !CompanionMap(field,flags)
        || PlayerAvatar_GetState(field->playerAvatar) != PLAYER_STATE_WALKING) return 0;
    u32 map = field->location->mapId;
    if (map == MAP_UNDERGROUND || map == MAP_JUBLIFE_GLOBAL_TRADE_STATION
        || map == MAP_HEARTHOME_SUPER_CONTEST_HALL_STAGE || map == MAP_HEARTHOME_SUPER_CONTEST_HALL_SEATS
        || (map >= MAP_BATTLE_TOWER_ELEVATOR && map <= MAP_WIFI_MULTI_BATTLE_AREA)
        || map == MAP_BATTLE_TOWER_PARTNER_ROOM || map == MAP_POKEMON_LEAGUE_HALL_OF_FAME) return 0;
    // A map can set up a scripted partner before it sets the partner save flag.
    if (MapObjectManager_GetFirstActiveObjectWithMovement(field->mapObjectManager,PARTNER_MOVEMENT)) return 0;
    Pokemon *mon = Cfru_GetLeadFollowerMon(SaveArray_Party_Get(field->saveData));
    return mon ? Cfru_FollowerSpriteId(mon) : 0;
}

static BOOL LeadLeftBehind(FieldSystem *field, LocalMapObject *object) {
    int dx = (int)PlayerAvatar_GetXCoord(field->playerAvatar) - (int)MapObject_GetXCoord(object);
    int dz = (int)PlayerAvatar_GetZCoord(field->playerAvatar) - (int)MapObject_GetZCoord(object);
    return (dx < 0 ? -dx : dx) + (dz < 0 ? -dz : dz) > 3;
}

void Cfru_UpdateTravelPartner(FieldSystem *field) {
    MapObjectManager *manager = field->mapObjectManager;
    if (!manager) return;
    LocalMapObject *human = MapObjectManager_GetFirstActiveObjectByID(manager,TRAVEL_PARTNER_OBJECT);
    LocalMapObject *lead = LeadObject(manager);
    SaveVarsFlags *flags = Save_VarsFlags_Get(field->saveData);
    BOOL storyPartner = Save_VarsFlags_CheckHaveFollower(flags);
    int partner = storyPartner ? 0 : AvailablePartner(field,flags);
    u16 sprite = (u16)(SPRITE_SEVEN1 + partner - 1);
    if (human && (!partner || MapObject_GetSpriteID(human) != sprite
        || MapObject_GetMapID(human) != field->location->mapId)) {
        MapObject_Remove(human);
        human = NULL;
    }
    u16 leadSprite = storyPartner || partner ? 0 : LeadSprite(field,flags);
    if (lead && (!leadSprite || MapObject_GetSpriteID(lead) != leadSprite
        || MapObject_GetMapID(lead) != field->location->mapId || LeadLeftBehind(field,lead))) {
        MapObject_Remove(lead);
        lead = NULL;
    }
    if (partner && !human) CreateCompanion(field,TRAVEL_PARTNER_OBJECT,POKETOOLS_SCRIPT,sprite);
    if (leadSprite && !lead) {
        lead = CreateCompanion(field,CFRU_LEAD_FOLLOWER_OBJECT,LEAD_FOLLOWER_SCRIPT,leadSprite);
        // Other actors may walk through the companion, including scripted trainers.
        if (lead) MapObject_SetFlagsBits(lead,MAPOBJECTFLAG_UNK18);
    }
}
#endif
