/* Keyboard routing follows pinned ContentDialog_Partial.cpp (MIT). */
#include "content_dialog.h"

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
        l.commands=(im_rect){x+border[0],bottom-(im_fixed)bar,x+width-border[2],bottom};
        /* A single action occupies the trailing star column in WinUI. */
        int index=count==1 ? 1 : 0;
        for (int i=0;i<3;++i) {
            const char *label=d->options.buttons[i].label;
            if (!label || !*label) continue;
            int column=d->options.rtl ? columns-1-index : index;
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

static void pointer_input(im_content_dialog *d, const im_input_event *e) {
    if (d->captured && e->pointer_id!=d->pointer) return;
    if (e->kind==IM_INPUT_POINTER_CANCEL || (e->device==IM_DEVICE_PEN &&
        (e->pointer_valid_mask&IM_POINTER_HAS_PEN_FLAGS) &&
        (e->pen_flags&(IM_PEN_FLAG_ERASER|IM_PEN_FLAG_BARREL)))) {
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
        if (e->device==IM_DEVICE_TOUCH && r.bottom-r.top<IM_TOUCH_MIN_DIP*IM_ONE) {
            r.top-=(IM_TOUCH_MIN_DIP*IM_ONE-(r.bottom-r.top))/2;
            r.bottom=r.top+IM_TOUCH_MIN_DIP*IM_ONE;
        }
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

bool im_content_dialog_input(im_content_dialog *d, const im_input_event *event, bool content_handled) {
    if (!d || !d->owner || !event) return false;
    if (d->busy || content_handled) return true;
    if (event->kind==IM_INPUT_FOCUS_LOST) {
        d->captured=false;
        d->hover=IM_DIALOG_ROOT;
    }
    if (event->kind<=IM_INPUT_POINTER_WHEEL || event->kind==IM_INPUT_POINTER_LEAVE)
        pointer_input(d,event);
    if (event->kind!=IM_INPUT_KEY_DOWN) return true;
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
