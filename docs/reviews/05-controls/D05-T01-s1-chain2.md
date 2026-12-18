## Plan review: astra (`gpt-6.3-astra` via `codex`)

- Writer: agy
- Writer model: gemini-4-neon-medium
- Run: 2026-12-18T22:11:48Z
- Candidate: 9c96571c84f91e86154a3d8b05fee79ab76ece18
- Effort: medium
- Lenses: plan
- Lines: 109
- Digest: 9cf8319896642aba

The plan has gaps. The corrected compiler-backed template test is present, but several acceptance criteria still allow invalid controls to pass.

I ran all four offline checks successfully.

| Check | Verified result |
|---|---|
| `inventory.py --check` | 855 records across 7 files |
| `check_control.py --all` | 4 controls |
| `check_control.py --winui-coverage` | 77 folders and 127 templates |
| `check_roadmap.py` | 391 mappings and 21 detailed answers |

I also ran in-memory fault injections against the actual checker without modifying the checkout.

### Findings

1. **P1.** The compiler-backed registry test can disappear from test discovery without failing the contract.

   **Path:** An author renames the generated test method or converts it into a helper while reorganising control tests.

   **Evidence:** Ran `python3 -B` with an in-memory scaffold, renaming `test_check_box_template_in_registry` to `helper_check_box_template_in_registry`. `check_control()` returned `[]`. `tools/check_control.py:227-232` checks only for two strings. `tests/test_ui.py:9892` removes a string rather than disabling discovery.

   Require a discoverable, executable registry test. Plant a renamed or removed test while retaining its registry identifiers, and verify that the contract refuses it.

2. **P1.** Registry membership does not establish that the control uses its own template.

   **Path:** An author copies an existing control or supplies an incorrect `--template-key` that belongs to another implemented control.

   **Evidence:** Traced `tools/new_control.py:237-243`. Any registered key or target type succeeds. `ui/template_data.c:7-13` contains both Button and ToggleSwitch entries. The regression at `tests/test_ui.py:9818-9845` exercises only an unregistered template.

   Bind the returned template to the expected control or an explicitly approved template mapping. Add a wrong-but-registered template mutation.

3. **P1.** The matrix check accepts missing required visual states.

   **Path:** A control author omits a state while editing its reference cases.

   **Evidence:** Ran `python3 -B` with the generated CheckBox fixture and removed every `Disabled` case. `check_control()` returned `[]`. `tools/check_control.py:238-241,319-321` requires only two distinct states. The generator at `tools/new_control.py:144-158` supplies five generic states, while `todo/05-controls/TODO-01-controls.md:293` specifies distinct checked, unchecked and indeterminate states.

   Require the matrix to cover the control's declared template states. Test deletion of an entire required state while retaining valid JSON, themes, scales and directions.

4. **P1.** Header colour literals escape the mechanical audit.

   **Path:** A developer places a hardcoded fill in a control header as a shared constant.

   **Evidence:** Ran `python3 -B` with `#define FILL 0xFF112233u` added to the generated header. `check_control()` returned `[]`. `tools/check_control.py:212-226` reads both files but sends only the C implementation to the colour checker.

   Include control headers in literal enforcement and add a header mutation. Reconcile the contract's duration-literal prohibition at `docs/control-contract.md:13` with its named checks too.

5. **P1.** Reference-package fallback is selectable without establishing eligibility.

   **Path:** An author invokes `new_control.py --reference-mode compiled_template` for a control available in the live reference package.

   **Evidence:** Traced `tools/new_control.py:46-57` and `tools/check_control.py:174-181`. The directory determines the reference mode. Neither establishes eligibility against `reference/package.json:151-186`. `tests/test_ui.py:9803-9816` explicitly accepts a fallback fixture using Button.

   Require an authoritative missing-control declaration, the corresponding compiled template and rejection of conflicting manifests. Add positive and negative eligibility tests.

6. **P2.** The threat model omits interrupted inventory publication and scaffold recovery.

   **Path:** An inventory refresh encounters a missing source blob, full disk or locked destination after earlier files have been written. A scaffold operation encounters an interruption between file creations.

   **Evidence:** Traced `tools/inventory.py:482-504,626-634`. Source files are overwritten sequentially before validation. `tools/new_control.py:275-282` handles ordinary exceptions but cannot recover an interrupted process.

   Extend the threat model and acceptance criteria to cover partial writes, preservation of existing data, interrupted operations and safe retry. Verify a failed refresh leaves a recoverable inventory and a failed scaffold does not overwrite existing work.

7. **P2.** The four shipped controls have deferrals without complete owning obligations.

   **Path:** Phase-3 authors complete the referenced sections while existing controls continue to receive exemptions.

   **Evidence:** Ran `python3 -B tools/check_control.py --all --strict`. It reported outstanding mechanical obligations that ordinary `--all` suppresses. `tools/check_control.py:37-54,346-356` verifies that the referenced headings exist. However, §6 at `todo/05-controls/TODO-01-controls.md:240-258` covers RepeatButton, ToggleButton and HyperlinkButton, while §55 at lines 1862-1878 covers matrix comparisons. Neither explicitly owns all the assigned retrofits for Button, ListView, TextBox and ToggleSwitch.

   Record the exact outstanding obligations in their receiving sections and define when each exemption expires.

8. **P2.** The contract, roadmap answers and acceptance counts disagree.

   **Path:** An author implements the stated 13-point contract and omits the fourteenth behavioural test obligation.

   **Evidence:** Traced `todo/05-controls/TODO-01-controls.md:109,112`, `docs/control-contract.md:11-30`, `tools/check_control.py:18-33` and `tests/test_ui.py:9881-9905`. The checker and regression exercise 14 points. `tools/check_roadmap.py:83-87` and `docs/os-roadmap-answers.md:15-16` preserve the obsolete count.

   Establish one authoritative list of 14 points. Require a regression that checks the documented obligations against the checker, including `test_file`.

9. **P2.** The exclusion acceptance criterion is stronger than its checker.

   **Path:** A maintainer changes the explanation for an excluded folder during a pin update while retaining its category.

   **Evidence:** Ran `python3 -B` with the Charts reason changed to `browser service`. `check_winui_coverage()` returned `[]`. `tools/check_control.py:513-521` accepts any nonempty reason for an approved category. The plan at lines 104 and 116 promises exact reasons.

   Validate the approved reason or explicitly define the category as the authoritative reason. Test a swapped explanation separately from a swapped category.

10. **P2.** The generated control reads its visual state before initialisation.

    **Path:** Every generated activation driver and gallery stub constructs an uninitialised local control and immediately calls its initializer.

    **Evidence:** Traced `tools/new_control.py:87-89,118-125,138-140,211-214`. The initializer assigns `ctl->visual_state` from a function that first reads that same uninitialised field.

    Require deterministic initialization and a regression that verifies the initial visual state from a deliberately prefilled control.

11. **P3.** The build order retains obsolete template counts and incomplete checkout instructions.

    Line 109 still specifies 71 templates and a single bootstrap checkout location despite the corrections at lines 104 and 109. The verified count is 127. Consolidate the corrected requirements into the build order and update the historical review reference to the preserved chain.

### Plan verdict

The inventory-first build order is sound. The current offline checks establish baseline coverage, but the planted faults demonstrate that the test checkpoint does not yet prove the full authoring contract. The threat model needs the write-failure and recovery paths above.

Ctrl+K reach, user settings and application undo are outside this tooling section. Persistence and recovery apply to the inventory and scaffold writers.

LENS plan: findings
HIGHEST: P1
PLAN: gaps
OVERALL: needs-attention

## Plan Resolution

All 11 plan-review findings from `docs/reviews/05-controls/D05-T01-s1.md` have been folded into `todo/05-controls/TODO-01-controls.md`, `docs/control-contract.md`, `docs/os-roadmap-answers.md`, `tools/check_control.py`, `tools/new_control.py`, `tools/inventory.py`, `tools/check_roadmap.py`, and `tests/test_ui.py` (`ControlsContractTests` 4/4 OK in 7.1s):
- P1 #1 (`discoverable registry test`): `tools/check_control.py` uses `ast.parse` (`_has_discoverable_registry_test`) to require an actual `unittest.TestCase` `def test_*` method testing `im_template_<name>`, `IM_CONTROL_TEMPLATE_KEY`, `im_templates`, and `IM_TEMPLATE_COUNT`. Verified by renaming `test_sample_widget_template_in_registry` to `helper_...`.
- P1 #2 (`control uses its own template`): `tools/new_control.py` emits `#define IM_CONTROL_TEMPLATE_KEY` and asserts `strcmp(tpl, IM_CONTROL_TEMPLATE_KEY) == 0` alongside `im_templates[]` lookup. Verified by returning `"ToggleSwitch"` for a `"Button"` control.
- P1 #3 (`declared visual states`): `tools/new_control.py` emits `#define IM_CONTROL_STATES` and `tools/check_control.py` requires `reference/cases/` to cover every declared state. Verified by deleting `"Disabled"` while keeping 4 valid states.
- P1 #4 (`header colour literals + duration wording`): `has_raw_color_literal` now checks both `.h` and `.c` (verified with `#define BAD_FILL 0xFF112233u` in `.h`), and `docs/control-contract.md` aligns with the named hex-colour check.
- P1 #5 (`compiled_template eligibility`): gated against `reference/package.json` `missing_controls` (refused for `Button`, accepted for `DataGrid`, conflicting dual manifests refused).
- P2 #6 (`atomic inventory refresh`): `tools/inventory.py` stages and validates refreshes in a sibling temp directory with rollback on I/O failure (verified by failed-refresh preservation test).
- P2 #7 (`Phase-1 deferrals`): exact retrofit obligations and exemption expiration recorded in `§5`, `§6`, `§30`, and `§55` of `todo/05-controls/TODO-01-controls.md`.
- P2 #8 (`14-point contract`): unified at 14 points across `docs/control-contract.md`, `tools/check_control.py`, `docs/os-roadmap-answers.md`, `tools/check_roadmap.py`, and `todo/05-controls/TODO-01-controls.md`, with a 1:1 regression test against `CONTRACT_POINTS`.
- P2 #9 (`exact exclusion reason`): `EXACT_ALLOWED_EXCLUSIONS` validates `(category, exact_reason)` pairs (verified by swapping `Charts`'s reason to `"browser service"`).
- P2 #10 (`deterministic init`): `im_<name>_init` sets `ctl->visual_state = 0;` before calling `im_state_<name>(ctl)` (verified from `memset(&ctl, 0xA5, sizeof(ctl))`).
- P3 #11 (`build order`): consolidated to 127 templates, all 3 WinUI checkout paths, and `D05-T01-s1-chain1.md`.
