#ifndef POKEDIAMOND_CFRU_FIELD_ICON_H
#define POKEDIAMOND_CFRU_FIELD_ICON_H

#include "script.h"

#include "msgdata.h"

void Cfru_AppendFieldItemDescription(String *text, MsgData *bank, unsigned message);
void Cfru_BufferFieldItem(u32 slot, u16 item);
void Cfru_ShowFieldItem(ScriptContext *ctx, u16 bank, u16 message);
void Cfru_CloseFieldItem(FieldSystem *field);

#endif
