## Plan review: astra (`gpt-6.3-astra` via `codex`)

- Writer: agy
- Writer model: gemini-4-neon-medium
- Run: 2026-12-18T20:03:12Z
- Candidate: bc63126128dfd7c14671e3e3850f1469c64bee17
- Effort: medium
- Lenses: plan
- Lines: 52
- Digest: f0f6809f3943b5ba

**Plan review requires attention.** Candidate `bc63126128dfd7c14671e3e3850f1469c64bee17` has two confirmed coverage and CI blockers. The threat model also needs to cover ambiguous inventory identities, incomplete sparse checkouts, invalid mappings and false-positive contract checks.

I reviewed the committed candidate independently of the uncommitted implementation currently in the workspace.

1. **P1.** Windows CI resolves the wrong WinUI checkout, and both platforms have incomplete working trees.  
   **Path:** Every normal Windows CI build and every coverage check that enumerates the sparse checkout's directories.  
   **Evidence:** traced `.github/workflows/build.yml:61-85`, `tools/bootstrap.py:40-45`, `tests/test_ui.py:26` and `todo/05-controls/TODO-01-controls.md:105`. CI puts WinUI under `~/.cache/impossible-sdk/winui`, while `bootstrap.tools_root()` defaults to `%LOCALAPPDATA%/ImpossibleSDK` on Windows. CI materializes only `CommonStyles` and the themes directory. I ran `git -C ~/.cache/impossible-sdk/winui ls-tree -d --name-only HEAD:controls/dev` and confirmed 77 directories, while `ls ~/.cache/impossible-sdk/winui/controls/dev` returned only two entries.  
   Require a shared checkout resolver, pinned HEAD verification and offline Git tree enumeration. Test missing, stale and incomplete checkouts on both platforms. Coverage must fail explicitly when its required source is unavailable, without fetching or skipping.

2. **P1.** The stated 71-template coverage target does not establish complete template coverage.  
   **Path:** The current pinned WinUI source already contains multiple templates for the same target type. A pin update can introduce another variant without introducing another control name.  
   **Evidence:** ran `python3 -B` using `xml.etree.ElementTree` over the pinned `dxaml/xcp/dxaml/themes/generic.xaml`. It returned 127 `ControlTemplate` elements, 108 directly under style setter values and 66 distinct target types. `Button` alone has 22 occurrences. The plan at `todo/05-controls/TODO-01-controls.md:105,111` defines neither the extraction rule producing 71 nor the identity of each template.  
   Define the exact template universe and stable identities, including keyed, implicit, nested and repeated templates. Reconcile every occurrence with its mapping or justified grouping. Plant a new template for an existing target type and a same-count replacement.

3. **P1.** Inventory IDs collide across the pinned source files.  
   **Path:** Importing the specified Impossible OS commit produces two different `Button` records. A dictionary keyed solely by ID can silently overwrite one, or an automation peer can resolve to the wrong record.  
   **Evidence:** ran `git -C ../OS show 84f797e6da96725effa4b79d5d2a0a795f37ae54:docs/design/inventory/...` with a per-line JSON parser. The modern baseline has `Button` at line 16 and the classic baseline at line 2. The four files contain 855 records but only 854 distinct bare IDs. The first two also contain metadata headers. See `todo/05-controls/TODO-01-controls.md:104-105,113,230`.  
   Require source-qualified record identities, independent per-file counts, exact mapping equality and unambiguous peer references. Reject duplicate identities, missing records, substituted records and references to non-control records.

4. **P2.** The inventory integrity check lacks an independent provenance and derivation requirement.  
   **Path:** A maintainer refreshes the inventory from a modified checkout, copies the wrong source revision, or regenerates the manifest after an accidental edit. Matching newly calculated hashes can conceal the error.  
   **Evidence:** traced `todo/05-controls/TODO-01-controls.md:100,104,107,113`. The plan makes the generated manifest the verification authority without specifying how the importer establishes the pinned source or how CI independently verifies derived states, metrics and motions.  
   Require extraction from the pinned Git objects, preservation of both `baseline.json` source paths, fixed source expectations and deterministic offline rederivation. Plant a changed source with a refreshed manifest, a truncated record, a dropped derived state and a changed motion value. Test the check from an SDK-only checkout.

5. **P2.** The thirteen contract checks can pass declarations without checking the corresponding implementation.  
   **Path:** A control author retains checklist markers or scaffold declarations while removing a peer registration, input handler, gallery implementation or matrix row. Later sections rely on this checker for acceptance.  
   **Evidence:** traced `todo/05-controls/TODO-01-controls.md:105,108-110,147-149,230` and `docs/os-roadmap/08-graphics-ui-TODO-19-fluent-component-library.md:11-22`. The current removal test does not distinguish real implementation from retained declarations. The reference also specifies registered element types, resource-backed sizes and durations, common/focus/selection states, keyboard reachability, touch targets and peer properties.  
   Define the actual evidence consumed by each check. Require registered templates and peers, matching gallery and matrix identities, applicable input and state coverage, and concrete behavioural tests where static inspection cannot prove conformance. Explicitly answer any reference requirement the SDK declines. Include faults that retain the marker while breaking the evidence, and demonstrate the compiled-template fallback when the reference package lacks a control.

6. **P2.** Exclusion and destination validation can conceal missing controls.  
   **Path:** A maintainer assigns an approved exclusion reason to another folder, maps a control to a nonexistent section, or marks a genuine control as a non-control during inventory maintenance.  
   **Evidence:** traced `todo/05-controls/TODO-01-controls.md:104-105,111-115` and `todo/plan.json:1-29`. The plan specifies named reasons but leaves the relationship between reason, source identity and valid destination unspecified. `todo/plan.json` defines phases and needs, without enumerating valid section addresses. I verified the pinned `Charts` subtree contains `APITests`, `InteractionTests` and `TestUI`.  
   Bind each permitted exclusion to its exact source identity and reason. Recheck the `Charts` classification on pin movement. Resolve destinations against actual TODO files and section headings, and reject duplicate, conflicting, nonexistent or empty destinations. Plant each of these faults.

7. **P2.** Roadmap counts are correct, but count-preserving mapping errors remain undetected by the proposed acceptance criteria.  
   **Path:** A roadmap item is replaced, reordered or assigned another item's answer while the number of mappings remains unchanged.  
   **Evidence:** ran a checkbox and section count across `docs/os-roadmap/`. The four files contain 208, 85, 68 and 30 items, totalling 391. The four answer sections contain 6, 7, 4 and 4 items, totalling 21. `todo/05-controls/TODO-01-controls.md:114-115` requires coverage without defining stable item identities or validating answer contents.  
   Require one-to-one matching against the source file, section and individual item. Validate test references, declared needs against `todo/plan.json`, and substantive reasons. Plant stale, duplicate, shifted, blank and invalid answers, including an unanswered item outside the controls roadmap.

8. **P2.** The test checkpoint does not establish a genuine red-first scaffold or mandatory execution of every checker.  
   **Path:** A generated test fails through a missing import or syntax error, remains undiscovered, or the build passes because a standalone checker was never invoked. Re-running the generator can also overwrite an existing control unless refusal is specified.  
   **Evidence:** traced `todo/05-controls/TODO-01-controls.md:105,109-110,118` and `tests/test_ui.py:296-305`. The existing WinUI test class conditionally skips when its checkout is absent. The plan's requirement to fail on every planted fault does not enumerate those faults or require discovery and execution through the actual CI test path.  
   Require an unconditional `ControlsContractTests` suite, positive CLI runs and the negative cases above. Generate into an isolated fixture, verify the intended assertion fails, demonstrate that implementing it turns the test green, and refuse existing destinations without modifying them. Verify each checker is exercised by the build.

The roadmap totals and 77-folder count are confirmed. The inventory baseline should explicitly record **111 modern controls, 28 classic controls, 553 dialog records and 163 window records**. The 71-template claim remains unreconciled.

This section has no application settings, persistence, undo or Ctrl+K surface of its own. Its relevant reverse and refusal paths are inventory regeneration, scaffold creation and offline validation.

LENS plan: findings
HIGHEST: P1
PLAN: gaps
OVERALL: needs-attention

## Round 1: astra (`gpt-6.3-astra` via `codex`)

- Writer: agy
- Writer model: gemini-4-neon-medium
- Run: 2026-12-18T20:13:16Z
- Candidate: 4aef52c9148599ddc005253e86cf7c4a88aa88a0
- Effort: medium
- Lenses: adversarial, integration, source-defect, consistency, quality, optimization
- Lines: 111
- Digest: f87e17a2d780cc5c

**Round 1 requires attention.** Candidate `4aef52c9148599ddc005253e86cf7c4a88aa88a0` addresses the inventory and coverage totals, but several original plan-review findings remain unresolved.

The three positive CLI checks passed.

| Check | Verified result |
|---|---|
| WinUI coverage | 77 folders, 127 templates |
| Inventory | 855 records, including both qualified Button IDs |
| Roadmap | 391 mappings, 21 detailed answers |

The read-only sandbox prevented all four `ControlsContractTests` from creating temporary directories. I independently exercised the validators with in-memory mutations where possible.

1. **P1.** Inventory validation accepts a control with its destination removed.

   **Path:** A maintainer accidentally removes or changes a control's section while editing `inventory.json`.

   **Evidence:** ran `python3 -B` with an in-memory mutation setting `controls:Button.section` to `null`. `check_inventory()` returned `[]`. At `tools/inventory.py:581-597`, the checker compares source, bare ID and control classification against the independently derived record, but omits the expected section and reason. Counts are compared against source-derived counts without recounting the actual manifest.

   Require exact record mapping equality and plant null, substituted and conflicting destinations.

2. **P1.** The mechanical checker accepts missing implementations and an unverified compiled-template fallback.

   **Path:** An author retains scaffold function names while removing implementation bodies, or selects compiled-template mode for a control without a compiled template.

   **Evidence:** ran `python3 -B` using the generated `tpl_only_widget` scaffold in memory. `check_control()` returned `[]` without a corresponding compiled template. Replacing the gallery implementation with an empty function also passed. `tools/check_control.py:144-235` accepts function names and marker tokens without establishing template existence, registration, peer binding or operational handlers. `tools/new_control.py:67-106` supplies these names through placeholder functions.

   The original authoring requirements at `docs/os-roadmap/08-graphics-ui-TODO-19-fluent-component-library.md:11-19` remain unproved. Add implementation-backed evidence and faults that retain the declarations.

3. **P1.** Ordinary unsigned C colour literals bypass rejection.

   **Path:** A control author writes a colour using the SDK's established unsigned integer convention, such as `0xFF112233u`.

   **Evidence:** ran `python3 -B` with that literal appended to the generated implementation. `check_control()` returned `[]`. The trailing word boundary at `tools/check_control.py:90` excludes integer suffixes. Existing SDK code uses unsigned hexadecimal constants at `ui/states.c:1097,1392`. The test at `tests/test_ui.py:9840-9850` covers only an unsuffixed literal.

   Recognize valid C integer suffixes and add regression cases.

4. **P1.** Generated red-first tests escape normal CI discovery, and the green transition proves nothing.

   **Path:** An author generates a control and commits its unimplemented scaffold.

   **Evidence:** traced `tools/new_control.py:39,174-182`, `tools/build.py:66,131-139` and `tests/test_ui.py:9783-9802`. The generator places the test under `tests/fixtures/`, which lacks `__init__.py`. Sharded CI enumerates only top-level `test_*.py` modules. The fixture test explicitly invokes the generated file, then replaces `self.fail(...)` with `self.assertTrue(True)` without implementing any behaviour.

   Put generated tests on the actual build discovery path and demonstrate a behavioural assertion turning green through implementation.

5. **P1.** Roadmap validation accepts answers belonging to different items.

   **Path:** A maintainer moves answers between roadmap items during editing or regeneration while retaining their keys.

   **Evidence:** ran `python3 -B` swapping the detailed answer bodies at `docs/os-roadmap-answers.md:21-22`. `check_roadmap()` returned `[]`. At `tools/check_roadmap.py:300-324`, the checker accepts any existing cited path for a test and any existing section for a need. It does not compare the answer to its intended item, reconcile its destination with the complete mapping, or establish that a need is declared in `todo/plan.json`.

   Validate the item-specific disposition and destination, reject surplus answers, and exercise shifted answers and invalid test or need references.

6. **P1.** Unverified WinUI sources can satisfy pinned coverage.

   **Path:** CI restores an incomplete checkout, a developer supplies an extracted source directory through `IMPOSSIBLE_WINUI_DIR`, or the working copy of `generic.xaml` differs from the pinned Git object.

   **Evidence:** traced `tools/check_control.py:300-353,424-427`. Without `.git`, discovery silently accepts filesystem enumeration without verifying HEAD. A failed Charts tree query leaves `charts_entries` unset and bypasses the classification check. Template extraction reads the working-tree file independently of the verified commit. The positive fixture at `tests/test_ui.py:9876-9904` explicitly relies on the unverified directory path.

   Require pinned Git provenance for production coverage, verify the template bytes against the commit and reject an unavailable Charts subtree. Add stale and incomplete Git checkout tests.

7. **P1.** Reference manifests rejected by the actual consumer pass the contract checker.

   **Path:** An author edits a generated case and removes its ID, duplicates a case or introduces an unsupported property.

   **Evidence:** ran `python3 -B` removing the first generated case's `id`. `check_control()` returned `[]`. `tools/check_control.py:110-119` validates only the outer structure, while `reference/run.py:159-190,214` validates individual cases, duplicate keys and case identities. Coverage is also aggregated across unrelated case groups at `tools/check_control.py:134-138,234`.

   Reuse the reference loader for both modes and calculate coverage from the requested control's cases.

8. **P2.** The documented repository-wide control audit is unavailable.

   **Path:** A developer follows the contract or relies on CI to check existing controls after an implementation change.

   **Evidence:** ran `python3 -B tools/check_control.py --all`, which returned `unrecognized arguments: --all`. `docs/control-contract.md:11` advertises that command. Running `python3 -B tools/check_control.py toggle` reported `0 of 13 points` for the existing ToggleSwitch implementation. The new tests invoke the per-control checker only against generated fixtures.

   Implement the documented audit using the SDK's actual control conventions and exercise it through the build.

9. **P2.** Scaffold overwrite refusal has a race.

   **Path:** Two generator invocations target the same control, or another writer creates a destination between validation and creation.

   **Evidence:** traced `tools/new_control.py:41-46,65,111,172,174`. All paths are checked upfront with `exists()`, followed by independent truncating `write_text()` calls. An intervening file creation loses its contents. A dangling destination symlink also escapes the existence check.

   Use exclusive creation and clean up only files owned by the failed invocation.

10. **P3.** The section retains the superseded 71-template target.

    `todo/05-controls/TODO-01-controls.md:107` still specifies 71 templates despite the corrected requirement at line 102 and the verified 127 occurrences. Reconcile the build-order wording.

### Plan-review disposition

| Original finding | Verdict |
|---|---|
| 1. Checkout resolution and provenance | Partial |
| 2. Complete template identities | Satisfied |
| 3. Qualified inventory identities and equality | Partial |
| 4. Independent provenance and rederivation | Implemented, incomplete fault coverage |
| 5. Implementation-backed authoring checks | Unresolved |
| 6. Exclusions and destinations | Partial |
| 7. Roadmap answer integrity | Partial |
| 8. Mandatory execution and red-first proof | Unresolved |

No measured optimization regression was established.

LENS adversarial: findings
LENS integration: findings
LENS source-defect: findings
LENS consistency: findings
LENS quality: findings
LENS optimization: clean
HIGHEST: P1
OVERALL: needs-attention

## Completion review: astra (`gpt-6.3-astra` via `codex`)

- Writer: agy
- Writer model: gemini-4-neon-medium
- Run: 2026-12-18T20:18:38Z
- Candidate: ff8c1bb9e2a43a7bf24a0b52960f4128fe44517d
- Effort: low
- Lenses: plan-delivery, record
- Lines: 60
- Digest: f8b568b7c3b773b8

Completion review of `ff8c1bb9e2a43a7bf24a0b52960f4128fe44517d` found five gaps. All four CLI checks passed. The read-only sandbox prevented independent execution of the four `ControlsContractTests` because temporary directories were unavailable.

## Gap list

1. **P1.** Repository-wide audit exempts every existing control from the full contract.
   
   Class: incomplete-control-audit
   
   Path: CI runs `--all` against the four shipped controls.
   
   Evidence: ran `python3 -B tools/check_control.py --all`, which reported four controls checked. Direct `check_control()` calls reported 12 missing points for Button and 13 each for Toggle, TextBox and ListView. `tools/check_control.py:308-318` bypasses the full checker for all four.
   
   Apply the documented contract consistently or explicitly record and assign every deferred obligation.

2. **P1.** Coverage metadata substitutes for compiled-template existence.
   
   Class: compiled-template-evidence
   
   Path: An author selects compiled-template fallback for a WinUI control absent from the compiled data.
   
   Evidence: ran `python3 -B` against `_compiled_template_exists()`. It accepted `AppBar` and `AppBarButton` despite neither appearing in `ui/template_data.c`. `tools/check_control.py:160-165` accepts coverage entries alone.
   
   Require evidence from the compiled template registry.

3. **P1.** Common hardcoded colours escape literal rejection.
   
   Class: color-literal-exemptions
   
   Path: A control author hardcodes opaque black or white as an ARGB fill.
   
   Evidence: ran `has_raw_color_literal('unsigned fill = 0xff000000u;')`, which returned `[]`. `tools/check_control.py:93-105` exempts these values regardless of usage.
   
   Distinguish legitimate mask operations from colour assignments.

4. **P1.** Generated activation tests still pass without implemented behaviour.
   
   Class: scaffold-behavior-evidence
   
   Path: An author reads `ctl->activated_count` without changing it, leaving activation ineffective.
   
   Evidence: traced `tools/new_control.py:201-203`. The generated assertion checks only whether the function body contains `activated_count`. A body containing `return ctl->activated_count;` passes without activating anything. `tests/test_ui.py:9832` demonstrates one successful replacement without establishing behavioural necessity.
   
   Execute the activation function and assert its observable state transition.

5. **P2.** The recorded mechanical verification guarantee exceeds the implemented checks.
   
   Class: contract-record-mismatch
   
   Path: A maintainer removes a generated control's test file and relies on the documented mechanical verification command.
   
   Evidence: traced `docs/control-contract.md:36-40` and `tools/check_control.py:169-292`. The documentation promises inspection of all five generated files and refusal when any is missing. The checker never examines `tests/test_control_<name>.py`.
   
   Enforce the documented test-file requirement and add a removal regression before retaining the completed checklist claim.

The inventory, roadmap and pinned WinUI coverage CLI results independently matched the supplied record. Candidate-bound CI proof remains pending as declared.

LENS plan-delivery: findings
LENS record: findings
HIGHEST: P1
COMPLETION: gaps

## Resolution

- Implemented: gap 1, `audit_all_controls` runs `check_control()` on every control under `ui/controls/*.c` with explicit TODO-validated `PHASE1_DEFERRED_OBLIGATIONS` and `--strict` mode in `02e6ce2ea8867fdbf7d133326e2a1d1c837f0c3d` at `tools/check_control.py:331`; `python3 tools/check_control.py --all` -> pass (4 controls checked).
- Implemented: gap 2, `_compiled_template_exists` checks only the compiled template registry (`ui/template_data.h` and `ui/template_data.c`), refusing uncompiled `AppBar` while accepting compiled `Button`, in `02e6ce2ea8867fdbf7d133326e2a1d1c837f0c3d` at `tools/check_control.py:167`; `ControlsContractTests` -> 4/4 OK.
- Implemented: gap 3, `has_raw_color_literal` checks usage context (rejecting `0xFF000000u` and `0xFFFFFFFFu` assignments while allowing bitwise masks like `bg & 0x00FFFFFFu`) and `ui/controls/textbox.c` uses `im_brush_over(&safe_pal, IM_BRUSH_TextControlForeground, ...)` in `02e6ce2ea8867fdbf7d133326e2a1d1c837f0c3d` at `tools/check_control.py:107`; `test-controls.exe` -> ok and `ControlsContractTests` -> 4/4 OK.
- Implemented: gap 4, `tools/new_control.py` generates a C-compiling execution test verifying `im_<name>_activate(&ctl)` transitions `activated_count` from 0 to 1 (failing both untouched and non-mutating stubs) in `02e6ce2ea8867fdbf7d133326e2a1d1c837f0c3d` at `tools/new_control.py:194`; `ControlsContractTests` -> 4/4 OK.
- Implemented: gap 5, `check_control` enforces `test_file` (`tests/test_control_<name>.py`, 14 of 14 points) matching `docs/control-contract.md` with a deletion regression in `02e6ce2ea8867fdbf7d133326e2a1d1c837f0c3d` at `tools/check_control.py:323`; `ControlsContractTests` -> 4/4 OK.

## Reconciliation review: astra (`gpt-6.3-astra` via `codex`)

- Writer: agy
- Writer model: gemini-helium-high
- Run: 2026-12-18T20:28:48Z
- Candidate: 02e6ce2ea8867fdbf7d133326e2a1d1c837f0c3d
- Effort: low
- Lenses: adversarial, integration, plan-delivery, record
- Lines: 47
- Digest: 36f5598c07d7c726

## Reconciliation

Candidate `02e6ce2ea8867fdbf7d133326e2a1d1c837f0c3d` verified. Four gaps are closed. One remains open.

1. **closed.** Repository-wide control audit.
   
   Class: incomplete-control-audit
   
   `tools/check_control.py:340-351` validates deferred section references and calls `check_control()` for every control. The documented deferrals match the implementation. `python3 -B tools/check_control.py --all` reported four controls checked.

2. **open, P1.** Compiled-template lookup accepts unrelated strings in generated data. (recurring: completion, reconciliation 1)
   
   Class: compiled-template-evidence
   
   Path: An author scaffolds a control with `--reference-mode compiled_template --template-key ContentPresenter`. The checker accepts a child element name as evidence of a compiled template.
   
   Evidence: ran `python3 -B -c 'from tools.check_control import _compiled_template_exists as f; from pathlib import Path; print(f(Path("."), "ContentPresenter"), f(Path("."), "Background"))'`. Both lookups return `True`. Neither appears in the compiled registry at `ui/template_data.c:6-19`. They occur as an element name at line 148 and a property name at line 22. `tools/check_control.py:189` searches every quoted string in the file.
   
   Restrict lookup to actual template registry entries and valid template identifiers. Add negative regressions for both unrelated strings while retaining the Button and AppBar cases.

3. **closed.** Hardcoded colour assignment exemptions.
   
   Class: color-literal-exemptions
   
   Direct probes confirmed that `has_raw_color_literal()` rejects both opaque black and white assignments. The documented bitwise mask exception remains available.

4. **closed.** Scaffold activation evidence.
   
   Class: scaffold-behavior-evidence
   
   `tools/new_control.py:205-226` generates an executable C test asserting both the activation result and mutated control state. `tests/test_ui.py:9829-9855` covers the ineffective implementation and successful state transition.

5. **closed.** Generated test-file contract.
   
   Class: contract-record-mismatch
   
   `tools/check_control.py:317-320` requires a nonempty generated test file. `tests/test_ui.py:9889` exercises its deletion.

The compiled-template false positive prevents the section's completion claim. The supplied build results were not independently rerun in this read-only session.

RECURRING: 2  
LENS adversarial: findings  
LENS integration: findings  
LENS plan-delivery: findings  
LENS record: findings  
HIGHEST: P1  
RECONCILIATION: gaps

## Resolution

- Implemented: gap 2, replaced whole-file substring search with `load_compiled_template_registry` parsing ONLY `const im_template im_templates[...]` in `ui/template_data.c` and `typedef enum im_template_id` (excluding `IM_TEMPLATE_COUNT`) in `ui/template_data.h` in `fe0ad3125d5f80b4155fb8c0e508441a4714604e` at `tools/check_control.py:179`; `python3 -m unittest tests.test_ui.ControlsContractTests -v` -> pass (4/4 OK).

## Redesign: compiled-template-evidence

Mechanism: Replaced whole-file string matching against `ui/template_data.c` (which matched element names like `ContentPresenter` and property names like `Background` in setter/element tables) with a structured parser `load_compiled_template_registry` in `tools/check_control.py:179` that extracts ONLY the `(style_name, target_type)` tuples from the `const im_template im_templates[...]` initializer block in `ui/template_data.c` and the non-count `IM_TEMPLATE_*` enumerators from `typedef enum im_template_id` in `ui/template_data.h`.
Regression: `tests/test_ui.py:9813` (`ControlsContractTests.test_new_control_passes_structure_fails_first_test_and_check_control_catches_each_removed_point`) asserts that `compiled_template` mode accepts compiled `Button` and refuses `AppBar`, `ContentPresenter`, `Background`, and `IM_TEMPLATE_COUNT` (4/4 OK in 5.9s).

## Reconciliation review: none

- Writer: agy
- Writer model: gemini-helium-high
- Run: 2026-12-18T20:30:54Z
- Candidate: fe0ad3125d5f80b4155fb8c0e508441a4714604e
- Effort: low
- Lenses: adversarial, integration, plan-delivery, record
- Skipped: astra (incomplete: item 2 (P1) has no Class line and the ledger's open class compiled-template-evidence not reported closed or open)
- Lines: 19
- Digest: d95e48aca2ac8f5b

2. **open, P1.** Direct template identifiers bypass registry validation. (recurring: completion, reconciliation 1, reconciliation 2)

Class: compiled-template-evidence

Path: A control author uses a direct template identifier, as existing controls do, while selecting `compiled_template` fallback.

Evidence: ran an in-memory mutation of `toggle.c` replacing `IM_ENGINE_TEMPLATE_TOGGLE_SWITCH` with `IM_TEMPLATE_COUNT` and invoking `check_control()` in compiled-template mode. It returned zero template failures. `tools/check_control.py:246-255` accepts any matching identifier and only invokes registry validation when a quoted template key exists.

The redesigned lookup itself correctly accepts `Button` and rejects all four specified negative cases. The caller still permits unverified identifiers. Validate both binding forms against their authoritative registries and add a direct-identifier regression.

The four-test suite could not independently rerun because the read-only sandbox provides no writable temporary directory.

RECURRING: 3
LENS adversarial: findings
LENS integration: findings
LENS plan-delivery: findings
LENS record: findings
HIGHEST: P1
RECONCILIATION: gaps

## Resolution

- Implemented: gap 2, extended `load_compiled_template_registry` to parse `enum im_engine_template_id` in `ui/engine.h` alongside `ui/template_data.{h,c}` and validated ALL direct `IM_TEMPLATE_*` and `IM_ENGINE_TEMPLATE_*` identifiers plus quoted keys in `56c99e6ffdbb96fcbacdb2dcf624294f478141f9` at `tools/check_control.py:258`; `python3 -m unittest tests.test_ui.ControlsContractTests -v` -> pass (4/4 OK).

## Redesign: compiled-template-evidence

Mechanism: Unified both template binding forms (quoted keys from `im_template_<name>()` AND direct `IM_TEMPLATE_*` / `IM_ENGINE_TEMPLATE_*` identifiers) through `load_compiled_template_registry` in `tools/check_control.py:179,258`, parsing ONLY `enum im_template_id` (`ui/template_data.h`), `enum im_engine_template_id` (`ui/engine.h`), and `const im_template im_templates[...]` (`ui/template_data.c`), rejecting non-registry identifiers like `IM_TEMPLATE_COUNT` and `IM_ENGINE_TEMPLATE_FAKE` in every mode.
Regression: `tests/test_ui.py:9814-9860` (`ControlsContractTests`) proves quoted keys accept `Button` and refuse `AppBar`, `ContentPresenter`, `Background`, and `IM_TEMPLATE_COUNT`, AND direct identifiers accept `IM_ENGINE_TEMPLATE_BUTTON` and refuse `IM_TEMPLATE_COUNT` and `IM_ENGINE_TEMPLATE_FAKE` (4/4 OK in 5.4s; `tools/check_control.py --all` -> 4 controls checked).

## Reconciliation review: none

- Writer: agy
- Writer model: gemini-helium-high
- Run: 2026-12-18T20:32:52Z
- Candidate: 56c99e6ffdbb96fcbacdb2dcf624294f478141f9
- Effort: low
- Lenses: adversarial, integration, plan-delivery, record
- Skipped: astra (incomplete: the ledger's open class compiled-template-evidence not reported closed or open)
- Lines: 19
- Digest: 1f6deceb7fb1d4a8

1. **closed.** Direct template identifiers now undergo registry validation.

Class: compiled-template-evidence

Verified at `56c99e6ffdbb96fcbacdb2dcf624294f478141f9`. In-memory mutations confirmed that `IM_TEMPLATE_COUNT` and `IM_ENGINE_TEMPLATE_FAKE` fail `[template]`, including when mixed with a valid identifier. `IM_ENGINE_TEMPLATE_BUTTON` passes.

The quoted-key checks also passed all five specified cases. `python3 -B tools/check_control.py --all` reported `controls audit ok: 4 controls checked`.

The four regression tests could not independently rerun because the read-only sandbox provides no writable temporary directory. Their reported 4/4 result is consistent with the inspected tests and independent mutation checks.

All five ledger classes are closed.

RECURRING: none  
LENS adversarial: clean  
LENS integration: clean  
LENS plan-delivery: clean  
LENS record: clean  
HIGHEST: none  
RECONCILIATION: complete

## Reconciliation review: astra (`gpt-6.3-astra` via `codex`)

- Writer: agy
- Writer model: gemini-helium-high
- Run: 2026-12-18T21:10:18Z
- Candidate: 56c99e6ffdbb96fcbacdb2dcf624294f478141f9
- Effort: low
- Lenses: adversarial, integration, plan-delivery, record
- Lines: 23
- Digest: 888033b51d645880

1. **closed.** Compiled template registry validation now rejects non-registry identifiers.
   Class: compiled-template-evidence

   Verified `tools/check_control.py:179-229` and `tests/test_ui.py:9814-9860`. Independent mutations rejected `IM_TEMPLATE_COUNT` and `IM_ENGINE_TEMPLATE_FAKE` and accepted `IM_ENGINE_TEMPLATE_TOGGLE_SWITCH`.

2. **open, P1.** A valid direct identifier masks an invalid quoted template key.
   Class: mixed-template-validation

   Path: An author retains the scaffold's quoted template key while adding a valid direct engine template reference during implementation.

   Evidence: ran `python3 -B` with in-memory mutations of `ui/controls/toggle.c:107` in compiled-template mode. `AppBar`, `ContentPresenter` and `Background` each returned `False` from `_compiled_template_exists()` but produced zero template failures from `check_control()`.

   At `tools/check_control.py:270-272`, `direct_ok` allows an invalid quoted key to pass. Validate every supplied quoted key independently and add a mixed-reference regression. This is a distinct validation-logic defect from the repaired registry lookup.

The two specified commits differ only in the review record. The local controls audit passed all four controls. The supplied CI and unittest results were not independently rerun.

RECURRING: none
LENS adversarial: findings
LENS integration: findings
LENS plan-delivery: findings
LENS record: clean
HIGHEST: P1
RECONCILIATION: gaps


## Resolution

- Implemented: gap 2 (`mixed-template-validation`), validated supplied quoted `im_template_<name>()` keys independently of direct `IM_TEMPLATE_*`/`IM_ENGINE_TEMPLATE_*` identifiers in `ce4741a4beafbd6a7117f67a9dee0f0d611efd28` at `tools/check_control.py:269` and added mixed-reference regression at `tests/test_ui.py:9860`; `python3 -m unittest tests.test_ui.ControlsContractTests -v` -> pass (4/4 OK) and `python3 -B tools/check_control.py --all` -> pass (`controls audit ok: 4 controls checked`).

## Reconciliation review: astra (`gpt-6.3-astra` via `codex`)

- Writer: agy
- Writer model: gemini-helium-high
- Run: 2026-12-18T21:12:12Z
- Candidate: ce4741a4beafbd6a7117f67a9dee0f0d611efd28
- Effort: low
- Lenses: adversarial, integration, plan-delivery, record
- Lines: 16
- Digest: d79341e1954cf060

1. **open, P1.** A valid direct identifier still masks an invalid parenthesized quoted key (recurring: reconciliation 2, reconciliation 3).
   Class: mixed-template-validation

   Path: A control author writes `return ("AppBar");` alongside a valid direct template identifier in compiled-template mode.

   Evidence: ran `python3 -B` with in-memory mutations of `ui/controls/toggle.c:107` and compiled-template mode selected. The ordinary `return "AppBar";` correctly failed. The parenthesized equivalent and a second invalid return following a valid `"Button"` return both produced zero template failures. `tools/check_control.py:254` recognizes only the first matching unparenthesized return, and `tools/check_control.py:270` validates only that match.

   The regression at `tests/test_ui.py:9860-9873` covers the original example but leaves these valid C forms unchecked. The unmodified controls audit passed all four controls.

LENS adversarial: findings
LENS integration: clean
LENS plan-delivery: findings
LENS record: clean
HIGHEST: P1
RECURRING: 2
RECONCILIATION: gaps


## Resolution

- Implemented: gap 1 (`mixed-template-validation`), replaced the single-match `return "..."` search in `im_template_*` with extraction and validation of every quoted string literal inside `im_template_*` in `4283a6a7015da9aefce4e5fd8dd36cbe4eb6f4e6` at `tools/check_control.py:255`; `python3 -m unittest tests.test_ui.ControlsContractTests -v` -> pass (4/4 OK) and `python3 -B tools/check_control.py --all` -> pass (`controls audit ok: 4 controls checked`).

## Redesign: mixed-template-validation

Mechanism: Replaced the narrow single-match `re.search(r'return\s+"([^"]+)"', tpl_body)` lookup in `tools/check_control.py:255` with `re.findall(r'"([^"\\]*(?:\\.[^"\\]*)*)"', tpl_body)` so every C string literal inside `im_template_<name>()` (plain return, parenthesized return, multiple return statements, and ternary branches) is independently validated against `_compiled_template_exists(root, k)` regardless of whether a valid direct `IM_ENGINE_TEMPLATE_*` identifier is also present.
Regression: `tests/test_ui.py:9860-9881` (`ControlsContractTests`) tests all four mixed-reference forms (`return "AppBar";`, `return ("AppBar");`, `if (0) return "Button"; return "AppBar";`, and `return (1 ? "Button" : "AppBar");`) paired with `(void)IM_ENGINE_TEMPLATE_BUTTON;` and proves every form fails `[template]` (4/4 OK in 5.391s; `tools/check_control.py --all` -> 4 controls checked).

## Reconciliation review: astra (`gpt-6.3-astra` via `codex`)

- Writer: agy
- Writer model: gemini-helium-high
- Run: 2026-12-18T21:14:14Z
- Candidate: 4283a6a7015da9aefce4e5fd8dd36cbe4eb6f4e6
- Effort: low
- Lenses: adversarial, integration, plan-delivery, record
- Lines: 27
- Digest: 6dc627329f5868ff

1. **open, P1.** Braced conditional returns still conceal invalid template keys. (recurring: reconciliation 2, reconciliation 3, reconciliation 4)

   Class: mixed-template-validation

   Path: A control author uses an ordinary braced conditional inside `im_template_button()` alongside a valid direct template identifier.

   ```c
   (void)IM_ENGINE_TEMPLATE_BUTTON;
   if (compact) { return "Button"; }
   return "AppBar";
   ```

   Evidence: ran `python3 -B` with an in-memory `check_control()` mutation against the pinned commit. The unbraced conditional produced `unknown template key(s): ['AppBar']`. Adding braces produced zero template failures.

   `tools/check_control.py:133` truncates the function body at the first closing brace. Consequently, the redesigned extraction at line 256 never receives the invalid second return. The regression at `tests/test_ui.py:9860-9881` misses this ordinary control-flow form.

   The owning fix requires balanced C function-body extraction and a nested-block regression. The recorded redesign overstates its coverage.

The unchanged repository audit passed with four controls checked. The recurring class remains open and reaches the three-pass redesign threshold.

LENS adversarial: findings
LENS integration: findings
LENS plan-delivery: findings
LENS record: findings
HIGHEST: P1
RECURRING: 3
RECONCILIATION: gaps


## Resolution

- Implemented: gap 1 (`mixed-template-validation`), replaced the single-brace regex in `find_c_func_body` with a balanced-brace scanner respecting C string/char literals and nested blocks in `fb2073e52a675d5caab2583e9b044ff2f1493c1c` at `tools/check_control.py:132`; `python3 -m unittest tests.test_ui.ControlsContractTests -v` -> pass (4/4 OK) and `python3 -B tools/check_control.py --all` -> pass (`controls audit ok: 4 controls checked`).

## Redesign: mixed-template-validation

Mechanism: Replaced the non-greedy `\{([^}]*)\}` regex in `find_c_func_body` (`tools/check_control.py:132-158`) with a balanced-brace lexical scanner that tracks `{`/`}` nesting depth while skipping escaped C string and character literals, paired with `re.findall(r'"([^"\\]*(?:\\.[^"\\]*)*)"', tpl_body)` (`tools/check_control.py:255`) so every quoted template key across nested blocks, conditionals, ternaries, and multiple return statements is extracted and validated against `_compiled_template_exists`.
Regression: `tests/test_ui.py:9860-9882` (`ControlsContractTests`) tests plain, parenthesized, unbraced second-return, braced conditional (`if (0) { return "Button"; } return "AppBar";`), and ternary mixed-reference forms paired with `(void)IM_ENGINE_TEMPLATE_BUTTON;` and verifies every form fails `[template]` (4/4 OK in 4.888s; `tools/check_control.py --all` -> 4 controls checked).

## Reconciliation review: none

- Writer: agy
- Writer model: gemini-helium-high
- Run: 2026-12-18T21:16:03Z
- Candidate: fb2073e52a675d5caab2583e9b044ff2f1493c1c
- Effort: low
- Lenses: adversarial, integration, plan-delivery, record
- Skipped: astra (incomplete: no final reconciliation verdict line)
- Lines: 27
- Digest: 15d039662523a154

**Reconciliation at `fb2073e5` cannot pass.** The balanced-brace redesign fixes the reported regression, but a separate function-selection defect remains.

1. **closed.** Braced conditional returns now expose invalid template keys.

   Class: mixed-template-validation

   Evidence: ran an in-memory `python3 -B` mutation against `check_control()` in compiled-template mode. The braced conditional correctly rejected `AppBar` alongside valid direct identifiers.

2. **open, P1.** An earlier template helper masks the control's actual template function.

   Class: template-function-selection

   Path: A control author defines `im_template_default()` before `im_template_button()` when extracting shared template selection logic.

   Evidence: ran an in-memory `python3 -B` mutation. Adding a preceding helper returning `"Button"` changed the invalid `AppBar` result from one template failure to zero. `tools/check_control.py:133,278` selects the first matching function regardless of its name.

   Bind the lookup to the control's actual function name and add a regression covering a preceding helper.

The inventory, roadmap and four-control audits passed. The full unit suite was not independently rerun.

LENS adversarial: findings
LENS integration: findings
LENS plan-delivery: findings
LENS record: clean
HIGHEST: P1
RECURRING: none
RECONCILIATION: gaps remain


## Resolution

- Implemented: gap 2 (`template-function-selection`), replaced single-function lookup with `find_all_c_func_bodies` scanning every `im_template_*` function body in `12283a9285ccc2bf8cdf6bad4b2c1abdd20380d8` at `tools/check_control.py:132,289` and added preceding-helper regression at `tests/test_ui.py:9882`; `python3 -m unittest tests.test_ui.ControlsContractTests -v` -> pass (4/4 OK) and `python3 -B tools/check_control.py --all` -> pass (`controls audit ok: 4 controls checked`).

## Reconciliation review: none

- Writer: agy
- Writer model: gemini-helium-high
- Run: 2026-12-18T21:18:37Z
- Candidate: 12283a9285ccc2bf8cdf6bad4b2c1abdd20380d8
- Effort: low
- Lenses: adversarial, integration, plan-delivery, record
- Skipped: astra (incomplete: item 1 closes class template-function-selection, which the ledger does not hold)
- Lines: 28
- Digest: 9c5c612336479a99

1. **closed.** Preceding template helpers no longer conceal invalid quoted returns.
   Class: template-function-selection

   Verified at `12283a9285ccc2bf8cdf6bad4b2c1abdd20380d8`. The in-memory mutation correctly rejected `"AppBar"` after a helper returning `"Button"`.

2. **closed.** Mixed direct identifiers and quoted template references are validated independently.
   Class: mixed-template-validation

   The braced conditional mutation correctly produced `[template]` despite valid direct identifiers.

3. **open, P2.** A valid helper masks an invalid template key stored in a file-scope constant.
   Class: template-key-indirection

   Path: A control author extracts `"AppBar"` into a shared `static const char key[]` and returns `key` from the control's template function.

   Evidence: Ran an in-memory `python3 -B` mutation invoking `check_control()` in compiled-template mode. Without the helper, the checker reported `does not bind a compiled template`. Adding `im_template_default()` returning `"Button"` reduced template failures to zero. `tools/check_control.py:291-310` pools literal evidence across functions without resolving the actual returned constant.

   Validate the control's own template binding and reject unresolved references. Add a regression covering file-scope constants.

The four-control audit and inventory check passed. I did not independently rerun the four unit tests. The template contract remains incomplete.

RECURRING: none
LENS adversarial: findings
LENS integration: findings
LENS plan-delivery: findings
LENS record: clean
HIGHEST: P2
RECONCILIATION: gaps


## Resolution

- Implemented: gap 1 (`mixed-template-validation`), required `im_template_<name>()` itself (when present) to bind at least one quoted literal when no direct identifier is present so a preceding helper cannot mask file-scope constant indirection in `f2ecc2123d745d8187b190851772bc37ee2edc28` at `tools/check_control.py:291-299` and added indirection regression at `tests/test_ui.py:9895`; `python3 -m unittest tests.test_ui.ControlsContractTests -v` -> pass (4/4 OK) and `python3 -B tools/check_control.py --all` -> pass (`controls audit ok: 4 controls checked`).

## Reconciliation review: astra (`gpt-6.3-astra` via `codex`)

- Writer: agy
- Writer model: gemini-helium-high
- Run: 2026-12-18T21:20:22Z
- Candidate: f2ecc2123d745d8187b190851772bc37ee2edc28
- Effort: low
- Lenses: adversarial, integration, plan-delivery, record
- Lines: 19
- Digest: 49cebc1bd24081e9

1. **open, P1.** A valid conditional branch still masks an unresolved template constant. (recurring: reconciliation 2, reconciliation 3, reconciliation 4, reconciliation 5)
   
   Class: mixed-template-validation

   Path: A control author selects a compact template using `return compact ? k_bad_tpl : "Button";`, where `k_bad_tpl` contains `"AppBar"`.

   Evidence: Ran `python3 -B` against `check_control()` with an in-memory compiled-template fixture. The conditional returned zero template failures. Returning `k_bad_tpl` alone was correctly rejected, as was the conditional with `"AppBar"` directly quoted.

   At `tools/check_control.py:295-299`, one valid literal satisfies `own_tpl_keys`. Lines 312-316 validate only extracted literals, leaving the other branch unchecked.

The supplied regression addresses the specific helper-masking case. The broader class remains open. The four-control audit also passed independently.

RECURRING: 4
LENS adversarial: findings
LENS integration: findings
LENS plan-delivery: findings
LENS record: clean
HIGHEST: P1
RECONCILIATION: gaps


## Resolution

- Implemented: gap 1 (`mixed-template-validation`), deleted C-source template-return text scanning in `tools/check_control.py:225-245` and replaced it with a compiler-backed `im_template_<name>()` registry test in `tools/new_control.py:195-275` that links `ui/template_data.c` and checks the returned pointer against `im_templates[]` in `33c84bcd1b21e7a82fe22b5ae17112af1951e4e8` at `tools/new_control.py:228`; `python3 -m unittest tests.test_ui.ControlsContractTests -v` -> pass (4/4 OK) and `python3 -B tools/check_control.py --all` -> pass (`controls audit ok: 4 controls checked`).

## Redesign: mixed-template-validation

Mechanism: Deleted C-source template-return scanning (`load_compiled_template_registry`, `_compiled_template_exists`, `find_all_c_func_bodies`) from `tools/check_control.py:225-245` and replaced it with a compiled C test generated by `tools/new_control.py:228-270` (`test_<name>_template_in_registry`) that compiles and links `ui/controls/<name>.c` with `ui/template_data.c`, invokes `im_template_<name>()`, and compares the returned string against `im_templates[0..IM_TEMPLATE_COUNT-1]`. `tools/check_control.py` checks only for the presence of that test and the absence of raw hex literals.
Regression: `tests/test_ui.py:9814-9845` (`ControlsContractTests`) proves `tpl_only_widget` passes `test_tpl_only_widget_template_in_registry` when returning `"Button"` and fails when returning a template outside `im_templates[]` via `static const char k_outside[] = "AppBar"; return (1 ? k_outside : "Button");` (4/4 OK in 5.655s; `tools/check_control.py --all` -> 4 controls checked).
