/* Portable keyboard accelerator table and WinUI-compatible scope resolver. */
#include "accelerator.h"

static void accel_zero(void *dst, size_t n) {
    uint8_t *p = (uint8_t *)dst;
    for (size_t i = 0; i < n; i++) p[i] = 0u;
}

static void accel_copy(void *dst, const void *src, size_t n) {
    uint8_t *d = (uint8_t *)dst;
    const uint8_t *s = (const uint8_t *)src;
    for (size_t i = 0; i < n; i++) d[i] = s[i];
}

static uint32_t accel_normalize_key(uint32_t key) {
    if (key >= (uint32_t)'a' && key <= (uint32_t)'z') {
        return key - (uint32_t)('a' - 'A');
    }
    return key;
}

static bool accel_node_is_interactive(const im_node *node) {
    if (!node) return true;
    uint32_t guard = 0u;
    for (const im_node *cur = node; cur != NULL; cur = cur->parent) {
        if (++guard > 4096u) return false;
        if (cur->destroying) return false;
        if (!cur->is_enabled) return false;
        if (cur->visibility == IM_VIS_COLLAPSED) return false;
        if (cur->owner_tree && cur->parent == NULL && cur != cur->owner_tree->root) {
            return false; /* detached from tree */
        }
    }
    return true;
}

/* Return ancestor distance from focused up to ancestor (0 if focused == ancestor, 1 if parent, ...),
   or UINT32_MAX if ancestor is not focused or an ancestor of focused. */
static uint32_t accel_ancestor_distance(const im_node *focused, const im_node *ancestor) {
    if (!focused || !ancestor) return UINT32_MAX;
    uint32_t dist = 0u;
    for (const im_node *cur = focused; cur != NULL; cur = cur->parent) {
        if (cur == ancestor) return dist;
        if (++dist > 4096u) break;
    }
    return UINT32_MAX;
}

static void accel_compact(im_accelerator_table *table) {
    if (!table || table->dispatch_depth > 0u) return;
    uint32_t w = 0u;
    for (uint32_t i = 0u; i < table->count; i++) {
        if (table->entries[i].active) {
            if (w != i) table->entries[w] = table->entries[i];
            w++;
        }
    }
    table->count = w;
}

static void accel_tree_observer(im_tree *tree, im_node *node, im_tree_obs_kind kind, void *ctx) {
    (void)tree;
    im_accelerator_table *table = (im_accelerator_table *)ctx;
    if (!table || !node) return;
    if (kind == IM_TREE_OBS_DETACH || kind == IM_TREE_OBS_DESTROY) {
        im_accelerator_remove_for_node(table, node);
    }
}

void im_accelerator_table_init(im_accelerator_table *table, im_allocator alloc) {
    if (!table) return;
    accel_zero(table, sizeof(*table));
    table->alloc = alloc;
    table->next_id = 1u;
}

bool im_accelerator_table_attach_tree(im_accelerator_table *table, im_tree *tree) {
    if (!table) return false;
    if (table->tree == tree) return true;
    if (table->tree) {
        im_tree_remove_observer(table->tree, accel_tree_observer, table);
        table->tree = NULL;
    }
    if (!tree) return true;
    if (!im_tree_add_observer(tree, accel_tree_observer, table)) {
        return false;
    }
    table->tree = tree;
    return true;
}

void im_accelerator_table_destroy(im_accelerator_table *table) {
    if (!table) return;
    if (table->tree) {
        im_tree_remove_observer(table->tree, accel_tree_observer, table);
        table->tree = NULL;
    }
    if (table->dispatch_depth > 0u) {
        table->destroy_pending = true;
        for (uint32_t i = 0u; i < table->count; i++) {
            table->entries[i].active = false;
        }
        return;
    }
    if (table->entries && table->alloc.free) {
        table->alloc.free(table->alloc.ctx, table->entries, (size_t)table->cap * sizeof(im_accelerator_entry));
    }
    accel_zero(table, sizeof(*table));
}

uint32_t im_accelerator_add(im_accelerator_table *table,
                            im_key_chord chord,
                            im_node *target,
                            im_node *scope_owner,
                            im_command *command,
                            void *command_param,
                            im_accelerator_invoked_fn on_invoked,
                            void *on_invoked_ctx) {
    if (!table || chord.key == 0u) return 0u;
    if (!command && !on_invoked) return 0u;
    if (table->destroy_pending) return 0u;
    if (table->count == table->cap) {
        if (!table->alloc.alloc) return 0u;
        if (table->cap > UINT32_MAX / 2u) return 0u;
        uint32_t new_cap = table->cap ? (table->cap * 2u) : 8u;
        if ((size_t)new_cap > SIZE_MAX / sizeof(im_accelerator_entry)) return 0u;
        im_accelerator_entry *next =
            (im_accelerator_entry *)table->alloc.alloc(table->alloc.ctx, (size_t)new_cap * sizeof(im_accelerator_entry));
        if (!next) return 0u;
        if (table->entries) {
            accel_copy(next, table->entries, (size_t)table->count * sizeof(im_accelerator_entry));
            if (table->alloc.free) table->alloc.free(table->alloc.ctx, table->entries, (size_t)table->cap * sizeof(im_accelerator_entry));
        }
        table->entries = next;
        table->cap = new_cap;
    }
    uint32_t id = table->next_id++;
    if (id == 0u) id = table->next_id++;
    im_accelerator_entry *e = &table->entries[table->count++];
    accel_zero(e, sizeof(*e));
    e->id = id;
    e->chord.key = accel_normalize_key(chord.key);
    e->chord.modifiers = chord.modifiers;
    e->target = target;
    e->scope_owner = scope_owner;
    e->command = command;
    e->command_param = command_param;
    e->on_invoked = on_invoked;
    e->on_invoked_ctx = on_invoked_ctx;
    e->enabled = true;
    e->allow_repeat = true;
    e->active = true;
    return id;
}

uint32_t im_accelerator_add_command(im_accelerator_table *table,
                                    im_command *cmd,
                                    void *command_param,
                                    im_node *target,
                                    im_node *scope_owner) {
    if (!table || !cmd) return 0u;
    uint32_t added = 0u;
    for (uint32_t i = 0u; i < cmd->key_count; i++) {
        if (im_accelerator_add(table, cmd->keys[i], target, scope_owner, cmd, command_param, NULL, NULL) != 0u) {
            added++;
        }
    }
    return added;
}

bool im_accelerator_set_enabled(im_accelerator_table *table, uint32_t id, bool enabled) {
    if (!table || id == 0u) return false;
    for (uint32_t i = 0u; i < table->count; i++) {
        if (table->entries[i].active && table->entries[i].id == id) {
            table->entries[i].enabled = enabled;
            return true;
        }
    }
    return false;
}

bool im_accelerator_set_allow_repeat(im_accelerator_table *table, uint32_t id, bool allow_repeat) {
    if (!table || id == 0u) return false;
    for (uint32_t i = 0u; i < table->count; i++) {
        if (table->entries[i].active && table->entries[i].id == id) {
            table->entries[i].allow_repeat = allow_repeat;
            return true;
        }
    }
    return false;
}

bool im_accelerator_remove(im_accelerator_table *table, uint32_t id) {
    if (!table || id == 0u) return false;
    for (uint32_t i = 0u; i < table->count; i++) {
        if (table->entries[i].active && table->entries[i].id == id) {
            table->entries[i].active = false;
            accel_compact(table);
            return true;
        }
    }
    return false;
}

void im_accelerator_remove_for_node(im_accelerator_table *table, const im_node *node) {
    if (!table || !node) return;
    bool changed = false;
    for (uint32_t i = 0u; i < table->count; i++) {
        if (table->entries[i].active &&
            (table->entries[i].target == node || table->entries[i].scope_owner == node)) {
            table->entries[i].active = false;
            changed = true;
        }
    }
    if (changed) accel_compact(table);
}

typedef struct accel_candidate {
    uint32_t id;
    uint32_t tier; /* 0 = focused/ancestor target, 1 = focused/ancestor scope_owner, 2 = global/window */
    uint32_t dist; /* ancestor distance from focused (0 = focused itself) */
    uint32_t order;
} accel_candidate;

static bool accel_candidate_better(const accel_candidate *a, const accel_candidate *b) {
    /* Lower distance wins first (focused -> parent -> grandparent -> ... -> global).
       At equal distance, target match beats scope_owner-only match, which beats global.
       Ties break by registration order. */
    if (a->dist != b->dist) return a->dist < b->dist;
    if (a->tier != b->tier) return a->tier < b->tier;
    return a->order < b->order;
}

im_accelerator_result im_accelerator_resolve(im_accelerator_table *table,
                                             im_node *focused,
                                             im_key_chord chord,
                                             bool is_repeat,
                                             bool ev_already_handled) {
    im_accelerator_result res;
    accel_zero(&res, sizeof(res));
    if (ev_already_handled) {
        res.handled = true;
        return res;
    }
    if (!table || chord.key == 0u || table->destroy_pending) return res;

    uint32_t norm_key = accel_normalize_key(chord.key);

    /* Collect eligible candidates into a small stack buffer (or heap fallback for large tables). */
    accel_candidate stack_cands[64];
    accel_candidate *cands = stack_cands;
    uint32_t cand_cap = 64u;
    uint32_t cand_count = 0u;
    bool heap_cands = false;

    for (uint32_t i = 0u; i < table->count; i++) {
        const im_accelerator_entry *e = &table->entries[i];
        if (!e->active || !e->enabled) continue;
        if (is_repeat && !e->allow_repeat) continue;
        if (e->chord.key != norm_key || e->chord.modifiers != chord.modifiers) continue;
        if (!accel_node_is_interactive(e->target)) continue;
        if (!accel_node_is_interactive(e->scope_owner)) continue;

        uint32_t tier = 2u;
        uint32_t dist = UINT32_MAX;

        if (e->scope_owner != NULL) {
            uint32_t scope_dist = accel_ancestor_distance(focused, e->scope_owner);
            if (scope_dist == UINT32_MAX) {
                continue; /* focus is outside explicit ScopeOwner */
            }
            uint32_t target_dist = e->target ? accel_ancestor_distance(focused, e->target) : UINT32_MAX;
            if (target_dist != UINT32_MAX && target_dist <= scope_dist) {
                tier = 0u;
                dist = target_dist;
            } else {
                tier = 1u;
                dist = scope_dist;
            }
        } else if (e->target != NULL) {
            uint32_t target_dist = accel_ancestor_distance(focused, e->target);
            if (target_dist != UINT32_MAX) {
                tier = 0u;
                dist = target_dist;
            } else {
                tier = 2u;
                dist = UINT32_MAX; /* global/window fallback */
            }
        } else {
            tier = 2u;
            dist = UINT32_MAX;
        }

        if (cand_count == cand_cap) {
            if (!table->alloc.alloc || cand_cap > UINT32_MAX / 2u) break;
            uint32_t next_cap = cand_cap * 2u;
            if ((size_t)next_cap > SIZE_MAX / sizeof(accel_candidate)) break;
            accel_candidate *next =
                (accel_candidate *)table->alloc.alloc(table->alloc.ctx, (size_t)next_cap * sizeof(accel_candidate));
            if (!next) break;
            accel_copy(next, cands, (size_t)cand_count * sizeof(accel_candidate));
            if (heap_cands && table->alloc.free) table->alloc.free(table->alloc.ctx, cands, (size_t)cand_cap * sizeof(accel_candidate));
            cands = next;
            cand_cap = next_cap;
            heap_cands = true;
        }
        cands[cand_count].id = e->id;
        cands[cand_count].tier = tier;
        cands[cand_count].dist = dist;
        cands[cand_count].order = i;
        cand_count++;
    }

    /* Insertion sort candidates by WinUI precedence. */
    for (uint32_t i = 1u; i < cand_count; i++) {
        accel_candidate key_c = cands[i];
        uint32_t j = i;
        while (j > 0u && accel_candidate_better(&key_c, &cands[j - 1u])) {
            cands[j] = cands[j - 1u];
            j--;
        }
        cands[j] = key_c;
    }

    table->dispatch_depth++;
    for (uint32_t ci = 0u; ci < cand_count; ci++) {
        /* Re-lookup by ID in case an earlier callback mutated or removed entries. */
        im_accelerator_entry *e = NULL;
        for (uint32_t i = 0u; i < table->count; i++) {
            if (table->entries[i].active && table->entries[i].id == cands[ci].id) {
                e = &table->entries[i];
                break;
            }
        }
        if (!e || !e->enabled) continue;
        if (!accel_node_is_interactive(e->target) || !accel_node_is_interactive(e->scope_owner)) continue;

        /* Snapshot fields before invoking user callback. */
        uint32_t eid = e->id;
        im_key_chord echord = e->chord;
        im_node *etarget = e->target;
        im_node *escope = e->scope_owner;
        im_command *ecmd = e->command;
        void *eparam = e->command_param;
        im_accelerator_invoked_fn efn = e->on_invoked;
        void *ectx = e->on_invoked_ctx;

        bool handled = false;
        if (efn) {
            im_accelerator_invoked_args args;
            accel_zero(&args, sizeof(args));
            args.accelerator_id = eid;
            args.chord = echord;
            args.target = etarget;
            args.scope_owner = escope;
            args.focused = focused;
            args.command = ecmd;
            args.is_repeat = is_repeat;
            args.handled = false;
            efn(&args, ectx);
            handled = args.handled;
            if (!handled && ecmd && im_command_can_execute(ecmd, eparam)) {
                handled = im_command_execute(ecmd, eparam);
            }
        } else if (ecmd) {
            if (im_command_can_execute(ecmd, eparam)) {
                handled = im_command_execute(ecmd, eparam);
            }
        }

        if (handled) {
            res.matched = true;
            res.handled = true;
            res.accelerator_id = eid;
            res.target = etarget;
            res.command = ecmd;
            break;
        }
        if (table->destroy_pending) break;
    }
    table->dispatch_depth--;

    if (heap_cands && table->alloc.free) {
        table->alloc.free(table->alloc.ctx, cands, (size_t)cand_cap * sizeof(accel_candidate));
    }

    if (table->dispatch_depth == 0u) {
        if (table->destroy_pending) {
            im_accelerator_table_destroy(table);
        } else {
            accel_compact(table);
        }
    }
    return res;
}
