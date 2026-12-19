## Plan review: none

- Writer: agy
- Writer model: gemini-4-neon-medium
- Run: 2026-12-19T16:27:33Z
- Candidate: 4fbfd0eefa781c05fbaadbae3400b2c93874bc2b
- Effort: medium
- Lenses: plan
- Skipped: astra (incomplete: no final plan verdict line)
- Lines: 68
- Digest: eb3a662233e5163f

**Plan review at `4fbfd0e`: changes required.** The revised plan addresses most prior findings, but the threat model and acceptance checks still leave material gaps.

1. **P1.** The 200-paragraph acceptance test has only 10 distinct cases.

   **Path:** Every live CI run using the existing corpus.

   **Evidence:** `ran` the corpus generator from `tests/test_live.py:4778-4815` with `python3 -B`, counting total, distinct and width-constrained cases. Output was `200 10 40`. The word indices, direction, pattern and width repeat together every ten iterations.

   Require 200 distinct cases, with independently varied directions, widths and content. Assert uniqueness and coverage explicitly.

2. **P1.** Live parity can pass with missing glyphs and incorrect wrapped lines.

   **Path:** Arabic ligatures, missing glyphs, directional controls and wrapped mixed-direction text in the live corpus.

   **Evidence:** `traced` `tests/test_live.py:4865-4881`. Comparison runs only when `mw == 0`, excluding all 40 width-constrained cases. Intersecting the two offset sets also permits missing characters, including an empty intersection. `tests/fixtures/test_bidi.c:865-875` emits line boundaries that the parser discards at `tests/test_live.py:4856-4861`.

   Require matching line counts, logical boundaries, complete expected cluster coverage and visual order on every line. Define the mapping for legitimate ligature differences. Plant faults that remove a visible cluster and corrupt a subsequent wrapped line.

3. **P1.** RTL overflow can leave the active caret outside the TextBox viewport.

   **Path:** A user types or pastes a long Hebrew or Arabic string into a single-line RTL TextBox and navigates to its logical end.

   **Evidence:** `traced` `ui/controls/textbox.c:312-316` selects right alignment without wrapping. `ui/paragraph.c:940-947,2205-2207,2250` permits a negative line origin when content exceeds the available width. `ui/controls/textbox.c:1404-1414` clamps horizontal scrolling to zero, preventing access to negative coordinates. Hit-testing consumes that same scroll offset at `ui/controls/textbox.c:1021`.

   Add overflow, scrolling and viewport coordinate consistency to the threat model. Require caret visibility, selection painting and pointer round-trips at both ends, including after direction changes.

4. **P1.** Several control text consumers still default to LTR.

   **Path:** An application sets inherited RTL flow on a container holding Buttons, Toggles, ListViews and an empty TextBox.

   **Evidence:** `traced` `ui/controls/button.c:484-495`, `ui/controls/toggle.c:480-491`, `ui/controls/listview.c:789-800` and `ui/controls/textbox.c:1381-1393`. These construct independent text styles without `base_dir`. Its zero value means LTR, which `ui/text.c:133` forwards unchanged. The corrected plan names only `states.c` and `textbox.c` as control consumers.

   Cover every independent text-style constructor. Test inherited RTL, explicit LTR overrides and switching back, using mixed-direction labels and placeholder text.

5. **P2.** Mirrored frame parity does not cover TextBox internal geometry.

   **Path:** A user focuses an empty RTL TextBox, enters text, then clicks its clear button.

   **Evidence:** `traced` `ui/controls/textbox.c:1426-1433` paints the empty caret at the left edge. Lines `999-1006` anchor the clear button to the right. Lines `744,1015,1356` reserve space on the right for navigation, hit-testing and drawing. The parent frame mirroring at `ui/layout.c:1017-1026` cannot correct these internal coordinates.

   Add empty, focused, placeholder, populated and clear-button-visible states to the mirrored control probe. Verify the actionable button region and text viewport alongside painted geometry.

6. **P2.** Home and End have contradictory navigation requirements.

   **Path:** A user presses Home, End or their Shift variants on a mixed-direction line whose logical endpoints differ from its visual edges.

   **Evidence:** `traced` `todo/01-interface/TODO-02-text.md:317` specifies logical Home/End, while line `324` specifies visual Home/End. `ui/caret.c:1243-1267` currently implements logical line and document endpoints.

   Choose the WinUI-observed behavior explicitly for line, document and selection-extension variants. Include a script where the two interpretations produce different positions.

7. **P2.** TextBox allocation failure silently substitutes logical navigation and approximate hit-testing.

   **Path:** A paragraph rebuild fails under memory pressure after a direction change or edit, followed by a keyboard or pointer action.

   **Evidence:** `traced` `ui/controls/textbox.c:298-300,316-321` destroys the previous layout before confirming the replacement. Lines `747-755` fall back to logical UTF-8 navigation, and `1027-1034` estimate pointer positions from byte counts. The proposed atomicity contract covers paragraph APIs but leaves these consumer failure paths unspecified.

   Extend the threat model to TextBox rebuild failure. Specify preservation or safe refusal of navigation and selection changes, recovery on successful rebuild, and allocation-fault tests.

8. **P3.** The corrected note cites the wrong archived review.

   `todo/01-interface/TODO-02-text.md:317` references `D01-T02-s9.md`. The archived review present at this candidate is `D01-T02-s9-chain1.md`, correctly identified at line `309`.

**Threat model verdict:** Expand it to cover RTL viewport overflow, independent control consumers, mirrored internal interaction geometry and TextBox rebuild failure.

This was a read-only plan review. The corpus calculation was executed locally. The remaining findings are static contract traces. No Windows parity run was performed.

LENS plan: findings
HIGHEST: P1

## Plan review: astra (`gpt-6.3-astra` via `codex`)

- Writer: agy
- Writer model: gemini-4-neon-medium
- Run: 2026-12-19T16:35:03Z
- Candidate: 3d6088b6b9e0fae00973111a29ad822e18547dd6
- Effort: medium
- Lenses: plan
- Lines: 40
- Digest: 8e7babe790d14361

**Plan review at `3d6088b`: changes required.** The revised corpus contains 200 distinct texts, including 40 width-constrained cases. The direction forwarding, logical Home/End requirements and archived review reference are corrected. Four gaps remain.

1. **P1.** The live parity test cannot execute.

   **Path:** Every Windows `live` CI run reaching the new bidi test.

   **Evidence:** `ran` `PYTHONPATH=tests python3 -B` invoking `LiveReference.test_bidi_200_paragraphs_live_parity()`. It raised `AttributeError: 'LiveReference' object has no attribute '_build'` at `tests/test_live.py:4773`. The same method uses an undefined `ref_run` at line 4821. The import at line 123 is local to `setUpClass`.

   Amend `TODO-02-text.md:324` to require the existing `_test_binary("test-bidi.exe")` lookup, a scoped reference-runner import and successful execution of the live comparison.

2. **P1.** The visual-order comparison still accepts missing clusters and truncated wrapped paragraphs.

   **Path:** Mixed Hebrew, Arabic and Latin paragraphs whose SDK layout drops visible clusters or subsequent wrapped lines.

   **Evidence:** `ran` the corpus generator and comparison from `tests/test_live.py:4778-4818,4865-4896` with `python3 -B`. The generator produced `200 200 200 40` for total cases, distinct cases, distinct texts and constrained widths. A planted SDK result retaining seven of ten clusters on unwrapped lines and one cluster from only the first wrapped line passed with `40 0` for wrapped cases checked and mismatches.

   Amend lines 317 and 326-327 to require matching line counts, logical boundaries, complete expected cluster coverage and visual order. Define legitimate ligature mappings and require mutations deleting a visible cluster or subsequent line to fail.

3. **P1.** The WinUI caret and selection acceptance criteria lack executable bidi comparisons.

   **Path:** Users navigate across direction boundaries, extend selections with Shift, press Home/End or select logically contiguous text spanning disjoint visual runs.

   **Evidence:** `traced` `reference/App.xaml.cs:3291-3337` emits character geometry only. `tests/test_live.py:4819,4850-4896` requests and compares visual order only. The SDK fixture supports `BIDI_SEL` at `tests/fixtures/test_bidi.c:924-949`, but the live test never requests it. Portable assertions at lines 584-651 cannot establish WinUI equality.

   Amend lines 324 and 328-329 to require real WinUI mixed-direction key scripts, affinity-sensitive hit tests and disjoint selection rectangle comparisons, including wrapped lines and logical Home/End variants. Require planted navigation and rectangle discrepancies to fail.

4. **P2.** TextBox rebuild atomicity remains incomplete after edits and history restoration.

   **Path:** A user types, pastes, undoes or redoes mixed-direction text under memory pressure, then navigates or clicks before layout successfully rebuilds.

   **Evidence:** `traced` `ui/controls/textbox.c:413-424,492-499,516-523` commits changed text and destroys the previous paragraph through `tb_invalidate_para` at lines 325-329. A subsequent failed build leaves navigation using `tb_move_fallback` at lines 749-757 and pointer handling using proportional byte estimates at lines 1025-1041. The allocation-failure fixture at `tests/fixtures/test_bidi.c:745-755` exercises only a direction change with an existing valid paragraph.

   Extend the threat model at line 319 and build requirements at line 324 to specify transactional edit and history failure behavior, safe refusal of geometry-dependent actions when no matching layout exists, and recovery after allocation succeeds. Require allocation-fault tests for edit, undo, redo and initial layout.

The proposed threat model otherwise covers the relevant portable shaping, coordinate, direction and viewport hazards. Its TextBox failure contract needs the expansion in finding 4.

LENS plan: findings
HIGHEST: P1
PLAN: gaps
OVERALL: needs-attention
