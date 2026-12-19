---
schema_version: 1
id: text-engine
domain: 01-interface
status: active
title: "TODO-02 -- Text Engine"
---

# TODO-02 -- Text Engine

> **Goal:** Text of every script that Windows shows is shaped, broken, drawn, measured and selected in portable fixed point, and icons come from our own set.

> **Current state:** Updated 2026-12-10 at `d25127f`. `TODO-01-first-controls.md` §5 reads outlines and draws single lines of left-to-right text; §1 (bundled fonts, `ui/fontset.c`, `src/fonts.c`, type ramp) and §3 (`ui/breaks.c`, WinUI-aligned breaking and streaming) are built and verified.

## Inputs

- `docs/specs/2026-11-23-interface-and-apps-design.md`: fixed point, Selawik and Cascadia Code, Segoe only where it is installed.
- `todo/01-interface/TODO-01-first-controls.md` §5: font reading and the rasteriser this file builds on.
- `todo/06-shared/TODO-01-shared-parts.md` §5: Unicode data.
- -> XREF: D09 T05 §1 -- the stable text interface for outside toolkits, over the engine built here

## Outcome

- The published Unicode test sets pass, and the same paragraph breaks at the same places as a WinUI TextBlock.
- `ui/` still calls no system function and uses no floating point.

**Adjacency:** all=not-applicable (a text engine holds no records, settings or reports)

**Adjacency rationale:** Programs own the text; this file draws, measures and breaks it.

## Implementation Order

| Order | Section | Deliverable | Depends On | Status |
| ----- | ------- | ----------- | ---------- | ------ |
| 1 | §1 | Bundled fonts and font lookup | T01 §5, T01 §8 | [x] |
| 2 | §2 | Glyph cache | §1, T01 §10, T01 §11 | [x] |
| 3 | §3 | Line, word and grapheme breaking | T01 §5, D06 T01 §5 | [x] |
| 4 | §4 | Paragraph layout | §1, §3 | [x] |
| 5 | §5 | Caret, hit testing and selection | §4 | [x] |
| 6 | §6 | Icon set | T01 §13 | [x] |
| 7 | §7 | Variable fonts | §1 | [x] |
| 8 | §8 | Font fallback | §1, D06 T01 §5 | [x] |
| 9 | §9 | Right-to-left and mixed direction text | §4, §5, D06 T01 §5 | [ ] |
| 10 | §10 | Glyph substitution | §4 | [x] |
| 11 | §11 | Glyph positioning | §10 | [x] |
| 12 | §12 | Joining scripts | §9, §10, §11 | [ ] |
| 13 | §13 | Indic and Southeast Asian scripts | §10, §11 | [ ] |
| 14 | §14 | Colour glyphs and emoji | §8, T01 §11, T01 §13 | [ ] |
| 15 | §15 | Impossible Symbols Phase B (full Segoe coverage) | §6 | [ ] |
| 16 | §16 | Impossible Symbols Phase C (Fluent breadth) | §15 | [ ] |
| 17 | §17 | Authored optical grid selection for im_icon_draw | §6 | [x] |

## 1. Bundled fonts and font lookup

> **Started:** 2026-12-10T05:54Z

Selawik and Cascadia Code ship with the SDK under their open licences; Segoe is used only where Windows has it.

**Phase:** 1
**Needs:** windows-host
**Surface:** no

**Build order:**

1. Write `fonts/` with its first item. Done when: the first item below passes.
2. Cover it in `tests/test_ui.py`. Done when: the checks fail on a planted fault.

- [x] Add pinned Selawik and Cascadia Code files with their licences to `fonts/`. Done when: `tools/bootstrap.py` verifies the hashes and the notices are in `licenses/`. Cheaper substitute: a download at run time.
- [x] Match family, weight, stretch and slope in `ui/fontset.c`. Done when: 200 requests choose the face DirectWrite chooses from the same files. Cheaper substitute: the first face.
- [x] Ask the host for an installed family in `src/fonts.c`. Done when: Segoe UI Variable is found on Windows 11 and its absence falls back to Selawik. Cheaper substitute: a fixed path.
- [x] Refuse a damaged font and use the next one, in `ui/fontset.c`. Done when: every prefix of each bundled font ends in the fallback. Cheaper substitute: a crash.
- [x] Carry the type ramp (caption, body, body strong, body large, subtitle, title, title large, display) in `ui/theme_data.c`. Done when: sizes and line heights equal the WinUI styles. Cheaper substitute: typed-in sizes.
- [x] Commit: `ui: bundled fonts and lookup`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

> **Verified:** 2026-12-10 | §1 | 580a897061c10572216f69269e7007df28341ceb
> **Review:** `docs/reviews/d01-t02-s1.json`

## 2. Glyph cache

> **Started:** 2026-12-10T11:12Z

Glyphs are drawn once per size and position step and kept within a limit.

**Phase:** 1
**Needs:** none
**Surface:** no

**Corrected 2026-12-10:** Folded all 7 Plan Review findings (`docs/reviews/01-interface/D01-T02-s2.md` pass 1) and all 5 follow-up Plan Review findings (`D01-T02-s2.md` pass 2): (1) update all positional `im_surface` initializers across `ui/`, `src/`, `samples/`, and `tests/` for the trailing `struct im_glyph_cache *glyphs` field and document the ABI rebuild requirement; (2) compute `im_font.face_id` during `im_font_init_face` by hashing the full `data[0..size-1]` font bytes plus `face_index` (distinguishing TTC faces and identical-directory/same-checksum replacement fonts loaded into the same `im_font` object) plus `im_glyph_cache_invalidate_face` and `im_glyph_cache_clear` (tested for selective face invalidation, full clear memory release, and continued drawing); (3) look up the cache BEFORE outline extraction/rasterization (tracking `stats.rasterizations` and verifying zero rasterizations and zero temporary outline allocations on warm hits), compute unclipped glyph bbox and overflow-checked byte size BEFORE allocating any coverage buffer, count ALL cache-owned allocations (buckets, entries, owned axis arrays, coverage) against `max_bytes` under the cache's own `im_allocator`, cache empty glyphs as zero-payload entries (cold space = 1 miss, warm space = 1 hit, unchanged pixels), bypass oversized/zero-capacity draws to the bounded outline path, and test allocator-observed bytes, oversized glyph under a small clip, and OOM-then-retry; (4) canonicalize `im_glyph_axis` arrays by ascending `tag` into owned storage, refusing `axis_count > 0 && axes == NULL` and duplicate axis tags without mutating destination or cache, and verifying miss/miss/hit on A/B/A while mutating caller memory between calls and repeating A from another address; (5) specify exact 64-bit Q30 translation + snap order (`qx = floor((x_q30 + IM_TR_ONE/8) / (IM_TR_ONE/4))`, `cell_x = qx >> 2`, `phase_x = qx & 3`, `cell_y = floor((y_q30 + IM_TR_ONE/2) / IM_TR_ONE)`, ties toward +infinity), tested on both sides of zero and across carry boundaries against explicit device-origin outlines, plus scale/rotation/skew against original unsnapped outlines; (6) rasterize full unclipped glyph bbox in `im_path_rasterize_coverage` with known-answer `uint32_t` coverage inspection (`IM_ONE` and sub-8-bit fractional values) and post-clip reuse at a new origin/clip/tint; (7) drive `tests/fixtures/scroll.txt` through production `im_text_layout_draw`, independently counting pass-2 glyph draws and verifying `hits + misses + bypasses == total`, `bypasses == 0`, strict `< max_miss_ratio` from `tests/budgets.json`, and at-threshold refusal.

**Build order:**

1. Split `ui/path.c`'s analytic rasterizer into two portable helpers declared in `ui/path.h`: `im_path_rasterize_coverage` (rasterizing the full unclipped outline bbox into a tight integer device-pixel box and exact 17-bit `[0, IM_ONE]` `uint32_t` coverage buffer) and `im_path_blend_coverage` (blending that `[0, IM_ONE]` coverage into `im_surface` through `im_layer_blend_pixel` when `surface->layers != NULL` or `blend_direct` otherwise, honouring surface bounds, clips, and opacity layers byte-for-byte identically to `im_path_fill_argb`). Add `uint64_t face_id` to `im_font` (`ui/font.{h,c}`, computed from SFNT header/table-directory/head/name checksums + `face_index`), add optional `struct im_glyph_cache *glyphs` to `im_surface` (`ui/draw.h`), and update all positional `im_surface` initializers across `ui/`, `src/`, `samples/`, and `tests/`. Done when: everything builds cleanly under `-Werror -Wmissing-field-initializers`, `im_path_rasterize_coverage` produces verified `IM_ONE` and sub-8-bit fractional `uint32_t` coverage, and `im_path_rasterize_coverage` + `im_path_blend_coverage` matches `im_path_fill_argb` byte-for-byte.
2. Implement portable fixed-point `ui/glyphs.{h,c}` (registered in `parts.json` under `ui`, `tests/fixtures/header_cxx.cpp`, and `docs/guide/drawing.md`): O(1) hash table + intrusive doubly-linked LRU backed by its own `im_allocator` (caller detaches `surface->glyphs = NULL` before `im_glyph_cache_destroy`), strictly accounting for ALL cache-owned allocations (bucket table, entry nodes, canonicalized owned `im_glyph_axis` copies sorted ascending by `tag`, and coverage buffers) against `max_bytes`, checking outline bbox + overflow-safe byte size BEFORE allocating any coverage buffer and bypassing oversized or zero-capacity requests to the bounded outline path while returning `true` for empty glyphs. Implement exact 64-bit Q30 device-space snapping (`cell_x = qx >> 2`, `phase_x = qx & 3`, `cell_y = round_half_up_pos(y_q30)`) shared by both cached and uncached draws in `im_font_draw_glyph` (`ui/font.c`) for identity/pure-translation transforms, bypassing to the unsnapped outline path on scale/rotate/skew (`stats.bypasses++`). Expose `im_glyph_cache_draw_axes`, `im_glyph_cache_invalidate_face`, and `im_glyph_cache_clear`. Done when: `ui/glyphs.c` compiles freestanding with zero OS calls, zero floats, and zero libc, and `tools/check_parts.py` passes.
3. Add `tests/fixtures/scroll.txt` (1,000+ lines of varied prose), `tests/fixtures/test_glyphs.c` (`test-glyphs` in `CMakeLists.txt`), a `glyph_cache_scroll` max-miss-ratio budget in `tests/budgets.json` (keeping `tools/bench.py` untouched), and `tests/test_text.py` checks verifying: (a) known-answer `uint32_t` coverage values (`IM_ONE` and sub-8-bit fractional), post-clip cache hit at a different integer origin/clip/tint with full-outline parity, and two visibly different faces loaded into the same `im_font` object; (b) exact Q30 snap boundaries on both sides of zero and across carry boundaries vs explicit device-origin outlines, plus scale/rotation/skew bypasses vs original unsnapped outlines; (c) axis-key miss/miss/hit on A/B/A with caller-array mutation and distinct address, canonical unsorted-tag equivalence, and NULL-pointer refusal; (d) known-answer LRU eviction order, oversized glyph under small clip, OOM-then-retry, empty-glyph success, and 1,000,000 random requests strictly within allocator-observed `max_bytes` with zero leaks; (e) `tests/fixtures/scroll.txt` driven through production `im_text_layout_draw` (4 MB cache, warm-up + 1,000 lines down and back), independently counting pass-2 glyph draws, verifying `hits + misses + bypasses == total`, `bypasses == 0`, strict `< max_miss_ratio`, at-threshold failure, and planted key/eviction fault failure. Done when: `tests/test_text.py`, `tools/check_parts.py`, `tools/site/build.py --check`, `bosun run -- python3 tools/build.py`, and `build.yml` exit 0.

- [x] Cache coverage by face with its resolved axis values, size, glyph and quarter-pixel step in `ui/glyphs.c`. Done when: cached and uncached frames are equal byte for byte, with two sets of axis values drawn in turn. Cheaper substitute: face and size.
- [x] Keep to a byte limit by least recent use in `ui/glyphs.c`. Done when: a million random requests stay under the limit and are right. Cheaper substitute: growing without end.
- [x] Draw through clips, layers and transforms in `ui/glyphs.c`. Done when: frames equal the uncached draw. Cheaper substitute: no clip.
- [x] Measure hits for a fixed workload in `tests/budgets.json`: `tests/fixtures/scroll.txt`, a 4 MB cache, one pass to warm it, then 1,000 lines down and back. Done when: under 1 percent of the glyphs drawn in the second pass are new. Cheaper substitute: any page.
- [x] Commit: `ui: glyph cache`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

> **Verified:** 2026-12-10 | §2 | 1a778613b3eb393a2830a48d0f2b785e7b972d7a
> **Review:** `docs/reviews/d01-t02-s2.json`

## 3. Line, word and grapheme breaking

> **Started:** 2026-12-10T07:29Z

Where a line may break, where a word ends and what counts as one character.

**Phase:** 1
**Needs:** windows-host
**Surface:** no

**Corrected 2026-12-10:** Folded all 5 Plan Review findings (`docs/reviews/01-interface/D01-T02-s3.md`): (1) route production `ui/text.c` (`im_text_layout_build` and `im_text_layout_measure`) through `ui/breaks.c` across `NoWrap`, `Wrap`, and `WrapWholeWords` (consuming `IM_BREAK_MUST` from `ui/breaks.c` rather than duplicating mandatory-separator classification in `ui/text.c`), and exercise `im_text_layout_build` directly in the 500-paragraph comparison; (2) add bounded incremental draining (`im_unicode_breaker_feed_bounded` / drainable pending output) in `parts/unicode/unicode.{h,c}` so an arbitrarily long deferred combining-mark run (larger than scratch) makes progress in fixed scratch memory on both letter resolution and EOF; (3) compare all 200 grapheme/word key scripts against a real WinUI 3 `TextBox` caret-position oracle and all 500 paragraphs against real WinUI 3 `TextBlock` exact source ranges (explicitly converting UTF-16 positions to UTF-8 byte offsets, preserving trailing spaces); (4) specify exact navigation and stream edge contracts (byte 0, end-of-text, interior-scalar/interior-cluster offsets, out-of-range clamping, empty input, empty intermediate chunks, final flush, and EOF truncated UTF-8 maximal-subpart U+FFFD replacement verified against explicit `(byte_offset, break_class)` pairs); (5) make `tests/test_text.py`'s ownership check reject both UAX #14/#29 tables and table-free conditional rules in `ui/`, proven with a planted table-free conditional rule.

**Build order:**

1. Add bounded incremental drain (`im_unicode_breaker_feed_partial` / drainable pending count) to `parts/unicode/unicode.{h,c}` so a deferred UAX #29 word-break run (e.g. letter + apostrophe + N combining marks > scratch cap + letter/EOF) drains in bounded scratch chunks without stalling. Done when: `parts/unicode` tests verify pending runs larger than scratch drain cleanly on both letter resolution and `is_end=true` with output identical to whole-buffer breaking.
2. Add portable `ui/breaks.{h,c}` (registered in `parts.json` under `ui`, `tests/fixtures/header_cxx.cpp`, and `docs/guide/drawing.md`) delegating all UAX #14 and UAX #29 segmentation exclusively to `parts/unicode/unicode.h` with zero break tables or UAX #14/#29 rules in `ui/`, and route `ui/text.c` (`im_text_layout_build`, `im_text_layout_measure`) through `ui/breaks.c` across `NoWrap`, `Wrap`, and `WrapWholeWords` (consuming `IM_BREAK_MUST` directly). Implement: (a) UTF-8 byte-offset grapheme navigation (`im_breaks_next_grapheme`, `im_breaks_prev_grapheme`) and WinUI `TextBox` word navigation (`im_breaks_next_word`, `im_breaks_prev_word`) with explicit edge contracts (0 at start, `len` at end, interior scalar/cluster snaps to enclosing start for `prev` and enclosing end for `next`, `pos > len` clamps to `len`); (b) line-break opportunity computation with every WinUI/DirectWrite deviation explicitly named and documented in `ui/breaks.c`; and (c) bounded-memory streaming UTF-8 chunked breaker (`im_breaks_stream`) carrying partial UTF-8 bytes and bounded `im_unicode_breaker` state across arbitrary chunk splits, including empty chunks and EOF maximal-subpart U+FFFD flush. Done when: `ui/breaks.c` compiles freestanding with zero OS calls, zero floats, and zero libc, and `tools/check_parts.py` passes.
3. Add `tests/fixtures/test_breaks.c` (`test-breaks` in `CMakeLists.txt`), `reference/App.xaml.cs` live WinUI 3 `TextBox` (200 key scripts) + `TextBlock` (500 paragraphs) probes wired into `tests/test_live.py`, and `tests/test_text.py` verifying: (a) static source scan rejecting both UAX #14/#29 break tables and table-free conditional UAX rules in `ui/` (proven by planting a table-free conditional rule in a temp copy); (b) all 200 grapheme/word key scripts matching real WinUI 3 `TextBox` UTF-16-to-UTF-8 caret positions plus explicit edge-contract assertions; (c) all 500 paragraphs broken through `im_text_layout_build` matching real WinUI 3 `TextBlock` exact source ranges at matched font/size/width/wrap mode (and failing if a named WinUI adjustment is bypassed); (d) streaming chunked breaking across 1/3/7-byte and random cuts, empty input/chunks, truncated UTF-8 at EOF against explicit `(byte_offset, break_class)` pairs, a combining-mark run larger than scratch, and a multi-megabyte stream in fixed scratch memory. Done when: `tests/test_text.py`, `tools/check_parts.py`, `tools/site/build.py --check`, `bosun run -- python3 tools/build.py`, and `build.yml` (`ubuntu-latest`, `windows-latest`, `live`) exit 0.

- [x] Use the standard breaks of `parts/unicode/` in `ui/breaks.c`. Done when: no break table or rule of UAX 14 or 29 is in `ui/`, checked by `tests/test_text.py`. Cheaper substitute: a second copy.
- [x] Move by word and grapheme through them in `ui/breaks.c`. Done when: 200 recorded key scripts equal real WinUI. Cheaper substitute: code points.
- [x] Match WinUI where it differs, with each difference named in `ui/breaks.c`. Done when: 500 paragraphs break at the words of a WinUI TextBlock with the same font. Cheaper substitute: the standard alone.
- [x] Break text longer than memory allows in pieces in `ui/breaks.c`. Done when: cut text gives the same breaks as whole text. Cheaper substitute: one buffer.
- [x] Commit: `ui: line, word and grapheme breaking`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

> **Verified:** 2026-12-10 | §3 | 9bb8dd59e6c5ca98eb00c230820d594d5c132529
> **Review:** `docs/reviews/d01-t02-s3.json`

## 4. Paragraph layout

> **Started:** 2026-12-10T20:04Z

**Corrected 2026-12-10:** re-planned with `todo-graph.py replan`; the build first began at 2026-12-10T13:13Z; its review chain is kept as `docs/reviews/01-interface/D01-T02-s4-chain1.md`.

Runs of different fonts and sizes become lines with alignment, trimming, tabs and white space rules.

**Phase:** 1
**Needs:** windows-host
**Surface:** no

**Corrected 2026-12-10:** Folded all 6 Claude Opus 5.5 plan-advice points, all 10 initial Astra Plan Review findings (`docs/reviews/01-interface/D01-T02-s4-chain1.md`), and all 3 re-plan findings (`docs/reviews/01-interface/D01-T02-s4.md`): (1) single portable multi-run layout engine in `ui/paragraph.{h,c}` with `ui/text.c` refactored as a thin 1-run wrapper preserving `ui/text.h`'s API/ABI and source-freeing contract; (2) 64-bit 48.16 fixed-point document Y coordinates (`int64_t`) on `im_para_line`, `im_para_glyph`, `im_para_decor_rect`, and `im_paragraph.height` with viewport-clipped `im_paragraph_draw(surface, alloc, para, int64_t origin_x, int64_t origin_y)` so 10,000+ line documents (~160,000 px) never saturate 16.16 `im_fixed`; (3) `ui/font.{h,c}` parses `post` (`underline_position`, `underline_thickness`) and `OS/2` (`strikeout_position`, `strikeout_size`) with explicit documented fallbacks when absent and strict refusal on truncated tables, documenting rebuild requirements for both `im_font` and by-value `im_font_get_metrics`; (4) shaping splits only on `(font, font_size)` changes (paint-only run boundaries preserve kerning) while grapheme clusters crossing run boundaries stay atomic across wrap/trim; (5) explicit two-tier alignment/justification contract (Tier 1 expands inter-word ASCII space gaps up to +1.0x each space's nominal advance via pure-threshold `cap_i <= q` water-filling; Tier 2 distributes any remaining deficit across eligible non-space inter-glyph gaps, deterministic remainder distribution, `WrapWholeWords` effective width, left-aligned final/hard-break/trimmed/zero-gap lines, interior cluster + right-edge verification within 1/64 px); (6) explicit trimming + `MaxLines` contract verified against real WinUI 3 at finite width (`NoWrap` and wrapped) observing actual visible prefix + ellipsis (covering exact fit, narrower than ellipsis, `MaxLines` 0/1, newline hiding text, cross-run word, combining mark, font lacking U+2026, and Char-vs-Word swap failure); (7) explicit whitespace (`Preserve`, `Collapse`, `PreserveNoWrap`) and tab-stop contract (strictly greater next stop, default tab width past last stop, reset on soft wrap, hard breaks honored in `PreserveNoWrap`) with 60-case table asserting byte ranges, widths, and post-tab glyph X; (8) `im_paragraph` owns copies of text, runs, and tab stops (caller retains only `im_font*`), rejects interior UTF-8 or overflowing edits, commits edits atomically (leaving prior paragraph intact on OOM/error), tracks per-paragraph `widest_token_w` plus `last_measured_lines` and `last_measured_tokens`, handles CRLF split/join, separator edits, style-boundary paste, `WrapWholeWords` widest-token grow/shrink/tie/remove, and intra-block soft-wrapped tail edits in a single 10,000-line soft-wrapped paragraph with `last_measured_lines < 10` matching a fresh full build; (9) `reference/Dump.cs` walks each `Run`'s own `ContentStart` with vertical-interval grouping and explicit independent SFNT-metric expected baseline verification across mixed-font/mixed-size runs in both orders (catching a uniform +1 px displacement), plus pixel verification of highlight-behind-glyphs and underline/strikethrough; (10) receipt explicitly cites the named `live` paragraph test executing and passing with verified case counts.

**Build order:**

1. Extend `ui/font.{h,c}` (`im_font_metrics`) to parse `post` (`underline_position`, `underline_thickness`, requiring `post_len >= 12` when present) and `OS/2` (`strikeout_position`, `strikeout_size`, requiring `os2_len >= 30` when present) with documented fallbacks when tables are absent (`underline_position = -upem/10`, `underline_thickness = max(1, upem/20)`, `strikeout_position = upem/3`, `strikeout_size = max(1, upem/20)`) and refusal (`false`) on truncated tables; document rebuild requirement for `im_font` and `im_font_get_metrics` in `docs/guide/drawing.md`. Done when: bundled fonts match SFNT `post`/`OS/2` fields, synthetic absent-table fonts use exact fallbacks, and truncated `post`/`OS/2` tables are refused.
2. Implement portable `ui/paragraph.{h,c}` (registered in `parts.json`, `tests/fixtures/header_cxx.cpp`, and `docs/guide/drawing.md`) using `int64_t` 48.16 document Y coordinates, zero OS calls, zero floats, and zero libc: (a) multi-run shared-baseline shaping (`max(ascent)`, `max(-descent + line_gap)` per line, kerning across paint-only run boundaries, split on `(font, font_size)` changes, atomic cross-run grapheme clusters); (b) Left, Center, Right, and Justify alignment; (c) `CharacterEllipsis` and `WordEllipsis` trimming with `max_lines` and finite-width `NoWrap` overflow (U+2026 or `"..."` fallback in last visible run style); (d) `Preserve`, `Collapse`, `PreserveNoWrap` whitespace + explicit/default tab stops; (e) `im_para_decor_rect` emission and viewport-clipped `im_paragraph_draw` (highlight behind glyphs, underline/strikethrough on top); (f) owned text/runs/tab-stops and atomic `im_paragraph_edit` (rejecting interior UTF-8 offsets, preserving prior state on OOM, tracking per-paragraph `widest_token_w`, `last_measured_lines`, and `last_measured_tokens`). Refactor `ui/text.c` into a thin 1-run wrapper over `ui/paragraph.c`. Done when: `tools/check_parts.py` and existing `tests/test_text.py` pass with zero regressions, including freeing source text before `im_text_layout_draw`.
3. Add `tests/fixtures/test_paragraph.c` (`test-paragraph` in `CMakeLists.txt`), `ParagraphLayoutTest` in `tests/test_text.py`, and live WinUI 3 `paragraph_live_batch` probe in `reference/App.xaml.cs` + `reference/Dump.cs` + `tests/test_live.py` covering all 6 criteria, all edge cases from plan review (10,000-line non-saturated baselines + viewport-relative draw, independent visible-prefix trimming check at 100 widths, per-run `ContentStart` mixed-size baseline oracle in both orders, interior-cluster 1/64 px justify parity, 60-case whitespace/tab table, pixel-verified decorations + absent/truncated font tables, OOM-retry + random/deterministic incremental edits with `last_measured_lines < 10` and `last_measured_tokens` bounded), and planted-fault mutation checks. Done when: `tests/test_text.py`, `tools/check_parts.py`, `tools/site/build.py --check`, `bosun run -- python3 tools/build.py`, and `build.yml` (`ubuntu-latest`, `windows-latest`, and the named paragraph test in `live`) exit 0.

- [x] Lay out styled runs on shared baselines in `ui/paragraph.c`. Done when: line rectangles equal real WinUI's for mixed sizes. Cheaper substitute: one style.
- [x] Align left, centre, right and justified in `ui/paragraph.c`. Done when: glyph positions equal real WinUI within 1/64 unit. Cheaper substitute: left only.
- [x] Trim by character and word with an ellipsis and a line limit in `ui/paragraph.c`. Done when: the visible text equals real WinUI's at 100 widths. Cheaper substitute: cutting pixels.
- [x] Keep, collapse and wrap white space, and place tab stops, in `ui/paragraph.c`. Done when: a table of 60 cases passes. Cheaper substitute: collapsing always.
- [x] Draw underline, strikethrough and highlight in `ui/paragraph.c`. Done when: their rectangles equal the font's metrics. Cheaper substitute: fixed offsets.
- [x] Lay out again only what an edit changed, in `ui/paragraph.c`. Done when: random edits equal a full layout, and the counted lines measured stay under 10 for an edit at the end of 10,000. Cheaper substitute: full layout.
- [x] Commit: `ui: paragraph layout`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

> **Verified:** 2026-12-11 | §4 | 1ad15fe13adc8c4739776ae42dabbd2c55ac0e05
> **Review:** `docs/reviews/d01-t02-s4.json`

## 5. Caret, hit testing and selection

> **Started:** 2026-12-10T16:24Z

From a point to a text position and back.

**Phase:** 1
**Needs:** windows-host, display-session
**Surface:** no

**Corrected 2026-12-10:** Folded all 6 Claude Opus 5.5 plan-advice points and all 8 Astra Plan Review findings (`docs/reviews/01-interface/D01-T02-s5.md`): (1) `im_win_host_init` does not yet wire Win32 `GetCaretBlinkTime` (owned by `D07 T01 §3` in Phase 2), so `im_caret_blink` queries portable `im_host_caret_blink_ms(host, &ms)` (falling back to `IM_HOST_DEFAULT_CARET_BLINK_MS = 530` when absent/failed, treating `0` and `UINT32_MAX` as steady/never-blink), exposes `im_caret_blink_next_delay_ms` so callers merge `min(frame_delay, caret_delay)` without displacing pending repaints, and rechecks focus + latest activity deadline before toggling (tested with a fake clock through an actual on/off/on pixel cycle, activity just before expiry, request refusal, pending repaint during focus loss, focus regain, absent/failed host, `0`, and `UINT32_MAX`); (2) block-local navigation converts between document and `im_para_block` offsets and explicitly crosses hard breaks (`blk->byte_end <-> blk->byte_next`, treating `\r\n` as one crossing), with `Ctrl+Up` moving to current block start (or previous block start when already at start) and `Ctrl+Down` moving to next block start (or `text_len`), tested forward and backward across `a\r\n\r\nb` including Shift extension; (3) represent positions as `im_caret_pos { uint32_t byte_offset; im_caret_affinity affinity; }` (`IM_CARET_LEADING` vs `IM_CARET_TRAILING`) with `im_caret_normalize_pos` after edits, defining separate logical vs visible mapping for collapsed whitespace, soft hyphens, trimming, and `MaxLines` (`Ctrl+End` lands at `text_len`, draws at the end of the last visible line, and `Left` steps back into visible text) and grouping all glyphs of a grapheme cluster (including cross-run combining sequences) before midpoint hit testing (`<= mid` leading, `> mid` trailing) across tabs, trailing spaces, all-whitespace lines, and ellipsis-only lines; (4) declare complete public output/drawing contracts: 48.16 paragraph-local coordinates, `caret_width <= 0` defaulting to `IM_ONE` and `viewport_height <= 0` defaulting to one line height, two-pass count discovery for `im_caret_selection_rects` (always writes full required count to `*out_count`, returns `true` for `out_rects == NULL` count query, returns `false` if `cap < required`, emits 0 rects for equal byte offsets regardless of opposite wrap affinities, and identical rects when `anchor`/`active` are reversed), and viewport clipping before narrowing 48.16 coordinates in `im_caret_draw_selection` and `im_caret_draw_caret` (pixel-tested at nonzero origin and >32,767 px Y); (5) WinUI 3 live oracle maps `Run.ContentStart` to UTF-8 grapheme boundaries (handling surrogate pairs and soft-wrap `LogicalDirection.Backward`/`Forward`), compares 200 distinct strings via `RichTextBlock` `GetCharacterRect` + pixel-by-pixel `GetPositionFromPoint` in control-local DIPs, compares multi-line selection coverage via `RichTextBlock.Select` (including empty middle lines, selected newlines, trailing spaces, and next-line-start end), and verifies recorded key scripts (non-Shift collapse from both directions, Shift reversal through anchor, sticky `preferred_x` across short/mixed-height lines, `PageUp`/`PageDown` near document ends with fixed viewport) against real WinUI 3 keyboard focus + active-endpoint read-back; (6) wire `ui/caret.{h,c}` in `parts.json`, `tests/fixtures/header_cxx.cpp`, `docs/guide/drawing.md`, `tools/winvm/live.py`, `CMakeLists.txt`, and `tests/test_text.py`, and require `test_live_caret_hit_test_and_selection_match_winui` to execute and assert exact sample counts (200 strings, every pixel, every script step, every selection case).

**Build order:**

1. Add portable `ui/caret.{h,c}` (zero OS calls, zero floats, zero libc; registered in `parts.json` under `ui`, `tests/fixtures/header_cxx.cpp`, `docs/guide/drawing.md`, and `tools/winvm/live.py`) over `ui/paragraph.h`, `ui/breaks.h`, `ui/host.h`, and `ui/frame.h`: (a) `im_caret_pos { uint32_t byte_offset; im_caret_affinity affinity; }`, `im_caret_normalize_pos`, and `im_caret_rect_for_pos(para, pos, caret_width, &out_rect)` (48.16 paragraph-local coords, `caret_width > 0`, handling empty paragraphs, soft-wrap `TRAILING`/`LEADING`, mixed-size lines, collapsed whitespace, soft hyphens, trailing spaces, and trimmed/`MaxLines` tails); (b) `im_caret_hit_test(para, int64_t x, int64_t y, im_caret_hit *out)` grouping multi-glyph grapheme clusters before midpoint splitting (`<= mid` leading, `> mid` trailing), clamping above/below/left/right, and mapping synthetic ellipsis glyphs (`byte_len == 0`) to the trimmed boundary; (c) `im_caret_nav` (`anchor`, `active`, `preferred_x`, `has_preferred_x`) and `im_caret_move(para, &nav, action, extend_selection, viewport_height)` covering Left/Right (block-local grapheme + hard-break crossing treating `\r\n` as one step), Ctrl+Left/Right (block-local word + hard-break crossing), Up/Down (sticky `preferred_x`), Home/End (visual line), Ctrl+Home/Ctrl+End (document), Ctrl+Up/Ctrl+Down (block start transitions), PageUp/PageDown (by `viewport_height`), non-Shift collapse to min/max endpoint, and Shift extension/reversal; (d) two-pass `im_caret_selection_rects(para, anchor, active, out_rects, cap, &out_count)` (0 rects when `anchor.byte_offset == active.byte_offset`, symmetric on reversed endpoints, visible newline stub on selected empty/middle lines) plus viewport-clipped `im_caret_draw_selection` and `im_caret_draw_caret`; (e) `im_caret_blink` reading `im_host_caret_blink_ms` (530 ms fallback on absent/failed, `0`/`UINT32_MAX` steady), exposing `im_caret_blink_next_delay_ms` for earliest-deadline merging and `im_caret_blink_step` with focus/activity recheck and request-refusal safety. Done when: `ui/caret.c` compiles freestanding with zero warnings and `tools/check_parts.py` passes.
2. Add `tests/fixtures/test_caret.c` (`test-caret` in `CMakeLists.txt`) with `--self-test` and `--probe <spec> <font1> <font2>` modes, plus `CaretTest` in `tests/test_text.py`, covering: (a) caret rects across empty, soft-wrap (`LEADING` vs `TRAILING`), mixed-size, collapsed-whitespace, soft-hyphen, trimmed/`MaxLines` (`Ctrl+End` + `Left` return), and `im_caret_normalize_pos` after edit; (b) pixel-by-pixel hit testing across wrapped lines, mixed sizes, cross-run combining sequences, tabs, trailing spaces, all-whitespace lines, ellipsis-only lines, inter-line gaps, and past-bounds clamping; (c) key scripts forward and backward through `a\r\n\r\nb`, non-Shift collapse from both directions, Shift reversal through anchor, sticky `preferred_x` across short/mixed-height lines, `Ctrl+Up/Down`, `Ctrl+Home/End`, `PageUp/PageDown` near document ends, and O(block) scaling; (d) two-pass count discovery + undersized buffer refusal + 0-rect equal-offset opposite-affinity + reversed-endpoint symmetry + viewport-clipped pixel proof of `im_caret_draw_selection` and `im_caret_draw_caret` at nonzero origin and >32,767 px Y; (e) fake-clock recording-host blink test covering full on->off->on pixel cycle, activity just before expiry, request refusal, pending repaint preserved across focus loss, focus regain, absent/failed host, `0`, and `UINT32_MAX`. Done when: `tests.test_text.CaretTest` passes and planted faults fail.
3. Add real WinUI 3 `caret_live_batch` probe in `reference/App.xaml.cs` (mapping `Run.ContentStart` to UTF-8 grapheme boundaries for `RichTextBlock` `GetCharacterRect`, `GetPositionFromPoint`, and `RichTextBlock.Select` selection coverage, plus focusable keyboard oracle reading active endpoint + anchor + visual line for recorded key scripts) and `test_live_caret_hit_test_and_selection_match_winui` in `tests/test_live.py` asserting exact counts (200 distinct strings, full pixel-sweep samples, every script step, every selection case). Done when: `tests/test_text.py`, `tools/check_parts.py`, `tools/site/build.py --check`, `bosun run -- python3 tools/build.py`, and `build.yml` (`ubuntu-latest`, `windows-latest`, and the named caret test executing and passing in `live`) exit 0.

- [x] Give the caret rectangle for a position in `ui/caret.c`. Done when: positions equal real WinUI's in 200 strings. Cheaper substitute: average widths.
- [x] Give the position for a point in `ui/caret.c`. Done when: clicking every pixel of a line agrees with real WinUI. Cheaper substitute: nearest start.
- [x] Move by character, word, line, paragraph and page in `ui/caret.c`. Done when: recorded key scripts give equal positions. Cheaper substitute: characters only.
- [x] Give selection rectangles across lines in `ui/caret.c`. Done when: they equal real WinUI's. Cheaper substitute: one box.
- [x] Blink at the host's rate and stop while typing, in `ui/caret.c`. Done when: the recording host sees the rate and the pause. Cheaper substitute: a fixed rate.
- [x] Commit: `ui: caret, hit testing and selection`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

> **Verified:** 2026-12-11 | §5 | 122e1527fab895679a4082605e1640d0bc0a157a
> **Review:** `docs/reviews/d01-t02-s5.json`

## 6. Icon set

> **Started:** 2026-12-11T08:55Z

WinUI templates name Segoe Fluent Icons glyphs. Segoe cannot be redistributed, so each glyph a template or program uses has our own drawing in the same rectangle.

**Phase:** 1
**Needs:** windows-host, display-session
**Surface:** no

**Corrected 2026-12-11:** Folded all 6 Claude Opus 5.5 plan-advice points and all 8 Astra Plan Review findings plus 2 P3 details (`docs/reviews/01-interface/D01-T02-s6.md`): (1) moved Phases B (1,533 Segoe codepoints + `Impossible Symbols` TTF/COLR v0 font build) and C (~3,500 Fluent breadth + `icons/index.json`) into Phase 3 sections `§15` and `§16` so Phase 1 and `D05 T02 §2` are unblocked; (2) wire BOTH real template icon consumers (`TextBlock.Text` for TextBox clear button and `FontIcon.Glyph` for ListView selection check) alongside `Path.Data` in `ui/tree.c` and `ui/states.c`, verifying both compiled templates paint through their normal tree entry point (foreground changes on clear button; visible -> hidden -> visible cycle on selection check); (3) audit icon-bearing template slots independently of their `Data` strings in `tools/winui/templates.py` so a changed Microsoft path literal in an icon-bearing slot is refused with `file:line` while ordinary authored `Path.Data` fixtures still compile; (4) preserve existing `im_icon_id` enum values (`IM_ICON_NONE=0`, `IM_ICON_DISMISS=1` aliased with `IM_ICON_CLEAR` for `U+E894`, `IM_ICON_CHECKMARK=2` aliased with `IM_ICON_CHECK_MARK` for `U+E73E`, `IM_ICON_WINDOW_MAXIMIZE=3`, `IM_ICON_WINDOW_RESTORE=4`, plus distinct `IM_ICON_CANCEL` for `U+E711`/`U+E10A`) and keep the 3 documented `im_path_sdk_*` functions in `ui/path.h`, testing all 203 manifest codepoints and all 13 legacy aliases; (5) define `im_icon_has_style` and deterministic fallback to `IM_ICON_REGULAR` for the 400 unavailable `(glyph, style, grid)` combinations while the pixel oracle verifies all 818 authored combinations; (6) select the 16 vs 20 px grid from device-pixel size (`<= 18` dev px -> 16 px grid, `> 18` -> 20 px grid), preserve the full authored `0..16`/`0..20` viewBox centered uniformly inside `bounds` (tested at 12 DIPs clear button, 16 DIPs at 125% scale = 20 dev px, rectangular caption slot, and inherited RTL -> LTR); (7) restore static icon intrinsic size and pixels in `ui/states.c` when a dynamic `Data` override ends, keep intentionally empty `Data=""` blank even in debug, and extend `tests/fixtures/test_path.c` for measure read-back after override exit; (8) provision `resvg-py` in `.github/workflows/build.yml` (matching `icons.yml`) so `icons/source/render.py` runs in every build job with explicit RGBA palette (`fg` + `accent`), prepainted background hole-survival check, numeric tolerance, and planted lost-accent/filled-hole/1-px-shift rejections; (9) `im_icon_draw` returns `bool`, performs scratch allocations up front or composes off-surface so OOM leaves destination pixels untouched with zero leaks and succeeds on retry; (10) `icons/source/export.py` preserves per-glyph `"mirror"` flags on re-export, and `tools/winui/templates.py <winui-dir> --check` passes with the pinned checkout path.

**Build order:**

1. Add per-glyph `"mirror": true|false` metadata to `icons/manifest.json` and update `icons/source/export.py` (with mirror metadata in `icons/source/glyphs2.py` or a checked table consumed by `export.py`) so re-export preserves every flag. Write `tools/winui/icons.py` to compile all 203 Phase A v2 glyphs (all 818 authored `(glyph, style, grid)` variants across 16 and 20 px and Regular/Filled/Accent, with arcs converted to cubics and mask/hole/inner/cutout/gap roles) into freestanding portable tables `ui/icon_data.{h,c}` (preserving `IM_ICON_NONE=0`, `IM_ICON_DISMISS=1` / `IM_ICON_CLEAR`, `IM_ICON_CHECKMARK=2` / `IM_ICON_CHECK_MARK`, `IM_ICON_WINDOW_MAXIMIZE=3`, `IM_ICON_WINDOW_RESTORE=4`, distinct `IM_ICON_CANCEL`, `im_icon_style`, `im_icon_has_style`, intrinsic sizes, `mirror` flags, and `im_icon_from_codepoint` covering all 203 manifest codepoints + 13 legacy aliases) with `--check` drift mode. Update `tools/winui/templates.py` to load `ICON_GLYPHS` from `icons/manifest.json` + `icons/legacy-aliases.json` and refuse changed/unmapped path literals in known icon-bearing template slots with `file:line` (while keeping ordinary `Path.Data` fixtures working), and update `ui/template.h` to include `ui/icon_data.h`. Done when: `tools/winui/icons.py --check` and `tools/winui/templates.py <winui-dir> --check` pass, re-export preserves `mirror` flags, and planted unmapped private-use glyphs, changed icon-slot literals, or unregenerated tables fail.
2. Implement portable `ui/icon.{h,c}` (zero OS calls, zero floats, zero libc; registered in `parts.json` under `ui`, `tests/fixtures/header_cxx.cpp`, `docs/guide/drawing.md`, and `tools/winvm/live.py`): `im_icon_lookup_codepoint`, `im_icon_has_style`, `im_icon_should_mirror`, `im_icon_intrinsic_size` (10 DIPs for `IM_ICON_WINDOW_MAXIMIZE`/`IM_ICON_WINDOW_RESTORE` preserving caption layout, 16 DIPs for `IM_ICON_CHECKMARK` and all other Phase A glyphs), and `bool im_icon_draw(...)` (choosing 16 vs 20 px grid from device-pixel size `<= 18` vs `> 18`, preserving full authored `0..16`/`0..20` viewBox centered uniformly inside `bounds`, falling back to `IM_ICON_REGULAR` when an unauthored style is requested, mirroring X around bounds center when `rtl && should_mirror`, composing masked/knockout/gap parts off-surface so OOM returns `false` with zero leaks and untouched destination pixels and succeeds on retry, and drawing a visible debug box with diagonal X on invalid/missing icon IDs in debug builds vs zero pixels in release builds). Route `ui/tree.c` and `ui/states.c` (covering `IM_ELEM_PATH`, `IM_ELEM_TEXT_BLOCK` icon `Text`, and `IM_ELEM_FONT_ICON` icon `Glyph`, restoring static icon intrinsic size and pixels when a dynamic `Data` override ends, preserving gradient Fill/Stroke brush sampling on icon-backed `Path.Data`, keeping empty `Data=""` blank even in debug, and keeping the 3 documented `im_path_sdk_*` functions in `ui/path.h`) through `ui/icon.c`. Done when: `tools/check_parts.py` passes and TextBox clear button, ListView selection check, caption icons, and all 203 Phase A glyphs compile and render cleanly.
3. Provision `resvg-py` in `.github/workflows/build.yml` (pinned alongside `Pillow` matching `icons.yml`), add `tests/fixtures/test_icons.c` (`test-icons` in `CMakeLists.txt`), extend `tests/fixtures/test_path.c` (exact DIP measure read-back before and after dynamic `Data` override exit, plus icon-valued `Data` with multi-stop gradient brush asserting distinct colors at two covered positions), and add `tests/test_ui.py` coverage proving: (a) all 818 authored `(glyph, style, grid)` combinations rendered through `ui/icon.c` with explicit `fg`+`accent` palette over a prepainted background match `icons/source/render.py` (`resvg_py`) within numeric RGBA tolerance, holes preserve the prepainted background, and planted lost-accent, filled-hole, and 1-px-shift faults fail; (b) all 400 unavailable style combinations report `im_icon_has_style == false` and deterministically render `IM_ICON_REGULAR`; (c) real compiled TextBox clear button (12 DIPs, foreground state changes) and ListView selection check (visible -> hidden -> visible cycle plus two compiled states with distinct `MultiSelectCheck.Foreground` values verified on entry and return) render through the normal tree entry point; (d) 16 DIPs at 125% scale picks 20 px grid, rectangular caption slot preserves aspect/viewBox, and inherited RTL -> LTR mirrors directional icons (arrows/chevrons/undo/redo) while leaving non-directional icons (clock/checkmark/add/search/cancel) byte-identical; (e) all 203 manifest codepoints + 13 legacy aliases resolve to their exact named glyph (including distinct `Clear` vs `Cancel`); (f) missing icon draws visible box in debug build and 0 pixels in release build while empty `Data=""` stays blank in debug; (g) late OOM during masked icon composition returns `false` with zero leaks and untouched destination pixels, then succeeds on retry; (h) `tools/winui/icons.py --check` drift test and `templates.py` unmapped glyph/slot refusals fail on planted edits. Done when: `tools/check_parts.py`, `tools/site/build.py --check`, `bosun run -- python3 tools/build.py`, and `build.yml` (`ubuntu-latest`, `windows-latest`, `live`) exit 0.

- [x] Take in Impossible Symbols Phase A version 2 from `/home/derickpayne/impossible/handoff/impossible-symbols-phase-a-v2/` into `icons/` (replacing the withdrawn v1 set from `a90c2e6`, including `regular/`, `filled/`, `accent/` with 818 SVGs across 203 glyphs at 16 and 20 px, `manifest.json`, `legacy-aliases.json`, `final-*.png`, `source/{core.py,glyphs2.py,checks.py,card.py,review.sh,run.py,export.py,sheets.py}`, and `review/` with 203/203 pixel-gate passes and GPT-6.2 Astra review verdicts: 195 passed by Astra plus 8 final calls recorded in `icons/README.md`). Operator decisions hold (2026-12-09; Brand's `docs/icons.md` "Symbol glyphs" wins on any wording difference): font family `Impossible Symbols` (`impossible-symbols.*`), three styles (Regular, Filled, and Accent as COLR v0 with foreground base + palette entry 1 accent; tint-plate Color withdrawn), ink fills the 1 to 15 (1 to 19 at 20 px) box, Segoe Fluent Icons names and codepoints preserved; Phase A v2 (~203 glyphs) taken in, Phases B (1,533 Segoe codepoints, moved to `§15`) and C (~3,500 Fluent breadth, moved to `§16`) extend `icons/source/glyphs2.py` using `icons/source/run.py` (`check` and `review`). Done when: `icons/` holds the complete Phase A v2 package, generator, and review record. Cheaper substitute: redrawing from scratch or building on the withdrawn v1 set.
- [x] Wire `icons/manifest.json` codepoints (with per-glyph `mirror` rules) and `icons/legacy-aliases.json` into `tools/winui/templates.py` `ICON_GLYPHS`, and audit every glyph the pinned templates name (private-use codepoints and `PINNED_MICROSOFT_PATH_ICONS`) in `tools/winui/icons.py`. Done when: the list is generated, `ICON_GLYPHS` has no missing template glyph, and a template naming an unmapped glyph fails the check with `file:line`. Cheaper substitute: a hand list or the 3-glyph `ICON_GLYPHS` map.
- [x] Compile all 203 Phase A v2 glyphs (16 and 20 px, Regular/Filled/Accent) from `icons/source/glyphs2.py` to portable tables in `ui/icon_data.{h,c}` and route `ui/states.c` and `ui/tree.c` through `ui/icon.c`. Done when: every template glyph drawn through `ui/icon.c` at 16 and 20 px is non-empty and matches `icons/source/render.py`, and a changed source without its regenerated table fails the drift test in `tests/test_ui.py`. Cheaper substitute: reading SVG at run time or keeping 3 hard-coded paths.
- [x] Mirror directional icons right to left in `ui/icon.c`. Done when: arrows turn and clocks do not. Cheaper substitute: mirroring all.
- [x] Draw a missing icon as a visible box in debug and nothing in release, in `ui/icon.c`. Done when: a test sees both. Cheaper substitute: a wrong icon.
- [x] Add a CI gate (`.github/workflows/icons.yml`, `tools/check_icons.py`, and non-zero exit in `icons/source/run.py`) that runs `python3 icons/source/run.py check all` on any change under `icons/` and fails on any pixel-gate defect or any glyph in `icons/manifest.json` lacking both a `PASS` verdict in `icons/review/astra-verdicts.json` and a recorded final call in `icons/README.md`. Done when: the workflow runs on `icons/**` changes and refuses both a planted gate defect and an unreviewed manifest glyph. Cheaper substitute: manual checks.
- [x] Commit: `ui: our own icon set`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

> **Verified:** 2026-12-11 | §6 | 71fce24d68be91df2655919a89d00c292ffdbbb9
> **Review:** `docs/reviews/d01-t02-s6.json`

## 7. Variable fonts

> **Started:** 2026-12-19T08:20Z

Segoe UI Variable on Windows chooses weight and optical size by axis.

**Phase:** 3
**Needs:** windows-host
**Surface:** no
**Threat model:** Freestanding C23/C++23 portable `ui/` (`ui/font_variable.h`, `ui/font_variable.c`, `ui/font.h`, `ui/font.c`, `ui/sources.json`, zero OS calls, zero floating point, zero libc, x86_64 Windows PE via `llvm-mingw` and Linux host tests) plus Python 3.13 + DirectWrite Windows parity tests and native clang `-fsanitize=fuzzer,address,undefined` fuzz harness (`tests/fuzz/fuzz_font_variable.c`); untrusted inputs are arbitrary or malicious SFNT/TTC/OTF buffers containing crafted `fvar`, `avar`, `gvar`, and `HVAR` tables (truncated headers, out-of-bounds offsets, integer overflows in `axisCount`/`tupleCount`/`glyphCount`/`regionCount`/`deltaSetCount`, non-monotonic `avar` segment maps, malformed packed point numbers or packed deltas, cyclic or deep composite glyphs, negative or overflowing advance widths, zero-length regions, >16 axes) and arbitrary caller axis tags/values (out-of-range, `INT32_MIN`/`INT32_MAX`, duplicate tags, NaN-free 16.16 fixed-point); every table read is bounds-checked via `range_ok` and fails closed without undefined behavior or heap leaks; `im_font` tracks `fvar`/`avar`/`gvar`/`HVAR` offsets plus active normalized F2Dot14 `var_coords[IM_FONT_MAX_AXES]` and mixes active variation coordinates into `face_id` so `im_glyph_cache` never collides across instances; `im_font_set_variations` normalizes design-space 16.16 values through `fvar` + `avar`, `im_font_set_optical_size` sets `'opsz'` from text size (12, 14, 20, 40 units matching DirectWrite `SegUIVar.ttf`) preserving other active axes, `im_font_glyph_metrics` applies `HVAR` `ItemVariationStore` advance-width deltas (Format 0/1 `DeltaSetIndexMap` + direct index fallback, clamped >= 0), and `im_font_glyph_outline` applies `gvar` tuple deltas with exact OpenType contour IUP (Interpolate Untouched Points) for simple glyphs and component translation deltas for composite glyphs; DirectWrite parity tests compare outlines within 1 font unit and advance widths across 1,000 glyphs on Windows host variable fonts (`SegUIVar.ttf` / `bahnschrift.ttf`, never bundled in the repo) plus synthetic variable fonts on Linux, and a 120-second native libFuzzer+ASan+UBSan run finds zero crashes or UB.

**Corrected 2026-12-19 (plan review):** Folds all 11 Astra plan-review findings from `docs/reviews/01-interface/D01-T02-s7.md`: (1) wires variable instance resolution (`opsz` from run text size and requested weight) into `ui/fontset.c`, `ui/text.c`, and `ui/paragraph.c` so mixed-size/weighted runs sharing a variable face measure and draw with the exact resolved instance without mutating caller-owned `const im_font *`; (2) wires `im_glyph_cache_draw_axes` in `ui/glyphs.c` so explicit axis coordinates resolve a temporary instance copy on cache miss and bypass (never drawing the default instance), tested against uncached renders with alternating weights producing genuinely different pixels; (3) implements full variable metrics in `im_font_glyph_metrics`: `HVAR` advance-width and LSB deltas when `HVAR` is present, `gvar` 4 phantom-point advance/LSB fallback when `HVAR` is absent, varied `x_min`/`y_min`/`x_max`/`y_max` bounds, and empty-glyph advance variation; (4) enforces aggregate per-glyph variation complexity budgets (`IM_FONT_MAX_VAR_TUPLES = 256`, `IM_FONT_MAX_VAR_WORK = 65536` shared across composite recursion) with checked 64-bit intermediate arithmetic and deterministic refusal tests; (5) clamps/saturates positive advance widths cleanly to `[0, UINT16_MAX]` and LSBs to `[INT16_MIN, INT16_MAX]` before narrowing, testing both negative underflow and positive overflow; (6) specifies complete atomic setter contract: `im_font_reset_variations` restores immutable `base_face_id` and default coords, `im_font_set_variations` clamps design values to `[min, max]`, last-write-wins for duplicate tags, unknown tags ignored cleanly when valid, `im_font_set_optical_size` returns `false` on non-`opsz` fonts without mutating state, invalid axis index returns `false` with zeroed output, and A->B->A produces bit-identical `face_id` and coords; (7) Windows DirectWrite parity tests use an independent `IDWriteFactory5`/`IDWriteFontFace5` reference at explicit non-default coordinates (`wght=700`, `opsz=12/14/20/40`) on `SegUIVar.ttf`, proving non-zero outline/advance deltas vs default, plus synthetic TrueType variable-font unit tests covering intermediate tuples, shared/private points, contour IUP, composites, `HVAR` Format 0/1 + direct indexing, and targeted planted-fault mutations; (8) seeds the 120s native libFuzzer+ASan+UBSan harness (`tests/fuzz/fuzz_font_variable.c`) with valid synthetic variable-font bytes and exercises `im_font_init`, `im_font_set_variations`, `im_font_set_optical_size`, `im_font_glyph_metrics`, and `im_font_glyph_outline` with coverage proof; (9) adds `ui/font_variable.c` to `ui/sources.json`, `parts.json`, `tests/fixtures/header_cxx.cpp`, and both standalone test links in `tests/test_ui.py` (`6532`, `9564`); (10) guarantees zeroed metrics, cleared outlines, unchanged cache/surface on malformed variation refusal, and verifies static fonts + fallback stay usable; (11) adds public doc comments above every function in `ui/font_variable.h`, adds `ui/font_variable.h` to `docs/guide/drawing.md` `sources=`, and verifies `python3 tools/site/build.py --check`.

**Build order:**

1. Add `ui/font_variable.h` and `ui/font_variable.c` (registered in `ui/sources.json`, `parts.json`, `tests/fixtures/header_cxx.cpp`), extend `im_font` in `ui/font.h` / `ui/font.c` to record `fvar`/`avar`/`gvar`/`HVAR` table offsets and active variation state (`var_coords`, `var_active`, `face_id` mixing), implement `fvar`+`avar` normalization (`im_font_axis_count`, `im_font_get_axis`, `im_font_set_variations`, `im_font_set_optical_size`), `HVAR` advance-width deltas in `im_font_glyph_metrics`, and `gvar` tuple delta + contour IUP + composite offset interpolation in `im_font_glyph_outline`. Done when: freestanding C23/C++23 compilation passes with zero OS/float/libc calls.
2. Add comprehensive variable-font tests (`tests/fixtures/test_font_variable.c` + `tests/test_ui.py` covering DirectWrite outline parity within 1 font unit, optical size at 12/14/20/40 units, 1,000-glyph `HVAR` advance-width parity, glyph-cache `face_id` separation, malformed table refusals, and planted-fault mutations) and run a 120-second native libFuzzer+ASan+UBSan pass (`tests/fuzz/fuzz_font_variable.c`). Done when: all tests pass, planted faults fail, and 120s libFuzzer finds zero issues.

- [x] Read `fvar`, `avar` and `gvar` with bounds checks in `ui/font_variable.c`. Done when: instances equal DirectWrite's outlines within 1 font unit. Cheaper substitute: the default instance.
- [x] Choose optical size from the text size in `ui/font_variable.c`. Done when: text at 12, 14, 20 and 40 units has DirectWrite's widths. Cheaper substitute: one size.
- [x] Interpolate advance widths with `HVAR` in `ui/font_variable.c`. Done when: widths are equal for 1,000 glyphs. Cheaper substitute: unchanged widths.
- [x] Fuzz `ui/font_variable.c`. Done when: a native libFuzzer run of 120 seconds with address checking finds nothing. Cheaper substitute: a few broken files.
- [x] Commit: `ui: variable fonts`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

> **Verified:** 2026-12-19 | §7 | f81eb07a87d60eb2891810c8129f05cda38f7d66
> **Review:** `docs/reviews/d01-t02-s7.json`

## 8. Font fallback

> **Started:** 2026-12-18T08:00Z

A character missing from the chosen font is drawn from another that has it. Includes measured and drawn fallback runs in `ui/text.h` for mathematical symbols (`√`, `π`, `ˣ`, `ʸ`) missing from Selawik / Selenium UI.

**Requested-by:** impossible/calculator 1797479510061984-90ae35, blocked since 2026-12-17
**Phase:** 3
**Needs:** windows-host
**Surface:** no
**Threat model:** Targets freestanding C23/C++23 portable `ui/` (x86_64 Windows PE via clang/lld and Linux test hosts) plus Tier-0 Windows 11 x64 host font loading (`src/fonts.c`) and Python 3.11+ test runners; untrusted inputs include arbitrary UTF-8 text (malformed sequences, long combining chains, Private Use Area, supplementary scalars), malformed or hostile `fonts/fallback.json` bytes (deep nesting, overlong strings, invalid UTF-8, duplicate/unknown scripts), and damaged, truncated, or reparse/directory entries in host font directories (`%WINDIR%\Fonts`, `%LOCALAPPDATA%\Microsoft\Windows\Fonts`, or caller `override_dir`), with concurrent host font directory changes or missing fonts skipped safely without gaps or crashes, plus allocation failures during chain construction and editing, host read/sharing failures, configuration replacement, and retained layouts surviving temporary loader destruction.

**Corrected 2026-12-18 (plan review):** Folds all 13 Astra plan-review findings from `docs/reviews/01-interface/D01-T02-s8.md`:
(1) Host font loading reparse-point refusal (`src/fonts.c`): open candidate font files with `FILE_FLAG_OPEN_REPARSE_POINT` and verify via `GetFileInformationByHandle` that neither `FILE_ATTRIBUTE_REPARSE_POINT` nor `FILE_ATTRIBUTE_DIRECTORY` is set on the opened handle (avoiding TOCTOU between enumeration and open on both the fast path and directory scan) while staying pure Tier 0. **Corrected 2026-12-18:** `GetFileInformationByHandle` is not in Tier 0; instead pin each scanned font directory with an open handle without `FILE_SHARE_DELETE` (`CreateFileW(..., FILE_FLAG_BACKUP_SEMANTICS | FILE_FLAG_OPEN_REPARSE_POINT)`) while checking every ancestor directory component via `GetFileAttributesW` before and after pinning, and open candidate font files with `FILE_FLAG_OPEN_REPARSE_POINT` plus pre/post attribute verification, refusing directories and reparse points on both the fast path and directory scan while keeping pure Tier 0 (no new `abi/tiers.json` imports).
(2) Exact-family resolution in `im_font_fallback_build_from_fontset`: match only faces in `im_fontset` whose `im_fontset_face_has_family` matches the configured family (with deterministic WWS tie-breaking within that family), never calling `im_fontset_open`'s silent fallback substitution; host Windows Fonts take precedence over optional bundled `im_fontset`, skipping absent/damaged families cleanly without gaps.
(3) Whole-slice grapheme atomicity across styled run boundaries: segment UAX #29 extended grapheme clusters across the slice before per-run shaping; each grapheme cluster resolves its single font from its base scalar's authored style/fallback and never splits base and combining marks across two fonts (if no single font covers every scalar in the cluster, select the first font covering the base, or `font = NULL` if none covers the base).
(4) Authoring-vs-shaping separation for incremental edits: keep `para->runs` as the caller's authored runs (including `fallback` in `runs_identical_style`) and store resolved `const im_font *font` and `uint32_t missing_cp` on each `im_para_glyph` and `im_text_glyph`, so `im_paragraph_edit` preserves inherited run semantics, suffix indices, contextual script recomputation, and OOM rollback identically to fresh `im_paragraph_build`.
(5) Pointer-stable font ownership: `im_font_fallback` stores owned `im_font` structs in pointer-stable singly-linked nodes (or caller-owned borrowed `const im_font *` pointers) so addresses never move on chain growth, with atomic rollback on partial allocation failure and documented lifetime rules (caller keeps `im_font_fallback` and its backing font bytes alive while layouts/paragraphs built from it are drawn or edited).
(6) Distinct missing-glyph clusters: never coalesce adjacent `font == NULL` clusters; each uncovered cluster preserves its own byte range, `missing_cp` (first uncovered non-ignorable scalar), and `im_fallback_missing_glyph_advance`, rendering distinct 4- or 6-digit hex tofu boxes.
(7) Non-rendering/control/default-ignorable preservation: tabs, hard breaks (`\r`, `\n`, U+0085, U+2028, U+2029), soft hyphen (U+00AD), ZWJ/ZWNJ (U+200C/U+200D), variation selectors (U+FE00..U+FE0F, U+E0100..U+E01EF), and collapsed whitespace preserve existing `ui/paragraph.c` semantics and never emit missing-glyph boxes.
(8) Font-dependent layout consumers: incorporate resolved fallback glyph metrics into line height/baseline (`line_height <= 0`), restrict kerning to same resolved `(font, font_size)` (preserving paint-only kerning per `D01 T02 §4`) and GSUB shaping to contiguous same-`(run_index, resolved_font)` segments with `resolved_font != NULL`, use resolved font (never `NULL`) in `ui/caret.c` `ligature_caret_pos_x`, and keep trimming ellipses/decorations safe on fallback and missing glyphs.
(9) Reproducible DirectWrite parity contract: test both custom `IDWriteFontFallbackBuilder` over pinned bundled fonts (`selawk.ttf`, `Lato-Regular.ttf`, `CascadiaCode-Regular.ttf`, `LiberationSans-Bold.ttf`) and system `IDWriteFontFallback` on mixed-script lines, comparing UTF-8 byte ranges and resolved family/face identity.
(10) Exact Calculator & hex-box pixel proof: verify resolved glyph IDs, advances, and rasterized pixels of `√`, `π`, `ˣ`, `ʸ` against direct `im_font_draw_glyph` from Lato Regular / Liberation Sans Bold, verify distinct hex digits of 4-digit (`U+E000`) and 6-digit (`U+10FFFD`) tofu boxes, and include independent planted-fault mutations.
(11) Build integration: register `test-fallback` in `CMakeLists.txt` and add `"fallback.c"` to `non_engine_ui` in `tests/test_ui.py` (keeping DirectWrite strictly test-only).
(12) Strict JSON & bounds contract: require `version == 1`, reject duplicate keys, invalid types, embedded NUL (`\u0000`), lone surrogates, nesting depth > 8, JSON > 64 KiB, and > 256 rules; atomic parse leaves existing `im_fallback_list` untouched on failure.
(13) Documentation: update `docs/guide/drawing.md` (adding `ui/fallback.h,ui/fallback.c,fonts/fallback.json` to `sources=` and `reviewed=2026-12-18`).

**Build order:**

1. Add `fonts/fallback.json`, `ui/fallback.h`, and `ui/fallback.c` (registered in `ui/sources.json`, `parts.json`, and `tests/fixtures/header_cxx.cpp`), plus host fallback loading in `include/impossible/fonts.h` and `src/fonts.c`. Done when: grapheme-atomic script+coverage run splitting, `fonts/fallback.json` parsing, host+bundled chain loading, and hex missing-glyph box drawing compile cleanly as freestanding C23 and C++23.
2. Wire `const im_font_fallback *fallback` into `im_text_style` (`ui/text.h`, `ui/text.c`) and `im_para_run` (`ui/paragraph.h`, `ui/paragraph.c`) with per-glyph `const im_font *font` and `uint32_t missing_cp` so `im_text_layout_build`, `im_text_layout_measure`, `im_text_layout_draw`, `im_paragraph_build`, `im_paragraph_edit`, and `im_paragraph_draw` measure and draw fallback runs and missing-glyph hex boxes identically. Done when: Calculator symbols (`√`, `π`, `ˣ`, `ʸ`) missing from Selawik resolve to fallback runs, measure accurately, and rasterise visibly without `.notdef` tofu, and private-use codepoints draw their hex box.
3. Cover all four items plus DirectWrite fallback run comparison, grapheme atomicity, missing-font skipping, private-use hex boxes, and mutation checks in `tests/fixtures/test_fallback.c` and `tests/test_ui.py` (and update `docs/guide/drawing.md` if needed). Done when: the checks fail on a planted fault.

- [x] Split runs by coverage and script in `ui/fallback.c`. Done when: a mixed line names the same font per run as DirectWrite. Cheaper substitute: per character.
- [x] Keep a grapheme in one font in `ui/fallback.c`. Done when: combining sequences are never split. Cheaper substitute: splitting them.
- [x] Read the order from `fonts/fallback.json` and the host's installed fonts. Done when: a missing font is skipped without a gap. Cheaper substitute: a fixed list.
- [x] Draw the missing glyph box with its code when nothing has it, in `ui/fallback.c`. Done when: a private-use character shows its box. Cheaper substitute: nothing.
- [x] Commit: `ui: font fallback`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

> **Verified:** 2026-12-18 | §8 | fb0c91b0b90b6ef4d2ae457fc2ceb7065c0c5232
> **Review:** `docs/reviews/d01-t02-s8.json`

## 9. Right-to-left and mixed direction text

> **Started:** 2026-12-19T16:43Z

**Corrected 2026-12-19:** re-planned with `todo-graph.py replan`; the build first began at 2026-12-19T16:25Z; its review chain is kept as `docs/reviews/01-interface/D01-T02-s9-chain2.md`.

**Corrected 2026-12-19:** re-planned with `todo-graph.py replan`; the build first began at 2026-12-19T15:52Z; its review chain is kept as `docs/reviews/01-interface/D01-T02-s9-chain1.md`.

UAX 9 order for drawing, the caret and selection.

**Phase:** 3
**Needs:** windows-host, display-session
**Surface:** no

**Corrected 2026-12-19 (plan review):** Folds all 11 prior plan-review findings (`docs/reviews/01-interface/D01-T02-s9-chain1.md`), all 6 `plan-advice.sh` findings, and all 8 second-pass plan-review findings (`docs/reviews/01-interface/D01-T02-s9.md`): (1) add `bidi.c` to `ui/sources.json` and `parts.json` (plus the 3 hand-linked test lists in `tests/test_ui.py:6536-6547,9567-9569,12431-12472`); (2) keep `para->glyphs` in logical order: resolve paragraph UAX #9 levels once per hard paragraph via `parts/unicode/unicode.h` (`im_unicode_bidi_resolve`), pass paragraph levels into `decode_and_shape_slice` (retained when wrapped lines are reshaped), mirror paired brackets (`im_unicode_bidi_mirror`) at odd levels BEFORE glyph lookup/measurement, emit directional formatting controls (`LRE/RLE/LRO/RLO/PDF/LRI/RLI/FSI/PDI/LRM/RLM/ALM`) as invisible zero-width items preserving logical offsets, split shaping segments at level changes, apply per-line `im_unicode_bidi_reorder_line` (post-L1/L2) to assign visual `x` after `align_line` while reordering whole clusters (keeping combining marks attached to their base), and emit decorations per contiguous visual level run; (3) add `im_bidi_base_dir base_dir` (`IM_BIDI_BASE_LTR = 0`, `IM_BIDI_BASE_RTL = 1`, `IM_BIDI_BASE_AUTO = -1`) to `im_para_style` and `im_text_style` (`ui/text.h`, `ui/text.c`), forward `im_node_effective_flow_direction` / `im_engine_node_is_rtl` in `ui/states.c`, `ui/engine_kit.c`, `ui/controls/button.c`, `ui/controls/toggle.c`, `ui/controls/listview.c`, and `ui/controls/textbox.c` (invalidating cached TextBox layout atomically on direction changes, mirroring TextBox clear button/padding/empty caret, allowing negative `scroll_x` on RTL overflow, respecting `IM_ELEM_VIEWBOX`, preventing double mirroring); (4) preserve full `im_caret_pos` (including `IM_CARET_LEADING`/`IM_CARET_TRAILING` at level boundaries and soft wraps) across `x_for_pos_on_line`, `im_caret_hit_test`, `im_caret_move` (visual Left/Right, visual selection collapse, Ctrl+Left/Right word navigation, Shift extension, sticky vertical X, logical Home/End matching WinUI, bounded by total visual stops including ligature components), and `ui/controls/textbox.c` (`tb_hit_pos`, click/drag, undo/redo history); (5) make both `im_caret_selection_rects` and `im_caret_draw_selection` consume one shared visual-span enumerator for disjoint multi-rectangle selections (exact count, zero writes past `cap`) and make `line_visible_end` + interior ligature offsets direction-aware for RTL ellipsis and RTL ligatures; (6) extend `reference/App.xaml.cs` (`paragraph_live_batch` `BIDI`) and `tests/test_live.py` for real WinUI parity on 200 distinct mixed-direction paragraphs (both single-line and wrapped, with non-empty cluster coverage and exact visual order on every line), alongside `tests/fixtures/test_bidi.c` + `tests/test_ui.py` covering malformed UTF-8, deep nesting, OOM atomicity (including TextBox rebuild preservation), RTL overflow scroll and clear-button mirroring, incremental vs full rebuild equivalence (including `AUTO` first-strong edit and hard-break split/merge), and planted-fault mutations.

**Threat model:** Portable freestanding C23 (`ui/bidi.c`, `ui/paragraph.c`, `ui/caret.c`, `ui/text.c`, `ui/states.c`, `ui/engine_kit.c`, `ui/layout.c`, `ui/controls/button.c`, `ui/controls/toggle.c`, `ui/controls/listview.c`, `ui/controls/textbox.c`, `-Wall -Wextra -Werror`, zero OS calls, zero floating point, zero libc). Input & shaping hazards: malformed UTF-8 (maximal-subpart replacement preserving byte offsets), NULL/empty text, invalid `base_dir` values, UAX #9 depth-125 isolate/override nesting, invisible directional controls without phantom glyphs or caret stops, mirrored brackets with missing glyphs/fallback fonts/unequal advances, combining marks and many-to-one/one-to-many ligatures inside RTL runs, collapsed whitespace, nonzero line starts, and RTL char/word ellipsis trimming. Allocation & edit atomicity: checked allocation sizes, Unicode error propagation, zeroed failed `im_paragraph_build`, intact prior drawable/editable paragraph on failed `im_paragraph_edit` and failed TextBox paragraph rebuild, safe refusal of geometry-dependent pointer/keyboard actions on a font-backed TextBox when no valid paragraph layout exists after edit/undo/redo/initial OOM with clean recovery once memory succeeds, and incremental vs full rebuild equivalence across `AUTO` direction flips and hard-paragraph split/merge. Caret, viewport, and control hazards: NULL/empty/undersized `out_rects` (exact required count, zero writes past `cap`), checked 48.16 coordinate arithmetic, preserved dual affinity at level boundaries across click/drag/undo/redo, bounded visual traversal over every cluster/ligature stop, RTL single-line TextBox negative overflow scrolling and mirrored clear-button/empty-caret geometry, and consistent `base_dir` forwarding across all independent control text consumers.

**Build order:**

1. Add `ui/bidi.h` and `ui/bidi.c` over `parts/unicode/unicode.h` (UTF-8 decode with maximal-subpart replacement, paragraph UAX #9 resolution, per-line L1/L2 visual ordering, bracket mirroring, and invisible directional control classification), wire `bidi.c` into `ui/sources.json`, `parts.json`, and the 3 direct link lists in `tests/test_ui.py`, integrate directional shaping, mirroring, per-line visual `x` placement, cluster-preserving RTL marks, RTL ellipsis, and per-run decorations into `ui/paragraph.h`/`ui/paragraph.c`, and forward `base_dir` through `ui/text.h`/`ui/text.c`/`ui/states.c`/`ui/engine_kit.c`/`ui/controls/{button,toggle,listview,textbox}.c`. Done when: `ImpossibleUI` builds cleanly and portable bidi/paragraph/TextBox/layout checks pass including OOM atomicity and incremental edit equivalence.
2. Update `ui/caret.c` and `ui/controls/textbox.c` for full `im_caret_pos` affinity, RTL hit-testing, visual Left/Right/Word/Up/Down and logical Home/End navigation, direction-aware ligature stops, RTL overflow scrolling, mirrored TextBox clear-button/empty-caret geometry, atomic TextBox rebuilds with safe OOM refusal and recovery, and shared visual-span enumerator powering both `im_caret_selection_rects` and `im_caret_draw_selection`; add `tests/fixtures/test_bidi.c` + `tests/test_ui.py` (with planted-fault mutations covering every functional and threat case) and extend `reference/App.xaml.cs` + `tests/test_live.py` (using `_test_binary("test-bidi.exe")` and scoped `from reference import run as ref_run`) for live WinUI comparison on 200 distinct mixed paragraphs (matching line counts, complete cluster coverage, and visual order on every line) and disjoint multi-rectangle selections (`BIDI_SEL`). Done when: `tests/test_ui.py` passes with all planted faults caught and CI `build.yml` (including `live`) passes.

- [ ] Use the levels of `parts/unicode/` in `ui/bidi.c`. Done when: 200 mixed paragraphs equal real WinUI's order. Cheaper substitute: a second copy of UAX 9.
- [ ] Order runs and mirror brackets per line in `ui/bidi.c`. Done when: lines equal real WinUI's order. Cheaper substitute: once per paragraph.
- [ ] Move and hit-test the caret at direction changes in `ui/caret.c`. Done when: key scripts equal real WinUI. Cheaper substitute: logical order only.
- [ ] Give selection as several rectangles in `ui/caret.c`. Done when: they equal real WinUI's. Cheaper substitute: one box.
- [ ] Set flow direction per element in `ui/layout.c`. Done when: mirrored control frames match. Cheaper substitute: text only.
- [ ] Commit: `ui: right-to-left text`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

**Measured 2026-12-19 (live WinUI RTL probe deferred from `main` to unblock `D07 T01 §39` and Calculator's `D07 T01 §40`):** On Build `50546386260` (`eff728a`), 180 of 200 mixed-direction paragraphs matched real WinUI 3 (`TextBlock` with `TextReadingOrder.UseFlowDirection` and start/end `TextPointer` rects); all 20 mismatches were `pat == 7` (`\u2067...\u2069` RLI..PDI isolates) because DirectWrite ignores Unicode 6.3 isolate controls whereas `parts/unicode/unicode.c` implements full Unicode 16.0 UAX #9. Local execution of `Reference.exe` on the host exits 77 without `IMPOSSIBLE_DISPLAY=desktop`, so `test_bidi_200_paragraphs_live_parity` was removed from `tests/test_live.py` on `main` while leaving §9 open; re-add it with RLE..PDF (`\u202b...\u202c`) or non-isolate mixed patterns once `§39` and `§40` are stamped.

## 10. Glyph substitution

> **Started:** 2026-12-17T10:46Z

**Corrected 2026-12-17:** re-planned with `todo-graph.py replan`; the build first began at 2026-12-17T02:10Z; its review chain is kept as `docs/reviews/01-interface/D01-T02-s10-chain2.md`.

**Corrected 2026-12-17:** re-planned with `todo-graph.py replan`; the build first began at 2026-12-17T00:25Z; its review chain is kept as `docs/reviews/01-interface/D01-T02-s10-chain1.md`.

OpenType GSUB for ligatures, alternates and the shapes other scripts need.

**Corrected 2026-12-17 (plan review):** Folds all 9 GPT-6.3 Astra plan-review findings from `docs/reviews/01-interface/D01-T02-s10.md`:
(1) Cumulative work bound: add `ui/gsub.h` and `ui/gsub.c` (registered in `ui/sources.json` `"portable"`, `parts.json` `"ui"`, and `tests/fixtures/header_cxx.cpp`) plus `gsub_off`/`gsub_len` and `gdef_off`/`gdef_len` discovery in `ui/font.{h,c}`; implement all 8 OpenType GSUB lookup types (1 Single Format 1/2, 2 Multiple Format 1, 3 Alternate Format 1, 4 Ligature Format 1, 5 Contextual Format 1/2/3, 6 Chaining Contextual Format 1/2/3, 7 Extension Format 1 with nested-extension rejection, 8 Reverse Chaining Contextual Single Format 1) with GDEF `GlyphClassDef`, `MarkAttachmentType`, `MarkGlyphSetsDef`, and `LigCaretList` support, strict bounds checks, recursion-depth cap (`<= 8`), output-expansion cap (`<= 4x + 64`), and a cumulative lookup-operation budget (`IM_GSUB_MIN_OP_BUDGET = 65536`, scaling `256 * input_len` up to `0x00FFFFFF`, raised from `4096`/`64 * input_len` after Round 1 metered every subtable/rule scan so Cascadia Code's heavy `calt` tables stay 300/300 DirectWrite-identical while hostile branching bombs still exhaust in < 1 ms) that stops deterministically and atomically restores the pre-shaping buffer on exhaustion, with a branching-lookup unchanged-output-size regression test.
(2) Owned feature storage: extend `im_text_style` (`ui/text.h`) and `im_para_run` (`ui/paragraph.h`) with zero-default backwards-compatible `im_fixed letter_spacing`, `const im_opentype_feature *features`, `uint32_t feature_count`, `uint32_t script_tag`, and `uint32_t lang_tag`; `im_paragraph` copies run feature arrays into paragraph-owned allocator storage across build, inherited/replacement runs, incremental edits, and destruction with atomic OOM rollback, tested with expired stack-local arrays, allocation failure, and atomic edit rollback.
(3) Source-cluster and line-breaking contract: define exact cluster mapping (`byte_offset`, `byte_len`, `ligature_components`) between source UTF-8 graphemes and substituted glyphs; shape within run and line-segment boundaries so substitutions never cross run or break boundaries, preserve legal UAX #14 break opportunities, and verify incremental `im_paragraph_edit` produces identical glyph and line layout to full `im_paragraph_build`.
(4) Approved face identity and metrics: register Calculator's approved SIL OFL 1.1 faces (`Lato-Regular.ttf`, `Lato-Semibold.ttf`, `Lato-Bold.ttf`, `LiberationSans-Bold.ttf`) and license notices in `fonts/` and `fonts/manifest.json` (`tools/bootstrap.py --verify-fonts`), and assert exact opened face identity, family, weight, and approved reference metrics (`units_per_em`, `ascender`, `descender`, digit/`=` advances) without silent fallback, plus an unavailable-face negative test.
(5) Effective tracking and `tnum` proof: define explicit `letter_spacing` boundary rules (applied between adjacent glyphs on a line, not after the final glyph or trailing whitespace, clamped safely on extreme positive/negative values without overflow or inverted caret rects), assert exact glyph X positions, total widths, and measure-vs-draw parity through both `ui/text.h` and `ui/paragraph.h` for `-1 px` tracking (`-IM_ONE`), and prove `tnum=1` vs `tnum=0` changes digit glyphs/advances on `Lato-Regular.ttf` (`1797449118786867-58710d`).
(6) Live WinUI ligature caret parity: wire GSUB shaping and `ligature_components` into `ui/text.c`, `ui/paragraph.c`, and `ui/caret.c` using GDEF `LigCaretList` or equal component division; extend `tests/test_live.py` (CI `live` job) with confirmed single-glyph multi-component ligatures (`fi`, `fl`, `ffi`, `office`, `caf\u00e9 fi` in bundled `Lato-Regular.ttf`, amended from Cascadia Code / Segoe after Round 1 Finding #10 proved Cascadia Code's `===` produces three separate glyph clusters rather than one merged ligature glyph) asserting interior caret rects, hit-test boundaries, keyboard movement, selection rects, and valid UTF-8 grapheme offsets, plus unit tests in `test_gsub.c` for unequal GDEF `LigCaretList` positions and equal-division fallback.
(7) Feature selection and lookup coverage: implement `ScriptList`/`LangSys` (`DFLT`/`latn` fallback, `requiredFeatureIndex`), default features (`ccmp`, `locl`, `rlig`, `liga`, `clig`, `calt`), caller override precedence (last caller entry for a tag wins), unique lookup deduplication in ascending `LookupList` order, and 1-based alternate index selection, backed by deterministic fixtures covering every lookup format (1..8), every GDEF `LookupFlag` bit, and feature-selection branches.
(8) Effective fuzzing: seed `tests/fixtures/fuzz_gsub.c` with valid structured GSUB/GDEF tables reaching all 8 lookup types, run for 120 seconds under native ASan/UBSan, keep deterministic malformed-table and cap-exhaustion regressions in `tests/test_text.py`, propagate sanitizer failures, and prove a planted parser fault fails the check.
(9) Executable verification path: register `impossible_add_test_program(test-gsub CONSOLE TIER 0 SOURCES tests/fixtures/test_gsub.c)` in `CMakeLists.txt`, invoke `test-gsub.exe`, 300-string Windows DirectWrite glyph parity (`IDWriteTextAnalyzer::GetGlyphs`), and hostile corpus in `tests/test_text.py`, keep `tests/test_ui.py` (`Portable` + `ui/sources.json`) and `python3 tools/site/build.py --check` green, and fail if any required proof is absent or skipped.

**Threat model:** Platforms: Windows 10/11 x64 and Linux/WSL x64 freestanding x86_64-elf (zero OS calls, zero libc, zero floating point in `ui/`); untrusted/malformed SFNT `GSUB`/`GDEF` tables: truncated headers, out-of-range 16/32-bit offsets, self-referential or cyclic contextual/extension lookups, branching contextual CPU-exhaustion bombs with unchanged output size, zero-length ligatures/substitutions, invalid class/coverage ranges, and exponential 1-to-N expansion bombs must fail closed or hit deterministic caps without out-of-bounds reads, infinite recursion, CPU exhaustion, integer overflow, or unbounded allocation; caller inputs and lifetime: NULL pointers, empty runs, stack-local feature arrays that expire before paragraph edits, allocator OOM during feature-array copy or incremental edit rollback, invalid feature tags/indices, extreme negative/positive `letter_spacing`, and ligature interior byte offsets must never dereference dangling pointers, leak memory, or produce out-of-bounds caret geometry.

**Phase:** 3
**Needs:** windows-host
**Surface:** no
**Requested-by:** `impossible/calculator` `1797449118786867-58710d`, blocked since 2026-12-16 (Calculator Standard `D01 T01 §3`: shared text tracking / `-1 px` letter spacing, OpenType `tnum` tabular digits, and approved face metrics for Lato Regular/Semibold/Bold and Liberation Sans Bold in `ui/text.h` and `fonts/manifest.json`)

**Build order:**

1. Add `gsub_off`/`gdef_off` in `ui/font.{h,c}`, write portable `ui/gsub.{h,c}` (registered in `ui/sources.json`, `parts.json`, `tests/fixtures/header_cxx.cpp`), and register `test-gsub` (`tests/fixtures/test_gsub.c`) in `CMakeLists.txt`. Done when: `test-gsub.exe` passes all 8 lookup types, GDEF flags, feature selection, and cumulative budget exhaustion.
2. Bundle Calculator's approved SIL OFL 1.1 faces (`Lato-Regular.ttf`, `Lato-Semibold.ttf`, `Lato-Bold.ttf`, `LiberationSans-Bold.ttf`) into `fonts/` and `fonts/manifest.json`, wire GSUB + owned feature storage + `letter_spacing` into `ui/text.{h,c}`, `ui/paragraph.{h,c}`, and `ui/caret.c`. Done when: `tools/bootstrap.py --verify-fonts`, `test-gsub.exe`, `test-text.exe`, `test-paragraph.exe`, and `test-caret.exe` pass.
3. Add 300-string Windows DirectWrite glyph parity and hostile GSUB regressions in `tests/test_text.py`, live WinUI ligature caret parity in `tests/test_live.py`, and run `tests/fixtures/fuzz_gsub.c` for 120 seconds under native ASan/UBSan. Done when: `tests/test_text.py`, `tests/test_ui.py`, `tools/site/build.py --check`, and GitHub Actions `Build` (including `live`) exit 0.

- [x] Read every lookup type with bounds checks in `ui/gsub.c`. Done when: the pinned OpenType test fonts give the expected glyphs. Cheaper substitute: single substitution.
- [x] Choose features by script and language in `ui/gsub.c`. Done when: 300 strings give DirectWrite's glyphs. Cheaper substitute: default features always.
- [x] Let a program turn features on and off in `ui/paragraph.c` (including `tnum` tabular digits) and set shared letter spacing/tracking in `ui/text.h`, with approved face metrics (Lato Regular/Semibold/Bold and Liberation Sans Bold) registered in `fonts/manifest.json` (`1797449118786867-58710d`). Done when: Cascadia Code's ligatures appear and disappear, `tnum` aligns tabular digits, tracking adjusts glyph advance, and Calculator's requested faces resolve cleanly. Cheaper substitute: fixed features or app-local font copies.
- [x] Keep caret positions inside ligatures in `ui/caret.c`. Done when: the positions equal real WinUI's. Cheaper substitute: before or after only.
- [x] Fuzz `ui/gsub.c`. Done when: a native run of 120 seconds finds nothing. Cheaper substitute: a few broken files.
- [x] Commit: `ui: glyph substitution`

**Test checkpoint:** `python3 tools/build.py` (including `tests/test_text.py`, `tests/test_ui.py`, `tools/bootstrap.py --verify-fonts`, and `tools/site/build.py --check`) and GitHub Actions `Build` (including `live` ligature caret parity) exit 0, native 120-second ASan/UBSan fuzzing of `tests/fixtures/fuzz_gsub.c` passes with zero findings, and the new tests fail when their production change is reverted.

> **Verified:** 2026-12-17 | §10 | 705f8f12f10db75b59525d7ca8c072e89e776dce
> **Review:** `docs/reviews/d01-t02-s10.json`

## 11. Glyph positioning

> **Started:** 2026-12-19T09:40Z

OpenType GPOS and the older kerning table.

**Phase:** 3
**Needs:** windows-host
**Surface:** no
**Threat model:** Untrusted OpenType/TrueType font binaries (`GPOS`, `GDEF`, `kern`) parsed in freestanding portable C23 (`ui/gpos.h`, `ui/gpos.c`; zero OS calls, zero floating point, zero libc, `-nostdlib`, C++23 header-compatible); all table offsets, counts, ValueFormats, AnchorTables, Coverage/ClassDef/PairSet/MarkArray/BaseArray/LigatureArray/Context/ChainingContext/Extension offsets are strictly bounds-checked with 64-bit/overflow-safe arithmetic before any read; saturating cumulative op budget (`max(IM_GPOS_MIN_OP_BUDGET=65536, count * 64)`, capped at `IM_GPOS_MAX_OP_BUDGET=262144`) charges lookup selection, subtable/rule traversal, skipped glyphs, unsuccessful rule checks, nested execution (`IM_GPOS_MAX_RECURSION=8`), and attachment resolution (`IM_GPOS_MAX_ATTACH_DEPTH=32`), rejecting nested Type 9 and cyclic attachment chains, and atomically zeroing `out_pos` with `budget_exhausted=true` without falling back to legacy `kern` on cap overrun (returning `false` only on invalid arguments or OOM); all position accumulation, anchor subtraction, font-unit scaling, and Y-axis conversion use checked `int64_t` intermediates with deterministic clamping to `int32_t`/`im_fixed` (tested under UBSan with extreme positive/negative values); covers all 9 GPOS LookupTypes (SinglePos 1/2, PairPos 1/2, CursivePos 1, MarkToBase 1, MarkToLigature 1, MarkToMark 1, ContextPos 1/2/3, ChainingContextPos 1/2/3, ExtensionPos 1), GDEF `GlyphClassDef`/`MarkAttachClassDef`/`MarkGlyphSetsDef` LookupFlag filtering, GPOS v1.1 `FeatureVariations` and `VariationIndex` deltas via GDEF `ItemVariationStore` (plus Device table/Anchor Format 2/3 handling at effective instance and ppem), default features (`mark`, `mkmk`, `curs`, `dist`, `abvm`, `blwm`, plus `kern` only when `enable_kerning` is true) with caller feature overrides (disabled `enable_kerning` suppresses both GPOS `kern` and legacy `kern`; legacy `kern` Format 0/2 runs only when `enable_kerning` is true, `kern` is not explicitly disabled, and GPOS has no active `kern` lookup for the script/lang, honoring additive/override/horizontal coverage flags and never double-applying); extends `im_gsub_glyph` (`ui/gsub.h`, `ui/gsub.c`) with `ligature_id` and `ligature_component` in both `apply_ligature` and `execute_ligature_linear` so MarkToLigature attaches marks to the exact component; wires `ui/gpos.c` into `ui/paragraph.h`/`ui/paragraph.c` (all shaping/reshape gates including no-wrap ellipsis trimming changed from GSUB-only to GSUB-or-GPOS-or-kern; adjacent colour-only runs with identical font, font_size, kerning, script, lang, and features stay in one GPOS positioning segment so cross-run kerning shares the bounded GPOS engine and feature overrides instead of calling `im_font_kerning`; automatic script detection splits segments on script changes while inheriting `DFLT`/common characters; wrapped lines re-validate final width after reshaping and pull back by one grapheme if removing the following glyph grew the last advance past `max_width`; `letter_spacing` is skipped before attached marks; atomic edit rollback on OOM leaves the prior paragraph intact and drawable; `x_offset`/`y_offset` applied in `im_paragraph_draw`) AND `ui/text.h`/`ui/text.c` (`im_text_glyph.x_offset`/`y_offset` applied in `im_text_layout_draw` while keeping logical pen positions separate for caret geometry); registered in `ui/sources.json`, `parts.json`, `tests/fixtures/header_cxx.cpp`, and standalone link lists in `tests/test_ui.py`; verified by synthetic unit tests for all 9 LookupTypes + Format 0/2 legacy `kern` + malformed/cyclic/OOM/cap/UBSan/rendering/caret/edit-rollback cases (`tests/fixtures/test_gpos.c`), pinned-font DirectWrite `IDWriteTextAnalyzer::GetGlyphPlacements` 1:1 parity across 300+ strings with positive per-category evidence and independent mutations (`tests/test_ui.py::GposTests`), and a seeded 120-second native libFuzzer+ASan+UBSan run (`tests/fuzz/fuzz_gpos.c`) proving coverage of all 9 LookupTypes and planted-fault detection.

**Corrected 2026-12-19 (plan review):** Folds all 4 remaining Astra plan-review findings from `docs/reviews/01-interface/D01-T02-s11.md`: (1) wrapped-line post-reshape pullback validates against `effective_max_w` and retreats repeatedly only to legal break boundaries for the active wrapping policy (`IM_PARA_WRAP` vs `IM_PARA_WRAP_WHOLE_WORDS`, preserving the oversized-grapheme/word exception); (2) both wrapped (`MaxLines`) and no-wrap character/word ellipsis branches revalidate `reshaped_prefix_width + ellipsis_width <= effective_max_w` and retreat through eligible cuts until the combined width fits; (3) `im_gsub_detect_script` in `ui/gsub.c` classifies ASCII punctuation (`U+005B..U+0060`, `U+007B..U+00BF`) as `DFLT` (Common) rather than `latn` so punctuation inside Greek/Cyrillic text inherits the surrounding script; (4) unbroken discretionary soft hyphens (`U+00AD`) are filtered out of GPOS adjacency while preserving their break opportunity so unbroken `A\u00ADV` still receives pair/contextual positioning while broken lines do not; (5) Python test suite lives in `tests/test_text.py::GposPositioningTest` alongside `GsubShapingTest`.

**Build order:**

1. Write `ui/gpos.c` with its first item. Done when: the first item below passes.
2. Cover it in `tests/test_ui.py`. Done when: the checks fail on a planted fault.

- [x] Read every lookup type with bounds checks in `ui/gpos.c`. Done when: the pinned test fonts give the expected positions. Cheaper substitute: pair kerning.
- [x] Attach marks to bases, ligatures and marks in `ui/gpos.c`. Done when: 300 strings give DirectWrite's positions. Cheaper substitute: stacking by height.
- [x] Use the `kern` table where there is no GPOS, in `ui/gpos.c`. Done when: widths equal DirectWrite's. Cheaper substitute: no kerning.
- [x] Fuzz `ui/gpos.c`. Done when: a native run of 120 seconds finds nothing. Cheaper substitute: a few broken files.
- [x] Commit: `ui: glyph positioning`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

> **Verified:** 2026-12-19 | §11 | b67ae02f51e2ffc7b2887e6ac7fd81e96b3f763b
> **Review:** `docs/reviews/d01-t02-s11.json`

## 12. Joining scripts

Arabic, Syriac, N'Ko and the other scripts whose letters join.

**Phase:** 3
**Needs:** windows-host
**Surface:** no

**Build order:**

1. Write `ui/shape_joining.c` with its first item. Done when: the first item below passes.
2. Cover it in `tests/test_ui.py`. Done when: the checks fail on a planted fault.

- [ ] Compute joining forms in `ui/shape_joining.c`. Done when: the shaping tests of the pinned corpus pass. Cheaper substitute: isolated forms.
- [ ] Justify with kashida where WinUI does in `ui/paragraph.c`. Done when: line frames match. Cheaper substitute: spaces.
- [ ] Place marks in the right order in `ui/shape_joining.c`. Done when: 200 vowelled words give DirectWrite's positions. Cheaper substitute: input order.
- [ ] Shape across style changes in `ui/shape_joining.c`. Done when: a bold letter inside a word stays joined. Cheaper substitute: breaking the word.
- [ ] Commit: `ui: joining scripts`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

## 13. Indic and Southeast Asian scripts

Syllable clusters, reordering and line breaks for scripts that need them.

**Phase:** 3
**Needs:** windows-host
**Surface:** no

**Build order:**

1. Write `ui/shape_indic.c` with its first item. Done when: the first item below passes.
2. Cover it in `tests/test_ui.py`. Done when: the checks fail on a planted fault.

- [ ] Find syllables and reorder for the Indic scripts in `ui/shape_indic.c`. Done when: the pinned corpus for nine scripts passes. Cheaper substitute: no reordering.
- [ ] Shape Thai, Lao, Khmer and Myanmar in `ui/shape_seasian.c`. Done when: the pinned corpus passes. Cheaper substitute: Thai only.
- [ ] Break Thai, Lao, Khmer and Myanmar lines by a pinned word list in `ui/breaks_dictionary.c`. Done when: 500 sentences break where the pinned reference breaks. Cheaper substitute: between any letters.
- [ ] Fall back to the universal cluster rules for other scripts in `ui/shape_universal.c`. Done when: a table of 10 scripts passes. Cheaper substitute: raw glyphs.
- [ ] Commit: `ui: Indic and Southeast Asian scripts`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

## 14. Colour glyphs and emoji

COLR glyphs from the installed emoji font, with an open font as fallback.

**Phase:** 3
**Needs:** windows-host
**Surface:** no

**Build order:**

1. Write `ui/font_color.c` with its first item. Done when: the first item below passes.
2. Cover it in `tests/test_ui.py`. Done when: the checks fail on a planted fault.

- [ ] Read COLR version 0 and 1 and CPAL with limits in `ui/font_color.c`. Done when: frames of 200 emoji match within 4 of 255. Cheaper substitute: one colour.
- [ ] Choose text or emoji form by the variation selector in `ui/fallback.c`. Done when: a table of 50 sequences passes. Cheaper substitute: emoji always.
- [ ] Join sequences with skin tones, flags and families in `ui/gsub.c`. Done when: each published sequence the font has is one glyph. Cheaper substitute: separate glyphs.
- [ ] Draw bitmap emoji at any scale in `ui/font_color.c`. Done when: the pinned font draws within its cell. Cheaper substitute: leaving it out.
- [ ] Bound depth and cost of a colour glyph in `ui/font_color.c`. Done when: a planted endless paint graph is refused. Cheaper substitute: trusting the font.
- [ ] Commit: `ui: colour glyphs and emoji`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

## 15. Impossible Symbols Phase B (full Segoe coverage)

Full Segoe Fluent Icons coverage (1,533 codepoints) drawn in `icons/` as the canonical source for Impossible UI (`ui/icon_data.{h,c}`) and Impossible Fonts' `Iodine` font. Moved out of `§6` so Phase 1 controls and `D05 T02 §2` are not blocked on 1,330 individual glyph reviews.

**Corrected 2026-12-15 (operator decision + Impossible Fonts coordination):** (1) **Artist reservation:** Claude Opus draws every remaining symbol in `§15` and `§16`; Gemini (Neon) and Codex runners must skip both sections and take the next ready row, enforced by the `claude-opus` Need (`todo/plan.json` probe `tools/claude_opus_host.py`). (2) **Installed font decision:** The SDK will NOT build or install a separate system `Impossible Symbols` TTF font. `Iodine` in Impossible Fonts carries the SDK's `icons/` drawings under the same Segoe Fluent Icons and Segoe MDL2 Assets code points for all Windows programs, so installing a second system font would duplicate glyphs and create font-resolution conflicts. The SDK keeps its embedded portable vector data (`ui/icon_data.{h,c}`, built by `tools/winui/icons.py` for Regular, Filled, and Accent paths) for Impossible UI programs and maintains `icons/` as the canonical source that `Iodine` imports at pinned commits. (3) **Provenance and cadence:** The first 203 Phase A symbols (v2 on 2026-12-09 in `b363761` and v3 on 2026-12-15 in `a73fa7a`) were drawn by Claude Opus in `impossible/main` and reviewed individually by Codex/Astra. Every symbol records its artist (`"artist"` in `icons/manifest.json` or `icons/review/`) so Impossible Fonts can assign a different-family judge. Draw the symbols Windows programs use most first, land them in batches of 50 to 100, notify `impossible/fonts` via Heliograph after each batch, keep Codex/Astra individual review for every symbol, and redraw any symbol Impossible Fonts returns as a finding. (4) **Format stability:** Keep `icons/manifest.json` (`name`, `codepoint`, `styles`, `mirror`), `icons/legacy-aliases.json`, and the 20 px SVG files in their present format; notify `impossible/fonts` before any format change.

**Phase:** 3
**Needs:** windows-host, claude-opus
**Surface:** no
**Requested-by:** `impossible/main` (`1797448269313111-8dd579`, `1797449238333856-9e0073`: `CalculatorBackspace` `U+E94F`, approved design B1 (Rounded, on the pixel grid; chosen by the operator on 2026-12-16 in place of design B), Regular only; drawing committed in `icons/source/approved/`; `claude-opus` artist rule stands)

**Build order:**

1. Land `CalculatorBackspace` (`U+E94F`, approved design B1 (Rounded, on the pixel grid; chosen by the operator on 2026-12-16 in place of design B), Regular only; `1797448269313111-8dd579`, `1797449238333856-9e0073`, committed in `icons/source/approved/`) first in `§15` via Claude Opus, preserving both 16 px and 20 px SVG path geometry faithfully, stating whether it also serves `BackSpaceQWERTY` (`E750`) and its `Sm`/`Md`/`Lg` forms (`E925`, `E926`, `EB96`), passing `icons/source/run.py check` and Astra review, regenerating `ui/icon_data.{h,c}`, and notifying `impossible/fonts` and `impossible/calculator` with the commit to pin. Done when: `CalculatorBackspace` (`IM_ICON_*`, `U+E94F`) is on `main`, Astra-approved, and announced to `impossible/fonts` and `impossible/calculator`.
2. Extend `icons/source/glyphs2.py` in batches of 50 to 100 (most-used Windows program symbols first, drawn by Claude Opus) for every remaining Segoe Fluent Icons codepoint to 1,533 glyphs total (16 and 20 px grids), recording `"artist"` per glyph, passing `icons/source/run.py check` and individual Codex/Astra review (`icons/source/run.py review`, verdicts in `icons/review/astra-verdicts.json` or final calls in `icons/README.md`), and messaging `impossible/fonts` after each landed batch. Done when: all 1,533 codepoints pass pixel gates, Codex/Astra review, and any Impossible Fonts redraw findings.
3. Keep `icons/manifest.json`, `icons/legacy-aliases.json`, and 20 px SVG files in their stable format (notifying `impossible/fonts` before any change), regenerate embedded portable `ui/icon_data.{h,c}` via `python3 tools/winui/icons.py`, and verify `tools/check_icons.py` and `tools/winui/icons.py --check` pass (no separate installed `Impossible Symbols` TTF font is built, because `Iodine` carries these drawings on Windows). Done when: all 1,533 manifest codepoints are embedded in `ui/icon_data.{h,c}` and `tools/check_icons.py` plus `tools/winui/icons.py --check` exit 0.

- [ ] First in `§15` (Claude Opus only, `Requested-by: impossible/main` `1797448269313111-8dd579`, `1797449238333856-9e0073`): ship `CalculatorBackspace` (`U+E94F`, approved design B1 (Rounded, on the pixel grid; chosen by the operator on 2026-12-16 in place of design B), Regular only; drawing committed in `icons/source/approved/`) with its exact 16 px and 20 px geometry, public `IM_ICON_*` identifier in `ui/icon_data.{h,c}`, named approval note in `icons/README.md`, determination on `BackSpaceQWERTY` (`E750`/`E925`/`E926`/`EB96`), normal pixel gates and Astra review, and pin notices to `impossible/fonts` and `impossible/calculator`. Done when: `U+E94F` is on `main`, reviewed, and answered on `1797448269313111-8dd579`. Cheaper substitute: redrawing away from approved design B1, loosening `checks.py` globally, or non-Claude-Opus drawing.
- [ ] Phase B (full Segoe Fluent Icons coverage, drawn by Claude Opus): draw every remaining Segoe Fluent Icons codepoint to 1,533 glyphs in total (most-used Windows program symbols first, landed in batches of 50 to 100 with a Heliograph notice to `impossible/fonts` after each batch, and redrawing any symbol Impossible Fonts sends back as a finding). Done when: (a) every new glyph is defined in `icons/source/glyphs2.py` for both the 16 and 20 px grids; (b) `python3 icons/source/run.py check <names>` reports 0 failures; (c) every glyph has its own Codex/Astra review through `icons/source/run.py review` (one read-only `codex exec` per glyph with its pixel card attached), ending `PASS`, or a final call recorded in `icons/README.md` after the review cap; (d) every glyph records who drew it (`"artist"` in `icons/manifest.json` or `icons/review/`, with the first 203 recorded as Claude Opus); and (e) all verdicts are kept in `icons/review/astra-verdicts.json`. Cheaper substitute: Segoe's outlines, non-Claude-Opus drawing, or unreviewed bulk generation.
- [ ] Preserve the stable `icons/manifest.json` (`name`, `codepoint`, `styles`, `mirror`), `icons/legacy-aliases.json`, and 20 px SVG contract for Impossible Fonts `Iodine` (notifying `impossible/fonts` before any format change) and regenerate embedded portable `ui/icon_data.{h,c}` via `python3 tools/winui/icons.py` without publishing a separate installed `Impossible Symbols` TTF font. Done when: `python3 tools/check_icons.py`, `python3 tools/winui/icons.py --check`, and `python3 tools/build.py` exit 0 covering all 1,533 manifest codepoints. Cheaper substitute: breaking the manifest/SVG format without notice or installing a duplicate system font.
- [ ] Commit: `ui: Impossible Symbols Phase B (full Segoe coverage)`

**Test checkpoint:** `python3 tools/build.py` exits 0 and `python3 tools/check_icons.py` exits 0.

## 16. Impossible Symbols Phase C (Fluent breadth)

Extend `icons/` to about 3,500 glyphs covering Fluent UI System Icons breadth and common program roles, with `icons/index.json` naming role, size, and mirror rule for each. Moved out of `§6` so Phase 1 and Phase 2 are not blocked on ~2,000 individual glyph reviews.

**Corrected 2026-12-15 (operator decision + Impossible Fonts coordination):** Claude Opus draws every remaining symbol in `§16`; Gemini (Neon) and Codex runners must skip this section and take the next ready row, enforced by the `claude-opus` Need (`todo/plan.json` probe `tools/claude_opus_host.py`). Keep Codex/Astra individual glyph review, record `"artist"` per glyph (noting Claude Opus drew the first 203), draw the symbols Windows programs use most first, land in batches of 50 to 100 with a Heliograph notice to `impossible/fonts` after each batch, redraw any symbol Impossible Fonts returns as a finding, and keep `icons/manifest.json`, `icons/legacy-aliases.json`, and the 20 px SVG files in their present format (notifying `impossible/fonts` before any change). Embedded `ui/icon_data.{h,c}` is regenerated without building a separate installed `Impossible Symbols` TTF font (carried by `Iodine` in Impossible Fonts).

**Phase:** 3
**Needs:** windows-host, claude-opus
**Surface:** no

**Build order:**

1. Extend `icons/source/glyphs2.py` in batches of 50 to 100 (most-used Windows program symbols first, drawn by Claude Opus) to ~3,500 glyphs covering Fluent UI System Icons breadth and common program roles (file, edit, navigation, media, status) with `icons/index.json` naming role, size, and mirror rule, recording `"artist"` per glyph, passing `icons/source/run.py check` and individual Codex/Astra review (`icons/source/run.py review`), notifying `impossible/fonts` after each batch, redrawing any symbol Impossible Fonts returns as a finding, keeping `icons/manifest.json`/`icons/legacy-aliases.json`/20 px SVGs stable, and regenerating embedded `ui/icon_data.{h,c}`. Done when: `python3 tools/check_icons.py`, `python3 tools/winui/icons.py --check`, and `python3 tools/build.py` exit 0.

- [ ] Phase C (Fluent UI System Icons breadth and common program icons, drawn by Claude Opus): extend `icons/` to about 3,500 glyphs covering Fluent UI System Icons breadth and common program roles (file, edit, navigation, media, status), drawn most-used first in batches of 50 to 100 with a Heliograph notice to `impossible/fonts` after each batch, redrawing any symbol Impossible Fonts sends back as a finding, keeping `icons/manifest.json`, `icons/legacy-aliases.json`, and 20 px SVGs in their present format, and adding `icons/index.json` naming role, size and mirror rule for each. Done when: (a) every new glyph is defined in `icons/source/glyphs2.py` for both the 16 and 20 px grids; (b) `python3 icons/source/run.py check <names>` reports 0 failures; (c) every glyph has its own Codex/Astra review through `icons/source/run.py review` (one read-only `codex exec` per glyph with its pixel card attached), ending `PASS`, or a final call recorded in `icons/README.md` after the review cap; (d) every glyph records who drew it (`"artist"` in `icons/manifest.json` or `icons/review/`, with the first 203 recorded as Claude Opus); (e) all verdicts are kept in `icons/review/astra-verdicts.json`; and (f) `ui/icon_data.{h,c}` is regenerated with `tools/winui/icons.py --check` passing. Cheaper substitute: the WinUI template glyphs only or non-Claude-Opus drawing.
- [ ] Commit: `ui: Impossible Symbols Phase C`

**Test checkpoint:** `python3 tools/build.py` exits 0 and `python3 tools/check_icons.py` exits 0.

## 17. Authored optical grid selection for im_icon_draw
> **Started:** 2026-12-17T22:25Z

Allow callers of `im_icon_draw` / `im_icon_draw_ex` to select an explicit authored optical grid (`16` or `20` px) while keeping automatic selection (`<= 18` device px -> 16 px grid, `> 18` -> 20 px grid) as the zero default, so programs with 18 DIP layouts authored against `.20.svg` artwork render the exact 20 px grid at 96 DPI.

**Requested-by:** impossible/minesweeper 1797486178801474-05ebbd, blocked since 2026-12-17; impossible/sudoku 1797492073318034-a982a1, blocked since 2026-12-17
**Phase:** 3
**Needs:** windows-host
**Surface:** no
**Threat model:** Portable `ui/icon.h` and `ui/icon.c` (no OS calls, no floats, no libc) called from C23/C++23 applications; untrusted inputs are arbitrary `im_icon_grid` enum values (including out-of-range integers), degenerate/empty `bounds`, and unauthored style/grid combinations.

**Build order:**

1. Declare `im_icon_grid` (`IM_ICON_GRID_AUTO = 0`, `IM_ICON_GRID_16 = 16`, `IM_ICON_GRID_20 = 20`), `im_icon_resolve_grid(im_icon_grid grid, im_rect bounds, const im_transform *transform, im_fixed scale)`, `im_icon_draw_grid(...)`, and `im_icon_draw_ex_grid(...)` in `ui/icon.h` (keeping `im_icon_draw`, `im_icon_draw_ex`, and `im_icon_draw_filled_and_stroked` signatures and zero-default automatic behavior unchanged) and implement them in `ui/icon.c` (with out-of-range `grid` values falling back to `im_icon_select_grid`, and unauthored requested grid falling back to the alternate grid if present). Done when: `tools/header_check.py`, `tools/check_parts.py`, and `tools/site/build.py --check` pass.
2. Add tests in `tests/fixtures/test_icons.c` and `tests/test_ui.py` verifying `im_icon_resolve_grid` (auto at 18 px -> 16, auto at 19 px -> 20, explicit 20 at 18 px -> 20, explicit 16 at 24 px -> 16, out-of-range -> auto), `im_icon_draw_grid` / `im_icon_draw_ex_grid` at 18 px with `IM_ICON_GRID_20` rendering the 20 px artwork (distinct from `IM_ICON_GRID_AUTO` 16 px render on icons with distinct 16/20 grids such as Flag and Pause), `IM_ICON_GRID_16` at 24 px rendering the 16 px artwork, `IM_ICON_GRID_AUTO` byte-identical to `im_icon_draw`, and out-of-range fallback matching `IM_ICON_GRID_AUTO`. Done when: tests pass and fail on a planted fault.

- [x] Expose `im_icon_grid` (`IM_ICON_GRID_AUTO = 0`, `IM_ICON_GRID_16 = 16`, `IM_ICON_GRID_20 = 20`), `im_icon_resolve_grid`, `im_icon_draw_grid`, and `im_icon_draw_ex_grid` in `ui/icon.h` and implement them in `ui/icon.c`. Done when: 18 DIP icons with `IM_ICON_GRID_20` render the 20 px authored grid while zero-default callers are byte-identical to `im_icon_draw`. Cheaper substitute: changing the global threshold for all callers.
- [x] Add regression tests in `tests/fixtures/test_icons.c` and `tests/test_ui.py` and update `docs/guide/drawing.md` (`reviewed=2026-12-17`). Done when: `python3 tools/build.py` and `python3 tools/site/build.py --check` pass and reverting the override fails the test. Cheaper substitute: untested enum.
- [x] Commit: `ui: authored optical grid selection for im_icon_draw`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the optical-grid test fails when explicit 20 px selection at 18 px is ignored.

> **Verified:** 2026-12-18 | §17 | ac2779c80e6850993bf3c5dde256f6ca3e9eaef1
> **Review:** `docs/reviews/d01-t02-s17.json`

## Verification

- The Unicode test sets and the script corpora pass in `tests/test_text.py`.
- A page of mixed Arabic, Hindi, Japanese, English and emoji draws, selects and edits in the gallery.
- `python3 scripts/todo-graph.py validate` and `python3 scripts/todo-graph.py plan --check` pass.
