/* Native Tier 1 + portable self-test for D07 T01 s40: Windows regional number settings on im_host. */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <impossible/base.h>
#include <impossible/settings.h>
#include <impossible/win_host.h>
#include <impossible/window.h>
#include "host.h"
#include "input.h"
#include "tree.h"
#include "../../src/window_state.h"
#include <windows.h>

static bool streq(const char *a, const char *b) {
    if (!a || !b) return a == b;
    while (*a && *b) {
        if (*a != *b) return false;
        a++;
        b++;
    }
    return *a == *b;
}

#define CHECK(cond, msg)                         \
    do {                                         \
        if (!(cond)) {                           \
            im_print("FAIL: " msg "\n");         \
            return false;                        \
        }                                        \
    } while (0)

typedef struct fake_locale_state {
    const wchar_t *dec;
    const wchar_t *thou;
    const wchar_t *grp;
    const wchar_t *neg;
    const wchar_t *dig;
    const wchar_t *sub;
    LCTYPE fail_type; /* 0 = none */
} fake_locale_state;

static int fake_get_locale_info_ex(void *user, LPCWSTR locale, LCTYPE lctype, LPWSTR buf, int cch) {
    (void)locale;
    fake_locale_state *st = (fake_locale_state *)user;
    if (st->fail_type != 0u && lctype == st->fail_type) return 0;
    const wchar_t *src = NULL;
    switch (lctype) {
        case LOCALE_SDECIMAL: src = st->dec; break;
        case LOCALE_STHOUSAND: src = st->thou; break;
        case LOCALE_SGROUPING: src = st->grp; break;
        case LOCALE_SNEGATIVESIGN: src = st->neg; break;
        case LOCALE_SNATIVEDIGITS: src = st->dig; break;
        case LOCALE_IDIGITSUBSTITUTION: src = st->sub; break;
        default: return 0;
    }
    if (!src || !buf || cch <= 0) return 0;
    int len = 0;
    while (src[len] != L'\0') len++;
    if (len + 1 > cch) return 0;
    for (int i = 0; i <= len; i++) buf[i] = src[i];
    return len + 1;
}

static im_host_result fail_nf_cb(void *ctx, im_number_format *out) {
    (void)ctx;
    (void)out;
    return IM_HOST_FAILED;
}

static im_host_result empty_nf_cb(void *ctx, im_number_format *out) {
    (void)ctx;
    out->decimal_sep[0] = '\0';
    out->negative_sign[0] = '\0';
    out->digit_sub = (im_digit_substitution)99;
    return IM_HOST_OK;
}

static bool test_portable_grouping_and_host_compat(void) {
    uint8_t p = 99u, s = 99u;
    CHECK(im_number_format_parse_grouping("3;0", &p, &s) && p == 3u && s == 3u, "3;0 -> 3,3");
    CHECK(im_number_format_parse_grouping("3;2;0", &p, &s) && p == 3u && s == 2u, "3;2;0 -> 3,2");
    CHECK(im_number_format_parse_grouping("3", &p, &s) && p == 3u && s == 0u, "3 -> 3,0");
    CHECK(im_number_format_parse_grouping("0", &p, &s) && p == 0u && s == 0u, "0 -> 0,0");
    CHECK(im_number_format_parse_grouping("3;2", &p, &s) && p == 3u && s == 2u, "3;2 -> 3,2");

    p = 7u; s = 8u;
    CHECK(!im_number_format_parse_grouping(NULL, &p, &s) && p == 7u && s == 8u, "NULL grouping refused");
    CHECK(!im_number_format_parse_grouping("", &p, &s), "empty grouping refused");
    CHECK(!im_number_format_parse_grouping("3;", &p, &s), "trailing semi refused");
    CHECK(!im_number_format_parse_grouping("0;3", &p, &s), "leading zero with extra refused");
    CHECK(!im_number_format_parse_grouping("3;0;2", &p, &s), "interior zero refused");
    CHECK(!im_number_format_parse_grouping("10;0", &p, &s), "digit > 9 refused");
    CHECK(!im_number_format_parse_grouping("abc", &p, &s), "non-digit refused");

    /* Host v1..v5 compatibility and truncated/NULL/failing v6 checks. */
    im_host h;
    for (size_t i = 0u; i < sizeof(h); i++) ((uint8_t *)&h)[i] = 0u;
    im_number_format nf;
    const char *missing = NULL;

    /* v5 host even with full sizeof(im_host) is capped at IM_HOST_V5_SIZE. */
    h.version = 5u;
    h.size = (uint32_t)sizeof(h);
    h.number_format = empty_nf_cb;
    CHECK(im_host_accept(&h, NULL) == IM_HOST_OK, "v5 host accepted");
    CHECK(im_host_require(&h, "number_format", &missing) == IM_HOST_UNSUPPORTED && streq(missing, "number_format"), "v5 require refuses number_format");
    CHECK(im_host_number_format(&h, &nf) == IM_HOST_UNSUPPORTED && streq(nf.decimal_sep, ".") && nf.primary_group == 3u, "v5 returns unsupported + defaults");

    /* Truncated v6 host. */
    h.version = 6u;
    h.size = IM_HOST_V5_SIZE;
    CHECK(im_host_number_format(&h, &nf) == IM_HOST_UNSUPPORTED, "truncated v6 returns unsupported");

    /* Full v6 host with NULL callback. */
    h.size = IM_HOST_V6_SIZE;
    h.number_format = NULL;
    CHECK(im_host_require(&h, "number_format", &missing) == IM_HOST_UNSUPPORTED, "NULL v6 callback unsupported");
    CHECK(im_host_number_format(&h, &nf) == IM_HOST_UNSUPPORTED, "NULL v6 returns unsupported");

    /* Full v6 host with failing callback. */
    h.number_format = fail_nf_cb;
    CHECK(im_host_require(&h, "number_format", &missing) == IM_HOST_OK && missing == NULL, "v6 require succeeds");
    CHECK(im_host_number_format(&h, &nf) == IM_HOST_FAILED && streq(nf.decimal_sep, "."), "failing v6 returns failed + defaults");

    /* Full v6 host with empty/invalid fields normalized cleanly. */
    h.number_format = empty_nf_cb;
    CHECK(im_host_number_format(&h, &nf) == IM_HOST_OK && streq(nf.decimal_sep, ".") &&
          streq(nf.negative_sign, "-") && nf.digit_sub == IM_DIGIT_SUB_NONE, "v6 normalizes empty fields");

    CHECK(im_host_number_format(&h, NULL) == IM_HOST_INVALID, "NULL out returns invalid");
    return true;
}

static bool test_live_and_override_reads(void) {
    /* 1. Real live Windows GetLocaleInfoEx (no mock ops). */
    im_win_set_locale_ops(NULL);
    im_number_format live;
    CHECK(im_number_format_read(&live), "live Windows GetLocaleInfoEx succeeds");
    CHECK(live.decimal_sep[0] != '\0', "live decimal non-empty");
    CHECK(live.negative_sign[0] != '\0', "live negative non-empty");
    CHECK(live.primary_group <= 9u && live.secondary_group <= 9u, "live grouping valid");
    CHECK(live.digit_sub >= IM_DIGIT_SUB_CONTEXT && live.digit_sub <= IM_DIGIT_SUB_NATIONAL, "live digit_sub valid");
    for (uint32_t d = 0u; d < 10u; d++) CHECK(live.digits[d][0] != '\0', "live digit non-empty");

    /* 2. Custom overrides via im_win_set_locale_ops. */
    fake_locale_state fs = { L",", L".", L"3;0", L"-", L"0123456789", L"1", 0u };
    im_win_locale_ops ops = { fake_get_locale_info_ex, &fs };
    im_win_set_locale_ops(&ops);

    im_number_format nf;
    CHECK(im_number_format_read(&nf), "de-DE read");
    CHECK(streq(nf.decimal_sep, ",") && streq(nf.grouping_sep, ".") && nf.primary_group == 3u && nf.secondary_group == 3u, "de-DE values");

    /* Indian grouping 3;2;0. */
    fs.dec = L"."; fs.thou = L","; fs.grp = L"3;2;0";
    CHECK(im_number_format_read(&nf) && nf.primary_group == 3u && nf.secondary_group == 2u, "hi-IN 3;2;0");

    /* Arabic-Indic native digits with National vs None substitution. */
    static const wchar_t ar_digits[11] = {
        0x0660, 0x0661, 0x0662, 0x0663, 0x0664, 0x0665, 0x0666, 0x0667, 0x0668, 0x0669, 0
    };
    fs.dig = ar_digits;
    fs.sub = L"2"; /* IM_DIGIT_SUB_NATIONAL */
    CHECK(im_number_format_read(&nf) && nf.digit_sub == IM_DIGIT_SUB_NATIONAL, "ar-SA national sub");
    CHECK((uint8_t)nf.digits[0][0] == 0xD9u && (uint8_t)nf.digits[0][1] == 0xA0u && nf.digits[0][2] == '\0', "Arabic-Indic digit 0 UTF-8");
    CHECK((uint8_t)nf.digits[9][0] == 0xD9u && (uint8_t)nf.digits[9][1] == 0xA9u && nf.digits[9][2] == '\0', "Arabic-Indic digit 9 UTF-8");

    fs.sub = L"1"; /* IM_DIGIT_SUB_NONE -> ASCII digits kept */
    CHECK(im_number_format_read(&nf) && nf.digit_sub == IM_DIGIT_SUB_NONE && streq(nf.digits[0], "0") && streq(nf.digits[9], "9"), "None sub keeps ASCII");

    /* Transient failure on each of the 6 queries returns false + defaults. */
    LCTYPE all_types[6] = {
        LOCALE_SDECIMAL, LOCALE_STHOUSAND, LOCALE_SGROUPING,
        LOCALE_SNEGATIVESIGN, LOCALE_SNATIVEDIGITS, LOCALE_IDIGITSUBSTITUTION
    };
    fs.dec = L","; fs.thou = L".";
    for (int i = 0; i < 6; i++) {
        fs.fail_type = all_types[i];
        CHECK(!im_number_format_read(&nf), "single query failure returns false");
        CHECK(streq(nf.decimal_sep, ".") && streq(nf.grouping_sep, ","), "failed read fills defaults");
    }
    fs.fail_type = 0u;
    im_win_set_locale_ops(NULL);
    return true;
}

typedef struct win_nf_ctx {
    im_host host;
    im_tree tree;
    im_focus_manager fm;
    im_input_router router;
    uint32_t nf_events;
    uint32_t router_nf_events;
    im_number_format last_seen;
} win_nf_ctx;

static void win_nf_paint(im_window *w, im_canvas *canvas) {
    (void)w;
    (void)canvas;
}

static bool win_nf_event(im_window *w, const im_event *ev) {
    win_nf_ctx *ctx = (win_nf_ctx *)w->user;
    if (ev && ev->kind == IM_NUMBER_FORMAT_CHANGED) {
        ctx->nf_events++;
        (void)im_host_number_format(&ctx->host, &ctx->last_seen);
        im_input_event iev;
        if (im_win_event_to_input(ev, &iev) && iev.kind == IM_INPUT_NUMBER_FORMAT_CHANGED) {
            im_input_result res = im_input_route(&ctx->router, &iev);
            if (res.outcome == IM_INPUT_OUTCOME_NUMBER_FORMAT && res.handled) {
                ctx->router_nf_events++;
            }
        }
    }
    return false;
}

static bool test_window_settingchange_and_retry(void) {
    fake_locale_state fs = { L".", L",", L"3;0", L"-", L"0123456789", L"1", 0u };
    im_win_locale_ops ops = { fake_get_locale_info_ex, &fs };
    im_win_set_locale_ops(&ops);

    win_nf_ctx ctx;
    for (size_t i = 0u; i < sizeof(ctx); i++) ((uint8_t *)&ctx)[i] = 0u;

    im_window w = {0};
    w.title = L"nf-test";
    w.width = 160;
    w.height = 120;
    w.paint = win_nf_paint;
    w.event = win_nf_event;
    w.user = &ctx;
    im_win_host_init(&ctx.host, &w);
    CHECK(ctx.host.version == IM_HOST_VERSION && ctx.host.size == IM_HOST_V6_SIZE, "im_win_host_init sets v6");

    im_allocator alloc = im_host_allocator(&ctx.host);
    CHECK(im_tree_init(&ctx.tree, alloc), "nf tree init");
    im_node *root = im_tree_create_node(&ctx.tree, IM_ELEM_STACK_PANEL, "root");
    CHECK(root != NULL, "nf root");
    ctx.tree.root = root;
    CHECK(im_focus_init(&ctx.fm, &ctx.tree), "nf focus init");
    CHECK(im_input_router_init(&ctx.router, &ctx.tree, &ctx.fm, IM_ONE), "nf router init");

    CHECK(im_window_open(&w, false), "window open");
    HWND hwnd = w.state ? w.state->native : NULL;
    CHECK(hwnd != NULL, "window hwnd");

    /* Initial snapshot populated at open. */
    im_number_format cur;
    CHECK(im_host_number_format(&ctx.host, &cur) == IM_HOST_OK && streq(cur.decimal_sep, "."), "initial en-US snapshot");

    /* Unrelated WM_SETTINGCHANGE ("Environment") does NOT refresh or emit. */
    fs.dec = L","; fs.thou = L".";
    SendMessageW(hwnd, WM_SETTINGCHANGE, 0, (LPARAM)L"Environment");
    CHECK(ctx.nf_events == 0u, "unrelated WM_SETTINGCHANGE ignored");
    CHECK(im_host_number_format(&ctx.host, &cur) == IM_HOST_OK && streq(cur.decimal_sep, "."), "snapshot still en-US");

    /* Case-insensitive "INTL" refreshes and emits IM_NUMBER_FORMAT_CHANGED -> IM_INPUT_NUMBER_FORMAT_CHANGED! */
    SendMessageW(hwnd, WM_SETTINGCHANGE, 0, (LPARAM)L"INTL");
    CHECK(ctx.nf_events == 1u && ctx.router_nf_events == 1u, "INTL emitted and routed once");
    CHECK(streq(ctx.last_seen.decimal_sep, ",") && streq(ctx.last_seen.grouping_sep, "."), "callback saw de-DE");

    /* Repeating "intl" with unchanged values emits zero new events. */
    SendMessageW(hwnd, WM_SETTINGCHANGE, 0, (LPARAM)L"intl");
    CHECK(ctx.nf_events == 1u, "unchanged intl suppressed");

    /* Transient failure during WM_SETTINGCHANGE retains last valid de-DE snapshot (no partial defaults!). */
    fs.dec = L";";
    fs.fail_type = LOCALE_SGROUPING;
    SendMessageW(hwnd, WM_SETTINGCHANGE, 0, 0); /* lParam == 0 broadcast */
    CHECK(ctx.nf_events == 1u, "failed refresh emitted zero events");
    CHECK(im_host_number_format(&ctx.host, &cur) == IM_HOST_OK && streq(cur.decimal_sep, ","), "valid de-DE retained across failure");
    CHECK(w.state->number_format_retry_pending, "retry armed after transient failure");

    /* Recovery on next event after transient failure clears -> publishes hi-IN and notifies! */
    fs.fail_type = 0u;
    fs.dec = L"."; fs.thou = L","; fs.grp = L"3;2;0";
    SendMessageW(hwnd, WM_MOUSEMOVE, 0, 0);
    CHECK(ctx.nf_events == 2u && ctx.router_nf_events == 2u, "retry recovered and delivered event");
    CHECK(!w.state->number_format_retry_pending, "retry flag cleared");
    CHECK(ctx.last_seen.primary_group == 3u && ctx.last_seen.secondary_group == 2u, "recovered hi-IN snapshot");

    im_window_close(&w);
    im_input_router_destroy(&ctx.router);
    im_focus_destroy(&ctx.fm);
    im_tree_destroy(&ctx.tree);
    im_win_set_locale_ops(NULL);
    return true;
}

int im_main(void) {
    bool ok = test_portable_grouping_and_host_compat() &&
              test_live_and_override_reads() &&
              test_window_settingchange_and_retry();
    if (!ok) {
        im_print("TEST_NUMBER_FORMAT FAILED\n");
        return 1;
    }
    im_print("TEST_NUMBER_FORMAT OK\n");
    return 0;
}
