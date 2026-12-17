## Plan review: astra (`gpt-6.3-astra` via `codex`)

- Writer: agy
- Writer model: gemini-4-neon-medium
- Run: 2026-12-17T00:25:26Z
- Candidate: dd72135cd3b54b06fe4f7810aadbc4f0b33d071c
- Effort: medium
- Lenses: plan
- Lines: 22
- Digest: 65d8bf93d5dea570

1. **P1.** Contextual lookup execution has no total work bound. Path: An externally supplied font contains contextual lookups that repeatedly invoke other lookups without increasing the glyph count. Evidence: traced `todo/01-interface/TODO-02-text.md:299,301,317`. The recursion and expansion caps still permit exponential work within eight levels. Add a cumulative execution budget, deterministic exhaustion behaviour and a regression exercising branching lookups with unchanged output size. Include CPU exhaustion in the threat model.

2. **P1.** Feature arrays have no ownership or lifetime contract. Path: A program builds a paragraph using stack-local feature overrides, returns from that function and subsequently edits the paragraph. Evidence: traced `ui/paragraph.c:1231-1235,1297,1312-1328` and `ui/paragraph.h:179-195`. The existing run copy would retain the proposed feature pointer. Lines 299 and 315 must require owned feature storage across build, inherited and replacement runs, edit and destruction. Test caller storage expiry, allocation failure and atomic edit rollback. Add these failure paths to the threat model.

3. **P1.** Substitutions lack a source-cluster and line-breaking contract. Path: A paragraph containing ligatures or multiple substitutions wraps, trims or undergoes an incremental edit. Evidence: traced `ui/paragraph.c:681-686,753-758,883-897,1025-1035`. The existing layout indexes code points and glyph items together. Lines 299 and 313-316 must define the mapping between source graphemes and substituted glyphs, preserve legal break opportunities, prevent broken substitutions across boundaries and verify that incremental edits produce the same layout as rebuilding.

4. **P1.** Calculator's approved face metrics can pass with the wrong font. Path: Calculator requests Lato Semibold or Liberation Sans Bold and the resolver returns a fallback or nearest weight. Evidence: traced `ui/fontset.c:489-511` and `tools/bootstrap.py:598-622`. Manifest verification checks files and hashes, while successful resolution permits fallback. Lines 299 and 315 must assert the actual opened face, family, weight and approved reference metrics for all four faces, including an unavailable-face negative case.

5. **P1.** The tracking and tabular-digit proof permits ineffective implementations. Path: Calculator displays a multi-digit result using `-1 px` tracking and `tnum`. Evidence: traced `ui/text.c:117-136`, `ui/paragraph.c:279-314,404-441` and `todo/01-interface/TODO-02-text.md:315`. An adjusted advance alone does not prove correct total width, placement or agreement between measurement and drawing. Equal-width digits can already exist without enabling `tnum`. Require exact expected positions and widths through both public APIs, explicit spacing boundary rules and a font with demonstrably different enabled and disabled digit substitutions. Exercise extreme spacing without overflow or invalid caret geometry.

6. **P1.** Ligature interaction parity has no effective live test requirement. Path: A user navigates, clicks or selects inside a multi-character ligature. Evidence: traced `tests/test_live.py:3059-3088`, `ui/caret.c:122-171,290-291,361-370` and `AGENTS.md:14`. The existing 200-string comparison does not establish that a ligature formed. Lines 299 and 316 must extend the live WinUI comparison with confirmed ligatures, unequal GDEF caret positions and fallback division. Assert interior rectangles, hit-testing boundaries, keyboard movement, selection and valid UTF-8 grapheme offsets. Make the live job part of the checkpoint.

7. **P2.** Feature selection and lookup coverage are underspecified. Path: A multilingual font uses a required LangSys feature, language-specific substitutions, shared lookups or alternate indices. Evidence: traced `todo/01-interface/TODO-02-text.md:299,313-314`. The default list and 300 unspecified strings can pass without exercising required features, override precedence, lookup deduplication, alternate selection or every advertised format. Specify those semantics and pin fixtures with independently expected glyph sequences for every supported format, lookup flag and feature-selection branch.

8. **P2.** The fuzz checkpoint can pass without reaching the parser. Path: A native fuzz harness spends its run rejecting malformed outer font headers or never executes a valid contextual lookup. Evidence: traced `todo/01-interface/TODO-02-text.md:299,301,317,320`. Require valid structured seeds reaching GSUB and GDEF, deterministic malformed-table and cap-exhaustion regressions, sanitizer failure propagation and bounded execution. Demonstrate that a planted parser fault fails the checkpoint. Elapsed time alone cannot establish coverage.

9. **P2.** The build order does not establish an executable verification path. Path: The implementer follows steps 310-311 and adds the fixture without registering or invoking it. Evidence: traced `CMakeLists.txt:31`, `tests/test_text.py:823-830` and `todo/01-interface/TODO-02-text.md:299,310-311,320`. Register `test-gsub` in CMake, specify which Python suite invokes its assertions, reconcile `tests/test_ui.py` with `tests/test_text.py`, and identify how the native fuzz run and Windows comparison are executed and required. Make the checkpoint fail when either required proof is absent or skipped.

LENS plan: findings  
HIGHEST: P1  
PLAN: gaps  
OVERALL: needs-attention
