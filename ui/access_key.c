/* Portable WinUI-compatible Alt access-key manager and key-tip state machine. */
#include "access_key.h"

static void ak_zero(void *dst, size_t n) {
    uint8_t *p = (uint8_t *)dst;
    for (size_t i = 0; i < n; i++) p[i] = 0u;
}

static void ak_copy(void *dst, const void *src, size_t n) {
    uint8_t *d = (uint8_t *)dst;
    const uint8_t *s = (const uint8_t *)src;
    for (size_t i = 0; i < n; i++) d[i] = s[i];
}

static uint32_t ak_fold_cp(uint32_t cp) {
    if (cp >= (uint32_t)'a' && cp <= (uint32_t)'z') return cp - 32u;
    if ((cp >= 0x00E0u && cp <= 0x00F6u) || (cp >= 0x00F8u && cp <= 0x00FEu)) return cp - 32u;
    if (cp >= 0x03B1u && cp <= 0x03C9u) return cp - 32u; /* Greek lowercase */
    if (cp >= 0x0430u && cp <= 0x044Fu) return cp - 32u; /* Cyrillic lowercase */
    return cp;
}

/* Decode one UTF-8 code point from s; returns bytes consumed (0 at NUL). */
static uint32_t ak_utf8_next(const char *s, uint32_t *out_cp) {
    uint8_t b0 = (uint8_t)s[0];
    if (b0 == 0u) {
        *out_cp = 0u;
        return 0u;
    }
    if (b0 < 0x80u) {
        *out_cp = (uint32_t)b0;
        return 1u;
    }
    if ((b0 & 0xE0u) == 0xC0u && s[1] != '\0') {
        *out_cp = (((uint32_t)(b0 & 0x1Fu)) << 6) | ((uint32_t)((uint8_t)s[1] & 0x3Fu));
        return 2u;
    }
    if ((b0 & 0xF0u) == 0xE0u && s[1] != '\0' && s[2] != '\0') {
        *out_cp = (((uint32_t)(b0 & 0x0Fu)) << 12) |
                  (((uint32_t)((uint8_t)s[1] & 0x3Fu)) << 6) |
                  ((uint32_t)((uint8_t)s[2] & 0x3Fu));
        return 3u;
    }
    if ((b0 & 0xF8u) == 0xF0u && s[1] != '\0' && s[2] != '\0' && s[3] != '\0') {
        *out_cp = (((uint32_t)(b0 & 0x07u)) << 18) |
                  (((uint32_t)((uint8_t)s[1] & 0x3Fu)) << 12) |
                  (((uint32_t)((uint8_t)s[2] & 0x3Fu)) << 6) |
                  ((uint32_t)((uint8_t)s[3] & 0x3Fu));
        return 4u;
    }
    *out_cp = (uint32_t)b0;
    return 1u;
}

static uint32_t ak_utf8_encode(uint32_t cp, char out[4]) {
    if (cp == 0u || cp > 0x10FFFFu) return 0u;
    if (cp < 0x80u) {
        out[0] = (char)cp;
        return 1u;
    }
    if (cp < 0x800u) {
        out[0] = (char)(0xC0u | (cp >> 6));
        out[1] = (char)(0x80u | (cp & 0x3Fu));
        return 2u;
    }
    if (cp < 0x10000u) {
        out[0] = (char)(0xE0u | (cp >> 12));
        out[1] = (char)(0x80u | ((cp >> 6) & 0x3Fu));
        out[2] = (char)(0x80u | (cp & 0x3Fu));
        return 3u;
    }
    out[0] = (char)(0xF0u | (cp >> 18));
    out[1] = (char)(0x80u | ((cp >> 12) & 0x3Fu));
    out[2] = (char)(0x80u | ((cp >> 6) & 0x3Fu));
    out[3] = (char)(0x80u | (cp & 0x3Fu));
    return 4u;
}

/* Compare case-folded key against prefix:
   returns 0 if no match, 1 if prefix match (key longer than prefix), 2 if exact match. */
static int ak_match_folded(const char *key, const char *prefix) {
    const char *kp = key;
    const char *pp = prefix;
    for (;;) {
        uint32_t kcp = 0u, pcp = 0u;
        uint32_t kn = ak_utf8_next(kp, &kcp);
        uint32_t pn = ak_utf8_next(pp, &pcp);
        if (pn == 0u) {
            return (kn == 0u) ? 2 : 1;
        }
        if (kn == 0u) return 0;
        if (ak_fold_cp(kcp) != ak_fold_cp(pcp)) return 0;
        kp += kn;
        pp += pn;
    }
}

static bool ak_node_is_interactive(const im_node *node) {
    if (!node) return true;
    uint32_t guard = 0u;
    for (const im_node *cur = node; cur != NULL; cur = cur->parent) {
        if (++guard > 4096u) return false;
        if (cur->destroying) return false;
        if (!cur->is_enabled) return false;
        if (cur->visibility == IM_VIS_COLLAPSED) return false;
        if (cur->owner_tree && cur->parent == NULL && cur != cur->owner_tree->root) {
            return false;
        }
    }
    return true;
}

/* Compute deterministic visual-tree pre-order index of target under root (UINT32_MAX if not found). */
static bool ak_preorder_walk(const im_node *cur, const im_node *target, uint32_t *counter, uint32_t *out_idx) {
    if (!cur) return false;
    if (cur == target) {
        *out_idx = *counter;
        return true;
    }
    (*counter)++;
    for (uint32_t i = 0u; i < cur->child_count; i++) {
        if (ak_preorder_walk(cur->children[i], target, counter, out_idx)) {
            return true;
        }
    }
    return false;
}

static uint32_t ak_visual_order(const im_access_key_manager *mgr, const im_node *node) {
    if (!node) return UINT32_MAX;
    const im_node *root = (mgr && mgr->tree && mgr->tree->root) ? mgr->tree->root : node;
    if (!mgr || !mgr->tree || !mgr->tree->root) {
        uint32_t guard = 0u;
        while (root->parent && ++guard < 4096u) root = root->parent;
    }
    uint32_t counter = 0u;
    uint32_t idx = UINT32_MAX;
    if (ak_preorder_walk(root, node, &counter, &idx)) return idx;
    return UINT32_MAX;
}

static void ak_compact(im_access_key_manager *mgr) {
    if (!mgr || mgr->dispatch_depth > 0u) return;
    uint32_t w = 0u;
    for (uint32_t i = 0u; i < mgr->count; i++) {
        if (mgr->entries[i].active) {
            if (w != i) mgr->entries[w] = mgr->entries[i];
            w++;
        }
    }
    mgr->count = w;
}

static im_node *ak_active_scope(const im_access_key_manager *mgr) {
    if (!mgr || mgr->scope_depth == 0u) return NULL;
    return mgr->scope_stack[mgr->scope_depth - 1u];
}

typedef struct ak_candidate {
    uint32_t entry_index;
    uint32_t entry_id;
    uint32_t visual_order;
    int match_kind; /* 1 = prefix, 2 = exact */
} ak_candidate;

static bool ak_cand_better(const ak_candidate *a, const ak_candidate *b) {
    if (a->visual_order != b->visual_order) return a->visual_order < b->visual_order;
    return a->entry_index < b->entry_index;
}

static uint32_t ak_collect_candidates(const im_access_key_manager *mgr,
                                      const char *prefix,
                                      ak_candidate *out,
                                      uint32_t max_out) {
    im_node *scope = ak_active_scope(mgr);
    uint32_t n = 0u;
    for (uint32_t i = 0u; i < mgr->count; i++) {
        const im_access_key_entry *e = &mgr->entries[i];
        if (!e->active || !e->enabled) continue;
        if (e->scope_owner != scope) continue;
        if (!ak_node_is_interactive(e->target)) continue;
        if (!ak_node_is_interactive(e->scope_owner)) continue;
        if (e->command && !e->is_scope_owner && !im_command_can_execute(e->command, e->command_param)) {
            continue;
        }
        int mk = (prefix && prefix[0] != '\0') ? ak_match_folded(e->key, prefix) : 1;
        if (mk == 0) continue;
        if (n < max_out) {
            out[n].entry_index = i;
            out[n].entry_id = e->id;
            out[n].visual_order = ak_visual_order(mgr, e->target);
            out[n].match_kind = mk;
            n++;
        }
    }
    for (uint32_t i = 1u; i < n; i++) {
        ak_candidate k = out[i];
        uint32_t j = i;
        while (j > 0u && ak_cand_better(&k, &out[j - 1u])) {
            out[j] = out[j - 1u];
            j--;
        }
        out[j] = k;
    }
    return n;
}

static uint32_t ak_emit_tips(im_access_key_manager *mgr, im_keytip_event_kind kind) {
    if (kind == IM_KEYTIP_HIDE) {
        if (mgr->tip_fn) {
            mgr->dispatch_depth++;
            mgr->tip_fn(IM_KEYTIP_HIDE, NULL, 0u, "", mgr->tip_ctx);
            mgr->dispatch_depth--;
        }
        return 0u;
    }
    ak_candidate cands[128];
    uint32_t n = ak_collect_candidates(mgr, mgr->typed, cands, 128u);
    im_keytip_item items[128];
    for (uint32_t i = 0u; i < n; i++) {
        const im_access_key_entry *e = &mgr->entries[cands[i].entry_index];
        items[i].entry_id = e->id;
        items[i].target = e->target;
        items[i].access_key = e->key;
        items[i].matched_prefix_len = mgr->typed_len;
    }
    if (mgr->tip_fn) {
        mgr->dispatch_depth++;
        mgr->tip_fn(kind, items, n, mgr->typed, mgr->tip_ctx);
        mgr->dispatch_depth--;
    }
    return n;
}

static void ak_finish_dispatch(im_access_key_manager *mgr) {
    if (!mgr || mgr->dispatch_depth > 0u) return;
    if (mgr->destroy_pending) {
        im_access_key_destroy(mgr);
    } else {
        ak_compact(mgr);
    }
}

static void ak_tree_observer(im_tree *tree, im_node *node, im_tree_obs_kind kind, void *ctx) {
    (void)tree;
    im_access_key_manager *mgr = (im_access_key_manager *)ctx;
    if (!mgr || !node) return;
    if (kind == IM_TREE_OBS_DETACH || kind == IM_TREE_OBS_DESTROY) {
        im_access_key_unregister_node(mgr, node);
    }
}

void im_access_key_init(im_access_key_manager *mgr, im_allocator alloc) {
    if (!mgr) return;
    ak_zero(mgr, sizeof(*mgr));
    mgr->alloc = alloc;
    mgr->next_id = 1u;
}

bool im_access_key_attach_tree(im_access_key_manager *mgr, im_tree *tree) {
    if (!mgr) return false;
    if (mgr->tree == tree) return true;
    if (mgr->tree) {
        im_tree_remove_observer(mgr->tree, ak_tree_observer, mgr);
        mgr->tree = NULL;
    }
    if (!tree) return true;
    if (!im_tree_add_observer(tree, ak_tree_observer, mgr)) return false;
    mgr->tree = tree;
    return true;
}

void im_access_key_set_tip_callback(im_access_key_manager *mgr,
                                    im_access_key_tip_fn fn,
                                    void *ctx) {
    if (!mgr) return;
    mgr->tip_fn = fn;
    mgr->tip_ctx = ctx;
}

void im_access_key_destroy(im_access_key_manager *mgr) {
    if (!mgr) return;
    if (mgr->tree) {
        im_tree_remove_observer(mgr->tree, ak_tree_observer, mgr);
        mgr->tree = NULL;
    }
    if (mgr->dispatch_depth > 0u) {
        mgr->destroy_pending = true;
        mgr->active = false;
        for (uint32_t i = 0u; i < mgr->count; i++) mgr->entries[i].active = false;
        return;
    }
    if (mgr->entries && mgr->alloc.free) {
        mgr->alloc.free(mgr->alloc.ctx, mgr->entries, (size_t)mgr->cap * sizeof(im_access_key_entry));
    }
    ak_zero(mgr, sizeof(*mgr));
}

uint32_t im_access_key_register(im_access_key_manager *mgr,
                                im_node *target,
                                im_node *scope_owner,
                                const char *key,
                                bool is_scope_owner,
                                im_command *command,
                                void *command_param,
                                im_access_key_invoked_fn on_invoked,
                                void *on_invoked_ctx) {
    if (!mgr || mgr->destroy_pending) return 0u;
    const char *src_key = (key && key[0] != '\0') ? key : ((command && command->access_key[0] != '\0') ? command->access_key : NULL);
    if (!src_key || src_key[0] == '\0') return 0u;

    size_t len = 0u;
    while (src_key[len] != '\0') {
        len++;
        if (len >= IM_ACCESS_KEY_MAX_LEN) return 0u;
    }

    if (mgr->count == mgr->cap) {
        if (!mgr->alloc.alloc || mgr->cap > UINT32_MAX / 2u) return 0u;
        uint32_t new_cap = mgr->cap ? (mgr->cap * 2u) : 8u;
        if ((size_t)new_cap > SIZE_MAX / sizeof(im_access_key_entry)) return 0u;
        im_access_key_entry *next =
            (im_access_key_entry *)mgr->alloc.alloc(mgr->alloc.ctx, (size_t)new_cap * sizeof(im_access_key_entry));
        if (!next) return 0u;
        if (mgr->entries) {
            ak_copy(next, mgr->entries, (size_t)mgr->count * sizeof(im_access_key_entry));
            if (mgr->alloc.free) mgr->alloc.free(mgr->alloc.ctx, mgr->entries, (size_t)mgr->cap * sizeof(im_access_key_entry));
        }
        mgr->entries = next;
        mgr->cap = new_cap;
    }

    uint32_t id = mgr->next_id++;
    if (id == 0u) id = mgr->next_id++;
    im_access_key_entry *e = &mgr->entries[mgr->count++];
    ak_zero(e, sizeof(*e));
    e->id = id;
    e->target = target;
    e->scope_owner = scope_owner;
    ak_copy(e->key, src_key, len + 1u);
    e->command = command;
    e->command_param = command_param;
    e->on_invoked = on_invoked;
    e->on_invoked_ctx = on_invoked_ctx;
    e->is_scope_owner = is_scope_owner;
    e->enabled = true;
    e->active = true;
    return id;
}

bool im_access_key_unregister(im_access_key_manager *mgr, uint32_t id) {
    if (!mgr || id == 0u) return false;
    for (uint32_t i = 0u; i < mgr->count; i++) {
        if (mgr->entries[i].active && mgr->entries[i].id == id) {
            mgr->entries[i].active = false;
            ak_compact(mgr);
            return true;
        }
    }
    return false;
}

void im_access_key_unregister_node(im_access_key_manager *mgr, const im_node *node) {
    if (!mgr || !node) return;
    bool changed = false;
    for (uint32_t i = 0u; i < mgr->count; i++) {
        if (mgr->entries[i].active &&
            (mgr->entries[i].target == node || mgr->entries[i].scope_owner == node)) {
            mgr->entries[i].active = false;
            changed = true;
        }
    }
    if (changed) ak_compact(mgr);

    /* If an active scope on scope_stack was detached, unwind above it. */
    if (mgr->active) {
        for (uint32_t s = 0u; s < mgr->scope_depth; s++) {
            if (mgr->scope_stack[s] == node) {
                mgr->scope_depth = s;
                mgr->typed[0] = '\0';
                mgr->typed_len = 0u;
                if (mgr->scope_depth == 0u) {
                    mgr->active = false;
                    ak_emit_tips(mgr, IM_KEYTIP_HIDE);
                    ak_finish_dispatch(mgr);
                } else {
                    ak_emit_tips(mgr, IM_KEYTIP_UPDATE);
                    ak_finish_dispatch(mgr);
                }
                break;
            }
        }
    }
}

bool im_access_key_set_enabled(im_access_key_manager *mgr, uint32_t id, bool enabled) {
    if (!mgr || id == 0u) return false;
    for (uint32_t i = 0u; i < mgr->count; i++) {
        if (mgr->entries[i].active && mgr->entries[i].id == id) {
            mgr->entries[i].enabled = enabled;
            return true;
        }
    }
    return false;
}

im_access_key_result im_access_key_enter(im_access_key_manager *mgr, im_node *initial_scope) {
    im_access_key_result res;
    ak_zero(&res, sizeof(res));
    if (!mgr || mgr->destroy_pending) return res;
    mgr->active = true;
    mgr->typed[0] = '\0';
    mgr->typed_len = 0u;
    mgr->scope_stack[0] = initial_scope;
    mgr->scope_depth = 1u;
    res.visible_tip_count = ak_emit_tips(mgr, IM_KEYTIP_SHOW);
    if (res.visible_tip_count == 0u) {
        mgr->active = false;
        mgr->scope_depth = 0u;
        ak_emit_tips(mgr, IM_KEYTIP_HIDE);
        res.outcome = IM_AK_OUTCOME_NONE;
        res.handled = false;
    } else {
        res.outcome = IM_AK_OUTCOME_ENTERED;
        res.handled = true;
    }
    ak_finish_dispatch(mgr);
    return res;
}

im_access_key_result im_access_key_exit(im_access_key_manager *mgr) {
    im_access_key_result res;
    ak_zero(&res, sizeof(res));
    if (!mgr || !mgr->active) return res;
    mgr->active = false;
    mgr->typed[0] = '\0';
    mgr->typed_len = 0u;
    mgr->scope_depth = 0u;
    ak_emit_tips(mgr, IM_KEYTIP_HIDE);
    res.outcome = IM_AK_OUTCOME_EXITED;
    res.handled = true;
    ak_finish_dispatch(mgr);
    return res;
}

im_access_key_result im_access_key_on_alt(im_access_key_manager *mgr) {
    if (!mgr) {
        im_access_key_result empty;
        ak_zero(&empty, sizeof(empty));
        return empty;
    }
    if (mgr->active) return im_access_key_exit(mgr);
    return im_access_key_enter(mgr, NULL);
}

im_access_key_result im_access_key_on_escape(im_access_key_manager *mgr) {
    im_access_key_result res;
    ak_zero(&res, sizeof(res));
    if (!mgr || !mgr->active) return res;
    if (mgr->typed_len > 0u) {
        mgr->typed[0] = '\0';
        mgr->typed_len = 0u;
        res.visible_tip_count = ak_emit_tips(mgr, IM_KEYTIP_UPDATE);
        res.outcome = IM_AK_OUTCOME_FILTERED;
        res.handled = true;
        ak_finish_dispatch(mgr);
        return res;
    }
    if (mgr->scope_depth > 1u) {
        mgr->scope_depth--;
        res.visible_tip_count = ak_emit_tips(mgr, IM_KEYTIP_UPDATE);
        res.outcome = IM_AK_OUTCOME_SCOPE_EXITED;
        res.handled = true;
        ak_finish_dispatch(mgr);
        return res;
    }
    return im_access_key_exit(mgr);
}

im_access_key_result im_access_key_on_pointer_down(im_access_key_manager *mgr) {
    return im_access_key_exit(mgr);
}

im_access_key_result im_access_key_on_char(im_access_key_manager *mgr, uint32_t codepoint) {
    im_access_key_result res;
    ak_zero(&res, sizeof(res));
    if (!mgr || !mgr->active || mgr->destroy_pending || codepoint == 0u) return res;

    char encoded[4];
    uint32_t enc_len = ak_utf8_encode(codepoint, encoded);
    if (enc_len == 0u || mgr->typed_len + enc_len >= IM_ACCESS_KEY_MAX_LEN) {
        res.outcome = IM_AK_OUTCOME_NO_MATCH;
        res.handled = true;
        return res;
    }

    char next_prefix[IM_ACCESS_KEY_MAX_LEN];
    ak_copy(next_prefix, mgr->typed, mgr->typed_len);
    ak_copy(next_prefix + mgr->typed_len, encoded, enc_len);
    next_prefix[mgr->typed_len + enc_len] = '\0';

    ak_candidate cands[128];
    uint32_t n = ak_collect_candidates(mgr, next_prefix, cands, 128u);
    if (n == 0u) {
        res.outcome = IM_AK_OUTCOME_NO_MATCH;
        res.handled = true;
        return res;
    }

    /* WinUI rule: an exact match takes immediate priority over longer prefix matches,
       and duplicates resolve in visual-tree pre-order (cands is already sorted). */
    const ak_candidate *exact = NULL;
    for (uint32_t i = 0u; i < n; i++) {
        if (cands[i].match_kind == 2) {
            exact = &cands[i];
            break;
        }
    }

    if (exact != NULL) {
        im_access_key_entry snap = mgr->entries[exact->entry_index];
        res.entry_id = snap.id;
        res.target = snap.target;
        res.command = snap.command;
        res.handled = true;

        if (snap.is_scope_owner && snap.target != NULL &&
            mgr->scope_depth < IM_ACCESS_KEY_MAX_SCOPE_DEPTH) {
            mgr->scope_stack[mgr->scope_depth++] = snap.target;
            mgr->typed[0] = '\0';
            mgr->typed_len = 0u;
            res.outcome = IM_AK_OUTCOME_SCOPE_ENTERED;
            mgr->dispatch_depth++;
            if (snap.on_invoked) {
                snap.on_invoked(snap.target, snap.command, true, snap.on_invoked_ctx);
            }
            mgr->dispatch_depth--;
            if (!mgr->destroy_pending && mgr->active) {
                res.visible_tip_count = ak_emit_tips(mgr, IM_KEYTIP_SHOW);
            }
            ak_finish_dispatch(mgr);
            return res;
        }

        /* Leaf invocation exits access-key mode and hides tips before invoking command/callback. */
        mgr->active = false;
        mgr->typed[0] = '\0';
        mgr->typed_len = 0u;
        mgr->scope_depth = 0u;
        ak_emit_tips(mgr, IM_KEYTIP_HIDE);
        res.outcome = IM_AK_OUTCOME_INVOKED;

        mgr->dispatch_depth++;
        if (snap.on_invoked) {
            snap.on_invoked(snap.target, snap.command, false, snap.on_invoked_ctx);
        }
        if (snap.command) {
            (void)im_command_execute(snap.command, snap.command_param);
        }
        mgr->dispatch_depth--;
        ak_finish_dispatch(mgr);
        return res;
    }

    /* Prefix-only match: advance typed prefix and update visible key tips. */
    ak_copy(mgr->typed, next_prefix, mgr->typed_len + enc_len + 1u);
    mgr->typed_len += enc_len;
    res.outcome = IM_AK_OUTCOME_FILTERED;
    res.handled = true;
    res.visible_tip_count = ak_emit_tips(mgr, IM_KEYTIP_UPDATE);
    ak_finish_dispatch(mgr);
    return res;
}

bool im_access_key_is_active(const im_access_key_manager *mgr) {
    return mgr ? mgr->active : false;
}

im_node *im_access_key_current_scope(const im_access_key_manager *mgr) {
    return ak_active_scope(mgr);
}

const char *im_access_key_typed_prefix(const im_access_key_manager *mgr) {
    return mgr ? mgr->typed : "";
}
