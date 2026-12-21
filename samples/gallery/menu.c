/* Render an open presenter. The gallery supplies the item model and can inspect
   the same rows and peer tree after the frame is drawn. */
#include "ui/controls/menu.h"

static bool on_menu_action(im_menu *menu, im_menu_action action, size_t index, void *context) {
    (void)index;
    (void)context;
    if (action == IM_MENU_DISMISS) im_menu_close(menu);
    return true;
}

bool gallery_page_menu(im_surface *surface, const im_menu_options *options, const im_menu_item *items,
                       size_t count, const im_input_event *events, size_t event_count,
                       bool (*inspect)(im_menu *menu)) {
    if (!surface || !options || !options->alloc.alloc || !options->alloc.free ||
        !count || count > SIZE_MAX/sizeof(im_menu_row) || (event_count && !events)) return false;
    im_allocator alloc = options->alloc;
    size_t bytes = count*sizeof(im_menu_row);
    im_menu_row *rows = alloc.alloc(alloc.ctx,bytes);
    if (!rows) return false;
    im_menu menu;
    im_menu_init(&menu);
    bool ok = im_menu_show(&menu,options,items,count,rows,on_menu_action,NULL);
    for (size_t i=0; ok && i<event_count; ++i)
        ok = im_menu_input(&menu,&events[i],surface->scale);
    if (ok) ok = im_menu_draw(&menu,surface,0,0,1000);
    if (ok && inspect) ok = inspect(&menu);
    im_menu_close(&menu);
    alloc.free(alloc.ctx,rows,bytes);
    return ok;
}
