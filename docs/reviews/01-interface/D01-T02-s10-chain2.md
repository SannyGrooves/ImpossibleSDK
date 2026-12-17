## Plan review: astra (`gpt-6.3-astra` via `codex`)

- Writer: agy
- Writer model: gemini-4-neon-medium
- Run: 2026-12-17T02:12:05Z
- Candidate: c76d556198e9819986536a507a2c1a5dbe970423
- Effort: medium
- Lenses: plan
- Lines: 10
- Digest: 40bb6d383ddd93de

The updated plan at `0844702` addresses all nine original findings, but two gaps remain. **Threat model accepted.**

1. **P1.** Inherited edits can prevent ligatures from forming. Path: A user types `f` followed by `i` into a paragraph using inherited formatting. Evidence: traced `ui/paragraph.c:1305-1345` and `todo/01-interface/TODO-02-text.md:302`. The edit creates separate runs while the proposed shaping contract prohibits substitutions across run boundaries. Require coalescing compatible inherited runs and verify insertion and deletion against a fresh single-run layout, including glyphs, widths and caret stops.

2. **P2.** The Lato `tnum` acceptance test lacks a proportional-digit baseline. Path: Calculator enables tabular digits using its approved Lato Regular face. Evidence: ran `python3 -B` with `uharfbuzz` against `../Calculator/assets/fonts/Lato-Regular.ttf`. Both `tnum=0` and `tnum=1` produced identical glyphs and advances of 1160 units. With `pnum=1`, toggling `tnum` produced different glyphs and restored uniform advances. Update `todo/01-interface/TODO-02-text.md:304,325` to require that controlled comparison through both APIs.

LENS plan: findings  
HIGHEST: P1  
PLAN: gaps  
OVERALL: needs-attention

## Round 1: astra (`gpt-6.3-astra` via `codex`)

- Writer: agy
- Writer model: gemini-4-neon-medium
- Run: 2026-12-17T02:15:45Z
- Candidate: fd9b59e88b149e0599438ac0106489359357b0a7
- Effort: medium
- Lenses: adversarial, integration, source-defect, consistency, quality, optimization
- Lines: 74
- Digest: 81d45b186e5887f5

## Adversarial

1. **P1.** The cumulative CPU budget leaves attacker-controlled loops unmetered.  
   **Path:** An application opens an external font containing repeated feature references or large lookup and rule arrays.  
   **Evidence:** traced. `ui/gsub.c:1178-1195` collects features before establishing the operation budget. Each feature can traverse another 65,535 entries at `ui/gsub.c:1107-1113`, with linear deduplication at `ui/gsub.c:1077-1085`. During execution, `ui/gsub.c:936-949` charges one operation before traversing every subtable, and `ui/gsub.c:687-703` scans contextual rules without charging additional operations. The unchanged-output regression does not cover these paths. Charge all input-dependent traversal against a cumulative work bound.

2. **P1.** Budget exhaustion publishes partially substituted glyphs.  
   **Path:** An external font performs successful substitutions before a later lookup exhausts the operation, recursion or expansion budget.  
   **Evidence:** traced. `ui/gsub.c:394-402` mutates the caller's buffer immediately. `ui/gsub.c:1216-1222` stops execution and returns success without restoring the original glyphs. `ui/paragraph.c:1083-1096` consumes that partial result without examining `budget_exhausted`. This violates the atomic exhaustion requirement in `todo/01-interface/TODO-02-text.md:300`.

3. **P2.** GDEF caret coordinates can escape a zero-width ligature.  
   **Path:** A caller supplies sufficiently negative tracking to collapse a ligature's advance to zero while its font supplies a positive GDEF caret coordinate.  
   **Evidence:** traced. `ui/paragraph.c:291-301` permits zero advance. `ui/gsub.c:273-277` applies the upper coordinate clamp only when `glyph_advance > 0`. `ui/caret.c:137-141` then adds the positive coordinate to the glyph origin. Clamp every coordinate to the nonnegative effective advance, including zero.

## Integration

4. **P2.** Shaping can consume legal line breaks and cross run boundaries.  
   **Path:** Applications wrap text containing substitutions across optional break opportunities or supply adjacent formatting runs with compatible shaping settings.  
   **Evidence:** traced. `ui/paragraph.c:886-891` recognizes mandatory breaks and selected controls, while `ui/paragraph.c:1044-1048` continues through optional breaks and compatible runs. `ui/paragraph.c:1107-1121` restores only the surviving glyph's original break metadata. Although `ui/gsub.c:522-524` rejects a cross-run ligature, contextual matching at `ui/gsub.c:605-623` has no corresponding run check. This violates `todo/01-interface/TODO-02-text.md:302`.

5. **P2.** Extreme positive tracking produces different measured and emitted widths.  
   **Path:** A caller supplies `INT32_MAX` letter spacing to a paragraph with two positive-advance glyphs.  
   **Evidence:** traced. `ui/paragraph.c:291-301` returns an unclamped positive 64-bit step. `ui/paragraph.c:369-377` measures that value, whereas `ui/paragraph.c:507-522` clamps it to `im_fixed` before advancing the rendering pen. `ui/paragraph.c:559-560` publishes the independently measured widths. Apply the representable advance limit inside the shared helper.

## Source-defect

6. **P2.** Mark filtering incorrectly combines two mutually prioritized GDEF filters.  
   **Path:** A font sets both `USE_MARK_FILTERING_SET` and a mark attachment class, with a mark included in the filtering set but belonging to another attachment class.  
   **Evidence:** traced. `ui/gsub.c:340-348` rejects the mark by attachment class before consulting its filtering set. The [OpenType LookupFlag specification](https://learn.microsoft.com/en-us/typography/opentype/spec/chapter2#lookup-table) gives the filtering set precedence over attachment class, with `IGNORE_MARKS` taking precedence over both.

7. **P2.** Contextual sequence records retain obsolete input positions after substitutions change glyph count.  
   **Path:** A contextual lookup applies a multiple substitution or ligature followed by another record targeting the modified sequence.  
   **Evidence:** traced. `ui/gsub.c:569-590` fixes `npos` to the original input length and adjusts only the existing position entries by a scalar delta. After a one-to-two expansion, the inserted glyph has no corresponding position entry. A subsequent record targeting index 1 can act on the original next glyph or be discarded. Rebuild the matched sequence mapping after count-changing substitutions.

## Consistency

8. **P3.** The public feature documentation disagrees with the implemented defaults. `ui/gsub.h:72-75` lists six default features, while `ui/gsub.c:1031-1039` also enables `rvrn` and `rclt`. Document the effective defaults consistently.

9. **P3.** Several additional shaping limits silently discard otherwise supported operations. `ui/gsub.c:511-513`, `ui/gsub.c:694-695` and `ui/gsub.c:1170-1172` impose 32-component, 32-input and 512-active-lookup limits. `ui/gsub.c:1085` silently drops excess lookups. Expose the limits and report exhaustion consistently with the other deterministic caps.

## Quality

10. **P2.** The live caret test does not establish that it exercises a multi-component glyph.  
    **Path:** The required Windows live job runs the five Cascadia Code examples with the candidate's interior-ligature caret implementation disabled or incorrect.  
    **Evidence:** ran `python3 -B` using `ctypes` with `libharfbuzz.so.0` against `git show e1eaad4:fonts/CascadiaCode-Regular.ttf`. All five strings at `tests/test_live.py:3265` produced separate glyph clusters for every input character. For example, `===` produced `(2665,0), (3125,1), (3125,2)`. The committed Lato Regular `fi` produced a single glyph `(67,0)`. `tests/test_live.py:3336-3376` compares geometry without establishing a multi-component glyph, so the new branches at `ui/caret.c:187-202` and `ui/caret.c:432-465` can remain untested. Require a confirmed merged glyph and include a multibyte grapheme case.

11. **P2.** The `tnum` and feature-lifetime assertions pass with ineffective feature handling.  
    **Path:** Calculator uses Lato Regular, or a paragraph retains caller-owned feature storage after an edit.  
    **Evidence:** ran `python3 -B` with `fontTools.ttLib.TTFont` against `git show e1eaad4:fonts/Lato-Regular.ttf`. The default `0` and `1` advances are both 1160 font units. `tests/fixtures/test_gsub.c:846-862` measures the baseline but never asserts a changed result. `tests/fixtures/test_gsub.c:958-962` uses the same already-equal widths to prove feature ownership. Use a demonstrably proportional starting configuration, compare explicit disabled and enabled results, and verify the owned feature values after caller storage changes.

12. **P2.** The required structured sanitizer and hostile-corpus proof is absent from automated verification.  
    **Path:** A routine build or CI run accepts a parser regression without executing the required sanitizer or malformed-table checks.  
    **Evidence:** ran `git grep -n 'fuzz_gsub' e1eaad4 -- tests tools .github`, which returned no matches. `tests/fixtures/fuzz_gsub.c:16-68` provides a harness, but `tests/test_text.py:880-893` invokes the fixture executable and DirectWrite comparison without a sanitizer runner, structured seed setup or planted-fault verification. The required proof in `todo/01-interface/TODO-02-text.md:307-308` is therefore unenforced.

13. **P2.** Calculator face verification omits the approved metrics and unavailable-face resolution contract.  
    **Path:** A bundled face or matching implementation changes metrics or silently resolves a missing requested face to another font.  
    **Evidence:** traced. `tests/fixtures/test_gsub.c:924-944` asserts identifiers for positive matches and calls `im_fontset_face_has_family` on individual files for the negative case. It does not establish the required units per em, ascender, descender, digit and equals advances, or exercise unavailable-face resolution through the matcher. These are explicit requirements at `todo/01-interface/TODO-02-text.md:303`.

## Optimization

14. **P2.** Repeated substitutions move the entire remaining glyph stream quadratically.  
    **Path:** A long paragraph contains repeated ligatures or one-to-many substitutions from an accepted font.  
    **Evidence:** traced. `ui/gsub.c:437-441` moves the remaining suffix for every expansion, and `ui/gsub.c:547-554` moves it again for each deleted ligature component. For repeated two-component ligatures, cumulative glyph movement grows quadratically while the operation counter charges approximately one lookup per position. This defeats the section's bounded-work objective even with ordinary output sizes. Use a linear compaction or output-buffer strategy and include movement in the work accounting.

The review is against `e1eaad419f4c201ca0f9f15fdd52f4c62c0ec54a`. Font inspection ran against the committed binaries. Windows DirectWrite, live WinUI and the 120-second sanitizer run were not independently rerun in this read-only environment.

LENS adversarial: findings  
LENS integration: findings  
LENS source-defect: findings  
LENS consistency: findings  
LENS quality: findings  
LENS optimization: findings  
HIGHEST: P1  
OVERALL: needs-attention

## Completion review: none

- Writer: agy
- Writer model: gemini-4-neon-medium
- Run: 2026-12-17T02:26:36Z
- Candidate: b3f7b74295bb4e5ca85d0a8578643e6fb9912d65
- Effort: low
- Lenses: plan-delivery, record
- Skipped: astra (incomplete: no final completion verdict line and no ## Gap list heading for its blocking findings)
- Lines: 34
- Digest: 411072f96a58274e

Three P2 findings remain in `b3f7b74`. No P1 findings identified within the assigned lenses.

1. **P2.** The sanitizer check does not deliver the required 120-second fuzzing proof.
   
   Class: sanitizer-proof
   
   Path: Linux CI runs the automated GSUB verification before accepting a parser change.
   
   Evidence: traced `tests/test_text.py:1312-1348`. The driver processes each supplied file once, uses a 60-second execution timeout and silently skips sanitizer execution when Clang is unavailable. `todo/01-interface/TODO-02-text.md:311-312` requires structured fuzzing covering all eight lookup types, failure on missing proof and a planted-fault demonstration. These remain unverified.

2. **P2.** The live ligature confirmation accepts an empty shaping result as one glyph.
   
   Class: ligature-proof
   
   Path: The Windows live job runs `test-gsub.exe --shape-batch` against Lato when layout construction fails or returns zero glyphs.
   
   Evidence: traced `tests/fixtures/test_gsub.c:1231-1240` and `tests/test_live.py:3313-3317`. The fixture emits `G ` even when layout construction fails. Python evaluates `"".split(",")` as `[""]`, so both single-glyph assertions can pass without a glyph. Require a successfully parsed glyph ID and propagate layout failure.

3. **P2.** The implemented operation budget exceeds the approved section contract.
   
   Class: operation-budget-contract
   
   Path: Paragraph shaping processes an accepted external font containing expensive contextual substitutions.
   
   Evidence: traced `todo/01-interface/TODO-02-text.md:304`, `ui/gsub.h:29` and `ui/gsub.c:1381-1384`. The approved budget is `max(4096, 64 * input_len)`. The implementation permits `max(65536, 256 * input_len)`, increasing the minimum sixteenfold and the scaling factor fourfold. The candidate contains no corresponding plan correction or recorded justification.

**Record assessment:** The checklist remains unchecked. The committed review record contains only the plan review, while Round 1 is present in the working tree. The claimed resolution of all 14 findings is premature given findings 1 and 2.

Verification was read-only. Windows, live WinUI and native sanitizer execution were not independently rerun.

LENS plan-delivery: findings  
LENS record: findings  
HIGHEST: P2  
OVERALL: needs-attention

## Completion review: none

- Writer: agy
- Writer model: gemini-4-neon-medium
- Run: 2026-12-17T02:29:55Z
- Candidate: 4dc69fa938699e97c5d0ee8301475a617d79e292
- Effort: low
- Lenses: plan-delivery, record
- Skipped: astra (incomplete: no final completion verdict line)
- Lines: 25
- Digest: abfe34143662aad9

## Gap list

1. **P2.** The sanitizer proof still lacks structured coverage of all eight lookup types and a planted parser fault.

   Class: sanitizer-proof

   Path: Linux CI verifies the GSUB parser against external fonts before accepting changes.

   Evidence: ran `python3 -B` with an SFNT lookup inventory over the four seeds in `tests/test_text.py:1344-1348`. None contains type 8, including Lato's extension targets. `tests/test_text.py:1351-1366` plants an unrelated standalone allocation fault outside the parser. The reported 120-second run establishes crash-free execution but does not establish the coverage and parser-failure propagation required by `todo/01-interface/TODO-02-text.md:311-312`.

2. **P2.** The live caret checklist item was checked before its required candidate proof completed.

   Class: live-proof-record

   Path: The section completion process accepts the checked checklist as evidence of WinUI parity.

   Evidence: traced `todo/01-interface/TODO-02-text.md:325,330,334`. The supplied evidence identifies GitHub Actions as still running on `4dc69fa`. The committed review record at `docs/reviews/01-interface/D01-T02-s10.md:109-119` records an incomplete earlier completion review against `b3f7b74`. A successful candidate-specific `live` result remains unverified.

The operation-budget correction and nonzero ligature glyph assertions are present. Verification was read-only. I did not independently rerun Windows, WinUI or native fuzzing.

LENS plan-delivery: findings
LENS record: findings
HIGHEST: P2
COMPLETION: gaps
OVERALL: needs-attention

## Completion review: none

- Writer: agy
- Writer model: gemini-4-neon-medium
- Run: 2026-12-17T06:05:20Z
- Candidate: c98d01725547897acd0a1a2e2ce8b095a82ba35b
- Effort: low
- Lenses: plan-delivery, record
- Skipped: astra (incomplete: no final completion verdict line and no ## Gap list heading for its blocking findings)
- Lines: 21
- Digest: 1bd4578a645a388d

1. **open, P2.** The structured sanitizer corpus is improved, but the required 120-second fuzzing proof remains incomplete.

   Class: sanitizer-proof

   Path: Linux CI verifies GSUB parsing before accepting changes to the external font parser.

   Evidence: traced `tests/test_text.py:1314-1366,1368-1395`. The type 8 seed and planted parser fault are present. However, the driver processes each seed once, with a 60-second timeout. The previously reported 120-second run predates the expanded corpus. No candidate-specific 120-second fuzzing evidence establishes the requirement at `todo/01-interface/TODO-02-text.md:311,331,334`.

2. **closed.** Candidate-specific live caret proof is complete.

   Class: live-proof-record

   The supplied successful `live` job in Build run `49974010064` matches candidate `c98d01725547897acd0a1a2e2ce8b095a82ba35b`. The selection offset conversion and bounded hit-test comparison retain the substantive parity assertions.

Verification was read-only. CI results were supplied by the operator.

LENS plan-delivery: findings
LENS record: findings
HIGHEST: P2
RECONCILIATION: gaps
OVERALL: needs-attention

## Completion review: none

- Writer: agy
- Writer model: gemini-4-neon-medium
- Run: 2026-12-17T06:10:32Z
- Candidate: c98d01725547897acd0a1a2e2ce8b095a82ba35b
- Effort: low
- Lenses: plan-delivery, record
- Skipped: astra (incomplete: no final completion verdict line)
- Lines: 29
- Digest: 6935ea994854f6ad

## Gap list

1. **P2.** The structured sanitizer corpus does not exercise lookup type 3.
   
   Class: sanitizer-proof
   
   Path: Linux CI validates GSUB handling for externally supplied fonts.
   
   Evidence: ran `python3 -B` with FontTools against the candidate’s bundled fonts. Only Cascadia Code and Selawik contain type 3, exclusively under `aalt`, with no contextual references to those lookups. `tests/fixtures/fuzz_gsub.c:52-55` enables `tnum` and `salt`, leaving `aalt` inactive. The new type 8 seed closes the previous inventory gap, but the claimed eight-type execution coverage remains unearned. Add a structured type 3 seed with an active feature and matching glyph.

2. **P2.** Live caret parity omits the specified reference faces.
   
   Class: live-ligature-face-coverage
   
   Path: Windows applications use the specified Cascadia Code or Segoe faces for text navigation and selection.
   
   Evidence: traced `todo/01-interface/TODO-02-text.md:309` to `tests/test_live.py:3254-3354`. The corrected plan explicitly requires confirmed Cascadia Code / Segoe ligatures. The live test exclusively exercises Lato Regular. The Lato proof is valuable, but the candidate contains no corresponding amendment or owned deferral for the specified faces.

3. **P3.** The recorded native fuzz command omits required include paths.

   Evidence: ran `clang -fsyntax-only tests/fixtures/fuzz_gsub.c`, which failed at line 7 with `'ui/font.h' file not found`. Adding `-I.` succeeded. Record the actual include flags or environment used for the reported run.

The supplied CI and fuzz results were considered as reported evidence. I did not independently reproduce those runs.

LENS plan-delivery: findings
LENS record: findings
HIGHEST: P2
COMPLETION: gaps
OVERALL: needs-attention

## Completion review: astra (`gpt-6.3-astra` via `codex`)

- Writer: agy
- Writer model: gemini-4-neon-medium
- Run: 2026-12-17T09:04:16Z
- Candidate: 4cdf14b9d49c0bd74672cf0d69bc81dc1ebe2070
- Effort: low
- Lenses: plan-delivery, record
- Lines: 36
- Digest: 0eab4d0fc92c66f0

## Part 1. Plan delivery

1. **present**. All eight GSUB lookup types, GDEF flags, feature selection and budget exhaustion have deterministic coverage in `tests/fixtures/test_gsub.c:487-857`.
2. **present**. DirectWrite glyph parity covers 300 cases in `tests/test_text.py:893-1265`.
3. **present**. Calculator fonts, feature ownership, tabular digits and tracking are covered in `tests/fixtures/test_gsub.c:858-1357`. The candidate adds the negative-tracking pixel comparisons at lines 984-1037.
4. **missing-in-scope**. The live ligature test compares horizontal geometry but omits vertical caret and selection geometry.
5. **present**. The supplied 123-second sanitizer run covers unchanged production and fuzz-harness sources. The structured corpus and planted fault are implemented in `tests/test_text.py:1310-1415`.
6. **present**. Implementation and follow-up commits are recorded in Git, including `e1eaad4`, `b3f7b74` and `4cdf14b`.
7. **missing-in-scope**. The supplied green CI evidence belongs to parent `7a53b2d`. Candidate-specific CI remains unverified.

## Part 2. Excellence

DirectWrite and WinUI are the reference implementations. The scheduled lenses limit this review to delivery and evidence. The measurable shortfall is incomplete verification of WinUI rectangle parity.

## Gap list

1. **P2.** Live ligature rectangle parity omits vertical geometry (missing-in-scope).

   Class: ligature-rectangle-parity

   Path: A user moves the caret through `ffi` or selects part of a Lato ligature. Incorrect vertical placement or height can pass the required live comparison.

   Evidence: traced `todo/01-interface/TODO-02-text.md:310` through `tests/test_live.py:3362-3371` and `3393-3403`. The test discards SDK Y and height values and compares only X or X and width. `reference/App.xaml.cs:3334-3343` and `3492-3497` already supply vertical geometry. The existing general caret comparison at `tests/test_live.py:3172-3180` demonstrates the required assertions. Compare both dimensions for ligature carets and selections using the established tolerances.

2. **P2.** The candidate lacks verified green Build evidence (missing-in-scope).

   Class: candidate-build-evidence

   Path: The section is submitted for completion after adding a C fixture that must compile and pass on both supported platforms.

   Evidence: ran `git diff --stat 7a53b2d HEAD`, which confirmed 55 added lines in `tests/fixtures/test_gsub.c`. The supplied Build run `50002031001` belongs to the parent. `gh run list --commit $(git rev-parse HEAD)` failed to connect to GitHub, so I could not independently establish the candidate's result. The checkpoint at `todo/01-interface/TODO-02-text.md:336` requires a green Build including live. Record the successful Build for `4cdf14b` before stamping.

LENS plan-delivery: findings
LENS record: findings
HIGHEST: P2
COMPLETION: gaps

- Implemented: gap 1, added vertical caret and selection geometry assertions (y and h within 2.0 px) to test_live_ligature_caret_matches_winui, in 1fcd9c6 at tests/test_live.py:3365; Build 50016606624 live job -> success (10m49s)
- Implemented: gap 2, verified candidate-specific green GitHub Actions CI for 1fcd9c6 (including tests/fixtures/test_gsub.c negative-tracking parity from 4cdf14b), in 1fcd9c6 at tests/test_live.py:3403; Build 50016606624 (5/5 jobs: live, ubuntu-latest 1/2 & 2/2, windows-latest 1/2 & 2/2) -> success, Site 50016606715 -> success, pre-commit commits 50016606768 -> success

## Reconciliation review: astra (`gpt-6.3-astra` via `codex`)

- Writer: agy
- Writer model: gemini-4-neon-medium
- Run: 2026-12-17T10:44:30Z
- Candidate: 1fcd9c6ba5fc50dd4fd0d5f5e889674e1510012d
- Effort: low
- Lenses: adversarial, integration, plan-delivery, record
- Lines: 19
- Digest: de012e3f96998fc7

Both blocking P2 gaps are closed against candidate `1fcd9c6ba5fc50dd4fd0d5f5e889674e1510012d`.

1. **closed.** Ligature rectangle parity.
   Class: ligature-rectangle-parity

   Verified `tests/test_live.py:3365-3409` compares vertical position and height for both ligature carets and selection rectangles, using the established `delta=2.0` tolerance.

2. **closed.** Candidate build evidence.
   Class: candidate-build-evidence

   Verified the negative-tracking and draw-parity regression in `tests/fixtures/test_gsub.c:984-1037`. Independently confirmed all five jobs succeeded in [Build 50016606624](https://github.com/rizonesoft/ImpossibleSDK/actions/runs/50016606624), including `live` and both platform shards. Site and pre-commit also succeeded for the exact candidate.

LENS adversarial: clean
LENS integration: clean
LENS plan-delivery: clean
LENS record: clean
HIGHEST: none
RECURRING: none
RECONCILIATION: complete
