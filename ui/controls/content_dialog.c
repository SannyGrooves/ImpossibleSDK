/* Keyboard routing follows pinned ContentDialog_Partial.cpp (MIT). */
#include "content_dialog.h"

static void move_focus(im_content_dialog *d, bool reverse, bool tab) {
    uint64_t generation=d->generation;
    int count=tab && d->options.content_focusable ? 4 : 3;
    int index=(int)d->focus;
    if (index>=count) index=reverse ? 0 : count-1;
    for (int i=0; i<count; ++i) {
        index=(index+(reverse ? count-1 : 1))%count;
        im_dialog_button next=(im_dialog_button)index;
        bool available=next==IM_DIALOG_CONTENT || im_content_dialog_enabled(d,next);
        if (generation!=d->generation) return;
        if (available) {
            d->focus=next;
            return;
        }
    }
}

bool im_content_dialog_input(im_content_dialog *d, const im_input_event *event, bool content_handled) {
    if (!d || !d->owner || !event) return false;
    if (d->busy || content_handled || event->kind!=IM_INPUT_KEY_DOWN) return true;
    if (event->mods & (IM_INPUT_MOD_CTRL|IM_INPUT_MOD_ALT)) return true;
    switch (event->key) {
    case 9:
        move_focus(d,(event->mods & IM_INPUT_MOD_SHIFT)!=0,true);
        break;
    case 0x25: case 0x27:
        if (d->focus<IM_DIALOG_CONTENT) move_focus(d,(event->key==0x25)!=d->options.rtl,false);
        break;
    case 13: case 32:
        if (d->focus<IM_DIALOG_CONTENT) (void)im_content_dialog_activate(d,d->focus);
        else if (event->key==13 && d->options.default_button)
            (void)im_content_dialog_activate(d,(im_dialog_button)(d->options.default_button-1));
        break;
    case 27: {
        uint64_t generation=d->generation;
        if (!im_content_dialog_activate(d,IM_DIALOG_CLOSE) && generation==d->generation)
            (void)im_content_dialog_hide(d);
        break;
    }
    }
    return true;
}
