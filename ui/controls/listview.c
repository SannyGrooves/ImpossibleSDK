/* Impossible UI: compiled WinUI virtualized ListView control with 64-bit scroll and four selection modes. Portable.
   Ported from pinned microsoft-ui-xaml (MIT):
   - controls/dev/CommonStyles/ListViewItem_themeresources.xaml
   - dxaml/xcp/core/inc/ListViewBaseItem.h
   - dxaml/xcp/core/inc/ListViewItemChrome.h */
#include "controls/listview.h"
#include "controls/textbox.h"
#include "icon.h"
#include "layer.h"
#include "resources.h"
#include "text.h"

static im_fixed lv_scaled(im_fixed value, im_fixed scale) {
    return (im_fixed)(((int64_t)value * scale + IM_ONE / 2) >> 16);
}

static im_fixed lv_whole(im_fixed value) {
    return (value + IM_ONE / 2) & ~(IM_ONE - 1);
}

static im_fixed lv_dev_to_logical(im_fixed dev, im_fixed scale) {
    if (scale <= 0) return dev;
    return (im_fixed)(((int64_t)dev << 16) / (int64_t)scale);
}

static bool lv_rect_contains(im_rect r, im_fixed x, im_fixed y) {
    return x >= r.left && x < r.right && y >= r.top && y < r.bottom;
}

static bool lv_is_enabled(const im_listview *lv) {
    return lv->is_enabled && (!lv->node || im_node_is_effectively_enabled(lv->node));
}

static int64_t lv_max_scroll(const im_listview *lv, im_fixed viewport_h) {
    if (lv->row_count == 0u || lv->row_height <= 0) return 0;
    int64_t total = (int64_t)lv->row_count * (int64_t)lv->row_height;
    int64_t vp = viewport_h > 0 ? (int64_t)viewport_h : 0;
    return total > vp ? (total - vp) : 0;
}

static void lv_clamp_scroll(im_listview *lv, im_fixed viewport_h) {
    int64_t mx = lv_max_scroll(lv, viewport_h);
    if (lv->scroll_y < 0) lv->scroll_y = 0;
    if (lv->scroll_y > mx) lv->scroll_y = mx;
}

static bool lv_in_range(const im_listview *lv, uint32_t idx) {
    return lv->has_range && idx >= lv->range_start && idx <= lv->range_end;
}

/* Binary search sparse sorted array; returns true if found and writes index/insertion point to *out_pos. */
static bool lv_sparse_find(const im_listview *lv, uint32_t idx, uint32_t *out_pos) {
    uint32_t lo = 0u, hi = lv->sparse_count;
    while (lo < hi) {
        uint32_t mid = lo + (hi - lo) / 2u;
        if (lv->sparse[mid] < idx) lo = mid + 1u;
        else hi = mid;
    }
    if (out_pos) *out_pos = lo;
    return lo < lv->sparse_count && lv->sparse[lo] == idx;
}

static bool lv_sparse_toggle(im_listview *lv, uint32_t idx) {
    uint32_t pos = 0u;
    if (lv_sparse_find(lv, idx, &pos)) {
        for (uint32_t i = pos + 1u; i < lv->sparse_count; i++) {
            lv->sparse[i - 1u] = lv->sparse[i];
        }
        lv->sparse_count--;
        return true;
    }
    if (lv->sparse_count == lv->sparse_cap) {
        uint32_t new_cap = lv->sparse_cap ? lv->sparse_cap * 2u : 16u;
        uint32_t *nb = (uint32_t *)lv->alloc.alloc(lv->alloc.ctx, (size_t)new_cap * sizeof(uint32_t));
        if (!nb) return false;
        for (uint32_t i = 0u; i < lv->sparse_count; i++) nb[i] = lv->sparse[i];
        if (lv->sparse) lv->alloc.free(lv->alloc.ctx, lv->sparse, (size_t)lv->sparse_cap * sizeof(uint32_t));
        lv->sparse = nb;
        lv->sparse_cap = new_cap;
    }
    for (uint32_t i = lv->sparse_count; i > pos; i--) {
        lv->sparse[i] = lv->sparse[i - 1u];
    }
    lv->sparse[pos] = idx;
    lv->sparse_count++;
    return true;
}

static bool lv_row_disabled(const im_listview *lv, uint32_t idx) {
    if (!lv->get_item || idx >= lv->row_count) return false;
    im_list_item item = {0};
    if (!lv->get_item(lv->get_item_ctx, idx, &item)) return false;
    return item.disabled;
}

static bool lv_fire_selection_changed(im_listview *lv) {
    if (!lv || !lv->on_selection_changed) return true;
    bool destroyed = false;
    bool *prev = lv->in_callback_destroyed;
    lv->in_callback_destroyed = &destroyed;
    lv->on_selection_changed(lv, lv->on_selection_changed_ctx);
    if (destroyed) {
        if (prev) *prev = true;
        return false;
    }
    lv->in_callback_destroyed = prev;
    return true;
}

static bool lv_fire_activated(im_listview *lv, uint32_t idx) {
    if (!lv || !lv->on_item_activated) return true;
    bool destroyed = false;
    bool *prev = lv->in_callback_destroyed;
    lv->in_callback_destroyed = &destroyed;
    lv->on_item_activated(lv, idx, lv->on_item_activated_ctx);
    if (destroyed) {
        if (prev) *prev = true;
        return false;
    }
    lv->in_callback_destroyed = prev;
    return true;
}

bool im_listview_init(im_listview *lv, im_allocator alloc, const im_palette *palette) {
    if (!lv || !alloc.alloc || !alloc.free) return false;
    for (size_t i = 0; i < sizeof(*lv); i++) ((uint8_t *)lv)[i] = 0u;
    lv->alloc = alloc;
    if (palette) lv->palette = *palette;
    lv->row_height = IM_LISTVIEW_DEFAULT_ROW_HEIGHT_DIP * IM_ONE;
    lv->is_enabled = true;
    lv->scroll_lines = IM_APPEARANCE_DEFAULT_SCROLL_LINES;
    lv->selection_mode = IM_LIST_SELECT_SINGLE;
    lv->focused_index = IM_LISTVIEW_NO_INDEX;
    lv->anchor_index = IM_LISTVIEW_NO_INDEX;
    lv->hovered_index = IM_LISTVIEW_NO_INDEX;
    lv->pressed_index = IM_LISTVIEW_NO_INDEX;
    return true;
}

void im_listview_destroy(im_listview *lv) {
    if (!lv) return;
    if (lv->in_callback_destroyed) {
        *lv->in_callback_destroyed = true;
    }
    if (lv->sparse && lv->alloc.free) {
        lv->alloc.free(lv->alloc.ctx, lv->sparse, (size_t)lv->sparse_cap * sizeof(uint32_t));
        lv->sparse = NULL;
    }
    lv->sparse_count = 0u;
    lv->sparse_cap = 0u;
    lv->on_selection_changed = NULL;
    lv->on_selection_changed_ctx = NULL;
    lv->on_item_activated = NULL;
    lv->on_item_activated_ctx = NULL;
    lv->node = NULL;
}

void im_listview_attach_node(im_listview *lv, im_node *node, const im_palette *window_palette) {
    if (!lv) return;
    lv->node = node;
    if (node) {
        node->is_tab_stop = true;
        node->use_system_focus_visuals = true;
    }
    if (window_palette) lv->palette = *window_palette;
}

void im_listview_set_font(im_listview *lv, const im_font *font) {
    if (!lv) return;
    lv->font = font;
}

void im_listview_set_items(im_listview *lv, uint32_t row_count, im_list_get_item_fn fn, IM_CONTEXT void *ctx) {
    if (!lv) return;
    lv->get_item = fn;
    lv->get_item_ctx = ctx;
    im_listview_set_row_count(lv, row_count, 0);
}

void im_listview_set_row_count(im_listview *lv, uint32_t row_count, im_fixed viewport_height_dip) {
    if (!lv) return;
    lv->row_count = row_count;
    if (row_count == 0u) {
        lv->has_range = false;
        lv->sparse_count = 0u;
        lv->focused_index = IM_LISTVIEW_NO_INDEX;
        lv->anchor_index = IM_LISTVIEW_NO_INDEX;
        lv->hovered_index = IM_LISTVIEW_NO_INDEX;
        lv->pressed_index = IM_LISTVIEW_NO_INDEX;
        lv->scroll_y = 0;
        return;
    }
    if (lv->has_range) {
        if (lv->range_start >= row_count) {
            lv->has_range = false;
        } else if (lv->range_end >= row_count) {
            lv->range_end = row_count - 1u;
        }
    }
    while (lv->sparse_count > 0u && lv->sparse[lv->sparse_count - 1u] >= row_count) {
        lv->sparse_count--;
    }
    if (lv->focused_index != IM_LISTVIEW_NO_INDEX && lv->focused_index >= row_count) {
        lv->focused_index = row_count - 1u;
    }
    if (lv->anchor_index != IM_LISTVIEW_NO_INDEX && lv->anchor_index >= row_count) {
        lv->anchor_index = row_count - 1u;
    }
    if (lv->hovered_index != IM_LISTVIEW_NO_INDEX && lv->hovered_index >= row_count) {
        lv->hovered_index = IM_LISTVIEW_NO_INDEX;
    }
    if (lv->pressed_index != IM_LISTVIEW_NO_INDEX && lv->pressed_index >= row_count) {
        lv->pressed_index = IM_LISTVIEW_NO_INDEX;
    }
    if (viewport_height_dip > 0) {
        lv_clamp_scroll(lv, viewport_height_dip);
    } else {
        int64_t max_all = (int64_t)row_count * (int64_t)lv->row_height;
        if (lv->scroll_y > max_all) lv->scroll_y = max_all;
    }
}

void im_listview_set_row_height(im_listview *lv, im_fixed row_height_dip) {
    if (!lv || row_height_dip <= 0) return;
    lv->row_height = row_height_dip;
}

void im_listview_set_selection_mode(im_listview *lv, im_list_selection_mode mode) {
    if (!lv) return;
    lv->selection_mode = mode;
    if (mode == IM_LIST_SELECT_NONE) {
        im_listview_clear_selection(lv);
    } else if (mode == IM_LIST_SELECT_SINGLE && im_listview_selected_count(lv) > 1u) {
        uint32_t keep = (lv->focused_index < lv->row_count && im_listview_is_selected(lv, lv->focused_index))
                      ? lv->focused_index : IM_LISTVIEW_NO_INDEX;
        im_listview_clear_selection(lv);
        if (keep != IM_LISTVIEW_NO_INDEX) (void)im_listview_select_single(lv, keep);
    }
}

void im_listview_set_enabled(im_listview *lv, bool enabled) {
    if (!lv) return;
    lv->is_enabled = enabled;
    if (lv->node) lv->node->is_enabled = enabled;
    if (!enabled) {
        lv->pointer_pressed = false;
        lv->touch_dragging = false;
        lv->hovered_index = IM_LISTVIEW_NO_INDEX;
        lv->pressed_index = IM_LISTVIEW_NO_INDEX;
    }
}

void im_listview_set_focus(im_listview *lv, bool focused) {
    if (!lv) return;
    lv->focused = focused && lv_is_enabled(lv);
    if (lv->focused && lv->focused_index == IM_LISTVIEW_NO_INDEX && lv->row_count > 0u) {
        lv->focused_index = 0u;
    }
}

void im_listview_refresh_appearance(im_listview *lv, const im_appearance *app) {
    if (!lv || !app) return;
    lv->palette = app->palette;
    lv->scroll_lines = app->scroll_lines;
}

bool im_listview_set_hover(im_listview *lv, bool hovered) {
    if (!lv || hovered) return false;
    bool had = lv->hovered_index != IM_LISTVIEW_NO_INDEX;
    lv->hovered_index = IM_LISTVIEW_NO_INDEX;
    return had;
}

bool im_listview_is_selected(const im_listview *lv, uint32_t index) {
    if (!lv || index >= lv->row_count) return false;
    bool in_r = lv_in_range(lv, index);
    bool in_s = lv_sparse_find(lv, index, NULL);
    if (!(in_r ^ in_s)) return false;
    /* Disabled rows are never selectable even when inside a range selection. */
    if (lv->has_range && lv_row_disabled(lv, index)) return false;
    return true;
}

uint32_t im_listview_selected_count(const im_listview *lv) {
    if (!lv || lv->row_count == 0u) return 0u;
    uint32_t count = lv->has_range ? (lv->range_end - lv->range_start + 1u) : 0u;
    for (uint32_t i = 0u; i < lv->sparse_count; i++) {
        if (lv_in_range(lv, lv->sparse[i])) count--;
        else count++;
    }
    return count;
}

void im_listview_clear_selection(im_listview *lv) {
    if (!lv) return;
    lv->has_range = false;
    lv->sparse_count = 0u;
}

bool im_listview_select_single(im_listview *lv, uint32_t index) {
    if (!lv || index >= lv->row_count || lv->selection_mode == IM_LIST_SELECT_NONE) return false;
    if (lv_row_disabled(lv, index)) return false;
    lv->has_range = true;
    lv->range_start = index;
    lv->range_end = index;
    lv->sparse_count = 0u;
    lv->anchor_index = index;
    lv->focused_index = index;
    return true;
}

static bool lv_select_range(im_listview *lv, uint32_t a, uint32_t b) {
    if (a >= lv->row_count || b >= lv->row_count) return false;
    uint32_t lo = a < b ? a : b;
    uint32_t hi = a < b ? b : a;
    lv->has_range = true;
    lv->range_start = lo;
    lv->range_end = hi;
    lv->sparse_count = 0u;
    return true;
}

void im_listview_visible_range(const im_listview *lv, im_fixed viewport_height_dip,
                               uint32_t *out_first, uint32_t *out_count) {
    if (!lv || lv->row_count == 0u || lv->row_height <= 0 || viewport_height_dip <= 0) {
        if (out_first) *out_first = 0u;
        if (out_count) *out_count = 0u;
        return;
    }
    int64_t rh = (int64_t)lv->row_height;
    int64_t sy = lv->scroll_y < 0 ? 0 : lv->scroll_y;
    int64_t first64 = sy / rh;
    if (first64 >= (int64_t)lv->row_count) {
        if (out_first) *out_first = lv->row_count;
        if (out_count) *out_count = 0u;
        return;
    }
    int64_t end64 = (sy + (int64_t)viewport_height_dip + rh - 1) / rh;
    if (end64 > (int64_t)lv->row_count) end64 = (int64_t)lv->row_count;
    uint32_t first = (uint32_t)first64;
    uint32_t count = end64 > first64 ? (uint32_t)(end64 - first64) : 0u;
    if (out_first) *out_first = first;
    if (out_count) *out_count = count;
}

void im_listview_scroll_into_view(im_listview *lv, uint32_t index, im_fixed viewport_height_dip) {
    if (!lv || index >= lv->row_count || lv->row_height <= 0 || viewport_height_dip <= 0) return;
    int64_t row_top = (int64_t)index * (int64_t)lv->row_height;
    int64_t row_bot = row_top + (int64_t)lv->row_height;
    if (row_top < lv->scroll_y) {
        lv->scroll_y = row_top;
    } else if (row_bot > lv->scroll_y + (int64_t)viewport_height_dip) {
        lv->scroll_y = row_bot - (int64_t)viewport_height_dip;
    }
    lv_clamp_scroll(lv, viewport_height_dip);
}

static uint32_t lv_hit_row(const im_listview *lv, im_rect bounds, im_fixed ly) {
    if (lv->row_count == 0u || lv->row_height <= 0) return IM_LISTVIEW_NO_INDEX;
    int64_t y_in_list = (int64_t)(ly - bounds.top) + lv->scroll_y;
    if (y_in_list < 0) return IM_LISTVIEW_NO_INDEX;
    int64_t idx64 = y_in_list / (int64_t)lv->row_height;
    if (idx64 < 0 || idx64 >= (int64_t)lv->row_count) return IM_LISTVIEW_NO_INDEX;
    return (uint32_t)idx64;
}

static bool lv_apply_row_click(im_listview *lv, uint32_t idx, uint32_t mods, bool known_enabled) {
    if (idx >= lv->row_count) return false;
    if (!known_enabled && lv_row_disabled(lv, idx)) return false;
    lv->focused_index = idx;
    bool ctrl = (mods & IM_INPUT_MOD_CTRL) != 0u;
    bool shift = (mods & IM_INPUT_MOD_SHIFT) != 0u;

    switch (lv->selection_mode) {
    case IM_LIST_SELECT_NONE:
        return false;
    case IM_LIST_SELECT_SINGLE:
        if (ctrl && im_listview_is_selected(lv, idx)) {
            im_listview_clear_selection(lv);
            return true;
        }
        lv->has_range = true;
        lv->range_start = idx;
        lv->range_end = idx;
        lv->sparse_count = 0u;
        lv->anchor_index = idx;
        lv->focused_index = idx;
        return true;
    case IM_LIST_SELECT_MULTIPLE:
        lv->anchor_index = idx;
        return lv_sparse_toggle(lv, idx);
    case IM_LIST_SELECT_EXTENDED:
        if (shift && lv->anchor_index < lv->row_count) {
            return lv_select_range(lv, lv->anchor_index, idx);
        }
        if (ctrl) {
            lv->anchor_index = idx;
            return lv_sparse_toggle(lv, idx);
        }
        lv->has_range = true;
        lv->range_start = idx;
        lv->range_end = idx;
        lv->sparse_count = 0u;
        lv->anchor_index = idx;
        lv->focused_index = idx;
        return true;
    default:
        return false;
    }
}

bool im_listview_handle_event(im_listview *lv, const im_input_event *ev, im_rect bounds, im_fixed scale,
                              im_focus_manager *focus, uint32_t now_ms, bool *out_repaint) {
    (void)now_ms;
    if (out_repaint) *out_repaint = false;
    if (!lv || !ev) return false;

    if (ev->kind == IM_INPUT_FOCUS_LOST || ev->kind == IM_INPUT_POINTER_CANCEL) {
        if (ev->kind == IM_INPUT_POINTER_CANCEL && (lv->pointer_pressed || lv->touch_dragging) &&
            ev->pointer_id != lv->active_pointer_id) {
            return false;
        }
        bool had = lv->pointer_pressed || lv->touch_dragging;
        lv->pointer_pressed = false;
        lv->touch_dragging = false;
        lv->pressed_index = IM_LISTVIEW_NO_INDEX;
        if (ev->kind == IM_INPUT_FOCUS_LOST) {
            lv->hovered_index = IM_LISTVIEW_NO_INDEX;
            return false;
        }
        if (had && out_repaint) *out_repaint = true;
        return had;
    }

    if (!lv_is_enabled(lv)) return false;

    im_fixed lx = lv_dev_to_logical(ev->dev_x, scale);
    im_fixed ly = lv_dev_to_logical(ev->dev_y, scale);
    im_fixed vp_h = bounds.bottom - bounds.top;

    switch (ev->kind) {
    case IM_INPUT_POINTER_WHEEL: {
        if (!lv_rect_contains(bounds, lx, ly)) return false;
        if (lv->row_count == 0u || ev->wheel_dy == 0 || lv->scroll_lines == 0u) return false;
        int64_t prev = lv->scroll_y;
        /* Positive wheel_dy scrolls up (decreases scroll_y). Honours scroll_lines and preserves fractional remainders. */
        int64_t step_unit = (lv->scroll_lines == IM_APPEARANCE_SCROLL_PAGE)
                          ? (int64_t)(vp_h > lv->row_height ? vp_h : lv->row_height)
                          : ((int64_t)lv->scroll_lines * (int64_t)lv->row_height);
        if (ev->wheel_is_precise) {
            int64_t num = (int64_t)ev->wheel_dy * step_unit + lv->wheel_rem_y;
            int64_t step_px = num / 120;
            lv->wheel_rem_y = num - step_px * 120;
            lv->scroll_y -= step_px;
        } else {
            int64_t total_num = (int64_t)ev->wheel_dy + lv->wheel_rem_y;
            int64_t detents = total_num / 120;
            lv->wheel_rem_y = total_num - detents * 120;
            lv->scroll_y -= detents * step_unit;
        }
        lv_clamp_scroll(lv, vp_h);
        if (lv->scroll_y != prev) {
            if (out_repaint) *out_repaint = true;
        }
        return true;
    }

    case IM_INPUT_POINTER_MOVE: {
        bool inside = lv_rect_contains(bounds, lx, ly);
        if (lv->pointer_pressed && ev->pointer_id == lv->active_pointer_id && ev->device == IM_DEVICE_TOUCH) {
            int64_t dy64 = (int64_t)ly - (int64_t)lv->touch_start_y;
            int64_t abs_dy64 = dy64 < 0 ? -dy64 : dy64;
            if (!lv->touch_dragging && abs_dy64 >= (int64_t)(4 * IM_ONE)) {
                lv->touch_dragging = true;
                lv->pressed_index = IM_LISTVIEW_NO_INDEX;
            }
            if (lv->touch_dragging) {
                lv->scroll_y = lv->touch_start_scroll_y - dy64;
                lv_clamp_scroll(lv, vp_h);
                if (out_repaint) *out_repaint = true;
                return true;
            }
        }
        uint32_t next_hover = inside ? lv_hit_row(lv, bounds, ly) : IM_LISTVIEW_NO_INDEX;
        if (next_hover != lv->hovered_index) {
            lv->hovered_index = next_hover;
            if (out_repaint) *out_repaint = true;
        }
        return lv->pointer_pressed;
    }

    case IM_INPUT_POINTER_DOWN: {
        if (!lv_rect_contains(bounds, lx, ly)) return false;
        if (focus && lv->node) {
            bool destroyed = false;
            bool *prev = lv->in_callback_destroyed;
            lv->in_callback_destroyed = &destroyed;
            (void)im_focus_set(focus, lv->node, IM_FOCUS_POINTER);
            if (destroyed) {
                if (prev) *prev = true;
                return true;
            }
            lv->in_callback_destroyed = prev;
        }
        im_listview_set_focus(lv, true);
        uint32_t idx = lv_hit_row(lv, bounds, ly);
        lv->pointer_pressed = true;
        lv->touch_dragging = false;
        lv->active_pointer_id = ev->pointer_id;
        lv->touch_start_y = ly;
        lv->touch_start_scroll_y = lv->scroll_y;
        lv->pressed_index = (idx < lv->row_count && !lv_row_disabled(lv, idx)) ? idx : IM_LISTVIEW_NO_INDEX;
        if (out_repaint) *out_repaint = true;
        return true;
    }

    case IM_INPUT_POINTER_UP: {
        if (!lv->pointer_pressed || ev->pointer_id != lv->active_pointer_id) return false;
        uint32_t pressed = lv->pressed_index;
        bool was_drag = lv->touch_dragging;
        lv->pointer_pressed = false;
        lv->touch_dragging = false;
        lv->pressed_index = IM_LISTVIEW_NO_INDEX;
        if (!was_drag && lv_rect_contains(bounds, lx, ly)) {
            uint32_t up_idx = lv_hit_row(lv, bounds, ly);
            if (up_idx != IM_LISTVIEW_NO_INDEX && up_idx == pressed) {
                /* pressed was already verified enabled on POINTER_DOWN; avoid redundant provider calls. */
                bool sel_changed = lv_apply_row_click(lv, up_idx, ev->mods, true);
                if (out_repaint) *out_repaint = true;
                if (sel_changed) {
                    if (!lv_fire_selection_changed(lv)) return true;
                }
                if (!lv_fire_activated(lv, up_idx)) return true;
                return true;
            }
        }
        if (out_repaint) *out_repaint = true;
        return true;
    }

    case IM_INPUT_KEY_DOWN: {
        if (lv->row_count == 0u) return false;
        bool ctrl = (ev->mods & IM_INPUT_MOD_CTRL) != 0u;
        bool shift = (ev->mods & IM_INPUT_MOD_SHIFT) != 0u;
        if (ctrl && (ev->key == 'A' || ev->key == 'a')) {
            if (lv->selection_mode == IM_LIST_SELECT_MULTIPLE || lv->selection_mode == IM_LIST_SELECT_EXTENDED) {
                lv->has_range = true;
                lv->range_start = 0u;
                lv->range_end = lv->row_count - 1u;
                lv->sparse_count = 0u;
                if (out_repaint) *out_repaint = true;
                (void)lv_fire_selection_changed(lv);
                return true;
            }
            return false;
        }
        uint32_t cur = lv->focused_index < lv->row_count ? lv->focused_index : 0u;
        uint32_t next = cur;
        uint32_t page_rows = (vp_h > lv->row_height) ? (uint32_t)(vp_h / lv->row_height) : 1u;
        bool nav_key = true;
        switch (ev->key) {
        case IM_VK_UP:    next = cur > 0u ? cur - 1u : 0u; break;
        case IM_VK_DOWN:  next = cur + 1u < lv->row_count ? cur + 1u : lv->row_count - 1u; break;
        case IM_VK_HOME:  next = 0u; break;
        case IM_VK_END:   next = lv->row_count - 1u; break;
        case IM_VK_PRIOR: next = cur > page_rows ? cur - page_rows : 0u; break;
        case IM_VK_NEXT:  next = (cur + page_rows < lv->row_count) ? (cur + page_rows) : (lv->row_count - 1u); break;
        case IM_VK_SPACE:
        case IM_VK_RETURN: {
            nav_key = false;
            bool sel_ch = lv_apply_row_click(lv, cur, ev->mods, false);
            if (out_repaint) *out_repaint = true;
            if (sel_ch) {
                if (!lv_fire_selection_changed(lv)) return true;
            }
            if (ev->key == IM_VK_RETURN && !lv_row_disabled(lv, cur)) {
                (void)lv_fire_activated(lv, cur);
            }
            return true;
        }
        default:
            nav_key = false;
            break;
        }
        if (nav_key) {
            lv->focused_index = next;
            im_listview_scroll_into_view(lv, next, vp_h);
            bool sel_ch = false;
            if (lv->selection_mode == IM_LIST_SELECT_SINGLE && !ctrl) {
                sel_ch = im_listview_select_single(lv, next);
            } else if (lv->selection_mode == IM_LIST_SELECT_EXTENDED) {
                if (shift) {
                    if (lv->anchor_index >= lv->row_count) lv->anchor_index = cur;
                    sel_ch = lv_select_range(lv, lv->anchor_index, next);
                } else if (!ctrl) {
                    sel_ch = im_listview_select_single(lv, next);
                }
            }
            if (out_repaint) *out_repaint = true;
            if (sel_ch) (void)lv_fire_selection_changed(lv);
            return true;
        }
        return false;
    }

    default:
        return false;
    }
}

void im_listview_draw(im_listview *lv, im_surface *surface, im_rect bounds, uint32_t now_ms) {
    if (!lv || !surface) return;
    im_fixed s = surface->scale;
    im_fixed vp_h_log = lv_dev_to_logical(bounds.bottom - bounds.top, s);
    lv_clamp_scroll(lv, vp_h_log);

    uint32_t first = 0u, vis_count = 0u;
    im_listview_visible_range(lv, vp_h_log, &first, &vis_count);
    lv->last_first_visible = first;
    lv->last_visible_count = vis_count;
    lv->last_drawn_rows = 0u;
    lv->last_provider_calls = 0u;

    const im_fixed *corner = im_value(&surface->palette, IM_VALUE_ControlCornerRadius);
    im_radii item_radii = {
        lv_scaled(corner[0], s), lv_scaled(corner[1], s),
        lv_scaled(corner[2], s), lv_scaled(corner[3], s)
    };
    const im_fixed *cb_corner = im_value(&surface->palette, IM_VALUE_ListViewItemCheckBoxCornerRadius);
    im_radii cb_radii = {
        lv_scaled(cb_corner[0], s), lv_scaled(cb_corner[1], s),
        lv_scaled(cb_corner[2], s), lv_scaled(cb_corner[3], s)
    };
    im_fixed pad_x = lv_scaled(4 * IM_ONE, s);
    im_fixed pad_y = lv_scaled(2 * IM_ONE, s);
    bool multi = (lv->selection_mode == IM_LIST_SELECT_MULTIPLE);
    bool list_en = lv_is_enabled(lv);

    /* Clip partial top/bottom scrolled rows strictly to the ListView viewport bounds. */
    im_layer_ctx local_layers;
    bool created_layers = false;
    bool clip_pushed = false;
    if (bounds.right > bounds.left && bounds.bottom > bounds.top) {
        if (!surface->layers) {
            if (im_layer_init(&local_layers, surface, lv->alloc, 0u)) {
                created_layers = true;
            }
        }
        if (surface->layers) {
            clip_pushed = im_layer_push_clip_rect(surface->layers, bounds);
        }
    }

    im_state_machine item_sm;
    im_states_init(&item_sm, IM_TEMPLATE_LIST_VIEW_ITEM_EXPANDED, &surface->palette);
    im_states_set_reduced_motion(&item_sm, true, now_ms);
    if (lv->node) {
        im_states_set_resource_context(&item_sm, lv->node, &surface->palette);
    }

    for (uint32_t i = 0u; i < vis_count; i++) {
        uint32_t idx = first + i;
        im_list_item item = {0};
        bool avail = false;
        if (lv->get_item) {
            lv->last_provider_calls++;
            avail = lv->get_item(lv->get_item_ctx, idx, &item);
        }
        bool is_ph = !avail || item.is_placeholder;
        bool row_en = list_en && !item.disabled;
        bool sel = !is_ph && (lv_in_range(lv, idx) ^ lv_sparse_find(lv, idx, NULL));
        bool hov = row_en && (idx == lv->hovered_index);
        bool prs = row_en && (idx == lv->pressed_index);

        const char *common = "Normal";
        if (sel && prs) common = "PressedSelected";
        else if (sel && hov) common = "PointerOverSelected";
        else if (sel) common = "Selected";
        else if (prs) common = "Pressed";
        else if (hov) common = "PointerOver";

        (void)im_states_go_to(&item_sm, common, now_ms);
        (void)im_states_go_to(&item_sm, row_en ? "Enabled" : "Disabled", now_ms);
        (void)im_states_go_to(&item_sm, multi ? "MultiSelectEnabled" : "MultiSelectDisabled", now_ms);
        (void)im_states_go_to(&item_sm, is_ph ? "DataPlaceholder" : "DataAvailable", now_ms);

        int64_t row_y_log = (int64_t)idx * (int64_t)lv->row_height - lv->scroll_y;
        im_fixed ry0 = bounds.top + lv_scaled((im_fixed)row_y_log, s);
        im_fixed ry1 = bounds.top + lv_scaled((im_fixed)(row_y_log + (int64_t)lv->row_height), s);
        if (ry1 <= bounds.top || ry0 >= bounds.bottom) continue;

        im_rect item_r = { bounds.left + pad_x, ry0 + pad_y, bounds.right - pad_x, ry1 - pad_y };
        if (item_r.right <= item_r.left || item_r.bottom <= item_r.top) continue;

        uint32_t bg = im_states_sample_color(&item_sm, "BorderBackground", "Fill", now_ms, 0u);
        im_fixed bg_op = im_states_sample_fixed(&item_sm, "BorderBackground", "Opacity", now_ms, (sel || hov || prs) ? IM_ONE : 0);
        if (bg_op < 0) bg_op = 0;
        if (bg_op > IM_ONE) bg_op = IM_ONE;
        uint32_t bg_a = ((bg >> 24) * (uint32_t)bg_op + (uint32_t)(IM_ONE / 2)) >> 16;
        if (bg_a > 0u) {
            uint32_t eff_bg = (bg_a << 24) | (bg & 0x00FFFFFFu);
            im_fill_argb(surface, item_r, item_radii, eff_bg);
        }

        /* Left accent selection indicator pill (3x16 DIPs) matching WinUI ListViewItemPresenter. */
        if (sel) {
            im_fixed pill_w = lv_whole(lv_scaled(3 * IM_ONE, s));
            if (pill_w < IM_ONE) pill_w = IM_ONE;
            im_fixed pill_h = lv_scaled(16 * IM_ONE, s);
            im_fixed py = item_r.top + ((item_r.bottom - item_r.top) - pill_h) / 2;
            im_rect pill = { item_r.left, py, item_r.left + pill_w, py + pill_h };
            im_fixed pr = pill_w / 2;
            uint32_t pill_col = im_brush_over(&surface->palette, IM_BRUSH_ListViewItemSelectionIndicatorBrush, 0, IM_ONE, s);
            im_fill_argb(surface, pill, (im_radii){ pr, pr, pr, pr }, pill_col);
        }

        im_fixed text_left = item_r.left + lv_scaled(12 * IM_ONE, s);
        if (multi) {
            im_fixed cb_sz = lv_scaled(20 * IM_ONE, s);
            im_fixed cb_x = item_r.left + lv_scaled(10 * IM_ONE, s);
            im_fixed cb_y = item_r.top + ((item_r.bottom - item_r.top) - cb_sz) / 2;
            im_rect cb = { cb_x, cb_y, cb_x + cb_sz, cb_y + cb_sz };
            im_fixed bthick = lv_whole(lv_scaled(IM_ONE, s));
            if (bthick < IM_ONE) bthick = IM_ONE;
            uint32_t cb_bg = sel ? im_brush_over(&surface->palette, IM_BRUSH_ListViewItemCheckBoxBrush, 0, IM_ONE, s)
                                 : im_brush_over(&surface->palette, IM_BRUSH_ListViewItemBackground, 0, IM_ONE, s);
            uint32_t cb_bd = im_brush_over(&surface->palette, IM_BRUSH_ListViewItemCheckBoxBorderBrush, 0, IM_ONE, s);
            im_fill_argb(surface, cb, cb_radii, cb_bg);
            im_stroke_argb(surface, cb, cb_radii, bthick, cb_bd);
            if (sel) {
                im_rect ir = im_inset(cb, lv_scaled(4 * IM_ONE, s));
                uint32_t ck = im_brush_over(&surface->palette, IM_BRUSH_ListViewItemCheckBrush, 0, IM_ONE, s);
                (void)im_icon_draw(surface, lv->alloc, IM_ICON_CHECKMARK, IM_ICON_REGULAR, ir, ck, ck, false);
            }
            text_left = cb.right + lv_scaled(10 * IM_ONE, s);
        }

        if (is_ph) {
            uint32_t ph_col = im_brush_over(&surface->palette, IM_BRUSH_ListViewItemPlaceholderBackground, 0, IM_ONE, s);
            im_rect pr = { text_left, item_r.top + lv_scaled(10 * IM_ONE, s),
                           item_r.right - lv_scaled(20 * IM_ONE, s), item_r.bottom - lv_scaled(10 * IM_ONE, s) };
            if (pr.right > pr.left && pr.bottom > pr.top) {
                im_fill_argb(surface, pr, item_radii, ph_col);
            }
        } else if (lv->font && item.text && item.text_len > 0u) {
            uint32_t fg = row_en
                ? im_states_sample_color(&item_sm, "ContentPresenter", "Foreground", now_ms,
                                         im_brush_over(&surface->palette, IM_BRUSH_ListViewItemForeground, 0, IM_ONE, s))
                : im_brush_over(&surface->palette, IM_BRUSH_TextFillColorDisabledBrush, 0, IM_ONE, s);
            im_fixed fs = lv_scaled(14 * IM_ONE, s);
            im_fixed avail_w = item_r.right - text_left - lv_scaled(8 * IM_ONE, s);
            if (avail_w > 0) {
                im_text_style tst = {
                    .font = lv->font,
                    .font_size = fs,
                    .line_height = 0,
                    .max_width = avail_w,
                    .align = IM_TEXT_ALIGN_LEFT,
                    .wrap = IM_TEXT_NO_WRAP,
                    .color = fg,
                    .kerning = true
                };
                im_text_layout layout;
                if (im_text_layout_build(&layout, lv->alloc, item.text, item.text_len, &tst)) {
                    im_fixed ty = item_r.top + ((item_r.bottom - item_r.top) - layout.height) / 2;
                    (void)im_text_layout_draw(surface, lv->alloc, &layout, &tst, text_left, ty);
                    im_text_layout_destroy(&layout);
                }
            }
        }

        /* Keyboard focus visual on the focused row. */
        if (lv->focused && idx == lv->focused_index && lv->node &&
            lv->node->focus_state == IM_FOCUS_KEYBOARD && lv->node->use_system_focus_visuals) {
            im_node row_node = *lv->node;
            row_node.absolute_rect = (im_rect){
                lv_dev_to_logical(item_r.left, s), lv_dev_to_logical(item_r.top, s),
                lv_dev_to_logical(item_r.right, s), lv_dev_to_logical(item_r.bottom, s)
            };
            row_node.parent = NULL;
            row_node.has_render_transform = false;
            (void)im_input_draw_focus_visual(surface, &row_node);
        }

        lv->last_drawn_rows++;
    }

    if (clip_pushed && surface->layers) {
        im_layer_pop_clip(surface->layers);
    }
    if (created_layers) {
        im_layer_destroy(&local_layers);
    }
}
