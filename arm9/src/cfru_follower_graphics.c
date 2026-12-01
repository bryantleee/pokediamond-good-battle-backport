#ifdef CFRU
#include "cfru_follower_graphics.h"
#include "constants/sprites.h"

typedef struct {
    u16 species;
    u8 form, female;
    u16 index;
} FollowerArt;

static const FollowerArt sFollowerArt[] = {
#include "../../backport/followers/forms.inc"
};

static unsigned ArtKey(unsigned species, unsigned form, unsigned female) {
    return (species << 8) | (form << 1) | female;
}

static int FindArt(int species, int form, BOOL female) {
    unsigned key = ArtKey((unsigned)species,(unsigned)form,female != FALSE);
    int first = 0, end = NELEMS(sFollowerArt);
    while (first < end) {
        int mid = first + (end-first)/2;
        const FollowerArt *art = &sFollowerArt[mid];
        unsigned entry = ArtKey(art->species,art->form,art->female);
        if (entry == key) return art->index;
        if (entry < key) first = mid+1;
        else end = mid;
    }
    return -1;
}

int Cfru_FollowerTextureMember(int species, int form, BOOL female, BOOL shiny) {
    if ((unsigned)(species-1) >= CFRU_LAST_BASE_SPECIES || (species > SPECIES_ARCEUS && species < SPECIES_VICTINI)) return 0;
    int index = -1;
    if ((unsigned)form <= 31) {
        index = FindArt(species,form,female);
        if (index < 0 && female) index = FindArt(species,form,FALSE);
    }
    if (index < 0 && form && female) index = FindArt(species,0,TRUE);
    if (index < 0) index = (species <= SPECIES_ARCEUS ? species : species-8)-1;
    return CFRU_FIRST_FOLLOWER_TEXTURE + 2*index + (shiny != FALSE);
}

u16 Cfru_FollowerSpriteId(Pokemon *mon) {
    static struct {
        u32 personality, trainer;
        u16 species, form, sprite;
    } previous;
    if (!mon) return 0;
    BOOL decrypt = AcquireMonLock(mon);
    int species = (int)GetMonData(mon,MON_DATA_SPECIES_OR_EGG,NULL);
    if (!species || species == SPECIES_EGG) {
        ReleaseMonLock(mon,decrypt);
        return 0;
    }
    u32 personality = GetMonData(mon,MON_DATA_PERSONALITY,NULL);
    u32 trainer = GetMonData(mon,MON_DATA_OT_ID,NULL);
    int form = (int)GetMonData(mon,MON_DATA_FORM,NULL);
    // Getting the gender ratio reads personal.narc. Do that only when the lead changes.
    if (species != previous.species || form != previous.form ||
        personality != previous.personality || trainer != previous.trainer) {
        BOOL female = GetMonGender(mon) == MON_FEMALE;
        BOOL shiny = CalcShininessByOtIdAndPersonality(trainer,personality);
        int member = Cfru_FollowerTextureMember(species,form,female,shiny);
        previous.species = (u16)species;
        previous.form = (u16)form;
        previous.personality = personality;
        previous.trainer = trainer;
        previous.sprite = member ? (u16)(CFRU_FOLLOWER_SPRITE_BASE + member - CFRU_FIRST_FOLLOWER_TEXTURE) : 0;
    }
    ReleaseMonLock(mon,decrypt);
    return previous.sprite;
}

int Cfru_FieldFollowerTexture(int sprite) {
    // Each distinct art index has at least one row in the manifest.
    unsigned index = (unsigned)sprite - CFRU_FOLLOWER_SPRITE_BASE;
    return index < 2*NELEMS(sFollowerArt) ? (int)index + CFRU_FIRST_FOLLOWER_TEXTURE : 0;
}

int Cfru_FieldSpriteTemplate(int sprite) {
    return Cfru_FieldFollowerTexture(sprite) ? SPRITE_PIKACHU : sprite;
}
#endif
