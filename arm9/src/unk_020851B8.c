#include "unk_020851B8.h"

#include "global.h"

#include "constants/items.h"

#include "heap.h"
#ifdef CFRU
#include "itemtool.h"

u32 Cfru_BerryArtIndex(u32 berry) {
    static const u8 art[] = { ITEM_CHILAN_BERRY - FIRST_BERRY_IDX, ITEM_JABOCA_BERRY - FIRST_BERRY_IDX, ITEM_ROWAP_BERRY - FIRST_BERRY_IDX };
    return berry < 64 ? berry : berry < 64 + NELEMS(art) ? art[berry-64] : 0;
}
#endif

struct UnkStruct_020851B8 *sub_020851B8(u8 heapID) {
    struct UnkStruct_020851B8 *ptr = Heap_Alloc((enum HeapID)heapID, sizeof(struct UnkStruct_020851B8));
    memset(ptr, 0, sizeof(struct UnkStruct_020851B8));
    return ptr;
}

void sub_020851DC(struct UnkStruct_020851B8 *param0, u16 item_id, BOOL param2) {
#ifdef CFRU
    u16 berry_id = ItemToBerryId(item_id);
    if (berry_id >= 67) return;
#else
    u16 berry_id = item_id - FIRST_BERRY_IDX;
#endif
    sub_02085200(param0, berry_id);

    if (param2 == TRUE) {
        param0->unk_8 = berry_id;
    }
}

void sub_020851F8(struct UnkStruct_020851B8 *param0, u8 param1, u8 param2, u8 param3) {
    param0->unk_9 = param1;
    param0->unk_A = param2;
    param0->unk_B = param3;
}

void sub_02085200(struct UnkStruct_020851B8 *param0, u16 berry_id) {
#ifdef CFRU
    if (berry_id >= 64) {
        if (berry_id < 67) param0->laterBerries |= 1u << (berry_id - 64);
        return;
    }
#endif
    param0->flags[berry_id / 32] |= 1u << (berry_id % 32);
}

u8 sub_02085224(struct UnkStruct_020851B8 *param0, u16 berry_id) {
#ifdef CFRU
    if (berry_id >= 64) return berry_id < 67 && (param0->laterBerries & (1u << (berry_id - 64)));
#endif
    return param0->flags[berry_id / 32] & (1u << (berry_id % 32)) ? 1 : 0;
}

void sub_0208524C(struct UnkStruct_020851B8 *param0, u8 *param1, u8 *param2) {
    *param1 = param0->unk_9;
    *param2 = param0->unk_A;
}
