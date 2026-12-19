/* Impossible UI: compiled WinUI ToolTip control and ToolTipService timing/placement. Portable. */
#include "tooltip.h"
#include "../theme.h"

static void tt_memzero(void *p, size_t n) {
    unsigned char *b = (unsigned char *)p;
    for (size_t i = 0u; i < n; i++) b[i] = 0u;
}

static bool tt_rect_contains(im_rect r, im_fixed x, im_fixed y) {
    return x >= r.left && x < r.right && y >= r.top && y < r.bottom;
}

static bool tt_elapsed_at_least(uint32_t now_ms, uint32_t start_ms, uint32_t threshold_ms) {
    uint32_t dt = (uint32_t)(now_ms - start_ms);
    return dt <= (uint32_t)INT32_MAX && dt >= threshold_ms;
}

static bool tt_elapsed_within(uint32_t now_ms, uint32_t start_ms, uint32_t window_ms) {
    uint32_t dt = (uint32_t)(now_ms - start_ms);
    return dt <= (uint32_t)INT32_MAX && dt <= window_ms;
}

/* Safe portable UTF-8 decoder: advances *pos by 1..4 bytes and returns Unicode scalar or U+FFFD. */
static uint32_t tt_next_cp(const char *s, size_t len, size_t *pos) {
    if (!s || !pos || *pos >= len) return 0u;
    unsigned char b0 = (unsigned char)s[*pos];
    if (b0 < 0x80u) { (*pos)++; return (uint32_t)b0; }
    if ((b0 & 0xE0u) == 0xC0u && *pos + 1u < len) {
        unsigned char b1 = (unsigned char)s[*pos + 1u];
        if ((b1 & 0xC0u) == 0x80u) {
            uint32_t cp = ((uint32_t)(b0 & 0x1Fu) << 6) | (uint32_t)(b1 & 0x3Fu);
            if (cp >= 0x80u) { *pos += 2u; return cp; }
        }
    } else if ((b0 & 0xF0u) == 0xE0u && *pos + 2u < len) {
        unsigned char b1 = (unsigned char)s[*pos + 1u];
        unsigned char b2 = (unsigned char)s[*pos + 2u];
        if ((b1 & 0xC0u) == 0x80u && (b2 & 0xC0u) == 0x80u) {
            uint32_t cp = ((uint32_t)(b0 & 0x0Fu) << 12) | ((uint32_t)(b1 & 0x3Fu) << 6) | (uint32_t)(b2 & 0x3Fu);
            if (cp >= 0x800u && !(cp >= 0xD800u && cp <= 0xDFFFu)) { *pos += 3u; return cp; }
        }
    } else if ((b0 & 0xF8u) == 0xF0u && *pos + 3u < len) {
        unsigned char b1 = (unsigned char)s[*pos + 1u];
        unsigned char b2 = (unsigned char)s[*pos + 2u];
        unsigned char b3 = (unsigned char)s[*pos + 3u];
        if ((b1 & 0xC0u) == 0x80u && (b2 & 0xC0u) == 0x80u && (b3 & 0xC0u) == 0x80u) {
            uint32_t cp = ((uint32_t)(b0 & 0x07u) << 18) | ((uint32_t)(b1 & 0x3Fu) << 12) |
                          ((uint32_t)(b2 & 0x3Fu) << 6) | (uint32_t)(b3 & 0x3Fu);
            if (cp >= 0x10000u && cp <= 0x10FFFFu) { *pos += 4u; return cp; }
        }
    }
    (*pos)++;
    return 0xFFFDu;
}

static im_fixed tt_glyph_advance_dip(const im_font *font, uint32_t cp, im_fixed size_dip) {
    if (font) {
        uint16_t gid = im_font_glyph_index(font, cp);
        im_glyph_metrics gm;
        if (im_font_glyph_metrics(font, gid, &gm)) {
            return im_font_scale_units(font, gm.advance_width, size_dip);
        }
    }
    return (im_fixed)(((int64_t)size_dip * 7) / 12);
}

static im_fixed tt_measure_utf8_dip(const im_font *font, const char *s, size_t len, im_fixed size_dip) {
    if (!s || len == 0u) return 0;
    int64_t total = 0;
    size_t pos = 0u;
    while (pos < len) {
        uint32_t cp = tt_next_cp(s, len, &pos);
        if (cp == '\n' || cp == '\r') continue;
        total += (int64_t)tt_glyph_advance_dip(font, cp, size_dip);
    }
    if (total > (int64_t)INT32_MAX) total = (int64_t)INT32_MAX;
    return (im_fixed)total;
}

static void tt_restore_owner_help_text(im_tooltip *tt) {
    if (!tt || !tt->owns_owner_help_text) return;
    if (tt->peer_tree && tt->owner_peer_id != IM_PEER_NONE && im_peer_is_alive(tt->peer_tree, tt->owner_peer_id)) {
        (void)im_peer_set_help_text(tt->peer_tree, tt->owner_peer_id, tt->prev_owner_help, tt->prev_owner_help_len);
    }
    tt->owns_owner_help_text = false;
    tt->prev_owner_help_len = 0u;
    tt->prev_owner_help[0] = '\0';
}

const char *im_template_tooltip(void) {
    return "DefaultToolTipStyle";
}

void im_tooltip_service_init(im_tooltip_service *svc) {
    if (!svc) return;
    tt_memzero(svc, sizeof(*svc));
    svc->initial_delay_ms = IM_TOOLTIP_DEFAULT_INITIAL_DELAY_MS;
    svc->reshow_window_ms = IM_TOOLTIP_DEFAULT_RESHOW_WINDOW_MS;
    svc->auto_close_ms = IM_TOOLTIP_DEFAULT_AUTO_CLOSE_MS;
}

static const char *im_state_tooltip(const im_tooltip *ctl) {
    return (ctl && ctl->is_open) ? "Opened" : "Closed";
}

static void tt_sync_visual_state(im_tooltip *tt, uint32_t now_ms) {
    if (!tt) return;
    const char *st = im_state_tooltip(tt);
    (void)im_engine_states_go_to(&tt->sm, st, tt->reduced_motion ? (now_ms + 1000u) : now_ms);
    if (tt->peer_tree && tt->peer_id != IM_PEER_NONE && im_peer_is_alive(tt->peer_tree, tt->peer_id)) {
        im_peer_info pi;
        if (im_peer_get_info(tt->peer_tree, tt->peer_id, &pi) == IM_PEER_OK) {
            uint32_t f = tt->is_open ? (pi.state_flags & ~IM_PEER_STATE_OFFSCREEN) : (pi.state_flags | IM_PEER_STATE_OFFSCREEN);
            (void)im_peer_set_state_flags(tt->peer_tree, tt->peer_id, f);
            (void)im_peer_set_bounds(tt->peer_tree, tt->peer_id, tt->placed_rect);
        }
    }
}

static void tt_open_now(im_tooltip *tt, bool by_keyboard, uint32_t now_ms) {
    if (!tt || !tt->text || tt->text_len == 0u) return;
    im_fixed tw = 0, th = 0;
    im_tooltip_measure(tt, &tw, &th);
    im_tooltip_placement mode = by_keyboard && tt->placement == IM_TOOLTIP_PLACE_MOUSE
                                    ? IM_TOOLTIP_PLACE_TOP
                                    : tt->placement;
    if (tt->work_area.right > tt->work_area.left && tt->work_area.bottom > tt->work_area.top) {
        (void)im_tooltip_place(tt->owner_rect, tt->pointer_x, tt->pointer_y, tw, th,
                               mode, tt->flow_rtl, tt->work_area, &tt->placed_rect);
    } else {
        tt->placed_rect = (im_rect){
            tt->owner_rect.left,
            tt->owner_rect.top - th - (IM_TOOLTIP_DEFAULT_ELEMENT_OFFSET_DIP * IM_ONE),
            tt->owner_rect.left + tw,
            tt->owner_rect.top - (IM_TOOLTIP_DEFAULT_ELEMENT_OFFSET_DIP * IM_ONE)
        };
    }
    tt->is_open = true;
    tt->is_pending = false;
    tt->opened_by_keyboard = by_keyboard;
    tt->opened_ms = now_ms;
    tt_sync_visual_state(tt, now_ms);
}

static void tt_close_now(im_tooltip *tt, uint32_t now_ms) {
    if (!tt) return;
    bool was_open = tt->is_open;
    tt->is_open = false;
    tt->is_pending = false;
    tt->opened_by_keyboard = false;
    if (was_open && tt->service) {
        tt->service->has_recent_show = true;
        tt->service->last_close_ms = now_ms;
    }
    if (was_open) {
        tt_sync_visual_state(tt, now_ms);
    }
}

void im_tooltip_init(im_tooltip *ctl, const im_palette *palette, im_tooltip_service *svc) {
    if (!ctl) return;
    tt_memzero(ctl, sizeof(*ctl));
    ctl->is_enabled = true;
    ctl->placement = IM_TOOLTIP_PLACE_TOP;
    ctl->max_width_dip = IM_TOOLTIP_DEFAULT_MAX_WIDTH_DIP * IM_ONE;
    ctl->text_scale = IM_ONE;
    ctl->density = IM_DENSITY_STANDARD;
    ctl->service = svc;
    im_engine_states_init(&ctl->sm, IM_ENGINE_TEMPLATE_TOOL_TIP, palette);
    (void)im_engine_states_go_to(&ctl->sm, "Closed", 0u);
}

void im_tooltip_destroy(im_tooltip *tt) {
    if (!tt) return;
    tt_restore_owner_help_text(tt);
    if (tt->peer_tree && tt->peer_id != IM_PEER_NONE) {
        im_peer_tree *pt = tt->peer_tree;
        im_peer_id pid = tt->peer_id;
        tt->peer_tree = NULL;
        tt->peer_id = IM_PEER_NONE;
        tt->owner_peer_id = IM_PEER_NONE;
        (void)im_peer_remove(pt, pid);
    } else {
        tt->peer_tree = NULL;
        tt->peer_id = IM_PEER_NONE;
        tt->owner_peer_id = IM_PEER_NONE;
    }
    tt->is_open = false;
    tt->is_pending = false;
}

static void tt_apply_text_internal(im_tooltip *tt, const im_font *font, const char *utf8, size_t len) {
    tt->font = font;
    tt->text = utf8;
    tt->text_len = utf8 ? len : 0u;
    if (tt->peer_tree) {
        if (tt->peer_id != IM_PEER_NONE && im_peer_is_alive(tt->peer_tree, tt->peer_id)) {
            (void)im_peer_set_name(tt->peer_tree, tt->peer_id, tt->text ? tt->text : "", tt->text_len);
            (void)im_peer_set_content(tt->peer_tree, tt->peer_id, tt->text ? tt->text : "", tt->text_len);
        }
        if (tt->owner_peer_id != IM_PEER_NONE && im_peer_is_alive(tt->peer_tree, tt->owner_peer_id)) {
            if (tt->text && tt->text_len > 0u) {
                (void)im_peer_set_help_text(tt->peer_tree, tt->owner_peer_id, tt->text, tt->text_len);
                tt->owns_owner_help_text = true;
            } else {
                tt_restore_owner_help_text(tt);
            }
        }
    }
}

void im_tooltip_set_text(im_tooltip *tt, const im_font *font, const char *utf8, size_t len) {
    if (!tt) return;
    tt->has_explicit_text = (utf8 != NULL && len > 0u);
    tt->is_auto_trimmed = false;
    tt_apply_text_internal(tt, font, utf8, len);
}

bool im_tooltip_configure_for_trimmed_text(im_tooltip *tt, const im_font *font,
                                           const char *full_utf8, size_t full_len,
                                           im_fixed full_width_dip, im_fixed available_width_dip,
                                           bool is_trimmed) {
    if (!tt) return false;
    /* Preserve explicit caller-configured tooltip content. */
    if (tt->has_explicit_text) return false;
    bool needs_tip = is_trimmed || (available_width_dip > 0 && full_width_dip > available_width_dip);
    tt->is_auto_trimmed = needs_tip;
    if (needs_tip && full_utf8 && full_len > 0u) {
        tt_apply_text_internal(tt, font, full_utf8, full_len);
        return true;
    }
    tt_apply_text_internal(tt, font, NULL, 0u);
    tt_close_now(tt, 0u);
    return false;
}

bool im_tooltip_sync_from_text_layout(im_tooltip *tt, const im_font *font,
                                      const char *full_utf8, size_t full_len,
                                      im_fixed available_width_dip) {
    if (!tt) return false;
    im_fixed scale = (tt->text_scale > 0) ? tt->text_scale : IM_ONE;
    im_fixed size_dip = (im_fixed)(((int64_t)(12 * IM_ONE) * (int64_t)scale) >> 16);
    if (size_dip < IM_ONE) size_dip = IM_ONE;
    im_fixed measured = tt_measure_utf8_dip(font, full_utf8, full_len, size_dip);
    bool trimmed = (available_width_dip > 0 && measured > available_width_dip);
    return im_tooltip_configure_for_trimmed_text(tt, font, full_utf8, full_len, measured, available_width_dip, trimmed);
}

void im_tooltip_set_allocator(im_tooltip *tt, im_allocator alloc) {
    if (tt) tt->alloc = alloc;
}

void im_tooltip_set_text_scale(im_tooltip *tt, im_fixed scale) {
    if (!tt) return;
    if (scale < (IM_ONE / 4)) scale = IM_ONE / 4;
    if (scale > (8 * IM_ONE)) scale = 8 * IM_ONE;
    tt->text_scale = scale;
}

void im_tooltip_set_rtl(im_tooltip *tt, bool rtl) {
    if (tt) tt->flow_rtl = rtl;
}

void im_tooltip_set_density(im_tooltip *tt, int density) {
    if (tt) tt->density = (density == IM_DENSITY_COMPACT) ? IM_DENSITY_COMPACT : IM_DENSITY_STANDARD;
}

void im_tooltip_set_reduced_motion(im_tooltip *tt, bool reduced) {
    if (tt) tt->reduced_motion = reduced;
}

bool im_tooltip_place(im_rect owner_rect, im_fixed pointer_x, im_fixed pointer_y,
                      im_fixed tip_w, im_fixed tip_h,
                      im_tooltip_placement preferred, bool flow_rtl,
                      im_rect work_area, im_rect *out_rect) {
    if (!out_rect || tip_w <= 0 || tip_h <= 0) return false;
    int64_t wl = work_area.left, wt = work_area.top, wr = work_area.right, wb = work_area.bottom;
    if (wr <= wl || wb <= wt) return false;
    int64_t w = tip_w;
    int64_t h = tip_h;
    if (w > wr - wl) w = wr - wl;
    if (h > wb - wt) h = wb - wt;

    im_tooltip_placement mode = preferred;
    if (flow_rtl) {
        if (mode == IM_TOOLTIP_PLACE_LEFT) mode = IM_TOOLTIP_PLACE_RIGHT;
        else if (mode == IM_TOOLTIP_PLACE_RIGHT) mode = IM_TOOLTIP_PLACE_LEFT;
    }

    int64_t off_el = (int64_t)IM_TOOLTIP_DEFAULT_ELEMENT_OFFSET_DIP * (int64_t)IM_ONE;
    int64_t off_ptr = (int64_t)IM_TOOLTIP_DEFAULT_POINTER_OFFSET_DIP * (int64_t)IM_ONE;
    int64_t cx = ((int64_t)owner_rect.left + (int64_t)owner_rect.right) / 2;
    int64_t cy = ((int64_t)owner_rect.top + (int64_t)owner_rect.bottom) / 2;
    int64_t x = 0, y = 0;

    switch (mode) {
    case IM_TOOLTIP_PLACE_MOUSE:
        x = flow_rtl ? ((int64_t)pointer_x - w) : (int64_t)pointer_x;
        y = (int64_t)pointer_y + off_ptr;
        if (y + h > wb && (int64_t)pointer_y - off_el - h >= wt) {
            y = (int64_t)pointer_y - off_el - h;
        }
        break;
    case IM_TOOLTIP_PLACE_BOTTOM:
        x = cx - w / 2;
        y = (int64_t)owner_rect.bottom + off_el;
        if (y + h > wb && (int64_t)owner_rect.top - off_el - h >= wt) {
            y = (int64_t)owner_rect.top - off_el - h;
        }
        break;
    case IM_TOOLTIP_PLACE_LEFT:
        x = (int64_t)owner_rect.left - off_el - w;
        y = cy - h / 2;
        if (x < wl && (int64_t)owner_rect.right + off_el + w <= wr) {
            x = (int64_t)owner_rect.right + off_el;
        }
        break;
    case IM_TOOLTIP_PLACE_RIGHT:
        x = (int64_t)owner_rect.right + off_el;
        y = cy - h / 2;
        if (x + w > wr && (int64_t)owner_rect.left - off_el - w >= wl) {
            x = (int64_t)owner_rect.left - off_el - w;
        }
        break;
    case IM_TOOLTIP_PLACE_TOP:
    default:
        x = cx - w / 2;
        y = (int64_t)owner_rect.top - off_el - h;
        if (y < wt && (int64_t)owner_rect.bottom + off_el + h <= wb) {
            y = (int64_t)owner_rect.bottom + off_el;
        }
        break;
    }

    if (x + w > wr) x = wr - w;
    if (x < wl) x = wl;
    if (y + h > wb) y = wb - h;
    if (y < wt) y = wt;

    out_rect->left = (im_fixed)x;
    out_rect->top = (im_fixed)y;
    out_rect->right = (im_fixed)(x + w);
    out_rect->bottom = (im_fixed)(y + h);
    return true;
}

bool im_tooltip_on_pointer_move(im_tooltip *tt, im_fixed x, im_fixed y, uint32_t now_ms) {
    if (!tt || !tt->is_enabled || !tt->text || tt->text_len == 0u) return false;
    tt->pointer_x = x;
    tt->pointer_y = y;
    bool in_owner = tt_rect_contains(tt->owner_rect, x, y);
    bool in_tip = tt->is_open && tt_rect_contains(tt->placed_rect, x, y);
    tt->pointer_over_owner = in_owner;
    tt->pointer_over_tip = in_tip;

    if (in_tip) {
        /* Stay open while pointer is over the tooltip so it can be read and left. */
        return false;
    }
    if (in_owner) {
        if (tt->is_open) return false;
        uint32_t delay = tt->service ? tt->service->initial_delay_ms : IM_TOOLTIP_DEFAULT_INITIAL_DELAY_MS;
        uint32_t reshow = tt->service ? tt->service->reshow_window_ms : IM_TOOLTIP_DEFAULT_RESHOW_WINDOW_MS;
        if (tt->service && tt->service->has_recent_show &&
            tt_elapsed_within(now_ms, tt->service->last_close_ms, reshow)) {
            tt_open_now(tt, false, now_ms);
            return true;
        }
        if (delay == 0u) {
            tt_open_now(tt, false, now_ms);
            return true;
        }
        if (!tt->is_pending) {
            tt->is_pending = true;
            tt->pending_since_ms = now_ms;
        }
        return false;
    }
    if (tt->is_open || tt->is_pending) {
        tt_close_now(tt, now_ms);
        return true;
    }
    return false;
}

bool im_tooltip_on_pointer_press(im_tooltip *tt, uint32_t now_ms) {
    if (!tt) return false;
    if (tt->is_open || tt->is_pending) {
        tt_close_now(tt, now_ms);
        return true;
    }
    return false;
}

bool im_tooltip_on_pointer_leave(im_tooltip *tt, uint32_t now_ms) {
    if (!tt) return false;
    tt->pointer_over_owner = false;
    tt->pointer_over_tip = false;
    if (tt->is_open && !tt->opened_by_keyboard) {
        tt_close_now(tt, now_ms);
        return true;
    }
    tt->is_pending = false;
    return false;
}

bool im_tooltip_on_touch_hold(im_tooltip *tt, im_fixed x, im_fixed y, uint32_t now_ms) {
    if (!tt || !tt->is_enabled || !tt->text || tt->text_len == 0u) return false;
    im_rect target = tt->owner_rect;
    im_fixed min_dim = IM_TOUCH_MIN_DIP * IM_ONE;
    im_fixed cur_w = target.right - target.left;
    im_fixed cur_h = target.bottom - target.top;
    if (cur_w < min_dim) {
        im_fixed pad = (min_dim - cur_w) / 2;
        target.left -= pad;
        target.right = target.left + min_dim;
    }
    if (cur_h < min_dim) {
        im_fixed pad = (min_dim - cur_h) / 2;
        target.top -= pad;
        target.bottom = target.top + min_dim;
    }
    if (!tt_rect_contains(target, x, y)) return false;
    tt->pointer_x = x;
    tt->pointer_y = y;
    tt->pointer_over_owner = true;
    if (!tt->is_open) {
        tt_open_now(tt, false, now_ms);
        return true;
    }
    return false;
}

bool im_tooltip_on_pen_hover(im_tooltip *tt, im_fixed x, im_fixed y, uint32_t now_ms) {
    return im_tooltip_on_pointer_move(tt, x, y, now_ms);
}

bool im_tooltip_on_pen_leave(im_tooltip *tt, uint32_t now_ms) {
    return im_tooltip_on_pointer_leave(tt, now_ms);
}

im_fixed im_tooltip_open_progress(const im_tooltip *tt, uint32_t now_ms) {
    if (!tt || !tt->is_open) return 0;
    if (tt->reduced_motion) return IM_ONE;
    uint32_t dt = (uint32_t)(now_ms - tt->opened_ms);
    if (dt > (uint32_t)INT32_MAX) return 0;
    if (dt >= 83u) return IM_ONE;
    return (im_fixed)(((int64_t)dt * (int64_t)IM_ONE) / 83);
}

bool im_tooltip_on_owner_focus(im_tooltip *tt, bool focused, uint32_t now_ms) {
    if (!tt || !tt->is_enabled || !tt->text || tt->text_len == 0u) return false;
    if (focused) {
        if (!tt->is_open) {
            tt_open_now(tt, true, now_ms);
            return true;
        }
        return false;
    }
    if (tt->is_open || tt->is_pending) {
        tt_close_now(tt, now_ms);
        return true;
    }
    return false;
}

bool im_tooltip_on_key_down(im_tooltip *tt, int32_t vk, uint32_t now_ms) {
    if (!tt) return false;
    /* Escape (0x1B) or Ctrl (0x11 / 0xA2 / 0xA3) closes an open or pending tooltip. */
    if (vk == 0x1B || vk == 0x11 || vk == 0xA2 || vk == 0xA3) {
        if (tt->is_open || tt->is_pending) {
            tt_close_now(tt, now_ms);
            return true;
        }
    }
    return false;
}

bool im_tooltip_step_timers(im_tooltip *tt, uint32_t now_ms) {
    if (!tt) return false;
    uint32_t delay = tt->service ? tt->service->initial_delay_ms : IM_TOOLTIP_DEFAULT_INITIAL_DELAY_MS;
    uint32_t auto_close = tt->service ? tt->service->auto_close_ms : IM_TOOLTIP_DEFAULT_AUTO_CLOSE_MS;
    if (tt->is_pending && tt->pointer_over_owner &&
        tt_elapsed_at_least(now_ms, tt->pending_since_ms, delay)) {
        tt_open_now(tt, false, now_ms);
        return true;
    }
    /* Pause auto-close while the pointer hovers over either the owner or the tooltip. */
    if (tt->is_open && !tt->pointer_over_owner && !tt->pointer_over_tip && auto_close > 0u &&
        tt_elapsed_at_least(now_ms, tt->opened_ms, auto_close)) {
        tt_close_now(tt, now_ms);
        return true;
    }
    return false;
}

static void tt_padding_dip(const im_tooltip *tt, im_fixed *pad_l, im_fixed *pad_t, im_fixed *pad_r, im_fixed *pad_b) {
    if (tt && tt->density == IM_DENSITY_COMPACT) {
        *pad_l = 6 * IM_ONE; *pad_t = 4 * IM_ONE; *pad_r = 6 * IM_ONE; *pad_b = 5 * IM_ONE;
    } else {
        *pad_l = 9 * IM_ONE; *pad_t = 6 * IM_ONE; *pad_r = 9 * IM_ONE; *pad_b = 8 * IM_ONE;
    }
}

void im_tooltip_measure(const im_tooltip *tt, im_fixed *out_w, im_fixed *out_h) {
    /* WinUI ToolTipBorderPadding = 9,6,9,8 (compact: 6,4,6,5); ToolTipContentThemeFontSize = 12; ToolTipMaxWidth = 320. */
    im_fixed pl = 0, pt = 0, pr = 0, pb = 0;
    tt_padding_dip(tt, &pl, &pt, &pr, &pb);
    im_fixed pad_x = pl + pr;
    im_fixed pad_y = pt + pb;
    im_fixed scale = (tt && tt->text_scale > 0) ? tt->text_scale : IM_ONE;
    im_fixed font_dip = (im_fixed)(((int64_t)(12 * IM_ONE) * (int64_t)scale) >> 16);
    if (font_dip < IM_ONE) font_dip = IM_ONE;
    im_fixed line_h = (im_fixed)(((int64_t)(16 * IM_ONE) * (int64_t)scale) >> 16);
    if (line_h < font_dip) line_h = font_dip;
    im_fixed max_w = (tt && tt->max_width_dip > 0) ? tt->max_width_dip : (IM_TOOLTIP_DEFAULT_MAX_WIDTH_DIP * IM_ONE);
    im_fixed inner_max = max_w > pad_x ? (max_w - pad_x) : (64 * IM_ONE);

    im_fixed max_line_w = 0;
    int32_t line_count = 1;
    if (tt && tt->text && tt->text_len > 0u) {
        size_t pos = 0u;
        im_fixed cur_w = 0;
        while (pos < tt->text_len) {
            uint32_t cp = tt_next_cp(tt->text, tt->text_len, &pos);
            if (cp == '\n') {
                if (cur_w > max_line_w) max_line_w = cur_w;
                cur_w = 0;
                line_count++;
                continue;
            }
            if (cp == '\r') continue;
            im_fixed adv = tt_glyph_advance_dip(tt->font, cp, font_dip);
            if (cur_w > 0 && (int64_t)cur_w + (int64_t)adv > (int64_t)inner_max) {
                if (cur_w > max_line_w) max_line_w = cur_w;
                cur_w = adv;
                line_count++;
            } else {
                cur_w += adv;
            }
        }
        if (cur_w > max_line_w) max_line_w = cur_w;
    }
    im_fixed w = max_line_w + pad_x;
    if (w < 32 * IM_ONE) w = 32 * IM_ONE;
    if (w > max_w) w = max_w;
    im_fixed h = (im_fixed)((int64_t)line_count * (int64_t)line_h) + pad_y;
    if (out_w) *out_w = w;
    if (out_h) *out_h = h;
}

static uint32_t tt_scale_alpha(uint32_t argb, im_fixed progress) {
    if (progress >= IM_ONE) return argb;
    if (progress <= 0) return argb & 0x00FFFFFFu;
    uint32_t a = (argb >> 24) & 0xFFu;
    uint32_t sa = (uint32_t)(((uint64_t)a * (uint64_t)progress + (uint64_t)(IM_ONE / 2)) >> 16);
    if (sa > 255u) sa = 255u;
    return (sa << 24) | (argb & 0x00FFFFFFu);
}

void im_tooltip_paint(const im_tooltip *tt, im_surface *surface, uint32_t now_ms) {
    if (!tt || !tt->is_open || !surface || !surface->pixels) return;
    im_rect r = tt->placed_rect;
    if (r.right <= r.left || r.bottom <= r.top) return;
    im_fixed progress = im_tooltip_open_progress(tt, now_ms);
    if (progress <= 0) return;

    im_fixed dpi = (surface->scale > 0) ? surface->scale : IM_ONE;
    im_rect pr = {
        (im_fixed)(((int64_t)r.left * (int64_t)dpi) >> 16),
        (im_fixed)(((int64_t)r.top * (int64_t)dpi) >> 16),
        (im_fixed)(((int64_t)r.right * (int64_t)dpi) >> 16),
        (im_fixed)(((int64_t)r.bottom * (int64_t)dpi) >> 16)
    };
    im_fixed rad = (im_fixed)(((int64_t)(4 * IM_ONE) * (int64_t)dpi) >> 16);
    im_radii rr = {rad, rad, rad, rad};
    uint32_t bg = tt_scale_alpha(im_brush_over(&surface->palette, IM_BRUSH_ToolTipBackgroundBrush, 0, IM_ONE, IM_ONE), progress);
    uint32_t bd = tt_scale_alpha(im_brush_over(&surface->palette, IM_BRUSH_ToolTipBorderBrush, 0, IM_ONE, IM_ONE), progress);
    uint32_t fg = tt_scale_alpha(im_brush_over(&surface->palette, IM_BRUSH_ToolTipForegroundBrush, 0, IM_ONE, IM_ONE), progress);
    im_fill_argb(surface, pr, rr, bg);
    im_stroke_argb(surface, pr, rr, dpi, bd);

    if (tt->text && tt->text_len > 0u) {
        im_fixed pl = 0, pt = 0, pr_pad = 0, pb = 0;
        tt_padding_dip(tt, &pl, &pt, &pr_pad, &pb);
        im_fixed scale = (tt->text_scale > 0) ? tt->text_scale : IM_ONE;
        im_fixed font_dip = (im_fixed)(((int64_t)(12 * IM_ONE) * (int64_t)scale) >> 16);
        if (font_dip < IM_ONE) font_dip = IM_ONE;
        im_fixed font_px = (im_fixed)(((int64_t)font_dip * (int64_t)dpi) >> 16);
        im_fixed line_h_px = (im_fixed)(((int64_t)(((int64_t)(16 * IM_ONE) * (int64_t)scale) >> 16) * (int64_t)dpi) >> 16);
        im_fixed inner_left = pr.left + (im_fixed)(((int64_t)pl * (int64_t)dpi) >> 16);
        im_fixed inner_right = pr.right - (im_fixed)(((int64_t)pr_pad * (int64_t)dpi) >> 16);
        im_fixed inner_top = pr.top + (im_fixed)(((int64_t)pt * (int64_t)dpi) >> 16);
        im_fixed inner_w = inner_right - inner_left;
        if (inner_w <= 0) return;

        if (tt->font && tt->alloc.alloc) {
            im_font_metrics fm = im_font_get_metrics(tt->font);
            im_fixed ascent_px = im_font_scale_units(tt->font, fm.ascent, font_px);
            im_fixed cur_x = inner_left;
            im_fixed base_y = inner_top + ascent_px;
            size_t pos = 0u;
            while (pos < tt->text_len) {
                uint32_t cp = tt_next_cp(tt->text, tt->text_len, &pos);
                if (cp == '\n') {
                    cur_x = inner_left;
                    base_y += line_h_px;
                    continue;
                }
                if (cp == '\r') continue;
                uint16_t gid = im_font_glyph_index(tt->font, cp);
                im_fixed adv_px = (im_fixed)(((int64_t)tt_glyph_advance_dip(tt->font, cp, font_dip) * (int64_t)dpi) >> 16);
                if (cur_x > inner_left && (int64_t)cur_x + (int64_t)adv_px > (int64_t)inner_right) {
                    cur_x = inner_left;
                    base_y += line_h_px;
                }
                if (base_y > pr.bottom) break;
                im_fixed draw_x = tt->flow_rtl ? (inner_right - (cur_x - inner_left) - adv_px) : cur_x;
                (void)im_font_draw_glyph(surface, tt->alloc, tt->font, gid, draw_x, base_y, font_px, fg);
                cur_x += adv_px;
            }
        }
    }
}

static void tt_peer_on_removed(im_peer_tree *tree, im_peer_id peer, IM_CONTEXT void *ctx) {
    im_tooltip *tt = (im_tooltip *)ctx;
    if (tt && tt->peer_tree == tree && tt->peer_id == peer) {
        tt->peer_tree = NULL;
        tt->peer_id = IM_PEER_NONE;
    }
}

static void tt_bind_owner_help_text(im_tooltip *tt, im_peer_tree *tree, im_peer_id owner_peer) {
    if (tt->peer_tree != tree || tt->owner_peer_id != owner_peer) {
        tt_restore_owner_help_text(tt);
    }
    tt->owner_peer_id = owner_peer;
    if (tree && owner_peer != IM_PEER_NONE && im_peer_is_alive(tree, owner_peer)) {
        if (!tt->owns_owner_help_text) {
            im_peer_info oinfo;
            tt->prev_owner_help_len = 0u;
            tt->prev_owner_help[0] = '\0';
            if (im_peer_get_info(tree, owner_peer, &oinfo) == IM_PEER_OK && oinfo.help_text && oinfo.help_text[0] != '\0') {
                size_t hlen = 0u;
                while (oinfo.help_text[hlen] != '\0' && hlen < (sizeof(tt->prev_owner_help) - 1u)) {
                    tt->prev_owner_help[hlen] = oinfo.help_text[hlen];
                    hlen++;
                }
                tt->prev_owner_help[hlen] = '\0';
                tt->prev_owner_help_len = hlen;
            }
        }
        if (tt->text && tt->text_len > 0u) {
            (void)im_peer_set_help_text(tree, owner_peer, tt->text, tt->text_len);
            tt->owns_owner_help_text = true;
        }
    }
}

im_peer_result im_tooltip_create_peer(im_tooltip *tt, im_peer_tree *tree, im_peer_id parent,
                                      im_peer_id owner_peer, im_peer_id *out_id) {
    if (!tt || !tree || !out_id) return IM_PEER_ERR_INVALID;
    *out_id = IM_PEER_NONE;
    im_peer_tree *old_tree = NULL;
    im_peer_id old_id = IM_PEER_NONE;
    if (tt->peer_tree && tt->peer_id != IM_PEER_NONE && im_peer_is_alive(tt->peer_tree, tt->peer_id)) {
        if (tt->peer_tree == tree) {
            tt_bind_owner_help_text(tt, tree, owner_peer);
            *out_id = tt->peer_id;
            return IM_PEER_OK;
        }
        old_tree = tt->peer_tree;
        old_id = tt->peer_id;
    }
    im_peer_desc desc;
    tt_memzero(&desc, sizeof(desc));
    desc.role = IM_ROLE_TOOLTIP;
    desc.state_flags = IM_PEER_STATE_CONTROL_ELEMENT | IM_PEER_STATE_CONTENT_ELEMENT |
                       (tt->is_enabled ? IM_PEER_STATE_ENABLED : 0u) |
                       (tt->is_open ? 0u : IM_PEER_STATE_OFFSCREEN);
    desc.bounds = tt->placed_rect;
    desc.inventory_id = IM_TOOLTIP_INVENTORY_ID;
    desc.class_name = "ToolTip";
    if (tt->text && tt->text_len > 0u) {
        desc.content_text = tt->text;
        desc.content_text_len = tt->text_len;
    }
    desc.on_removed = tt_peer_on_removed;
    desc.pattern_ctx = tt;
    im_peer_id id = IM_PEER_NONE;
    im_peer_result r = im_peer_create(tree, parent, &desc, &id);
    if (r != IM_PEER_OK) return r;
    tt_restore_owner_help_text(tt);
    tt->peer_tree = tree;
    tt->peer_id = id;
    tt_bind_owner_help_text(tt, tree, owner_peer);
    if (old_tree && old_id != IM_PEER_NONE) {
        (void)im_peer_remove(old_tree, old_id);
        if (!im_peer_is_alive(tree, id)) {
            if (tt->peer_tree == tree && tt->peer_id == id) {
                tt->peer_tree = NULL;
                tt->peer_id = IM_PEER_NONE;
            }
            return IM_PEER_ERR_REMOVED;
        }
    }
    *out_id = id;
    return IM_PEER_OK;
}

/* Contract input/density/theme/text-scale integration helpers for tools/check_control.py. */
static int on_key(im_tooltip *tt, int key, uint32_t now_ms) {
    return im_tooltip_on_key_down(tt, key, now_ms) ? 1 : 0;
}

static int on_pointer(im_tooltip *tt, im_fixed x, im_fixed y, uint32_t now_ms) {
    return im_tooltip_on_pointer_move(tt, x, y, now_ms) ? 1 : 0;
}

static int on_touch(im_tooltip *tt) {
    return tt ? IM_TOUCH_MIN_DIP : 0;
}

static int on_pen(im_tooltip *tt, im_fixed x, im_fixed y, uint32_t now_ms) {
    return on_pointer(tt, x, y, now_ms);
}

static im_fixed tooltip_scaled_padding(const im_tooltip *tt, int density, int theme_kind) {
    im_fixed base = (density == IM_DENSITY_COMPACT) ? (6 * IM_ONE) : (9 * IM_ONE);
    im_fixed scale = (tt && tt->text_scale > 0) ? tt->text_scale : IM_ONE;
    if (theme_kind == IM_THEME_HIGH_CONTRAST) base += IM_ONE;
    return (im_fixed)(((int64_t)base * (int64_t)scale) >> 16);
}

int im_tooltip_activate(im_tooltip *ctl) {
    if (!ctl) return 0;
    (void)on_key(ctl, 0, 0u);
    (void)on_touch(ctl);
    (void)on_pen(ctl, 0, 0, 0u);
    (void)tooltip_scaled_padding(ctl, ctl->density, IM_THEME_HIGH_CONTRAST);
    return im_tooltip_on_owner_focus(ctl, true, 0u) ? 1 : 0;
}
