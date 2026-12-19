## Plan review: astra (`gpt-6.3-astra` via `codex`)

- Writer: agy
- Writer model: gemini-4-neon-medium
- Run: 2026-12-19T15:54:20Z
- Candidate: 509bb5f2d1317fc6974aa88e83329e7d49d6d664
- Effort: medium
- Lenses: plan
- Lines: 65
- Digest: 817d0b7e3b6ebd8e

**Section 9 has gaps at `509bb5f`.** The proposed Unicode API delegation is sound, but the plan misses build integration, existing control consumers, selection painting and executable WinUI parity proof. The threat model also needs expansion.

1. **P1.** The proposed build integration fails source validation.
   - **Path:** Adding `ui/bidi.c` exactly as specified, then configuring `ImpossibleUI`.
   - **Evidence:** ran `python3 -B` with `tools.ui_sources.load_ui_sources()` and an in-memory addition of `bidi.c` to the source scan. Observed `ui/sources.json: unnamed .c file(s) under ui/: bidi.c`. `cmake/ImpossibleSDK.cmake:319-339` consumes this manifest, and `tools/ui_sources.py:163-183` enforces equality with `parts.json`.
   - Add `bidi.c` to the portable manifest and `parts.json`. Update direct compilation lists in `tests/test_ui.py:6536-6547,9567-9569,12431-12472` so existing fixtures link the new dependency.

2. **P1.** Paragraph-to-glyph mapping and directional shaping are unspecified.
   - **Path:** Mixed Arabic, Hebrew, combining marks, ligatures, collapsed whitespace and wrapped styled text.
   - **Evidence:** traced `parts/unicode/unicode.h:247-268` and `parts/unicode/unicode.c:2174-2177`. Reordering returns paragraph-relative codepoint indices and line-local levels. `ui/paragraph.c:858-872,1314-1336` collapses source characters, substitutes ligatures and emits multiple glyphs sharing offsets. Lines can be reshaped independently at `ui/paragraph.c:1633,1767,1821`.
   - Require an explicit mapping between original byte ranges, resolved codepoints, shaping clusters and visual glyphs. Preserve cluster integrity, split shaping at directional boundaries, retain paragraph resolution during line reshaping, and apply post-L1 levels to geometry. Test nonzero line starts, combining sequences, collapsed whitespace and many-to-one and one-to-many substitutions.

3. **P1.** Formatting controls and mirrored glyph metrics have no rendering contract.
   - **Path:** Pasted text containing directional isolates or overrides, and RTL brackets whose mirrored glyph has different metrics or font coverage.
   - **Evidence:** traced `parts/unicode/unicode.c:2090,2144-2177`, `parts/unicode/unicode.h:202-206` and `ui/paragraph.c:877-890,546-565`. The Unicode layer resolves controls and returns mirror codepoints. Existing layout performs font lookup and measurement separately and skips soft hyphens during emission.
   - Specify which directional controls remain invisible and zero-width while retaining logical offsets. Resolve mirrored glyph coverage and metrics before final wrapping and positioning. Test missing mirror mappings, fallback fonts, unequal advances, odd/even nesting and invisible controls without phantom glyphs or caret stops.

4. **P1.** Effective flow direction never reaches the existing TextBox paragraph.
   - **Path:** An application sets RTL on a parent panel, overrides it on a child, or changes direction after the TextBox has cached its layout.
   - **Evidence:** traced `ui/tree.c:1238-1243,1724-1730`, `ui/layout.c:1017-1021` and `ui/controls/textbox.c:288-310`. The setter invalidates arrangement, frame placement reads parent flow, and TextBox caches by width and scale while zero-initializing paragraph style.
   - Feed effective element direction into paragraph construction and invalidate cached text geometry on direction changes. Verify inherited RTL, explicit LTR override, reversal to RTL and unchanged-width relayout. Include the Viewbox exception and prevent double mirroring.

5. **P1.** Pointer selection and undo discard bidi affinity.
   - **Path:** A user clicks either visual side of a direction boundary, drags a selection, edits, then undoes or redoes.
   - **Evidence:** traced `ui/caret.h:14-24`, `ui/caret.c:338-341` and `ui/controls/textbox.c:1016-1017,1071-1072,1119-1122,488-489,512-513`. The geometry helper receives only the byte offset, TextBox discards hit affinity, and history restores leading affinity unconditionally.
   - Preserve full caret positions through geometry, pointer handling, selection and history restoration. Test both affinities at identical byte offsets, click-to-caret round trips, dragging, undo and redo.

6. **P1.** Disjoint selection rectangles do not guarantee correct painted selection.
   - **Path:** A user selects a logical range covering separated visual runs in TextBox.
   - **Evidence:** traced `ui/caret.c:869-880,895-906` and `ui/controls/textbox.c:1410`. Rectangle enumeration and painting independently call the existing single-rectangle helper. Updating only the named enumeration API leaves the drawing path incorrect.
   - Require both APIs to consume the same visual-span enumeration. Test actual painted pixels, untouched intervening text, reversed endpoints, partial ligatures, viewport clipping, count-only queries and insufficient capacity with guard values.

7. **P1.** Visual navigation leaves existing keyboard paths ambiguous.
   - **Path:** A user collapses an RTL selection with an arrow, extends across a mixed-direction boundary, uses Ctrl+Left/Right, or moves vertically across wrapped runs.
   - **Evidence:** traced `ui/caret.h:52-67,107-112`, `ui/caret.c:686-720` and `ui/controls/textbox.c:1210-1241`. Selection collapse currently chooses logical minimum or maximum. Word movement has separate implementations. Vertical navigation depends on the current caret X.
   - Define and verify visual selection collapse, word navigation, Shift extension, sticky vertical X, soft-wrap affinity transitions and line-edge traversal. Require bounded progress and reverse traversal over valid visual stops, including multiple stops within one ligature. A glyph-count-only bound cannot express every component stop.

8. **P1.** The real WinUI acceptance criteria lack an executable comparison path.
   - **Path:** CI passes the proposed portable fixture while SDK order, key scripts, selection geometry or mirrored frames differ from WinUI.
   - **Evidence:** traced `todo/01-interface/TODO-02-text.md:321-331` and `reference/live_job.py:111-132`. The plan names `tests/test_ui.py`, while the live job runs reference captures, `test_live` and applicable CI input tests. No section-specific reference cases, comparison mechanism or live test registration are specified.
   - Add reproducible WinUI reference cases and live comparisons for all five checkbox obligations. Define the 200-paragraph corpus, matching fonts and widths, expected visual indices, key sequences, rectangle comparisons and frame tolerances. Require missing results, skipped cases and mismatches to fail. The proposed mutations alone cannot establish WinUI parity.

9. **P2.** The threat model omits incremental-edit correctness and atomic allocation failure.
   - **Path:** Editing the first strong character in an AUTO paragraph, inserting or removing a hard break, or exhausting memory while replacing bidi scratch or layout data.
   - **Evidence:** traced `ui/paragraph.h:192-205`, `ui/paragraph.c:1502-1517,1959-2025,2204-2231` and `parts/unicode/unicode.h:244-254`. Existing build and edit contracts require zeroed failed builds and preservation of the previous drawable, editable paragraph on failed edits. Leak freedom alone does not establish either guarantee.
   - Expand the threat model and tests to cover checked allocation sizes, Unicode error propagation, invalid base-direction values, allocation failure at each new allocation, incremental versus full rebuild equivalence, AUTO changes and hard-paragraph split/merge. Verify retained text, runs, levels, glyphs and drawing after failed edits.

10. **P2.** RTL ellipsis and interior ligature geometry retain incompatible assumptions.
    - **Path:** Character or word trimming on an RTL line, a max-lines ellipsis, or clicking and selecting individual components of an RTL ligature.
    - **Evidence:** traced `ui/paragraph.c:581-599,630-673`, `ui/caret.c:34-51,132-156,433-450` and `ui/caret.h:99-102`. Visible-end calculation stops counting ordinary glyphs after encountering an ellipsis. Ligature component geometry progresses from the left edge. Neither assumption works generally for RTL.
    - Define trimmed logical boundaries independently of ellipsis placement, including three-dot fallback and ellipsis-only lines. Specify direction-aware interior caret positions for font-provided and proportional component offsets. Test both trimming modes, hit-testing, selection and navigation.

11. **P2.** Named threat cases have no mandatory failure-sensitive tests.
    - **Path:** Applications supply malformed UTF-8, empty text, deep directional nesting, extreme coordinates or undersized selection buffers.
    - **Evidence:** traced `todo/01-interface/TODO-02-text.md:317-322`, `ui/text.h:90-92`, `ui/caret.h:114-119` and `ui/caret.c:857-880,897-904`. The proposed mutation list covers five functional areas but leaves the stated malformed-input, overflow and capacity guarantees without explicit acceptance checks.
    - Require maximal-subpart replacement with preserved byte offsets, NULL/empty argument contracts, depth-limit cases, checked coordinate arithmetic, exact counts and no writes beyond capacity. Add mutations demonstrating that these failure paths are observable.

The existing Unicode API supports the proposed delegation, including AUTO base resolution, optional whole-paragraph ordering, per-line L1/L2 and mirror lookup. No duplicate Unicode implementation is necessary. The section introduces no independent command palette or persistent setting that requires Ctrl+K registration or storage read-back.

Review only. No repository files changed.

LENS plan: findings
HIGHEST: P1
PLAN: gaps
OVERALL: needs-attention
