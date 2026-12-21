/* Keyboard routing follows pinned ContentDialog_Partial.cpp (MIT). */
#include "content_dialog_internal.h"

const char *im_template_content_dialog(void) {
    return IM_CONTENT_DIALOG_TEMPLATE_KEY;
}

bool im_content_dialog_activate(im_content_dialog *ctl, im_dialog_button button) {
    im_content_dialog *d=ctl;
    if (!im_content_dialog_enabled(d,button)) return false;
    d->button=button;
    return im_content_dialog_click(d,button==IM_DIALOG_PRIMARY ? IM_DIALOG_RESULT_PRIMARY :
                   button==IM_DIALOG_SECONDARY ? IM_DIALOG_RESULT_SECONDARY : IM_DIALOG_RESULT_NONE);
}

static im_peer_result invoke(im_peer_tree *tree, im_peer_id peer, void *ctx) {
    im_content_dialog *d=ctx;
    if (d->owner && d->tree==tree)
        for (unsigned i=0;i<3;++i)
            if (d->actions[i]==peer)
                return im_content_dialog_activate(d,(im_dialog_button)i) ? IM_PEER_OK : IM_PEER_ERR_DISABLED;
    return IM_PEER_ERR_REMOVED;
}

bool im_content_dialog_create_peer(im_content_dialog *d) {
    if (!d || !d->owner || !d->tree || !d->peer) return false;
    im_peer_tree *tree=d->tree;
    im_peer_info info;
    if (im_peer_get_info(tree,d->peer,&info)!=IM_PEER_OK || info.role!=IM_ROLE_WINDOW ||
        !(info.effective_state_flags & IM_PEER_STATE_MODAL)) return false;
    uint64_t generation=d->generation;
    if (im_peer_set_inventory_id(tree,d->peer,IM_CONTENT_DIALOG_INVENTORY_ID,
                                 sizeof(IM_CONTENT_DIALOG_INVENTORY_ID)-1)!=IM_PEER_OK ||
        generation!=d->generation) return false;
    static const im_peer_pattern_ops ops={.invoke=invoke};
    for (unsigned i=0;i<3;++i) {
        const char *label=d->options.buttons[i].label;
        if (!label || !*label) continue;
        bool enabled=im_content_dialog_enabled(d,(im_dialog_button)i);
        if (generation!=d->generation) return false;
        im_peer_desc action={.role=IM_ROLE_BUTTON,.class_name="Button",.inventory_id="controls:Button",
            .explicit_name=label,.bounds=d->layout.buttons[i],.pattern_mask=IM_PAT_INVOKE,.pattern_ctx=d,
            .pattern_ops=&ops,.state_flags=IM_PEER_STATE_CONTROL_ELEMENT|IM_PEER_STATE_CONTENT_ELEMENT|
                (enabled ? IM_PEER_STATE_ENABLED|IM_PEER_STATE_KEYBOARD_FOCUSABLE : 0)};
        im_peer_id child;
        if (im_peer_create(tree,d->peer,&action,&child)!=IM_PEER_OK || generation!=d->generation) return false;
        d->actions[i]=child;
    }
    return d->focus>=IM_DIALOG_CONTENT || im_peer_set_focus(tree,d->actions[d->focus])==IM_PEER_OK;
}

static im_fixed clamp(int64_t value, im_fixed low, im_fixed high) {
    return value<low ? low : value>high ? high : (im_fixed)value;
}

static void scroll_by(im_content_dialog *d, int64_t amount) {
    d->offset=clamp(d->offset+amount,0,d->layout.limit);
}

bool im_content_dialog_arrange(im_content_dialog *d, const im_dialog_measure *m) {
    if (!d || !d->owner || !m || (unsigned)m->palette.theme>IM_CONTRAST ||
        m->scale<0 || m->width<=0 || m->height<=0 || m->desired_width<0 || m->title_height<0 ||
        m->content_height<0 || m->button_height<0) return false;
    const im_palette *p=&m->palette;
    const im_fixed *pad=im_value(p,IM_VALUE_ContentDialogPadding);
    const im_fixed *border=im_value(p,IM_VALUE_ContentDialogBorderWidth);
    im_fixed gap=im_value(p,IM_VALUE_ContentDialogButtonSpacing)[0];
    im_fixed separator=im_value(p,IM_VALUE_ContentDialogSeparatorThickness)[3];
    im_fixed title=clamp(m->title_height,0,im_value(p,IM_VALUE_ContentDialogTitleMaxHeight)[0]);
    im_fixed margin=title ? im_value(p,IM_VALUE_ContentDialogTitleMargin)[3] : 0;
    int count=0;
    for (int i=0;i<3;++i) {
        const char *label=d->options.buttons[i].label;
        if (label && *label) ++count;
    }
    im_fixed button=clamp(m->button_height,im_value(p,IM_VALUE_ContentDialogButtonMinHeight)[0],INT32_MAX);
    int64_t bar=count ? (int64_t)button+pad[1]+pad[3] : 0;
    int64_t fixed=bar+border[1]+border[3]+pad[1]+pad[3]+separator+title+margin;
    im_fixed width=clamp(m->desired_width,im_value(p,IM_VALUE_ContentDialogMinWidth)[0],
                         im_value(p,IM_VALUE_ContentDialogMaxWidth)[0]);
    im_fixed height=clamp(m->full ? m->height : fixed+m->content_height,
                          im_value(p,IM_VALUE_ContentDialogMinHeight)[0],im_value(p,IM_VALUE_ContentDialogMaxHeight)[0]);
    if (width>m->width) width=m->width;
    if (height>m->height) height=m->height;
    int columns=count==3 ? 3 : 2;
    im_fixed space=width-border[0]-border[2]-pad[0]-pad[2]-(columns-1)*gap;
    if (height<fixed || space<columns*IM_TOUCH_MIN_DIP*IM_ONE) return false;
    im_dialog_layout l={0};
    im_fixed x=(m->width-width)/2, y=(m->height-height)/2;
    l.bounds=(im_rect){x,y,x+width,y+height};
    im_fixed left=x+border[0]+pad[0], right=x+width-border[2]-pad[2];
    im_fixed top=y+border[1]+pad[1], bottom=y+height-border[3];
    if (title) l.title=(im_rect){left,top,right,top+title};
    l.content=(im_rect){left,top+title+margin,right,bottom-(im_fixed)bar-separator-pad[3]};
    l.limit=clamp(m->content_height-(l.content.bottom-l.content.top),0,INT32_MAX);
    if (count) {
        bool mirror=d->options.rtl;
        l.commands=(im_rect){x+border[0],bottom-(im_fixed)bar,x+width-border[2],bottom};
        /* A single action occupies the trailing star column in WinUI. */
        int index=count==1 ? 1 : 0;
        for (int i=0;i<3;++i) {
            const char *label=d->options.buttons[i].label;
            if (!label || !*label) continue;
            int column=mirror ? columns-1-index : index;
            im_fixed start=left+column*gap+space*column/columns;
            im_fixed end=left+column*gap+space*(column+1)/columns;
            l.buttons[i]=(im_rect){start,bottom-pad[3]-button,end,bottom-pad[3]};
            ++index;
        }
    }
    l.scale=m->scale ? m->scale : IM_ONE;
    d->captured=false;
    d->hover=IM_DIALOG_ROOT;
    d->layout=l;
    scroll_by(d,0);
    if (d->tree) {
        uint64_t generation=d->generation;
        if (!im_content_dialog_resize_popup(d) || d->generation!=generation) return false;
        for (int i=0;i<3;++i)
            if (d->actions[i] && (im_peer_set_bounds(d->tree,d->actions[i],l.buttons[i])!=IM_PEER_OK ||
                                  generation!=d->generation)) return false;
    }
    return true;
}

static void set_focus(im_content_dialog *d, im_dialog_button target) {
    d->focus=target;
    if (d->tree) (void)im_peer_set_focus(d->tree,target<IM_DIALOG_CONTENT ? d->actions[target] : d->peer);
}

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
            set_focus(d,next);
            return;
        }
    }
}

static bool inside(im_rect r, int64_t x, int64_t y) {
    return x>=r.left && x<r.right && y>=r.top && y<r.bottom;
}

static bool on_pen(const im_input_event *e) {
    return !(e->pointer_valid_mask&IM_POINTER_HAS_PEN_FLAGS) ||
           !(e->pen_flags&(IM_PEN_FLAG_ERASER|IM_PEN_FLAG_BARREL));
}

static im_rect on_touch(im_rect r) {
    if (r.bottom-r.top<IM_TOUCH_MIN_DIP*IM_ONE) {
        r.top-=(IM_TOUCH_MIN_DIP*IM_ONE-(r.bottom-r.top))/2;
        r.bottom=r.top+IM_TOUCH_MIN_DIP*IM_ONE;
    }
    return r;
}

static void on_pointer(im_content_dialog *d, const im_input_event *e) {
    if (d->captured && e->pointer_id!=d->pointer) return;
    if (e->kind==IM_INPUT_POINTER_CANCEL || (e->device==IM_DEVICE_PEN && !on_pen(e))) {
        d->captured=false;
        d->hover=IM_DIALOG_ROOT;
        return;
    }
    if (e->kind==IM_INPUT_POINTER_LEAVE) {
        d->hover=IM_DIALOG_ROOT;
        return;
    }
    if (!d->layout.scale) return;
    int64_t x=(int64_t)e->dev_x*IM_ONE/d->layout.scale;
    int64_t y=(int64_t)e->dev_y*IM_ONE/d->layout.scale;
    if (e->kind==IM_INPUT_POINTER_WHEEL) {
        if (inside(d->layout.content,x,y)) scroll_by(d,-(int64_t)e->wheel_dy*48*IM_ONE/120);
        return;
    }
    if (d->captured && d->pressed==IM_DIALOG_CONTENT) {
        if (e->kind==IM_INPUT_POINTER_MOVE) {
            scroll_by(d,d->drag_y-y);
            d->drag_y=y;
        }
        if (e->kind==IM_INPUT_POINTER_UP) d->captured=false;
        return;
    }
    im_dialog_button target=IM_DIALOG_ROOT;
    for (unsigned i=0;i<3;++i) {
        im_rect r=d->layout.buttons[i];
        if (r.right<=r.left) continue;
        if (e->device==IM_DEVICE_TOUCH) r=on_touch(r);
        if (inside(r,x,y)) target=(im_dialog_button)i;
    }
    d->hover=target;
    if (e->kind==IM_INPUT_POINTER_DOWN && !d->captured) {
        if (target==IM_DIALOG_ROOT && e->device==IM_DEVICE_TOUCH && inside(d->layout.content,x,y)) {
            target=IM_DIALOG_CONTENT;
            d->drag_y=y;
        } else if (!im_content_dialog_enabled(d,target)) return;
        d->captured=true;
        d->pointer=e->pointer_id;
        d->pressed=target;
        if (target!=IM_DIALOG_CONTENT) set_focus(d,target);
    } else if (e->kind==IM_INPUT_POINTER_UP && d->captured) {
        d->captured=false;
        if (d->pressed==target) (void)im_content_dialog_activate(d,target);
    }
}

static bool on_key(im_content_dialog *d, const im_input_event *event) {
    if (event->mods & (IM_INPUT_MOD_CTRL|IM_INPUT_MOD_ALT)) return true;
    switch (event->key) {
    case 0x21: case 0x22: {
        im_fixed page=d->layout.content.bottom-d->layout.content.top;
        scroll_by(d,event->key==0x21 ? -page : page);
        break;
    }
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

bool im_content_dialog_input(im_content_dialog *d, const im_input_event *event, bool content_handled) {
    if (!d || !d->owner || !event) return false;
    if (d->busy || content_handled) return true;
    if (event->kind==IM_INPUT_FOCUS_LOST) {
        d->captured=false;
        d->hover=IM_DIALOG_ROOT;
    }
    if (event->kind<=IM_INPUT_POINTER_WHEEL || event->kind==IM_INPUT_POINTER_LEAVE)
        on_pointer(d,event);
    if (event->kind!=IM_INPUT_KEY_DOWN) return true;
    return on_key(d,event);
}
