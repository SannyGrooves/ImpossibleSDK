/* Impossible SDK: portable worker thread pool, cooperative cancel token, and FIFO result mailbox. Tier 0. */
#include "worker_internal.h"
#include <stddef.h>

#ifdef _WIN32
#include <windows.h>
#else
#include <stdlib.h>
#include <string.h>
#endif

static int64_t g_live_allocs = 0;
static int64_t g_live_tokens = 0;
static int64_t g_live_targets = 0;
static uint64_t g_wake_calls = 0;
static int g_fail_alloc_countdown = 0;

static void *wk_alloc_zero(size_t size) {
    if (size == 0u) return NULL;
    int prev = __atomic_load_n(&g_fail_alloc_countdown, __ATOMIC_ACQUIRE);
    while (prev > 0) {
        if (__atomic_compare_exchange_n(&g_fail_alloc_countdown, &prev, prev - 1, false, __ATOMIC_ACQ_REL, __ATOMIC_ACQUIRE)) {
            if (prev == 1) return NULL;
            break;
        }
    }
#ifdef _WIN32
    void *p = HeapAlloc(GetProcessHeap(), HEAP_ZERO_MEMORY, size);
#else
    void *p = calloc(1u, size);
#endif
    if (p) __atomic_add_fetch(&g_live_allocs, 1, __ATOMIC_RELAXED);
    return p;
}

static void wk_free(void *p) {
    if (!p) return;
    __atomic_sub_fetch(&g_live_allocs, 1, __ATOMIC_RELAXED);
#ifdef _WIN32
    HeapFree(GetProcessHeap(), 0, p);
#else
    free(p);
#endif
}

void im_worker_test_get_stats(im_worker_test_stats *out) {
    if (!out) return;
    out->live_allocs = __atomic_load_n(&g_live_allocs, __ATOMIC_ACQUIRE);
    out->live_tokens = __atomic_load_n(&g_live_tokens, __ATOMIC_ACQUIRE);
    out->live_targets = __atomic_load_n(&g_live_targets, __ATOMIC_ACQUIRE);
    out->wake_calls = __atomic_load_n(&g_wake_calls, __ATOMIC_ACQUIRE);
}

void im_worker_test_reset_wake_count(void) {
    __atomic_store_n(&g_wake_calls, 0u, __ATOMIC_RELEASE);
}

void im_worker_test_fail_next_alloc(int fail_after) {
    __atomic_store_n(&g_fail_alloc_countdown, fail_after > 0 ? fail_after : 0, __ATOMIC_RELEASE);
}

/* --- Cooperative reference-counted cancellation token --- */

struct im_cancel_token {
    uint32_t refs;
    uint32_t cancelled;
};

im_status im_cancel_token_create(im_cancel_token **out_token) {
    if (!out_token) return IM_ERR_INVALID;
    im_cancel_token *tok = (im_cancel_token *)wk_alloc_zero(sizeof(im_cancel_token));
    if (!tok) return IM_ERR_NO_MEMORY;
    __atomic_store_n(&tok->refs, 1u, __ATOMIC_RELAXED);
    __atomic_store_n(&tok->cancelled, 0u, __ATOMIC_RELAXED);
    __atomic_add_fetch(&g_live_tokens, 1, __ATOMIC_RELAXED);
    *out_token = tok;
    return IM_STATUS_OK;
}

void im_cancel_token_retain(im_cancel_token *token) {
    if (!token) return;
    __atomic_add_fetch(&token->refs, 1u, __ATOMIC_RELAXED);
}

void im_cancel_token_cancel(im_cancel_token *token) {
    if (!token) return;
    __atomic_store_n(&token->cancelled, 1u, __ATOMIC_RELEASE);
}

bool im_cancel_token_is_cancelled(const im_cancel_token *token) {
    if (!token) return false;
    return __atomic_load_n(&token->cancelled, __ATOMIC_ACQUIRE) != 0u;
}

void im_cancel_token_release(im_cancel_token **token) {
    if (!token || !*token) return;
    im_cancel_token *t = *token;
    *token = NULL;
    if (__atomic_sub_fetch(&t->refs, 1u, __ATOMIC_ACQ_REL) == 0u) {
        __atomic_sub_fetch(&g_live_tokens, 1, __ATOMIC_RELAXED);
        wk_free(t);
    }
}

/* --- Fixed-size worker pool --- */

typedef struct wk_task {
    struct wk_task *next;
    im_cancel_token *token;
    void (*work)(IM_CONTEXT void *ctx, const im_cancel_token *cancel);
    void (*on_cleanup)(IM_CONTEXT void *ctx);
    IM_CONTEXT void *ctx;
} wk_task;

struct im_worker_pool {
    im_mutex lock;
    im_cond cv;
    im_thread *threads[IM_WORKER_MAX_THREADS];
    uint32_t thread_count;
    bool stopping;
    wk_task *head;
    wk_task *tail;
};

static void wk_run_or_clean_task(wk_task *task, bool skip_work) {
    if (!task) return;
    bool cancelled = skip_work || (task->token && im_cancel_token_is_cancelled(task->token));
    if (!cancelled && task->work) {
        task->work(task->ctx, task->token);
    }
    if (task->on_cleanup) {
        task->on_cleanup(task->ctx);
    }
    if (task->token) {
        im_cancel_token *tok = task->token;
        task->token = NULL;
        im_cancel_token_release(&tok);
    }
    wk_free(task);
}

static void wk_thread_main(IM_CONTEXT void *ctx) {
    im_worker_pool *pool = (im_worker_pool *)ctx;
    for (;;) {
        (void)im_mutex_lock(&pool->lock);
        while (!pool->stopping && !pool->head) {
            (void)im_cond_wait(&pool->cv, &pool->lock);
        }
        if (pool->stopping) {
            (void)im_mutex_unlock(&pool->lock);
            return;
        }
        wk_task *task = pool->head;
        pool->head = task->next;
        if (!pool->head) pool->tail = NULL;
        (void)im_mutex_unlock(&pool->lock);
        wk_run_or_clean_task(task, false);
    }
}

im_status im_worker_pool_start(im_worker_pool **out_pool, uint32_t thread_count) {
    if (!out_pool || thread_count == 0u || thread_count > IM_WORKER_MAX_THREADS) {
        return IM_ERR_INVALID;
    }
    im_worker_pool *pool = (im_worker_pool *)wk_alloc_zero(sizeof(im_worker_pool));
    if (!pool) return IM_ERR_NO_MEMORY;
    pool->lock = (im_mutex)IM_MUTEX_INIT;
    pool->cv = (im_cond)IM_COND_INIT;

    im_status st = IM_STATUS_OK;
    for (uint32_t i = 0u; i < thread_count; i++) {
        st = im_thread_start(&pool->threads[i], wk_thread_main, pool);
        if (st != IM_STATUS_OK) {
            /* Roll back partially started threads cleanly. */
            (void)im_mutex_lock(&pool->lock);
            pool->stopping = true;
            (void)im_cond_broadcast(&pool->cv);
            (void)im_mutex_unlock(&pool->lock);
            for (uint32_t j = 0u; j < i; j++) {
                (void)im_thread_join(&pool->threads[j]);
            }
            (void)im_cond_destroy(&pool->cv);
            (void)im_mutex_destroy(&pool->lock);
            wk_free(pool);
            return st;
        }
        pool->thread_count = i + 1u;
    }
    *out_pool = pool;
    return IM_STATUS_OK;
}

im_status im_worker_pool_stop(im_worker_pool **pool) {
    if (!pool || !*pool) return IM_ERR_INVALID;
    im_worker_pool *p = *pool;

    /* Refuse self-stop from one of the pool's own worker threads. */
    uint64_t self_id = im_thread_id();
    for (uint32_t i = 0u; i < p->thread_count; i++) {
        if (p->threads[i] && im_thread_handle_id(p->threads[i]) == self_id) {
            return IM_ERR_DEADLOCK;
        }
    }

    (void)im_mutex_lock(&p->lock);
    p->stopping = true;
    wk_task *queued = p->head;
    p->head = NULL;
    p->tail = NULL;
    (void)im_cond_broadcast(&p->cv);
    (void)im_mutex_unlock(&p->lock);

    /* Clean up unstarted queued tasks outside the lock. */
    while (queued) {
        wk_task *next = queued->next;
        wk_run_or_clean_task(queued, true);
        queued = next;
    }

    /* Join every worker thread; if any join fails, retain *pool so caller can retry. */
    im_status join_err = IM_STATUS_OK;
    for (uint32_t i = 0u; i < p->thread_count; i++) {
        if (p->threads[i]) {
            im_status js = im_thread_join(&p->threads[i]);
            if (js != IM_STATUS_OK && join_err == IM_STATUS_OK) {
                join_err = js;
            }
        }
    }
    if (join_err != IM_STATUS_OK) return join_err;

    (void)im_cond_destroy(&p->cv);
    (void)im_mutex_destroy(&p->lock);
    wk_free(p);
    *pool = NULL;
    return IM_STATUS_OK;
}

im_status im_worker_submit(im_worker_pool *pool, im_cancel_token *token,
                           void (*work)(IM_CONTEXT void *ctx, const im_cancel_token *cancel),
                           void (*on_cleanup)(IM_CONTEXT void *ctx),
                           IM_CONTEXT void *ctx) {
    if (!pool || !work) return IM_ERR_INVALID;
    wk_task *task = (wk_task *)wk_alloc_zero(sizeof(wk_task));
    if (!task) return IM_ERR_NO_MEMORY;
    task->work = work;
    task->on_cleanup = on_cleanup;
    task->ctx = ctx;

    (void)im_mutex_lock(&pool->lock);
    if (pool->stopping) {
        (void)im_mutex_unlock(&pool->lock);
        wk_free(task);
        return IM_ERR_BUSY;
    }
    if (token) {
        im_cancel_token_retain(token);
        task->token = token;
    }
    if (pool->tail) {
        pool->tail->next = task;
    } else {
        pool->head = task;
    }
    pool->tail = task;
    (void)im_cond_signal(&pool->cv);
    (void)im_mutex_unlock(&pool->lock);
    return IM_STATUS_OK;
}

/* --- Reference-counted FIFO UI-thread result target --- */

typedef struct wk_result_node {
    struct wk_result_node *next;
    void (*deliver)(struct im_window *window, IM_CONTEXT void *result);
    void (*drop)(IM_CONTEXT void *result);
    IM_CONTEXT void *result;
} wk_result_node;

struct im_window_target {
    im_mutex lock;
    uint32_t refs;
    struct im_window *window;
    im_worker_wake_fn wake_fn;
    IM_CONTEXT void *wake_ctx;
    bool detached;
    bool wake_posted;
    wk_result_node *head;
    wk_result_node *tail;
};

static void wk_target_release_raw(im_window_target *t) {
    if (!t) return;
    if (__atomic_sub_fetch(&t->refs, 1u, __ATOMIC_ACQ_REL) == 0u) {
        (void)im_mutex_destroy(&t->lock);
        __atomic_sub_fetch(&g_live_targets, 1, __ATOMIC_RELAXED);
        wk_free(t);
    }
}

im_status im_worker_target_create_core(struct im_window *window,
                                       im_worker_wake_fn wake_fn,
                                       IM_CONTEXT void *wake_ctx,
                                       im_window_target **out_target) {
    if (!window || !wake_fn || !out_target) return IM_ERR_INVALID;
    im_window_target *t = (im_window_target *)wk_alloc_zero(sizeof(im_window_target));
    if (!t) return IM_ERR_NO_MEMORY;
    t->lock = (im_mutex)IM_MUTEX_INIT;
    __atomic_store_n(&t->refs, 2u, __ATOMIC_RELAXED); /* 1 for caller + 1 for window attachment */
    t->window = window;
    t->wake_fn = wake_fn;
    t->wake_ctx = wake_ctx;
    __atomic_add_fetch(&g_live_targets, 1, __ATOMIC_RELAXED);
    *out_target = t;
    return IM_STATUS_OK;
}

void im_window_target_retain(im_window_target *target) {
    if (!target) return;
    __atomic_add_fetch(&target->refs, 1u, __ATOMIC_RELAXED);
}

void im_window_target_release(im_window_target **target) {
    if (!target || !*target) return;
    im_window_target *t = *target;
    *target = NULL;
    wk_target_release_raw(t);
}

im_status im_window_target_post(im_window_target *target,
                                void (*deliver)(struct im_window *window, IM_CONTEXT void *result),
                                void (*drop)(IM_CONTEXT void *result),
                                IM_CONTEXT void *result) {
    if (!target || !deliver) return IM_ERR_INVALID;
    wk_result_node *node = (wk_result_node *)wk_alloc_zero(sizeof(wk_result_node));
    if (!node) return IM_ERR_NO_MEMORY;
    node->deliver = deliver;
    node->drop = drop;
    node->result = result;

    bool need_wake = false;
    im_worker_wake_fn wake_fn = NULL;
    IM_CONTEXT void *wake_ctx = NULL;

    (void)im_mutex_lock(&target->lock);
    if (target->detached) {
        (void)im_mutex_unlock(&target->lock);
        wk_free(node);
        if (drop) drop(result);
        return IM_STATUS_OK;
    }
    if (target->tail) {
        target->tail->next = node;
    } else {
        target->head = node;
    }
    target->tail = node;
    if (!target->wake_posted) {
        target->wake_posted = true;
        need_wake = true;
        wake_fn = target->wake_fn;
        wake_ctx = target->wake_ctx;
    }
    (void)im_mutex_unlock(&target->lock);

    if (need_wake) {
        __atomic_add_fetch(&g_wake_calls, 1u, __ATOMIC_RELAXED);
        if (!wake_fn(wake_ctx)) {
            /* Wake failed: roll back this node if still queued and clear wake_posted so later posts can retry. */
            bool removed = false;
            (void)im_mutex_lock(&target->lock);
            target->wake_posted = false;
            wk_result_node *prev = NULL;
            wk_result_node *cur = target->head;
            while (cur) {
                if (cur == node) {
                    if (prev) prev->next = cur->next;
                    else target->head = cur->next;
                    if (target->tail == cur) target->tail = prev;
                    removed = true;
                    break;
                }
                prev = cur;
                cur = cur->next;
            }
            (void)im_mutex_unlock(&target->lock);
            if (removed) {
                wk_free(node);
                return IM_ERR_NO_RESOURCES;
            }
            /* Already drained or detached concurrently -> terminal outcome already handled. */
        }
    }
    return IM_STATUS_OK;
}

void im_worker_target_drain(IM_CONTEXT void *target_ptr) {
    im_window_target *t = (im_window_target *)target_ptr;
    if (!t) return;
    /* Retain across drain so a deliver callback that closes the window cannot free t mid-drain. */
    im_window_target_retain(t);

    (void)im_mutex_lock(&t->lock);
    if (t->detached) {
        (void)im_mutex_unlock(&t->lock);
        wk_target_release_raw(t);
        return;
    }
    /* Take only the bounded batch present on entry so floods never starve UI input/paint. */
    wk_result_node *batch = t->head;
    t->head = NULL;
    t->tail = NULL;
    t->wake_posted = false;
    struct im_window *win = t->window;
    (void)im_mutex_unlock(&t->lock);

    while (batch) {
        wk_result_node *next = batch->next;
        (void)im_mutex_lock(&t->lock);
        bool is_detached = t->detached;
        (void)im_mutex_unlock(&t->lock);
        if (is_detached) {
            if (batch->drop) batch->drop(batch->result);
        } else {
            batch->deliver(win, batch->result);
        }
        wk_free(batch);
        batch = next;
    }

    /* If new items arrived while draining and we are still attached, schedule the next wake. */
    bool need_wake = false;
    im_worker_wake_fn wake_fn = NULL;
    IM_CONTEXT void *wake_ctx = NULL;
    (void)im_mutex_lock(&t->lock);
    if (!t->detached && t->head && !t->wake_posted) {
        t->wake_posted = true;
        need_wake = true;
        wake_fn = t->wake_fn;
        wake_ctx = t->wake_ctx;
    }
    (void)im_mutex_unlock(&t->lock);
    if (need_wake) {
        __atomic_add_fetch(&g_wake_calls, 1u, __ATOMIC_RELAXED);
        if (!wake_fn(wake_ctx)) {
            (void)im_mutex_lock(&t->lock);
            t->wake_posted = false;
            (void)im_mutex_unlock(&t->lock);
        }
    }

    wk_target_release_raw(t);
}

void im_worker_target_detach(IM_CONTEXT void *target_ptr) {
    im_window_target *t = (im_window_target *)target_ptr;
    if (!t) return;

    (void)im_mutex_lock(&t->lock);
    if (t->detached) {
        (void)im_mutex_unlock(&t->lock);
        return;
    }
    t->detached = true;
    t->window = NULL;
    t->wake_posted = false;
    wk_result_node *leftover = t->head;
    t->head = NULL;
    t->tail = NULL;
    (void)im_mutex_unlock(&t->lock);

    while (leftover) {
        wk_result_node *next = leftover->next;
        if (leftover->drop) leftover->drop(leftover->result);
        wk_free(leftover);
        leftover = next;
    }

    /* Release the window attachment's reference; workers holding their own refs keep t alive until released. */
    wk_target_release_raw(t);
}
