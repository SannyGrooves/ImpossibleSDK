/* The host owns the caption buttons and the contents of the three slots. */
#include "ui/controls/title_bar.h"
#include "ui/controls/textbox.h"

static bool gallery_slot(im_title_part part, im_surface *surface, im_rect r, void *ctx) {
    const im_title_bar_options *o = ctx;
    if (part == IM_TITLE_CONTENT) {
        im_textbox search;
        if (!im_textbox_init(&search, o->alloc, NULL, &surface->palette)) return false;
        im_textbox_set_font(&search, o->caption.font, im_type_ramp(IM_TYPE_BODY)->font_size);
        im_textbox_set_labels(&search, "Search", 6, NULL, 0);
        im_textbox_draw(&search, surface, r, 0);
        im_textbox_destroy(&search);
        if (surface->scale > 0 && (int64_t)r.right - r.left >= 108LL * surface->scale) {
            im_fixed end = (im_fixed)((int64_t)r.right * IM_ONE / surface->scale);
            im_fixed mid = (im_fixed)(((int64_t)r.top + r.bottom) * IM_ONE / (2LL * surface->scale));
            im_rect glyph = {end - 24 * IM_ONE, mid - 8 * IM_ONE, end - 8 * IM_ONE, mid + 8 * IM_ONE};
            uint32_t color = im_brush_over(&surface->palette, IM_BRUSH_TextControlPlaceholderForeground,
                                           0, r.bottom, surface->scale);
            if (!im_icon_draw(surface, o->alloc, IM_ICON_SEARCH, IM_ICON_REGULAR, glyph, color, color, false))
                return false;
        }
    } else {
        im_button header;
        im_button_init(&header, IM_BUTTON, &surface->palette);
        if (part == IM_TITLE_LEFT) im_button_set_label(&header, o->caption.font, "Left", 4);
        else im_button_set_label(&header, o->caption.font, "Right", 5);
        im_button_draw(&header, surface, r, o->alloc, 0);
        im_button_destroy(&header);
    }
    return true;
}

bool gallery_page_title_bar(im_surface *surface, const im_font *font, im_allocator alloc,
                            const im_title_bar_options *example, im_engine_state *actual,
                            bool (*inspect)(im_title_bar *bar)) {
    if (!surface || !font || !example) return false;
    im_title_bar bar;
    im_title_bar_init(&bar);
    im_title_bar_options options = *example;
    options.palette = surface->palette;
    if (!options.draw_slot) {
        options.draw_slot = gallery_slot;
        options.slot_ctx = &options;
    }
    options.alloc = alloc;
    options.caption.font = font;
    options.caption.font_size = im_type_ramp(IM_TYPE_CAPTION)->font_size;
    options.caption.line_height = 0; /* CaptionTextBlockStyle uses the selected font metrics. */
    bool ok = im_title_bar_update(&bar, &options, 0) && im_title_bar_draw(&bar, surface);
    if (ok && actual) *actual = bar.states;
    if (ok && inspect) ok = inspect(&bar);
    im_title_bar_destroy(&bar);
    return ok;
}
