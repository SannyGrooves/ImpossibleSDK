/* LibFuzzer / ASan+UBSan harness for ui/gpos.c (OpenType GPOS + GDEF + legacy kern). */
#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include "font.h"
#include "gpos.h"

static void *fz_alloc(void *ctx, size_t n) {
    (void)ctx;
    return malloc(n ? n : 1u);
}

static void *fz_realloc(void *ctx, void *p, size_t old_n, size_t new_n) {
    (void)ctx;
    (void)old_n;
    return realloc(p, new_n ? new_n : 1u);
}

static void fz_free(void *ctx, void *p, size_t old_n) {
    (void)ctx;
    (void)old_n;
    free(p);
}

static void run_gpos_on_font(const im_font *font, const uint8_t *seed, size_t seed_len) {
    im_allocator alloc = { fz_alloc, fz_realloc, fz_free, NULL };
    im_gsub_glyph glyphs[24];
    im_gpos_pos pos[24];
    size_t count = (seed_len > 0u) ? (size_t)(seed[0] % 20u) + 1u : 8u;
    if (count > 24u) count = 24u;
    for (size_t i = 0u; i < count; i++) {
        memset(&glyphs[i], 0, sizeof(glyphs[i]));
        uint16_t gid = (seed_len > i + 1u) ? (uint16_t)(seed[i + 1u] % 64u) : (uint16_t)(i + 1u);
        glyphs[i].glyph_id = gid;
        glyphs[i].ligature_components = (i == 0u) ? 2u : 1u;
        glyphs[i].ligature_id = (i <= 2u) ? 1u : 0u;
        glyphs[i].ligature_component = (uint16_t)(i % 2u);
        glyphs[i].byte_offset = (uint32_t)i;
        glyphs[i].byte_len = 1u;
    }

    static const uint32_t scripts[3] = {
        IM_OT_TAG('l', 'a', 't', 'n'),
        IM_OT_TAG('a', 'r', 'a', 'b'),
        IM_OT_TAG('D', 'F', 'L', 'T')
    };
    uint32_t sc = scripts[seed_len % 3u];
    bool enable_kern = (seed_len & 1u) == 0u;
    uint32_t ops = 0u;
    bool exh = false;
    (void)im_gpos_shape(font, sc, 0u, NULL, 0u, enable_kern, 16 * IM_ONE, alloc,
                        glyphs, count, pos, &ops, &exh);
}

int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size) {
    if (!data || size < 4u || size > (2u * 1024u * 1024u)) return 0;

    /* Path 1: parse data directly as a complete SFNT font. */
    im_font font;
    if (im_font_init(&font, data, size)) {
        run_gpos_on_font(&font, data, size);
    }

    /* Path 2: treat raw bytes directly as an untrusted GPOS table (plus optional kern/GDEF slice)
       inside a synthetic im_font so the fuzzer reaches GPOS/GDEF/kern parsers on every input. */
    im_font synth;
    memset(&synth, 0, sizeof(synth));
    synth.data = data;
    synth.size = size;
    synth.metrics.units_per_em = 1000u;
    synth.gpos_off = 0u;
    synth.gpos_len = (uint32_t)size;
    synth.kern_off = 0u;
    synth.kern_len = (uint32_t)size;
    if (size >= 32u) {
        size_t half = size / 2u;
        synth.gdef_off = (uint32_t)half;
        synth.gdef_len = (uint32_t)(size - half);
    }
    synth.var_axis_count = 1u;
    synth.var_coords[0] = (int16_t)((size & 1u) ? 8192 : -4096);
    run_gpos_on_font(&synth, data, size);
    return 0;
}
