/* Modal lifetime and result ordering from pinned WinUI ContentDialog_Partial.cpp (MIT). */
#include "controls/content_dialog.h"
#include "command.h"
#include "text.h"

static bool valid_text(const char *text) {
    if (!text) return true;
    size_t n=0;
    while (text[n]) if (++n>UINT32_MAX) return false;
    for (size_t i=0; i<n;) {
        uint32_t cp;
        size_t used=im_utf8_decode(text+i,n-i,&cp);
        if (!used || (cp==0xfffdu && used!=3)) return false;
        i+=used;
    }
    return true;
}

void im_content_dialog_init(im_content_dialog *d) {
    if (d) *d=(im_content_dialog){0};
}

static im_dialog_response notify(im_content_dialog *d, im_dialog_event event) {
    d->stage=event;
    ++d->token;
    if (!d->token) ++d->token;
    return d->options.notify ? d->options.notify(d,event,d->result,d->token,d->options.ctx) : IM_DIALOG_ALLOW;
}

im_dialog_status im_content_dialog_show(im_content_dialog *d, im_dialog_window *window,
                                       const im_dialog_options *options) {
    if (!d || !window || !options) return IM_DIALOG_INVALID;
    if (window->current || d->owner) return IM_DIALOG_ALREADY_OPEN;
    if ((unsigned)options->default_button>IM_DIALOG_DEFAULT_CLOSE) return IM_DIALOG_INVALID;
    if (!valid_text(options->title) || !valid_text(options->content) || !valid_text(options->accessible_name))
        return IM_DIALOG_INVALID;
    for (unsigned i=0; i<3; ++i)
        if (!valid_text(options->buttons[i].label)) return IM_DIALOG_INVALID;
    *d=(im_content_dialog){.owner=window,.options=*options,.hover=IM_DIALOG_ROOT,.generation=d->generation+1,.token=d->token};
    window->current=d;
    uint64_t generation=d->generation;
    d->focus=options->content_focusable ? IM_DIALOG_CONTENT : IM_DIALOG_ROOT;
    if (d->focus==IM_DIALOG_ROOT) {
        for (int i=-1; i<3; ++i) {
            im_dialog_button candidate=(im_dialog_button)(i<0 ? (int)d->options.default_button-1 : i);
            bool available=im_content_dialog_enabled(d,candidate);
            if (d->generation!=generation) return IM_DIALOG_OK;
            if (available) {
                d->focus=candidate;
                break;
            }
        }
    }
    (void)notify(d,IM_DIALOG_OPENED);
    return IM_DIALOG_OK;
}

static void finish(im_content_dialog *d, im_dialog_result result) {
    ++d->generation;
    d->owner->current=NULL;
    d->owner=NULL;
    d->captured=d->deferred=d->busy=false;
    d->result=result;
    (void)notify(d,IM_DIALOG_CLOSED);
}

void im_content_dialog_destroy(im_content_dialog *d) {
    if (d && d->owner) finish(d,IM_DIALOG_RESULT_NONE);
}

static void advance(im_content_dialog *d, im_dialog_response response) {
    uint64_t generation=d->generation;
    while (d->generation==generation) {
        if (response==IM_DIALOG_DEFER) {
            d->deferred=true;
            return;
        }
        if (response!=IM_DIALOG_ALLOW) {
            d->busy=false;
            return;
        }
        if (d->stage==IM_DIALOG_CLOSING) {
            finish(d,d->result);
            return;
        }
        im_dialog_action action=d->options.buttons[d->button];
        if (action.command) {
            bool executed=im_command_execute(action.command,action.parameter);
            if (generation!=d->generation) return;
            if (!executed) {
                d->busy=false;
                return;
            }
        }
        response=notify(d,IM_DIALOG_CLOSING);
    }
}

static bool request(im_content_dialog *d, im_dialog_event event, im_dialog_result result) {
    uint64_t generation=d->generation;
    d->result=result;
    d->captured=false;
    d->busy=true;
    im_dialog_response response=notify(d,event);
    if (generation==d->generation) advance(d,response);
    return true;
}

bool im_content_dialog_enabled(im_content_dialog *d, im_dialog_button button) {
    if (!d || !d->owner || d->busy || (unsigned)button>IM_DIALOG_CLOSE) return false;
    im_dialog_action action=d->options.buttons[button];
    if (action.disabled || !action.label || !action.label[0]) return false;
    uint64_t generation=d->generation;
    if (!action.command) return true;
    d->busy=true;
    bool allowed=im_command_can_execute(action.command,action.parameter);
    if (d->generation!=generation) return false;
    d->busy=false;
    return allowed && action.command->enabled && !action.command->destroy_pending;
}

bool im_content_dialog_activate(im_content_dialog *d, im_dialog_button button) {
    if (!im_content_dialog_enabled(d,button)) return false;
    d->button=button;
    return request(d,IM_DIALOG_CLICK,button==IM_DIALOG_PRIMARY ? IM_DIALOG_RESULT_PRIMARY :
                   button==IM_DIALOG_SECONDARY ? IM_DIALOG_RESULT_SECONDARY : IM_DIALOG_RESULT_NONE);
}

bool im_content_dialog_hide(im_content_dialog *d) {
    return d && d->owner && !d->busy && request(d,IM_DIALOG_CLOSING,IM_DIALOG_RESULT_NONE);
}

bool im_content_dialog_complete(im_content_dialog *d, uint64_t token, bool allow) {
    if (!d || !d->owner || !d->deferred || d->token!=token) return false;
    d->deferred=false;
    advance(d,allow ? IM_DIALOG_ALLOW : IM_DIALOG_CANCEL);
    return true;
}
