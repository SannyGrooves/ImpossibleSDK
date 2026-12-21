/* The host owns the caption buttons and the contents of the three slots. */
#include "ui/controls/title_bar.h"
#include "ui/controls/textbox.h"

typedef struct gallery_slots {
    const im_title_bar_options *options;
    im_button left, right;
    im_textbox search;
} gallery_slots;

static bool publish_slots(im_title_bar *bar, gallery_slots *slots) {
    im_peer_tree *tree = bar->tree;
    const im_title_part parts[] = {IM_TITLE_LEFT, IM_TITLE_CONTENT, IM_TITLE_RIGHT};
    for (unsigned i = 0; i < 3; ++i) {
        im_rect bounds = bar->layout.parts[parts[i]];
        if (bounds.right <= bounds.left || bounds.bottom <= bounds.top) continue;
        im_peer_id child;
        if (parts[i] == IM_TITLE_CONTENT) {
            if (im_textbox_create_peer(&slots->search, tree, bar->peer, &child) != IM_PEER_OK ||
                im_peer_set_name(tree, child, "Search", 6) != IM_PEER_OK ||
                im_peer_set_automation_id(tree, child, "CaptionSearch", 13) != IM_PEER_OK) return false;
        } else if (im_button_create_peer(i ? &slots->right : &slots->left, tree, bar->peer, &child) != IM_PEER_OK) {
            return false;
        }
        if (im_peer_set_bounds(tree, child, bounds) != IM_PEER_OK) return false;
        if (parts[i] == IM_TITLE_LEFT) {
            im_peer_id previous = bar->buttons[IM_TITLE_PANE].peer_id;
            if (!previous) previous = bar->buttons[IM_TITLE_BACK].peer_id;
            if (im_peer_move_after(tree,child,previous) != IM_PEER_OK) return false;
        }
        if (parts[i] == IM_TITLE_CONTENT && bounds.right-bounds.left >= 108*IM_ONE) {
            im_fixed mid = bounds.top + (bounds.bottom-bounds.top)/2;
            im_peer_desc image = {
                .role=IM_ROLE_IMAGE, .class_name="Image", .state_flags=IM_PEER_STATE_ENABLED,
                .bounds={bounds.right-24*IM_ONE,mid-8*IM_ONE,bounds.right-8*IM_ONE,mid+8*IM_ONE}
            };
            if (im_peer_create(tree,bar->peer,&image,&child) != IM_PEER_OK) return false;
        }
    }
    return true;
}

static bool gallery_slot(im_title_part part, im_surface *surface, im_rect r, void *ctx) {
    gallery_slots *slots = ctx;
    const im_title_bar_options *o = slots->options;
    if (part == IM_TITLE_CONTENT) {
        im_textbox_draw(&slots->search, surface, r, 0);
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
        im_button_draw(part == IM_TITLE_LEFT ? &slots->left : &slots->right, surface, r, o->alloc, 0);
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
    gallery_slots slots = {.options = &options};
    if (!options.draw_slot) {
        if (options.content.present && !im_textbox_init(&slots.search, alloc, NULL, &surface->palette)) return false;
        if (options.content.present) {
            im_textbox_set_font(&slots.search, font, im_type_ramp(IM_TYPE_BODY)->font_size);
            im_textbox_set_labels(&slots.search, "Search", 6, NULL, 0);
        }
        im_button_init(&slots.left, IM_BUTTON, &surface->palette);
        im_button_init(&slots.right, IM_BUTTON, &surface->palette);
        im_button_set_label(&slots.left, font, "Left", 4);
        im_button_set_label(&slots.right, font, "Right", 5);
        options.draw_slot = gallery_slot;
        options.slot_ctx = &slots;
    }
    options.alloc = alloc;
    options.caption.font = font;
    options.caption.font_size = im_type_ramp(IM_TYPE_CAPTION)->font_size;
    options.caption.line_height = 0; /* CaptionTextBlockStyle uses the selected font metrics. */
    bool ok = im_title_bar_update(&bar, &options, 0) && im_title_bar_draw(&bar, surface);
    if (ok && actual) *actual = bar.states;
    if (ok && inspect) {
        im_peer_tree tree;
        im_peer_id id;
        ok = im_peer_tree_init(&tree, alloc) == IM_PEER_OK;
        if (ok) {
            ok = im_title_bar_create_peer(&bar, &tree, IM_PEER_NONE, &id) == IM_PEER_OK &&
                 (example->draw_slot || publish_slots(&bar, &slots)) && inspect(&bar);
            im_peer_tree_destroy(&tree);
        }
    }
    if (!example->draw_slot) {
        if (options.content.present) im_textbox_destroy(&slots.search);
        im_button_destroy(&slots.left);
        im_button_destroy(&slots.right);
    }
    im_title_bar_destroy(&bar);
    return ok;
}
