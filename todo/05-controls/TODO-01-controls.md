---
schema_version: 1
id: controls
domain: 05-controls
status: active
title: "TODO-01 -- Controls"
---

# TODO-01 -- Controls

> **Goal:** Every everyday control of WinUI, and the few the OS adds, drawn and behaving as the real one, on the OS's engines or on this kit's own.

> **Current state:** **Groomed 2026-11-23:** 29 of the 30 sections carried the same four items, none waited for the engine and none was a surface. §1 to §30 keep their addresses; sections that held several controls were split into §31 to §55. Template files, states and automation roles were read from the pinned WinUI commit. Measured 2026-11-23: the button is drawn; `01-interface` builds the first four controls.

## Inputs

- `docs/specs/2026-11-23-interface-and-apps-design.md`: where a feature belongs, and parts.
- `docs/os-roadmap/`: the OS sections whose work moved here.
- `todo/05-controls/TODO-02-more-controls.md` and `todo/05-controls/TODO-03-dialogs.md`: the rest.
- The WinUI checkout at `tools/winui/pin.json`; paths named `controls/dev/` and `dxaml/` are in it.

## Outcome

- Each control meets the authoring contract.
- The OS can import the controls and run them on its own engines.

**Adjacency:** all=not-applicable (controls hold no records, settings or reports; programs own those)

**Adjacency rationale:** A control shows and edits what the program gives it; the program decides what is kept.

## Implementation Order

| Order | Section | Deliverable | Depends On | Status |
| ----- | ------- | ----------- | ---------- | ------ |
| 1 | §1 | Inventory, coverage and authoring contract | D01 T01 §7, D01 T01 §17, D06 T01 §1 | [x] |
| 2 | §2 | Scroll view | §1, §5, D01 T01 §9, D07 T01 §4 | [ ] |
| 3 | §3 | Pop-ups, flyouts and light dismissal | §1, §5, D01 T01 §12, D01 T01 §15, D07 T01 §1 | [x] |
| 4 | §4 | Commands and data lists | §1 | [ ] |
| 5 | §5 | Automation peers and inventory ids | §1 | [x] |
| 6 | §6 | Repeat, toggle and hyperlink buttons | §4, §5 | [ ] |
| 7 | §7 | Check box | §5, D01 T01 §13 | [ ] |
| 8 | §8 | Slider | §5, §14 | [ ] |
| 9 | §9 | Text box fields and multi-line text | §2, §12, §4, §5, D01 T02 §4 | [ ] |
| 10 | §10 | Number box | §9 | [ ] |
| 11 | §11 | Combo box | §2, §3, §9 | [ ] |
| 12 | §12 | Menu flyout and context menu | §3, §5 | [x] |
| 13 | §13 | Command bar and tool bar | §6, §12 | [ ] |
| 14 | §14 | Tooltips | §3 | [x] |
| 15 | §15 | Content dialog | §3, §5, D01 T01 §7 | [ ] |
| 16 | §16 | Info bar | §6 | [ ] |
| 17 | §17 | Tab view | §6, §12, §20, D07 T01 §7 | [ ] |
| 18 | §18 | Navigation view | §2, §12, §44 | [ ] |
| 19 | §19 | Expander | §6 | [ ] |
| 20 | §20 | Items repeater and items view | §2, §4 | [ ] |
| 21 | §21 | Tree view | §20, D07 T01 §7 | [ ] |
| 22 | §22 | Flip view and pips pager | §20 | [ ] |
| 23 | §23 | Split view | §3 | [ ] |
| 24 | §24 | Calendar view | §2, §5, D06 T01 §5 | [ ] |
| 25 | §25 | Colour picker | §8, §10, §11, D01 T01 §13 | [ ] |
| 26 | §26 | Rating control | §5 | [ ] |
| 27 | §27 | Title bar | §5, D01 T01 §7, D07 T01 §1 | [x] |
| 28 | §28 | Media transport controls | §6, §8, §12 | [ ] |
| 29 | §29 | Classic controls with no modern form | §6, §9, §10, §13, §20 | [ ] |
| 30 | §30 | Controls gallery | §9, §18, §20, §55 | [ ] |
| 31 | §31 | Scroll bars | §2 | [ ] |
| 32 | §32 | Split, toggle split and drop-down buttons | §6, §12 | [ ] |
| 33 | §33 | Radio buttons | §5 | [ ] |
| 34 | §34 | Group box and separator | §1, §5 | [ ] |
| 35 | §35 | Progress bar | §5 | [ ] |
| 36 | §36 | Progress ring | §5, D01 T01 §13 | [ ] |
| 37 | §37 | Password box | §9 | [ ] |
| 38 | §38 | Rich edit box | §9, D01 T02 §4, D01 T02 §14 | [ ] |
| 39 | §39 | Spelling marks | §9 | [ ] |
| 40 | §40 | Auto-suggest and search box | §2, §3, §9 | [ ] |
| 41 | §41 | Menu bar | §12 | [ ] |
| 42 | §42 | Command bar flyout | §13 | [ ] |
| 43 | §43 | Teaching tip | §3, §6 | [ ] |
| 44 | §44 | Info badge | §5 | [ ] |
| 45 | §45 | Person picture | §44, D01 T01 §11 | [ ] |
| 46 | §46 | Selector bar and segmented control | §20 | [ ] |
| 47 | §47 | Breadcrumb bar | §12, §20 | [ ] |
| 48 | §48 | Settings card and settings expander | §6, §19 | [ ] |
| 49 | §49 | Grid view | §20, D07 T01 §7 | [ ] |
| 50 | §50 | List view groups, reorder and columns | §20, §31, §29, T02 §5, D07 T01 §7 | [ ] |
| 51 | §51 | Semantic zoom | §49 | [ ] |
| 52 | §52 | Two-pane view and splitter | §23 | [ ] |
| 53 | §53 | Date and time pickers | §3, §11, §24 | [ ] |
| 54 | §54 | Status bar | §1, §5 | [ ] |
| 55 | §55 | State matrix | §4, §5 | [ ] |

## 1. Inventory, coverage and authoring contract

> **Started:** 2026-12-18T22:32Z

**Corrected 2026-12-19:** re-planned with `todo-graph.py replan`; the build first began at 2026-12-18T22:08Z; its review chain is kept as `docs/reviews/05-controls/D05-T01-s1-chain2.md`.

**Corrected 2026-12-19:** re-planned with `todo-graph.py replan` for a single `gemini-4-neon-medium` review chain after the Helium trial ended; the build first began at 2026-12-18T20:01Z and its prior review chain is kept as `docs/reviews/05-controls/D05-T01-s1-chain1.md`. In `33c84bc` and the follow-up plan-review fixes, all 11 findings from `docs/reviews/05-controls/D05-T01-s1.md` are folded: (1) `tools/check_control.py` uses `ast.parse` to require a discoverable `unittest.TestCase` `def test_*` method testing `im_template_<name>`, `IM_CONTROL_TEMPLATE_KEY`, `im_templates`, and `IM_TEMPLATE_COUNT`; (2) generated `test_<name>_template_in_registry` binds `im_template_<name>()` to `IM_CONTROL_TEMPLATE_KEY` as well as registry presence; (3) `ui/controls/<name>.h` declares `IM_CONTROL_STATES` and `check_control.py` requires `reference/cases/` to cover every declared state; (4) `has_raw_color_literal` checks both `.h` and `.c`, and `docs/control-contract.md` drops the unbacked duration-literal wording; (5) `compiled_template` fallback is allowed only for controls declared in `reference/package.json` `missing_controls` with matching `compiled_template`, and conflicting dual manifests are refused; (6) `tools/inventory.py` stages and validates refreshes in a sibling temporary directory with rollback on failure; (7) Phase-1 exemptions for `button`, `listview`, `textbox`, and `toggle` are recorded in receiving sections `§5`, `§6`, `§30`, and `§55` and expire as each ships; (8) contract count is unified at 14 points (including `test_file`) across `docs/control-contract.md`, `tools/check_control.py`, `docs/os-roadmap-answers.md`, and `tools/check_roadmap.py`; (9) `EXACT_ALLOWED_EXCLUSIONS` validates exact `(category, reason)` pairs; (10) `im_<name>_init` zero-initializes `ctl->visual_state` before calling `im_state_<name>(ctl)`; (11) build order consolidated to 127 templates and all 3 WinUI checkout locations.

One contract for every control, one list that names where each WinUI control is carried, and the OS's Windows 11 inventory beside WinUI's source as the reference.

**Phase:** 3
**Needs:** none
**Surface:** no
**Threat model:** Untrusted or drifted upstream inventory copies, silent byte edits to pinned `docs/inventory/` files, interrupted or failing inventory refreshes or scaffold runs leaving partial/corrupted files on disk, missing or unmapped WinUI `controls/dev/` folders or `generic.xaml` templates introduced by a `tools/winui/pin.json` update, unapproved exclusion categories or swapped exclusion reasons hiding missing controls, controls missing any of the 14 required authoring-contract points (template with discoverable registry test + `IM_CONTROL_TEMPLATE_KEY`, declared `IM_CONTROL_STATES`, keyboard/pointer/touch/pen, automation peer + inventory id, RTL mirroring, compact density, light/dark/contrast themes, 100-300% text scaling, gallery page, state matrix row, discovered `test_file`) or using hardcoded hex colour literals in `.h` or `.c`, unauthorized `compiled_template` fallback or conflicting dual manifests, scaffolded controls passing tests before implementation or reading uninitialized state, and unmapped or unanswered items in `docs/os-roadmap/`. All checks run offline in CI on Linux and Windows without depending on an Impossible OS checkout.

**Corrected 2026-12-18 (plan review):** Folds all 8 Astra plan-review findings from `docs/reviews/05-controls/D05-T01-s1-chain1.md` plus `plan-advice.sh` findings: (1) `resolve_winui_checkout` resolves `$IMPOSSIBLE_WINUI_DIR`, `~/.cache/impossible-sdk/winui` (matching `.github/workflows/build.yml` on both Linux and Windows), and `bootstrap.tools_root() / "winui"`, verifies `HEAD == pin["commit"]`, enumerates `controls/dev/` offline via `git ls-tree -d`, checks `Charts` contains only `{APITests, InteractionTests, TestUI}`, and fails explicitly on missing/stale/incomplete checkouts; (2) `generic.xaml` extraction via `xml.etree.ElementTree` covers all 127 `<ControlTemplate>` elements with stable `<TargetType>#<Key>#<occ>` identities (tested with a planted `Button` template and same-count replacement); (3) `inventory.json` uses source-qualified IDs (`controls:`, `classic-controls:`, `dialogs:`, `window:`) across all 855 records (111 + 28 + 553 + 163) with independent per-file counts and `is_control` flags so `controls:Button` and `classic-controls:Button` never collide; (4) `tools/inventory.py` anchors `PINNED_SOURCE_DIGESTS` independently of `inventory.json` and re-derives `states-metrics-motions.json` offline; (5) `tools/new_control.py` and `tools/check_control.py` use `reference/run.py`'s strict `{"cases": [...]}` schema (validated via `reference/run.py:load_case_specs`, with `reference/template_cases/<name>.json` gated by `reference/package.json` `missing_controls`), verify real C handler definitions, source-qualified `IM_CONTROL_INVENTORY_ID` against `inventory.json` control records, `gallery_page_<name>`, and `case_group`, and refuse overwrites; (6) `EXACT_ALLOWED_EXCLUSIONS` binds every exclusion to its exact folder, category, and approved reason, and all section refs validate against actual `todo/*/*.md` headings; (7) `docs/os-roadmap-answers.md` keys all 391 items by `<file>::S<sec>::<idx>::<sha256_8>` and validates `[test]` repo paths, `[need]` TODO refs, and substantive `[reason]` notes; (8) unconditional `ControlsContractTests` in `tests/test_ui.py` exercises every checker and proves the red-first stub fails with `AssertionError` and turns green once implemented.

**Build order:**

1. Write `tools/inventory.py` to copy `docs/design/controls.md`, `docs/design/tokens.json`, `docs/design/inventory/controls/baseline.json`, `docs/design/inventory/classic-controls/baseline.json`, `docs/design/inventory/dialogs/common.json`, and `docs/design/inventory/window/chrome.json` from the pinned Impossible OS commit (`84f797e6da96725effa4b79d5d2a0a795f37ae54`) into `docs/inventory/` via a validated staging directory with rollback on failure, derive `docs/inventory/states-metrics-motions.json`, and record SHA-256 digests, byte sizes, record counts, and complete record-to-section mappings (plus explicit non-control reasons) in `inventory.json`, with `--check` verifying every byte and count offline in CI. Done when: `python3 tools/inventory.py --check` exits 0, refuses any changed byte or dropped record, and a failed refresh leaves the existing inventory intact.
2. Write `docs/control-contract.md` (with the reference-package fallback rule gated by `reference/package.json` `missing_controls` and all 14 contract points naming their checks), `tools/check_control.py` (verifying all 14 mechanical points including AST-discovered `unittest.TestCase` template-registry tests, `IM_CONTROL_STATES` coverage, `.h` and `.c` raw hex colour literal rejection, `inventory.json` id validation, and `--winui-coverage` against `docs/winui-coverage.json` + pinned WinUI checkout resolved via `$IMPOSSIBLE_WINUI_DIR`, `~/.cache/impossible-sdk/winui`, or `bootstrap.tools_root() / "winui"`), `tools/new_control.py` (scaffolding a control with deterministic init that passes `check_control.py` 14/14 and fails its red-first test stub), `docs/winui-coverage.json` (all 77 `controls/dev/` folders and 127 `generic.xaml` `<ControlTemplate>` occurrences with exact `(category, reason)` exclusions), `docs/os-roadmap-answers.md`, and `tools/check_roadmap.py` (mapping all 391 items in `docs/os-roadmap/` and answering all 21 items of `TODO-19` §1/§3 and `TODO-05` §7/§8). Done when: all CLI checks exit 0, `tools/check_control.py --all` audits all controls in `ui/controls/`, and `ControlsContractTests` in `tests/test_ui.py` passes and fails on every planted fault.

- [x] Copy the inventory's control records, states, metrics and motions, `controls.md` and `tokens.json` at the commit in `inventory.json` with `tools/inventory.py`. Done when: a changed byte is refused. Cheaper substitute: a copy by hand.
- [x] Write `docs/control-contract.md`, with the rule that a control the reference package lacks is checked against its compiled template, and: template, states, keyboard, pointer, touch, pen, automation, mirroring, density, themes, text size, gallery page, matrix row, test file. Done when: each point names its check. Cheaper substitute: a list.
- [x] Check the mechanical points in `tools/check_control.py`. Done when: removing any one from a fixture control names it. Cheaper substitute: review.
- [x] Add a new control's files and stubs with `tools/new_control.py`. Done when: the made control passes the contract's structure and fails its first test. Cheaper substitute: copying another.
- [x] Name every folder of `controls/dev` and every template of `generic.xaml` with its section here, or the reason it is left out, in `docs/winui-coverage.json`. Done when: a template added by a pin move fails the check. Cheaper substitute: memory.
- [x] Record there that `MapControl` and `WebView2` are services of a map provider and a browser, and that `Charts` has only tests in the pinned commit. Done when: the check accepts only these named reasons. Cheaper substitute: silence.
- [x] Name every inventory record that belongs to a control, and those that have none, in `inventory.json`. Done when: the counts agree with the inventory. Cheaper substitute: the known ones.
- [x] Answer each item of §1 and §3 of `docs/os-roadmap/08-graphics-ui-TODO-19-fluent-component-library.md`, and §7 and §8 of `docs/os-roadmap/08-graphics-ui-TODO-05-widget-library-core.md`, in `docs/os-roadmap-answers.md`. Done when: each has a test, a declared need or a reason. Cheaper substitute: a summary.
- [x] Map every item of `docs/os-roadmap/` to its section in `docs/os-roadmap-answers.md`. Done when: `tools/check_roadmap.py` finds no item without one. Cheaper substitute: a summary.
- [x] Commit: `controls: inventory, coverage and contract`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

> **Verified:** 2026-12-19 | §1 | ab1f00b6d63e0479497f8a3e7563fadcb5b90260
> **Review:** `docs/reviews/d05-t01-s1.json`

## 2. Scroll view

Content larger than its place, moved by wheel, touch, keys and code, as ScrollPresenter, ScrollView and ScrollViewer do.

**Phase:** 3
**Needs:** windows-host, display-session
**Surface:** yes
**Requested-by:** `impossible/watcher` `1797724556309956-ebced1`, `1797724608047555-3a1203`, blocked since 2026-12-20 (3 open app sections waiting on scroll, originally also scheduled ahead of menus)
**Fidelity:** real WinUI at the commit in `tools/winui/pin.json`, drawn by `reference/`; the limits are in `tests/test_ui.py`.
**Job:** the user moves through content larger than its place.
**Treatment:** WinUI's own states, sizes, timings and focus visual; Selawik or Segoe text in the same rectangle.
**Chrome:** none of its own; the gallery window hosts it.

**Build order:**

1. Compile the template and lay it out in `ui/controls/scroll_view.c`. Done when: the rectangles equal real WinUI's dump.
2. Add states, behaviour and the peer in `ui/controls/scroll_view.c`. Done when: the recorded script and the automation dump are equal.
3. Show it in `samples/gallery/scroll_view.c`. Done when: the state matrix row passes.

- [ ] Compile into `ui/template_data.c` the templates `ScrollView` of `controls/dev/ScrollView/ScrollView.xaml` (states NoIndicator, TouchIndicator, MouseIndicator, ScrollBarsSeparatorCollapsed, ScrollBarsSeparatorCollapsedDisabled, ScrollBarsSeparatorExpanded, ScrollBarsSeparatorDisplayedWithoutAnimation, ScrollBarsSeparatorExpandedWithoutAnimation, ScrollBarsSeparatorCollapsedWithoutAnimation, ContentClipped, ContentNotClipped); `ScrollViewer` of `controls/dev/CommonStyles/ScrollViewer_themeresources.xaml` (states NoIndicator, TouchIndicator, MouseIndicator, MouseIndicatorFull, ScrollBarSeparatorCollapsed, ScrollBarSeparatorExpanded, ScrollBarSeparatorExpandedWithoutAnimation, ScrollBarSeparatorCollapsedWithoutAnimation). Done when: the listing names every state and part, and an unknown property is refused. Cheaper substitute: drawing by hand.
- [ ] Draw every state from the theme data in `ui/controls/scroll_view.c`, with its cases in `reference/cases/scroll_view.json`. Done when: frames equal real WinUI at 100, 150, 200 and 300 percent in light, dark and contrast. Cheaper substitute: one theme.
- [ ] Hold offset, extent, viewport and zoom in `ui/controls/scroll_view.c`. Done when: random changes keep the offset in range and equal real WinUI. Cheaper substitute: an offset alone.
- [ ] Scroll by wheel, touchpad, touch with inertia, and pen in `ui/controls/scroll_view.c`. Done when: positions at 10 instants agree within 2 units. Cheaper substitute: whole lines.
- [ ] Chain to the outer view at the end, and lock to one direction in `ui/controls/scroll_view.c`. Done when: a nested script ends at real WinUI's offsets. Cheaper substitute: both moving.
- [ ] Bring an element into view with and without animation in `ui/controls/scroll_view.c`. Done when: 200 requests give real WinUI's offsets. Cheaper substitute: the top.
- [ ] Snap to points and anchor content that grows above in `ui/controls/scroll_view.c`. Done when: a chat list keeps its place. Cheaper substitute: jumping.
- [ ] Zoom around a point between limits in `ui/controls/scroll_view.c`. Done when: the point stays under the pointer. Cheaper substitute: from the corner.
- [ ] Handle arrows, Page Up, Page Down, Home, End and Ctrl with each in `ui/controls/scroll_view.c`. Done when: the script `reference/scripts/scroll_view.json` gives the events and focus real WinUI gives. Cheaper substitute: pointer only.
- [ ] Give the automation peer in `ui/controls/scroll_view.c`: Pane with the Scroll pattern, with name, state and inventory id. Done when: the dump equals real WinUI's. Cheaper substitute: a name.
- [ ] Mirror right to left, keep a 40 unit touch target and honour reduced animation in `ui/controls/scroll_view.c`. Done when: `tools/check_control.py scroll_view` passes every point of the contract. Cheaper substitute: left to right only.
- [ ] Add the page `samples/gallery/scroll_view.c` and its row in `tests/state_matrix.json`. Done when: the page shows each state and the row passes. Cheaper substitute: a screenshot.
- [ ] Answer each item of §9 of `docs/os-roadmap/08-graphics-ui-TODO-05-widget-library-core.md` in `docs/os-roadmap-answers.md`. Done when: each has a test, a declared need or a reason. Cheaper substitute: a summary.
- [ ] Commit: `controls: scroll view`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

## 3. Pop-ups, flyouts and light dismissal

> **Started:** 2026-12-19T01:00Z

The layer that menus, lists, tips and dialogs open in.

**Phase:** 3
**Needs:** windows-host, display-session
**Surface:** yes
**Fidelity:** real WinUI at the commit in `tools/winui/pin.json`, drawn by `reference/`; the limits are in `tests/test_ui.py`.
**Job:** the user sees extra content over the page and leaves it at once.
**Treatment:** WinUI's own states, sizes, timings and focus visual; Selawik or Segoe text in the same rectangle.
**Chrome:** none of its own; the gallery window hosts it.

**Corrected 2026-12-19:** `include/impossible/window.h` already exports `im_popup_open`/`im_popup_close`/`im_popup_is_open` for native Windows pop-ups, so the portable pop-up manager in `ui/popup.h` uses `im_popup_mgr_open`/`im_popup_mgr_close`/`im_popup_mgr_is_open` alongside `im_placement_compute` in `ui/placement.h`. Premultiplied-alpha compositing over active system backdrops is controlled via `im_surface.premul_alpha` in `ui/draw.h`, `ui/draw.c`, and `ui/layer.c`.

**Corrected 2026-12-19 (plan review):** Own-window hosting binds to `im_host` via `im_popup_mgr_set_host` (opening/closing native pop-up windows, rolling back on `popup_open` failure, and syncing external native dismissal via `im_popup_mgr_on_host_closed`). Reentrant `on_closed` callbacks run after stack removal, host close, and peer removal, re-checking stack indices so nested closures notify each pop-up at most once. `tests/fixtures/test_backdrop.c` tracks `phase1_ran` explicitly so early Phase 0 activation failure never prints uncaptured slot 1. Placement tests verify all 14 `im_placement_mode` values (13 explicit modes + Auto), disabled flip/slide, `IM_PLACE_FULL`, RTL mirroring, and mixed-DPI multi-monitor selection; focus/automation tests verify `IM_ROLE_WINDOW`, `IM_PAT_WINDOW`, conditional `IM_PEER_STATE_MODAL`, Tab trapping, detached-target fallback, and shared `im_shadow_cache` across simultaneous pop-ups.

**Threat model:** Platforms: Windows 11 x64 (llvm-mingw C23/C++23) and freestanding x86_64-elf (`ui/` portable, no OS/float/libc), plus Python 3.12+ test harnesses on Linux/WSL and Windows. Concurrent writers: none on `im_popup_manager` (single UI-thread state, caller-synchronized); `im_shadow_cache` is owned exclusively by one manager instance. Hostile or special filesystem objects: none (portable `ui/popup.c` and `ui/placement.c` perform zero filesystem I/O). Input origin: untrusted or extreme caller/window placement coordinates (zero/negative sizes, 32-bit coordinate bounds, empty monitor lists, mixed-DPI multi-monitor spans), unbounded nested pop-up opens (capped at `IM_POPUP_MAX_OPEN`), detached/destroyed automation peers during focus save/trap/return, and premultiplied-alpha compositing over active system backdrops (alpha clamped to `[0, 255]`, clipped to surface bounds).

**Build order:**

1. Write `ui/popup.c` with its first item. Done when: the first item below passes.
2. Cover it in `tests/test_ui.py`. Done when: the checks fail on a planted fault.

- [x] Open content in its own window or over the page in `ui/popup.c`. Done when: a pop-up larger than its window is whole. Cheaper substitute: clipping.
- [x] Place it by the 13 placements with flipping and sliding at edges in `ui/placement.c`. Done when: 500 random targets give real WinUI's rectangles. Cheaper substitute: below always.
- [x] Dismiss on a press outside, Escape, focus loss and scrolling, and pass or swallow that press, in `ui/popup.c`. Done when: recorded scripts give real WinUI's events. Cheaper substitute: closing only.
- [x] Nest pop-ups and close the right number in `ui/popup.c`. Done when: a three level script closes one per Escape. Cheaper substitute: all.
- [x] Move focus in, keep it in when asked, and return it, in `ui/popup.c`. Done when: the focus log equals real WinUI's. Cheaper substitute: no return.
- [x] Draw shadow, border, Acrylic area and the opening motion in `ui/popup.c`. Done when: frames at 10 instants match. Cheaper substitute: at once.
- [x] Draw every open pop-up's elevation shadow through one shared `im_shadow_cache` (`ui/shadow.h`, from `D01 T01 §12`) in `ui/popup.c`. Done when: an open menu's second frame records zero new blurs in `blur_computations`, through the production paint path rather than a direct `im_shadow_draw` call. Cheaper substitute: blurring each frame.
- [x] Compose engine drawing over an active system backdrop in premultiplied alpha, in `ui/draw.c` and `ui/layer.c`. Done when: a button and text drawn over a window whose `backdrop_active` is true keep their real WinUI pixels against the screen behind (alpha 255 where opaque, partial alpha at anti-aliased edges, 0 elsewhere), where `D01 T01 §12` covers only a canvas the caller writes itself. Cheaper substitute: opaque fallback colour under all engine content.
- [x] Label slot 0 as initial fallback and print slot 1 only when Phase 1 ran in `tests/fixtures/test_backdrop.c` diagnostic output (P3 filed from `D01 T01 §12` Reconciliation 5). Done when: initial-fallback failures print the captured slot 0 beside `want`. Cheaper substitute: printing zero-initialized slot 1.
- [x] Draw the overlay behind when asked in `ui/popup.c`. Done when: the covered page matches real WinUI. Cheaper substitute: none.
- [x] Give the Window pattern and modal state in `ui/popup.c`. Done when: the dump equals real WinUI's. Cheaper substitute: a group.
- [x] Commit: `controls: pop-ups, flyouts and light dismissal`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

> **Verified:** 2026-12-19 | §3 | 8136b439f5be208bc941765506ff65e9fa0f89a0
> **Review:** `docs/reviews/d05-t01-s3.json`

## 4. Commands and data lists

> **Started:** 2026-12-19T18:55Z

One command behind a button, menu item, key and access key; and lists that tell what changed. Neither draws anything.

**Phase:** 3
**Needs:** none
**Surface:** no
**Requested-by:** `impossible/watcher` `1797724556309956-ebced1`, blocked since 2026-12-20 (prerequisite for `D05 T01 §6` buttons, originally also scheduled ahead of menus)

**Threat model:** Platforms: portable C11 and C++23 (`ui/command.h`, `ui/command.c`, `ui/accelerator.h`, `ui/accelerator.c`, `ui/access_key.h`, `ui/access_key.c`, `ui/list.h`, `ui/list.c`, `ui/list_view_model.h`, `ui/list_view_model.c`, `ui/selection_model.h`, `ui/selection_model.c`, `ui/strings/commands.h`) built on Linux, Windows (mingw-clang), and Impossible OS with zero OS calls, zero floating point, and zero libc; Python 3.10+ for `tests/test_ui.py` and `tests/test_live.py`. Re-entrancy and lifetime: listeners and command callbacks may unregister listeners, disable/destroy commands, mutate lists, or change selection mid-dispatch; defended by tombstone-safe listener iteration (`dispatch_depth` + deferred compaction), generation-counted item/selection identity, and re-entrancy guards so no use-after-free or skipped/double notification occurs. Hostile or edge inputs: NULL pointers, out-of-range indices, move-to-same-index or move-out-of-bounds, empty/duplicate access-key sequences, prefix-ambiguous access keys (e.g. `"A"` vs `"AB"`), disabled/hidden/non-interactive scopes, integer overflow on capacity growth, and allocator OOM (transactional: failed insert/move/replace/listener-add/selection-grow leaves state unchanged and leaks zero bytes). Incremental loading re-entrancy: a slow source requested once per page when scrolling near the end must suppress duplicate overlapping requests while a load is in flight and resume cleanly on completion or failure without leaking or losing items. Legal/clean-room boundary: all standard command labels live in `ui/strings/commands.h` (our own concise English wording, never copied Microsoft strings) and icons use only `IM_ICON_*` from `ui/icon_data.h`.

**Corrected 2026-12-19 (plan review):** Folded all 13 Astra plan-review findings from `docs/reviews/05-controls/D05-T01-s4.md`: (1) monotonic `request_generation` on `im_list` incremental loading rejecting delayed completions/failures after reset, source replacement, or destroy (with teardown cleanup callback for caller-owned items); (2) explicit OOM dirty-invalidation and rebuild contract on `im_list_view_model` and `im_selection_model` when a dependent observer fails allocation after a source edit, tested with injected OOM at each observer; (3) complete re-entrant/destructive callback lifetime contract (`dispatch_depth` + deferred destroy/compaction, nested-mutation refusal returning `false` during active dispatch, newly added listeners skipped in the current dispatch); (4) executable command binding contract (`im_command_execute(cmd, param)`, `can_execute` predicate + `im_command_notify_can_execute_changed`, exact-once execution, disabled/predicate refusal, checked propagation, rebinding/teardown); (5) accelerator routing integrated with handled-event semantics, scope precedence (focused -> ancestor -> scope owner -> window/global), collision order, disabled/hidden skip, and repeat handling; (6) access-key manager with single state owner, key-tip show/update/hide callbacks, exact single-char priority over longer prefixes, visual-tree duplicate order, nested scope entry/return, Escape/pointer cancellation, ASCII/Unicode case-folding, and detached-target cleanup; (7) live WinUI parity tests in `tests/test_live.py` comparing `StandardUICommand` keys/icons and accelerator/access-key resolution without violating `Script.cs`'s Alt policy; (8) complete 17-entry `StandardUICommandKind` table in `ui/strings/commands.h` with invalid-kind refusal; (9) exact per-operation delta assertions (`action`, `old_index`, `new_index`, `old_id`, `new_id`, same-index no-op, zero events on refused ops); (10) live `im_list_view_model` sort/filter/group reconfiguration, `notify_item_changed`, stable ties, group create/remove, and full oracle comparison; (11) `im_selection_model` identity retention, current/anchor fallback on removal/filter/reset, mode transitions, range/toggle/select-all/clear, and seeded nonempty 10,000-edit oracle across all 4 modes; (12) incremental loading near-end threshold, partial/empty page exhaustion, failure/retry, and append delta verification; and (13) named planted-fault behavioral mutations in `tests/test_ui.py` covering command refusal, scope precedence, access-key collision, reset-only delta, omitted filter/group, index-only selection, and duplicate/stale page completions.

**Build order:**

1. Create `ui/strings/commands.h`, `ui/command.h`, `ui/command.c`, `ui/accelerator.h`, `ui/accelerator.c`, `ui/access_key.h`, and `ui/access_key.c` (registered in `ui/sources.json`, `parts.json`, `tests/fixtures/header_cxx.cpp`, and `docs/guide/drawing.md`). Implement: (a) `im_command` with label, description, `im_icon_id`, keyboard accelerators, access key, enabled/checked/can-execute predicate, multi-observer change notifications (tombstone-safe), and `im_command_init_standard(cmd, kind)` covering all `StandardUICommandKind` entries (`None`, `Cut`, `Copy`, `Paste`, `SelectAll`, `Delete`, `Forward`, `Backward`, `Undo`, `Redo`, `Share`, `Save`, `Pause`, `Play`, `Stop`, `Open`, `Close`) using `ui/strings/commands.h` and `IM_ICON_*`; (b) `im_accelerator_table` / `im_accelerator_resolve` implementing WinUI scope precedence (focused element -> ancestor chain -> scope owner -> window/global, disabled/invisible skip, exact modifier matching); (c) `im_access_key_manager` implementing WinUI Alt key-tip mode (enter/exit on Alt/Escape, prefix filtering, unambiguous immediate invoke, disabled/hidden exclusion, scope isolation). Done when: portable C11/C++23 builds pass with zero OS/libc/FP calls and 200 accelerator + Alt access-key scripts match WinUI rules.
2. Create `ui/list.h`, `ui/list.c`, `ui/list_view_model.h`, `ui/list_view_model.c`, `ui/selection_model.h`, and `ui/selection_model.c` (registered in `ui/sources.json`, `parts.json`, `tests/fixtures/header_cxx.cpp`, and `docs/guide/drawing.md`). Implement: (a) `im_list` observable collection with stable 64-bit `im_list_item_id`, `insert`/`remove`/`move`/`replace`/`reset` emitting exact delta events, tombstone-safe listeners, OOM-safe rollback, and incremental pagination (`im_list_request_more_near_end` calling the source at most once per in-flight page); (b) `im_list_view_model` maintaining live sorted, filtered, and grouped projection over an `im_list` via incremental event handling; (c) `im_selection_model` supporting `None`/`Single`/`Multiple`/`Extended` modes and keeping selected items and current item stable by item identity across 10,000 random inserts/removes/moves/replaces/resets. Add comprehensive portable tests + planted-fault mutations in `tests/fixtures/test_commands_lists.c` and `tests/test_ui.py` (plus live WinUI `StandardUICommand` / accelerator / access-key parity in `tests/test_live.py`). Done when: `test-commands-lists` passes with zero leaks, all planted faults fail, `tests.test_ui.Portable` passes, and `build.yml` CI is green.

- [ ] Define a command with label, icon, keys, enabled and checked state in `ui/command.c`. Done when: changing it changes every place that shows it. Cheaper substitute: a callback per place.
- [ ] Add the standard commands (cut, copy, paste, select all, delete, undo, redo, open, save, close, share and the rest of StandardUICommandKind) in `ui/command.c`. Done when: keys and icon rectangles equal WinUI's, and every icon and label is from our own `icons/` and `ui/strings/`. Cheaper substitute: Microsoft's icons and wording.
- [ ] Resolve keyboard accelerators by scope in `ui/accelerator.c`. Done when: 200 recorded presses run the command real WinUI runs. Cheaper substitute: the window only.
- [ ] Show and resolve access keys in `ui/access_key.c`. Done when: an Alt script equals real WinUI's. Cheaper substitute: underlines only.
- [ ] Define an observable list with insert, remove, move, replace and reset in `ui/list.c`. Done when: random edits replayed from events give the same list. Cheaper substitute: reset always.
- [ ] Sort, filter and group a list through a view in `ui/list_view_model.c`. Done when: random edits equal a fresh sort. Cheaper substitute: once.
- [ ] Keep selection and current item through edits in `ui/selection_model.c`. Done when: 10,000 random edits keep the same items selected. Cheaper substitute: indexes.
- [ ] Load more rows near the end in `ui/list.c`. Done when: a slow source is asked once per page. Cheaper substitute: all rows.
- [ ] Commit: `controls: commands and data lists`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

## 5. Automation peers and inventory ids

> **Started:** 2026-12-19T00:10Z

What a screen reader or a test can read and do, in portable C. It draws nothing; the Windows bridge is in `todo/07-windows/`.

**Phase:** 3
**Needs:** none
**Surface:** no
**Threat model:** Platforms: portable C11 and C++23 (`ui/peer.h`, `ui/peer.c`, `ui/peer_patterns.c`, `ui/peer_name.c`, `ui/peer_events.c`) built on Linux, Windows (mingw-clang), and Impossible OS with zero OS calls, zero floating point, and zero libc; Python 3.10+ for `tools/check_control.py` and `tests/test_ui.py`. Concurrent/re-entrant writers: single-threaded UI/automation tree with re-entrant pattern callbacks and event listeners that may remove peers, mutate properties, or unregister listeners mid-dispatch (defended by 64-bit generation-counted `im_peer_id` handles, recursive subtree generation bump returning `IM_PEER_ERR_REMOVED`, and tombstone-safe listener iteration). Hostile or special objects: no filesystem objects are touched by `ui/peer*`; hostile in-memory inputs include stale/forged handles, ABA slot reuse, cyclic `LabeledBy` graphs, out-of-range 16.16 fixed-point values, null/undersized output buffers, and multi-byte UTF-8 truncation boundaries (defended by generation checks, bounded visited-ID cycle detection, centralized capability/enabled/readonly guards, and UTF-8 boundary truncation). Input origin: screen readers, UI automation bridges, test harnesses, and Phase-1 controls (`button`, `toggle`, `textbox`, `listview`) whose `automation` deferral is removed from `PHASE1_DEFERRED_OBLIGATIONS` in `tools/check_control.py`.
**Corrected 2026-12-19 (plan review):** Folded all plan-review findings: (1) use control-specific inventory macros (`IM_<UPPER>_INVENTORY_ID`) in control headers with zero generic fallback so multi-header translation units compile cleanly with `-Werror`, update `tools/new_control.py` to scaffold real `im_<name>_create_peer` calling `im_peer_create` with `IM_ROLE_CUSTOM`, and tighten `tools/check_control.py` to require `IM_<UPPER>_INVENTORY_ID` and real `im_<name>_create_peer` calling `im_peer_create` for every control; (2) implement the full 19-pattern matrix matching `D07 T01 §8` plus portable `Text` document/selection operations (leaving Win32 COM `ITextProvider2`/`ITextRangeProvider` in `D07 T01 §9`), with capability discovery and refusal tests; (3) enforce bidirectional control-originated synchronization across all four Phase-1 controls (`button`, `toggle`, `textbox`, `listview`) with read-back and exact event counts, independent TextBox CR/LF/CRLF/UTF-16 supplementary boundary/selection/readonly/OOM tests, ListView all-four selection modes (`None`, `Single`, `Multiple`, `Extended`) plus shrink/regrowth and source-swap generation invalidation, and transactional OOM rollback on peer creation, rebinding, and row creation; (4) fold independent lifetime of caller-owned peer trees, bound controls, and `im_tree` elements (`im_tree_add_observer`, `node->node_uid` reuse guard, observer exhaustion, both destruction orders via `on_removed` detach callbacks, post-event and post-rebind `im_peer_is_alive` revalidation returning `IM_PEER_ERR_REMOVED`, and 10,000 actual removals) into the threat model; (5) keep `reference/Dump.cs` and `tests/reference/cases.json` unchanged (live WinUI store updates require operator `--update-store`), verify every stored automation entry in `tests/reference/cases.json` (failing if missing, never skipping) alongside 100+ deterministic name-precedence and metadata/event tests; (6) register all four sources in `ui/sources.json` and `parts.json`, remove `automation` from `PHASE1_DEFERRED_OBLIGATIONS` and `docs/control-contract.md`, and verify C11/C++23 compilation and freestanding symbols.

**Build order:**

1. Write `ui/peer.h` with its first item. Done when: the first item below passes.
2. Cover it in `tests/test_ui.py`. Done when: the checks fail on a planted fault.

- [x] Define the peer: role, name, value, state, rectangle, parent, children, actions and events in `ui/peer.h`. Done when: a test reads the tree of the four first controls. Cheaper substitute: a name.
- [x] Define each pattern's calls in `ui/peer_patterns.c`. Done when: a fake client works each on a fixture. Cheaper substitute: Invoke only.
- [x] Compute a name from content, header, label and tooltip in `ui/peer_name.c`. Done when: 100 cases equal real WinUI's dump. Cheaper substitute: the text.
- [x] Give landmarks, headings, position in set, level, live settings and help text in `ui/peer.c`. Done when: the dump equals real WinUI's. Cheaper substitute: none.
- [x] Raise events once per change in `ui/peer_events.c`. Done when: a listener's log equals real WinUI's. Cheaper substitute: polling.
- [x] Carry the inventory id in `ui/peer.c` and retrofit the `automation` contract point on the four Phase-1 controls (`button`, `listview`, `textbox`, `toggle`), removing their `automation` exemption from `PHASE1_DEFERRED_OBLIGATIONS` in `tools/check_control.py`. Done when: the contract's check finds each with zero `automation` deferrals. Cheaper substitute: a comment.
- [x] Survive an element removed during a call in `ui/peer.c`. Done when: 10,000 random removals give the named error. Cheaper substitute: a dangling pointer.
- [x] Commit: `controls: automation peers`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

> **Verified:** 2026-12-19 | §5 | d6a409e4792ebd40a169679bad64855ca107f668
> **Review:** `docs/reviews/d05-t01-s5.json`

## 6. Repeat, toggle and hyperlink buttons

The single-part buttons beyond the standard one, with icon and text content.

**Phase:** 3
**Needs:** windows-host, display-session
**Surface:** yes
**Requested-by:** `impossible/watcher` `1797724556309956-ebced1`, blocked since 2026-12-20 (originally scheduled ahead of dialogs)
**Fidelity:** real WinUI at the commit in `tools/winui/pin.json`, drawn by `reference/`; the limits are in `tests/test_ui.py`.
**Job:** the user starts an action, holds it, or switches it on.
**Treatment:** WinUI's own states, sizes, timings and focus visual; Selawik or Segoe text in the same rectangle.
**Chrome:** none of its own; the gallery window hosts it.

**Build order:**

1. Compile the template and lay it out in `ui/controls/buttons.c`. Done when: the rectangles equal real WinUI's dump.
2. Add states, behaviour and the peer in `ui/controls/buttons.c`. Done when: the recorded script and the automation dump are equal.
3. Show it in `samples/gallery/buttons.c`. Done when: the state matrix row passes.

- [ ] Compile into `ui/template_data.c` the templates `RepeatButton` of `controls/dev/CommonStyles/RepeatButton_themeresources.xaml` (states Normal, PointerOver, Pressed, Disabled); `ToggleButton` of `controls/dev/CommonStyles/ToggleButton_themeresources.xaml` (states Normal, PointerOver, Pressed, Disabled, Checked, CheckedPointerOver, CheckedPressed, CheckedDisabled, Indeterminate, IndeterminatePointerOver, IndeterminatePressed, IndeterminateDisabled); `HyperlinkButton` of `controls/dev/CommonStyles/HyperlinkButton_themeresources.xaml` (states Normal, PointerOver, Pressed, Disabled). Done when: the listing names every state and part, and an unknown property is refused. Cheaper substitute: drawing by hand.
- [ ] Draw every state from the theme data in `ui/controls/buttons.c`, with its cases in `reference/cases/buttons.json`. Done when: frames equal real WinUI at 100, 150, 200 and 300 percent in light, dark and contrast. Cheaper substitute: one theme.
- [ ] Repeat after the system's delay and interval, and stop outside in `ui/controls/buttons.c`. Done when: a 1 second hold fires as often as real WinUI. Cheaper substitute: one click.
- [ ] Toggle on, off and indeterminate in `ui/controls/buttons.c`. Done when: each order of clicks gives real WinUI's states. Cheaper substitute: two states.
- [ ] Open a hyperlink through the host, and show its visited state in `ui/controls/buttons.c`. Done when: the recording host receives the address once. Cheaper substitute: a click event.
- [ ] Draw standard, accent, subtle and icon-only styles of one type in `ui/controls/buttons.c`. Done when: one state matrix covers all. Cheaper substitute: a type per style.
- [ ] Make one default and one cancel button per scope in `ui/controls/buttons.c`. Done when: Enter and Escape reach them as in real WinUI. Cheaper substitute: focus only.
- [ ] Run a command and follow its enabled and checked state in `ui/controls/buttons.c`. Done when: changing the command restyles the button. Cheaper substitute: once.
- [ ] Handle Space on release, Enter on press and Escape to cancel in `ui/controls/buttons.c`, and retrofit the `keyboard`, `pointer`, `touch`, and `pen` contract points on the four Phase-1 controls (`button`, `listview`, `textbox`, `toggle`), removing those exemptions from `PHASE1_DEFERRED_OBLIGATIONS` in `tools/check_control.py`. Done when: the script `reference/scripts/buttons.json` gives the events and focus real WinUI gives and `check_control.py` passes those four points with zero deferrals. Cheaper substitute: pointer only.
- [ ] Give the automation peer in `ui/controls/buttons.c`: Button with Invoke or Toggle, Hyperlink with Invoke, with name, state and inventory id. Done when: the dump equals real WinUI's. Cheaper substitute: a name.
- [ ] Mirror right to left, keep a 40 unit touch target and honour reduced animation in `ui/controls/buttons.c`. Done when: `tools/check_control.py buttons` passes every point of the contract. Cheaper substitute: left to right only.
- [ ] Add the page `samples/gallery/buttons.c` and its row in `tests/state_matrix.json`. Done when: the page shows each state and the row passes. Cheaper substitute: a screenshot.
- [ ] Answer each item of §2 of `docs/os-roadmap/08-graphics-ui-TODO-19-fluent-component-library.md` in `docs/os-roadmap-answers.md`. Done when: each has a test, a declared need or a reason. Cheaper substitute: a summary.
- [ ] Commit: `controls: repeat, toggle and hyperlink buttons`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

## 7. Check box

Two and three state choice with its drawn mark.

**Phase:** 3
**Needs:** windows-host, display-session
**Surface:** yes
**Fidelity:** real WinUI at the commit in `tools/winui/pin.json`, drawn by `reference/`; the limits are in `tests/test_ui.py`.
**Job:** the user turns a choice on, off or sees it mixed.
**Treatment:** WinUI's own states, sizes, timings and focus visual; Selawik or Segoe text in the same rectangle.
**Chrome:** none of its own; the gallery window hosts it.

**Build order:**

1. Compile the template and lay it out in `ui/controls/check_box.c`. Done when: the rectangles equal real WinUI's dump.
2. Add states, behaviour and the peer in `ui/controls/check_box.c`. Done when: the recorded script and the automation dump are equal.
3. Show it in `samples/gallery/check_box.c`. Done when: the state matrix row passes.

- [ ] Compile into `ui/template_data.c` the template `CheckBox` of `controls/dev/CommonStyles/CheckBox_themeresources.xaml` (states UncheckedNormal, UncheckedPointerOver, UncheckedPressed, UncheckedDisabled, CheckedNormal, CheckedPointerOver, CheckedPressed, CheckedDisabled, IndeterminateNormal, IndeterminatePointerOver, IndeterminatePressed, IndeterminateDisabled). Done when: the listing names every state and part, and an unknown property is refused. Cheaper substitute: drawing by hand.
- [ ] Draw every state from the theme data in `ui/controls/check_box.c`, with its cases in `reference/cases/check_box.json`. Done when: frames equal real WinUI at 100, 150, 200 and 300 percent in light, dark and contrast. Cheaper substitute: one theme.
- [ ] Cycle unchecked, checked and indeterminate by the allowed states in `ui/controls/check_box.c`. Done when: each order equals real WinUI. Cheaper substitute: two states.
- [ ] Animate the mark's stroke in `ui/controls/check_box.c`. Done when: frames at 10 instants match. Cheaper substitute: at once.
- [ ] Take presses on the label as well as the box in `ui/controls/check_box.c`. Done when: the hit area equals real WinUI's. Cheaper substitute: the box only.
- [ ] Set a parent box from its children and back in `ui/controls/check_box.c`. Done when: a select-all script equals the WinUI Gallery sample. Cheaper substitute: by the program.
- [ ] Handle Space in `ui/controls/check_box.c`. Done when: the script `reference/scripts/check_box.json` gives the events and focus real WinUI gives. Cheaper substitute: pointer only.
- [ ] Give the automation peer in `ui/controls/check_box.c`: CheckBox with Toggle, with name, state and inventory id. Done when: the dump equals real WinUI's. Cheaper substitute: a name.
- [ ] Mirror right to left, keep a 40 unit touch target and honour reduced animation in `ui/controls/check_box.c`. Done when: `tools/check_control.py check_box` passes every point of the contract. Cheaper substitute: left to right only.
- [ ] Add the page `samples/gallery/check_box.c` and its row in `tests/state_matrix.json`. Done when: the page shows each state and the row passes. Cheaper substitute: a screenshot.
- [ ] Answer each item of §1 of `docs/os-roadmap/08-graphics-ui-TODO-05-widget-library-core.md` in `docs/os-roadmap-answers.md`. Done when: each has a test, a declared need or a reason. Cheaper substitute: a summary.
- [ ] Commit: `controls: check box`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

## 8. Slider

A value chosen along a track.

**Phase:** 3
**Needs:** windows-host, display-session
**Surface:** yes
**Fidelity:** real WinUI at the commit in `tools/winui/pin.json`, drawn by `reference/`; the limits are in `tests/test_ui.py`.
**Job:** the user chooses a value in a range.
**Treatment:** WinUI's own states, sizes, timings and focus visual; Selawik or Segoe text in the same rectangle.
**Chrome:** none of its own; the gallery window hosts it.

**Build order:**

1. Compile the template and lay it out in `ui/controls/slider.c`. Done when: the rectangles equal real WinUI's dump.
2. Add states, behaviour and the peer in `ui/controls/slider.c`. Done when: the recorded script and the automation dump are equal.
3. Show it in `samples/gallery/slider.c`. Done when: the state matrix row passes.

- [ ] Compile into `ui/template_data.c` the templates `Slider` of `controls/dev/CommonStyles/Slider_themeresources.xaml` (states Normal, PointerOver, Pressed, Disabled, FocusDisengaged, FocusEngagedHorizontal, FocusEngagedVertical); `Thumb` of `controls/dev/CommonStyles/Slider_themeresources.xaml` (states Normal, PointerOver, Pressed, Disabled). Done when: the listing names every state and part, and an unknown property is refused. Cheaper substitute: drawing by hand.
- [ ] Draw every state from the theme data in `ui/controls/slider.c`, with its cases in `reference/cases/slider.json`. Done when: frames equal real WinUI at 100, 150, 200 and 300 percent in light, dark and contrast. Cheaper substitute: one theme.
- [ ] Drag the thumb, press the track and turn the wheel in `ui/controls/slider.c`. Done when: values equal real WinUI's for a recorded script. Cheaper substitute: drag only.
- [ ] Snap to steps and ticks, and draw ticks in each placement in `ui/controls/slider.c`. Done when: frames and values match. Cheaper substitute: continuous.
- [ ] Work horizontally, vertically and reversed in `ui/controls/slider.c`. Done when: each direction's script passes. Cheaper substitute: horizontal.
- [ ] Show the value tip with a formatted text while dragging in `ui/controls/slider.c`. Done when: its place and text match. Cheaper substitute: none.
- [ ] Handle arrows, Page Up, Page Down, Home and End in `ui/controls/slider.c`. Done when: the script `reference/scripts/slider.json` gives the events and focus real WinUI gives. Cheaper substitute: pointer only.
- [ ] Give the automation peer in `ui/controls/slider.c`: Slider with RangeValue, with name, state and inventory id. Done when: the dump equals real WinUI's. Cheaper substitute: a name.
- [ ] Mirror right to left, keep a 40 unit touch target and honour reduced animation in `ui/controls/slider.c`. Done when: `tools/check_control.py slider` passes every point of the contract. Cheaper substitute: left to right only.
- [ ] Add the page `samples/gallery/slider.c` and its row in `tests/state_matrix.json`. Done when: the page shows each state and the row passes. Cheaper substitute: a screenshot.
- [ ] Answer each item of §3 of `docs/os-roadmap/08-graphics-ui-TODO-05-widget-library-core.md` in `docs/os-roadmap-answers.md`. Done when: each has a test, a declared need or a reason. Cheaper substitute: a summary.
- [ ] Commit: `controls: slider`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

## 9. Text box fields and multi-line text

The text box of the first controls, completed.

**Phase:** 3
**Needs:** windows-host, display-session
**Surface:** yes
**Fidelity:** real WinUI at the commit in `tools/winui/pin.json`, drawn by `reference/`; the limits are in `tests/test_ui.py`.
**Job:** the user enters and edits text.
**Treatment:** WinUI's own states, sizes, timings and focus visual; Selawik or Segoe text in the same rectangle.
**Chrome:** none of its own; the gallery window hosts it.

**Build order:**

1. Compile the template and lay it out in `ui/controls/text_box.c`. Done when: the rectangles equal real WinUI's dump.
2. Add states, behaviour and the peer in `ui/controls/text_box.c`. Done when: the recorded script and the automation dump are equal.
3. Show it in `samples/gallery/text_box.c`. Done when: the state matrix row passes.

- [ ] Compile into `ui/template_data.c` the template `TextBox` of `controls/dev/CommonStyles/TextBox_themeresources.xaml` (states Normal, Disabled, PointerOver, Focused, ButtonVisible, ButtonCollapsed). Done when: the listing names every state and part, and an unknown property is refused. Cheaper substitute: drawing by hand.
- [ ] Draw every state from the theme data in `ui/controls/text_box.c`, with its cases in `reference/cases/text_box.json`. Done when: frames equal real WinUI at 100, 150, 200 and 300 percent in light, dark and contrast. Cheaper substitute: one theme.
- [ ] Add header, description, placeholder and clear button in `ui/controls/text_box.c`. Done when: every state of the template matches. Cheaper substitute: text only.
- [ ] Wrap lines and scroll both ways in `ui/controls/text_box.c`. Done when: a 10,000 line text scrolls and edits within the frame budget. Cheaper substitute: one line.
- [ ] Limit length, casing and allowed characters, and refuse in one step in `ui/controls/text_box.c`. Done when: pasted text is cut as real WinUI cuts it. Cheaper substitute: typing only.
- [ ] Select by word, line and drag, with touch handles in `ui/controls/text_box.c`. Done when: recorded scripts give equal selections. Cheaper substitute: single clicks.
- [ ] Undo and redo in the steps real WinUI makes in `ui/controls/text_box.c`. Done when: a script of 200 edits agrees at every step. Cheaper substitute: each key.
- [ ] Move selected text by drag and take dropped text in `ui/controls/text_box.c`. Done when: the ends equal real WinUI's. Cheaper substitute: refusing.
- [ ] Show composition from the input method through `ui/host.h`. Done when: a composition played by the recording host draws, changes and commits as recorded. Cheaper substitute: committed text.
- [ ] Open its own menu with cut, copy, paste, undo, redo and select all in `ui/controls/text_box.c`. Done when: each entry is enabled exactly when real WinUI enables it. Cheaper substitute: keys only.
- [ ] Be read-only, and tell the keyboard what kind of text is wanted in `ui/controls/text_box.c`. Done when: the recording host sees the scope. Cheaper substitute: text always.
- [ ] Handle the whole editing key table of the inventory in `ui/controls/text_box.c`. Done when: the script `reference/scripts/text_box.json` gives the events and focus real WinUI gives. Cheaper substitute: pointer only.
- [ ] Give the automation peer in `ui/controls/text_box.c`: Edit with Value and Text, with name, state and inventory id. Done when: the dump equals real WinUI's. Cheaper substitute: a name.
- [ ] Mirror right to left, keep a 40 unit touch target and honour reduced animation in `ui/controls/text_box.c`. Done when: `tools/check_control.py text_box` passes every point of the contract. Cheaper substitute: left to right only.
- [ ] Add the page `samples/gallery/text_box.c` and its row in `tests/state_matrix.json`. Done when: the page shows each state and the row passes. Cheaper substitute: a screenshot.
- [ ] Answer each item of §4 of `docs/os-roadmap/08-graphics-ui-TODO-19-fluent-component-library.md` in `docs/os-roadmap-answers.md`. Done when: each has a test, a declared need or a reason. Cheaper substitute: a summary.
- [ ] Commit: `controls: text box fields and multi-line text`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

## 10. Number box

A number typed, stepped or calculated.

**Phase:** 3
**Needs:** windows-host, display-session
**Surface:** yes
**Requested-by:** `impossible/watcher` `1797724608047555-3a1203` (2 open sections across Calculator dates and Minesweeper custom board)
**Fidelity:** real WinUI at the commit in `tools/winui/pin.json`, drawn by `reference/`; the limits are in `tests/test_ui.py`.
**Job:** the user enters an exact number.
**Treatment:** WinUI's own states, sizes, timings and focus visual; Selawik or Segoe text in the same rectangle.
**Chrome:** none of its own; the gallery window hosts it.

**Build order:**

1. Compile the template and lay it out in `ui/controls/number_box.c`. Done when: the rectangles equal real WinUI's dump.
2. Add states, behaviour and the peer in `ui/controls/number_box.c`. Done when: the recorded script and the automation dump are equal.
3. Show it in `samples/gallery/number_box.c`. Done when: the state matrix row passes.

- [ ] Compile into `ui/template_data.c` the template `NumberBox` of `controls/dev/NumberBox/NumberBox.xaml` (states Normal, Disabled, SpinButtonsCollapsed, SpinButtonsVisible, SpinButtonsPopup, UpSpinButtonEnabled, UpSpinButtonDisabled, DownSpinButtonEnabled, DownSpinButtonDisabled). Done when: the listing names every state and part, and an unknown property is refused. Cheaper substitute: drawing by hand.
- [ ] Draw every state from the theme data in `ui/controls/number_box.c`, with its cases in `reference/cases/number_box.json`. Done when: frames equal real WinUI at 100, 150, 200 and 300 percent in light, dark and contrast. Cheaper substitute: one theme.
- [ ] Parse and format by the locale's number form in `ui/controls/number_box.c`. Done when: a table of 60 texts equals real WinUI. Cheaper substitute: one form.
- [ ] Evaluate simple sums exactly in fixed point in `ui/controls/number_box.c`. Done when: 2+3*4 gives 14 and a malformed sum is refused. Cheaper substitute: no sums.
- [ ] Step with hidden, inline and compact buttons, small and large in `ui/controls/number_box.c`. Done when: recorded scripts give equal values. Cheaper substitute: inline.
- [ ] Keep to limits, or wrap, or overwrite invalid text in `ui/controls/number_box.c`. Done when: the three modes equal real WinUI. Cheaper substitute: limits only.
- [ ] Return to the last good value and show the error state in `ui/controls/number_box.c`. Done when: typing abc restores the value. Cheaper substitute: keeping it.
- [ ] Handle Up, Down, Page Up, Page Down, Enter and Escape in `ui/controls/number_box.c`. Done when: the script `reference/scripts/number_box.json` gives the events and focus real WinUI gives. Cheaper substitute: pointer only.
- [ ] Give the automation peer in `ui/controls/number_box.c`: Spinner with RangeValue, with name, state and inventory id. Done when: the dump equals real WinUI's. Cheaper substitute: a name.
- [ ] Mirror right to left, keep a 40 unit touch target and honour reduced animation in `ui/controls/number_box.c`. Done when: `tools/check_control.py number_box` passes every point of the contract. Cheaper substitute: left to right only.
- [ ] Add the page `samples/gallery/number_box.c` and its row in `tests/state_matrix.json`. Done when: the page shows each state and the row passes. Cheaper substitute: a screenshot.
- [ ] Answer each item of §5 of `docs/os-roadmap/08-graphics-ui-TODO-19-fluent-component-library.md` in `docs/os-roadmap-answers.md`. Done when: each has a test, a declared need or a reason. Cheaper substitute: a summary.
- [ ] Commit: `controls: number box`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

## 11. Combo box

One choice from a list that opens over the field, editable or not.

**Phase:** 3
**Needs:** windows-host, display-session
**Surface:** yes
**Fidelity:** real WinUI at the commit in `tools/winui/pin.json`, drawn by `reference/`; the limits are in `tests/test_ui.py`.
**Job:** the user chooses one of many in little space.
**Treatment:** WinUI's own states, sizes, timings and focus visual; Selawik or Segoe text in the same rectangle.
**Chrome:** none of its own; the gallery window hosts it.

**Build order:**

1. Extend `reference/App.xaml.cs`, `reference/Dump.cs`, and `reference/Script.cs` for open-popup capture (popup pixels, open item geometry, automation, and focus) and `pointer_wheel` script input with delta/target, covered by an open/select/dismiss and wheel fixture in `tests/test_ui.py`. Done when: the open-popup and wheel fixtures fail if only the closed field is recorded or wheel selection is omitted.
2. Compile the template and lay it out in `ui/controls/combo_box.c`. Done when: the rectangles equal real WinUI's dump.
3. Add states, behaviour and the peer in `ui/controls/combo_box.c`. Done when: the recorded script and the automation dump are equal.
4. Show it in `samples/gallery/combo_box.c`. Done when: the state matrix row passes.

- [ ] Compile into `ui/template_data.c` the templates `ComboBox` of `controls/dev/ComboBox/ComboBox_themeresources.xaml` (17 states in the groups CommonStates 4, FocusStates 5, DropDownStates 2, EditableModeStates 6); `ComboBoxItem` of `controls/dev/ComboBox/ComboBox_themeresources.xaml` (states Normal, PointerOver, Disabled, Pressed, Selected, SelectedUnfocused, SelectedDisabled, SelectedPointerOver, SelectedPressed, InputModeDefault, TouchInputMode, GameControllerInputMode). Done when: the listing names every state and part, and an unknown property is refused. Cheaper substitute: drawing by hand.
- [ ] Draw every state from the theme data in `ui/controls/combo_box.c`, with its cases in `reference/cases/combo_box.json`. Done when: frames equal real WinUI at 100, 150, 200 and 300 percent in light, dark and contrast. Cheaper substitute: one theme.
- [ ] Open with the selected item over the field, within the work area in `ui/controls/combo_box.c`. Done when: rectangles equal real WinUI's for 100 positions. Cheaper substitute: below.
- [ ] Size the list to its widest item and limit its height in `ui/controls/combo_box.c`. Done when: widths match. Cheaper substitute: the field's width.
- [ ] Choose while closed and while open, by wheel too in `ui/controls/combo_box.c`. Done when: recorded scripts give the events real WinUI gives. Cheaper substitute: open only.
- [ ] Search by typing letters in `ui/controls/combo_box.c`. Done when: a timed script chooses equal items. Cheaper substitute: first letter.
- [ ] Edit text, complete it and accept a new value in `ui/controls/combo_box.c`. Done when: the submitted text equals real WinUI's. Cheaper substitute: a fixed list.
- [ ] Hold 10,000 items without making each in `ui/controls/combo_box.c`. Done when: fewer than 100 containers live. Cheaper substitute: all.
- [ ] Handle Alt-Down, F4, arrows, Home, End, Enter, Escape and letters in `ui/controls/combo_box.c`. Done when: the script `reference/scripts/combo_box.json` gives the events and focus real WinUI gives. Cheaper substitute: pointer only.
- [ ] Give the automation peer in `ui/controls/combo_box.c`: ComboBox with ExpandCollapse, Selection and Value, with name, state and inventory id. Done when: the dump equals real WinUI's. Cheaper substitute: a name.
- [ ] Mirror right to left, keep a 40 unit touch target and honour reduced animation in `ui/controls/combo_box.c`. Done when: `tools/check_control.py combo_box` passes every point of the contract. Cheaper substitute: left to right only.
- [ ] Add the page `samples/gallery/combo_box.c` and its row in `tests/state_matrix.json`. Done when: the page shows each state and the row passes. Cheaper substitute: a screenshot.
- [ ] Answer each item of §5 of `docs/os-roadmap/08-graphics-ui-TODO-05-widget-library-core.md` in `docs/os-roadmap-answers.md`. Done when: each has a test, a declared need or a reason. Cheaper substitute: a summary.
- [ ] Commit: `controls: combo box`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

## 12. Menu flyout and context menu

> **Started:** 2026-12-21T03:31Z

One menu for context menus, drop-down buttons, menu bars and the system menu.

**Phase:** 3
**Needs:** windows-host, display-session
**Surface:** yes
**Requested-by:** `impossible/watcher` `1797724556309956-ebced1`, `1797724608047555-3a1203`, blocked since 2026-12-20 (Minesweeper blocked; 9 open sections across Calculator, Minesweeper, and Sudoku wait on menus)
**Fidelity:** real WinUI at the commit in `tools/winui/pin.json`, drawn by `reference/`; the limits are in `tests/test_ui.py`.
**Job:** the user runs one of many actions.
**Treatment:** WinUI's own states, sizes, timings and focus visual; Selawik or Segoe text in the same rectangle.
**Chrome:** none of its own; the gallery window hosts it.

**Corrected 2026-12-21:** The operator ordered menus after the Title bar to free Calculator and Minesweeper. Use the command execution and observer API already in `ui/command.h` lines 152 to 158. Exercise live changes and observer teardown without waiting for the rest of §4. The pinned `MenuFlyout_themeresources.xaml` at line 290 requires vertical scrolling within the presenter. Implement and test that viewport here, including wheel, touch and keyboard access to the last item. The general ScrollView in §2 remains separate.

**Threat model:** Windows x64, Linux or WSL, portable C23 and C++23 consumers, Python 3. Each menu belongs to its window on one UI thread. Treat application models and input as untrusted. Reentrant input, timer, popup and command callbacks can destroy or replace the active chain. Reject stale timers, cyclic trees, malformed UTF-8, out-of-range offsets and invalid command lifetimes. Roll back failed allocations and partial peer registration, release focus and capture safely and test a successful retry. Use the pinned read-only reference inputs and existing generator guards against links, junctions, special files and concurrent writers. Bound child process trees and keep scratch data separate.

**Corrected 2026-12-21:** The separate `reference/scripts/menu.json` and `tests/state_matrix.json` paths do not exist. Follow `docs/control-contract.md` and carry both scripts and state cases in `reference/cases/menu.json`. The live job must exercise every state at each required scale and theme and compare layout, pixels, ordered events, focus and automation.

**Integration:** Keep the command and popup adapters outside `ui/controls/`. Both pull in engine headers, the latter through `ui/shadow.h`. Route secondary input before the primary-only path at `src/host.c` lines 383 to 396, without sending a primary press. Cover promotion of pen or touch to mouse, cancellation, and exactly one context request per gesture. Check the four triggers through the host and the portable menu.

**Reference:** Extend the control checker for the canonical `MenuFlyout` type and exercise a real open flyout through its presenter in the live harness. Capture the popup separately from its owner. Include `controls/dev/RadioMenuFlyoutItem/RadioMenuFlyoutItem_themeresources.xaml` with its ToggleMenuFlyoutItem target and the presenter backdrop. Verify compiled states and presenter parts against the pin. Make roadmap §12 answers required in `tools/check_roadmap.py`. Plant independent failures for command updates, toggles, radio exclusion, shared columns, scrolling, submenu delay and direction, input deduplication, focus restoration and peer patterns in `tests/test_control_menu.py`.

**Corrected 2026-12-21:** Exercise the production popup and command adapters. Test that a context request opens the associated menu at the pointer or keyboard anchor inside the work area, moves focus in, dismisses nested popups on outside press or focus loss, restores focus and reopens. Cover empty and wholly disabled lists. Check exactly one execution with the correct parameter and current availability, refusal after disable or destruction, independent split actions and toggle and radio state on success and refusal.

**Corrected 2026-12-21:** Destroy and replace the menu during command, popup and timer callbacks. Deliver stale callbacks and verify observer removal and the replacement's focus, capture and peers. Inject allocation, observer and peer registration failures. Reject malformed models and verify cleanup, preservation of the existing chain and a successful retry for each failure.

**Corrected 2026-12-21:** Check both scroll buttons at each boundary, continued scrolling while engaged and cancellation on leave or close. Script matching-letter cycling, labelled access keys, Tab, submenu entry and return, reversed RTL arrows and disabled-item exclusion separately. This section connects the menu to the accelerator and access-key services of §4. Invoke, toggle, expand and collapse through real peers, check command effects and property events and require refusal by disabled and dismissed peers.

**Corrected 2026-12-21:** Exercise compact and standard layout with independent text and DPI scaling, pen hover and proximity leave, capture and cancellation, both split touch regions and reduced-motion timing. Plant a failure for each of these behavioural checks.

**Build order:**

1. Compile the template and lay it out in `ui/controls/menu.c`. Done when: the rectangles equal real WinUI's dump.
2. Add states, behaviour and the peer in `ui/controls/menu.c`. Done when: the recorded script and the automation dump are equal.
3. Show it in `samples/gallery/menu.c`. Done when: the state matrix row passes.

- [x] Compile into `ui/template_data.c` the templates `MenuFlyoutItem` of `controls/dev/CommonStyles/MenuFlyout_themeresources.xaml` (states Normal, PointerOver, Pressed, Disabled, NoPlaceholder, CheckPlaceholder, IconPlaceholder, CheckAndIconPlaceholder, DefaultPadding, NarrowPadding, KeyboardAcceleratorTextCollapsed, KeyboardAcceleratorTextVisible); `ToggleMenuFlyoutItem` of `controls/dev/CommonStyles/MenuFlyout_themeresources.xaml` (states Normal, PointerOver, Pressed, Disabled, Unchecked, Checked, UncheckedWithIcon, CheckedWithIcon, DefaultPadding, NarrowPadding, KeyboardAcceleratorTextCollapsed, KeyboardAcceleratorTextVisible); `MenuFlyoutSubItem` of `controls/dev/CommonStyles/MenuFlyout_themeresources.xaml` (states Normal, PointerOver, Pressed, SubMenuOpened, Disabled, NoPlaceholder, CheckPlaceholder, IconPlaceholder, CheckAndIconPlaceholder, DefaultPadding, NarrowPadding); `SplitMenuFlyoutItem` of `controls/dev/CommonStyles/MenuFlyout_themeresources.xaml` (states Normal, PrimaryPointerOver, PrimaryPressed, SecondaryPointerOver, SecondaryPressed, SubMenuOpened, Disabled, NoPlaceholder, CheckPlaceholder, IconPlaceholder, CheckAndIconPlaceholder, DefaultPadding, NarrowPadding); `MenuFlyoutSeparator` of `controls/dev/CommonStyles/MenuFlyout_themeresources.xaml` (no states of its own); `MenuFlyoutPresenter` of `controls/dev/CommonStyles/MenuFlyout_themeresources.xaml` (no states of its own). Done when: the listing names every state and part, and an unknown property is refused. Cheaper substitute: drawing by hand.
- [x] Draw every state from the theme data in `ui/controls/menu.c`, with its cases in `reference/cases/menu.json`. Done when: frames equal real WinUI at 100, 150, 200 and 300 percent in light, dark and contrast. Cheaper substitute: one theme.
- [x] Build items from commands: command, toggle, radio, submenu, split and separator in `ui/controls/menu.c`. Done when: a command's change shows in an open menu. Cheaper substitute: a copy.
- [x] Align icon, check, label, key text and chevron columns over all items in `ui/controls/menu.c`. Done when: rectangles equal real WinUI's. Cheaper substitute: each item alone.
- [x] Open a submenu by delay, click and key, and keep it while the pointer moves toward it in `ui/controls/menu.c`. Done when: timed scripts equal real WinUI. Cheaper substitute: at once.
- [x] Scroll a menu taller than the work area in `ui/controls/menu.c`. Done when: every item can be reached. Cheaper substitute: cut off.
- [x] Raise one context request for right click, hold, the menu key and Shift-F10 in `ui/controls/menu.c`. Done when: four scripts give one event each with its place. Cheaper substitute: right click.
- [x] Skip disabled items and return focus on closing in `ui/controls/menu.c`. Done when: the focus log equals real WinUI's. Cheaper substitute: no return.
- [x] Restyle for touch with taller items when opened by touch in `ui/controls/menu.c`. Done when: heights match. Cheaper substitute: one height.
- [x] Handle arrows, Enter, Space, Escape, Home, End, Alt and letters in `ui/controls/menu.c`. Done when: the script `reference/cases/menu.json` gives the events and focus real WinUI gives. Cheaper substitute: pointer only.
- [x] Give the automation peer in `ui/controls/menu.c`: Menu and MenuItem with Invoke, Toggle or ExpandCollapse, with name, state and inventory id. Done when: the dump equals real WinUI's. Cheaper substitute: a name.
- [x] Mirror right to left, keep a 40 unit touch target and honour reduced animation in `ui/controls/menu.c`. Done when: `tools/check_control.py menu` passes every point of the contract. Cheaper substitute: left to right only.
- [x] Add the page `samples/gallery/menu.c` and its state matrix in `reference/cases/menu.json`. Done when: the page shows each state and the row passes. Cheaper substitute: a screenshot.
- [x] Answer each item of §12 of `docs/os-roadmap/08-graphics-ui-TODO-19-fluent-component-library.md` in `docs/os-roadmap-answers.md`. Done when: each has a test, a declared need or a reason. Cheaper substitute: a summary.
- [x] Commit: `controls: menu flyout and context menu`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted. Compare SDK output with committed WinUI captures and require the candidate's live job to pass against fresh captures.

> **Verified:** 2026-12-21 | §12 | d29201a3319d63a267227e94b88d361e815499da
> **Review:** `docs/reviews/d05-t01-s12.json`

## 13. Command bar and tool bar

A row of commands with an overflow menu. The tool bar of older programs is the same bar.

**Phase:** 3
**Needs:** windows-host, display-session
**Surface:** yes
**Fidelity:** real WinUI at the commit in `tools/winui/pin.json`, drawn by `reference/`; the limits are in `tests/test_ui.py`.
**Job:** the user finds the common actions of a page.
**Treatment:** WinUI's own states, sizes, timings and focus visual; Selawik or Segoe text in the same rectangle.
**Chrome:** none of its own; the gallery window hosts it.

**Build order:**

1. Compile the template and lay it out in `ui/controls/command_bar.c`. Done when: the rectangles equal real WinUI's dump.
2. Add states, behaviour and the peer in `ui/controls/command_bar.c`. Done when: the recorded script and the automation dump are equal.
3. Show it in `samples/gallery/command_bar.c`. Done when: the state matrix row passes.

- [ ] Compile into `ui/template_data.c` the templates `CommandBar` of `controls/dev/CommonStyles/CommandBar_themeresources.xaml` (16 states in the groups CommonStates 2, DisplayModeStates 9, AvailableCommandsStates 3, DynamicOverflowStates 2); `AppBarButton` of `controls/dev/CommonStyles/AppBarButton_themeresources.xaml` (23 states in the groups ApplicationViewStates 8, CommonStates 8, InputModeStates 3, KeyboardAcceleratorTextVisibility 2, FlyoutStates 2); `AppBarToggleButton` of `controls/dev/CommonStyles/AppBarToggleButton_themeresources.xaml` (25 states in the groups ApplicationViewStates 6, CommonStates 14, InputModeStates 3, KeyboardAcceleratorTextVisibility 2); `AppBarSeparator` of `controls/dev/CommonStyles/AppBarSeparator_themeresources.xaml` (states FullSize, Compact, Overflow); `AppBar` of `dxaml/xcp/dxaml/themes/generic.xaml` (states Normal, Disabled, CompactClosed, CompactOpenUp, CompactOpenDown, MinimalClosed, MinimalOpenUp, MinimalOpenDown, HiddenClosed, HiddenOpenUp, HiddenOpenDown). Done when: the listing names every state and part, and an unknown property is refused. Cheaper substitute: drawing by hand.
- [ ] Draw every state from the theme data in `ui/controls/command_bar.c`, with its cases in `reference/cases/command_bar.json`. Done when: frames equal real WinUI at 100, 150, 200 and 300 percent in light, dark and contrast. Cheaper substitute: one theme.
- [ ] Show labels below, at the right or collapsed, and the compact form in `ui/controls/command_bar.c`. Done when: each form's frames match. Cheaper substitute: one.
- [ ] Move commands to the overflow in the declared order as width shrinks, and back in `ui/controls/command_bar.c`. Done when: from 600 to 200 units none is lost. Cheaper substitute: cutting off.
- [ ] Open and close, stay open, and hide in `ui/controls/command_bar.c`. Done when: the AppBar display modes equal real WinUI. Cheaper substitute: always open.
- [ ] Hold other content at the start in `ui/controls/command_bar.c`. Done when: a search box in it works by key and pointer. Cheaper substitute: buttons only.
- [ ] Show one command in both places with one state in `ui/controls/command_bar.c`. Done when: disabling it disables both. Cheaper substitute: two.
- [ ] Handle arrows inside the bar, Tab out, Alt-Down and Escape in `ui/controls/command_bar.c`. Done when: the script `reference/scripts/command_bar.json` gives the events and focus real WinUI gives. Cheaper substitute: pointer only.
- [ ] Give the automation peer in `ui/controls/command_bar.c`: AppBar with ExpandCollapse and Toggle, Button for each, with name, state and inventory id. Done when: the dump equals real WinUI's. Cheaper substitute: a name.
- [ ] Mirror right to left, keep a 40 unit touch target and honour reduced animation in `ui/controls/command_bar.c`. Done when: `tools/check_control.py command_bar` passes every point of the contract. Cheaper substitute: left to right only.
- [ ] Add the page `samples/gallery/command_bar.c` and its row in `tests/state_matrix.json`. Done when: the page shows each state and the row passes. Cheaper substitute: a screenshot.
- [ ] Answer each item of §13 of `docs/os-roadmap/08-graphics-ui-TODO-19-fluent-component-library.md` and §3 of `docs/os-roadmap/08-graphics-ui-TODO-06-widget-dialogs.md` in `docs/os-roadmap-answers.md`. Done when: each has a test, a declared need or a reason. Cheaper substitute: a summary.
- [ ] Commit: `controls: command bar and tool bar`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

## 14. Tooltips

> **Started:** 2026-12-19T04:00Z

A short text over an element, by pointer and by keyboard.

**Requested-by:** impossible/sudoku 1797491695889748-3851db
**Phase:** 3
**Needs:** windows-host, display-session
**Surface:** yes
**Fidelity:** real WinUI at the commit in `tools/winui/pin.json`, drawn by `reference/`; the limits are in `tests/test_ui.py`.
**Job:** the user learns what an element is.
**Treatment:** WinUI's own states, sizes, timings and focus visual; Selawik or Segoe text in the same rectangle.
**Chrome:** none of its own; the gallery window hosts it.

**Corrected 2026-12-19:** `tests/state_matrix.json` does not exist yet in the repository; the control state matrix lives in `reference/cases/tooltip.json` (validated by `tools/check_control.py tooltip` point 13 `matrix_row`, marked `pending_store_capture: true` until the operator runs `reference/run.py --update-store` on their desktop). `tools/winui/resources.py` and `tools/winui/templates.py` extract `AcrylicBrush_themeresources.xaml` from the pinned WinUI commit so `DefaultToolTipStyle` compiles cleanly into `IM_TEMPLATE_TOOL_TIP` (`IM_ENGINE_TEMPLATE_TOOL_TIP` in `ui/engine.h`).

**Corrected 2026-12-19 (plan review):** Pending WinUI store capture (`pending_store_capture: true` in `reference/cases/tooltip.json`) is tracked as an explicit operator owner item; real WinUI frame equality is claimed only after the operator runs `reference/run.py --update-store`, removes `pending_store_capture`, and read-back validates the store. Timer acceptance specifies 1000 ms initial delay (configurable to OS roadmap 400 ms via `svc->initial_delay_ms`), 400 ms shared cross-owner reshow window, 5000 ms auto-close paused while hovering either owner or tooltip, and 32-bit wraparound safety. Painting renders real wrapped UTF-8 glyphs via `im_font_draw_glyph` with compact/standard density, independent `text_scale` and DPI scaling, Light/Dark/HighContrast foreground contrast, and observable 83 ms normal vs instant reduced-motion open progress. Placement tests assert exact expected rectangles across 200 pointer/element positions (flipping, sliding, RTL, offsets, insufficient work area). Input tests exercise keyboard Tab/focus/Escape/Ctrl, pointer hover/press/leave, touch hold within 40x40 DIP, and pen hover/leave. Trimmed-text integration (`im_tooltip_sync_from_text_layout`) measures real font glyph widths and preserves explicit tooltip text. Automation tests verify role, name, content, state, bounds, owner HelpText save/restore on update/rebind/destroy, stale peers, and failed peer allocation. Reference-store failure/recovery obligations (disk exhaustion, sharing violation, interrupted publication) preserve the previous valid store atomically via `reference/run.py`.

**Threat model:** Platforms: Windows 11 x64 (llvm-mingw C23/C++23) and freestanding x86_64-elf (`ui/controls/tooltip.c` portable, no OS/float/libc, engine boundary via `ui/engine.h` only), plus Python 3.12+ tooling (`tools/winui/resources.py`, `tools/winui/templates.py`, `tools/check_control.py`, `reference/run.py`) on Linux/WSL and Windows. Concurrent writers: single UI-thread `im_tooltip` and `im_tooltip_service` state; reference store locking in `reference/run.py` guards `tests/reference/` against concurrent readers/writers. Hostile or special filesystem objects: `ui/controls/tooltip.c` performs zero filesystem I/O; `tools/winui/templates.py` reads pinned WinUI XAML via `git archive` and `reference/run.py` rejects symlinks/foreign files and duplicate JSON keys. Input origin: untrusted or extreme tooltip text/rectangles (NULL pointers, empty/oversized UTF-8 strings, zero/inverted work areas or owner rectangles, 32-bit timestamp wraparound in 1000 ms/400 ms/5000 ms timers, rapid open/close/destroy cycles while bound to an automation peer tree).

**Build order:**

1. Compile the template and lay it out in `ui/controls/tooltip.c`. Done when: the rectangles equal real WinUI's dump.
2. Add states, behaviour and the peer in `ui/controls/tooltip.c`. Done when: the recorded script and the automation dump are equal.
3. Show it in `samples/gallery/tooltip.c`. Done when: the state matrix row passes.

- [x] Compile into `ui/template_data.c` the template `ToolTip` of `controls/dev/CommonStyles/ToolTip_themeresources.xaml` (states Closed, Opened). Done when: the listing names every state and part, and an unknown property is refused. Cheaper substitute: drawing by hand.
- [x] Draw every state from the theme data in `ui/controls/tooltip.c`, with its cases in `reference/cases/tooltip.json`. Done when: frames equal real WinUI at 100, 150, 200 and 300 percent in light, dark and contrast. Cheaper substitute: one theme.
- [x] Open after the system's time, at once when one was just shown, and close by time or movement in `ui/controls/tooltip.c`. Done when: timed scripts equal real WinUI. Cheaper substitute: one delay.
- [x] Place it by pointer or element within the work area in `ui/controls/tooltip.c`. Done when: 200 positions match. Cheaper substitute: below.
- [x] Open on keyboard focus and close with Escape or Ctrl in `ui/controls/tooltip.c`. Done when: the script equals real WinUI. Cheaper substitute: pointer only.
- [x] Stay while the pointer is over it in `ui/controls/tooltip.c`. Done when: it can be read and left. Cheaper substitute: closing.
- [x] Show the full text of trimmed text by itself in `ui/controls/tooltip.c`. Done when: a trimmed block has one and a whole one has none. Cheaper substitute: by the program.
- [x] Give the automation peer in `ui/controls/tooltip.c`: ToolTip, and the help text of its owner, with name, state and inventory id. Done when: the dump equals real WinUI's. Cheaper substitute: a name.
- [x] Mirror right to left, keep a 40 unit touch target and honour reduced animation in `ui/controls/tooltip.c`. Done when: `tools/check_control.py tooltip` passes every point of the contract. Cheaper substitute: left to right only.
- [x] Add the page `samples/gallery/tooltip.c` and its row in `tests/state_matrix.json`. Done when: the page shows each state and the row passes. Cheaper substitute: a screenshot.
- [x] Answer each item of §7 of `docs/os-roadmap/08-graphics-ui-TODO-06-widget-dialogs.md` in `docs/os-roadmap-answers.md`. Done when: each has a test, a declared need or a reason. Cheaper substitute: a summary.
- [x] Commit: `controls: tooltips`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

> **Verified:** 2026-12-19 | §14 | a75c2b844bd6f4ff363124a63a4042535b13d7a6
> **Review:** `docs/reviews/d05-t01-s14.json`

## 15. Content dialog

> **Started:** 2026-12-21T09:06Z

The one dialog frame, modal to its window.

**Phase:** 3
**Needs:** windows-host, display-session
**Surface:** yes
**Requested-by:** `impossible/watcher` `1797724556309956-ebced1`, `1797724608047555-3a1203`, blocked since 2026-12-20 (Minesweeper blocked; 9 open sections across Calculator, Minesweeper, and Sudoku wait on dialogs)
**Fidelity:** real WinUI at the commit in `tools/winui/pin.json`, drawn by `reference/`; the limits are in `tests/test_ui.py`.
**Job:** the user answers before going on.
**Treatment:** WinUI's own states, sizes, timings and focus visual; Selawik or Segoe text in the same rectangle.
**Chrome:** none of its own; the gallery window hosts it.

**Corrected 2026-12-21:** The operator ordered dialogs after menus for Calculator and Minesweeper. The pinned `ContentDialog_themeresources.xaml` at lines 256 to 258 uses ordinary Button for all three actions. Use D01 T01 §7 directly. Keep the content viewport at line 232 and test scrolling and resize here. The repeat, toggle and hyperlink variants in §6 remain separate.

**Threat model:** Windows x64, Linux or WSL, portable C23 and C++23 consumers, Python 3. Each content dialog belongs to its window on one UI thread. Treat application models and input as untrusted. Reentrant focus, close and asynchronous deferral callbacks can destroy the host or open a replacement. Reject stale deferrals, invalid text and out-of-range sizes. Roll back failed allocations and partial peer registration, release focus and capture safely and test a successful retry. Use the pinned read-only reference inputs and existing generator guards against links, junctions, special files and concurrent writers. Bound child process trees and keep scratch data separate.

**Corrected 2026-12-21:** The separate `reference/scripts/content_dialog.json` and `tests/state_matrix.json` paths do not exist. Follow `docs/control-contract.md` and carry both scripts and state cases in `reference/cases/content_dialog.json`. The live job must exercise every state at each required scale and theme and compare layout, pixels, ordered events, focus and automation.

**Corrected 2026-12-21:** Keep the portable control and Window peer in `ui/controls/content_dialog.c` and its public header. Put popup hosting and per-window modality in `ui/content_dialog_host.c`. Register both in `ui/sources.json` and `parts.json`. Build and run C23 and C++23 callers from `tests/test_control_content_dialog.py`. Require IM_ROLE_WINDOW in `tools/check_control.py` and explicit §14 answers in `tools/check_roadmap.py`.

**Build order:**

1. Compile the template and lay it out in `ui/controls/content_dialog.c`. Done when: the rectangles equal real WinUI's dump.
2. Add states, behaviour and the peer in `ui/controls/content_dialog.c`. Done when: the recorded script and the automation dump are equal.
3. Show it in `samples/gallery/content_dialog.c`. Done when: the state matrix row passes.

- [ ] Compile into `ui/template_data.c` the template `ContentDialog` of `controls/dev/CommonStyles/ContentDialog_themeresources.xaml` (19 states in the groups DialogShowingStates 3, DialogSizingStates 2, ButtonsVisibilityStates 8, DefaultButtonStates 4, DialogBorderStates 2). Done when: the listing names every state and part, and an unknown property is refused. Cheaper substitute: drawing by hand.
- [ ] Draw every state from the theme data in `ui/controls/content_dialog.c`, with its cases in `reference/cases/content_dialog.json`. Done when: frames equal real WinUI at 100, 150, 200 and 300 percent in light, dark and contrast. Cheaper substitute: one theme.
- [ ] Lay out title, content, and up to three buttons with the default one in `ui/controls/content_dialog.c`. Done when: every state of the template matches, with and without full size. Cheaper substitute: two buttons.
- [ ] Keep focus inside and return it through the dialog host. Verify initial focus, forward and reverse Tab, skipping disabled actions, restoration on each close route and fallback when the opener disappears. Cheaper substitute: leaving.
- [ ] Map Enter to the default and Escape to close, unless the content uses them in `ui/controls/content_dialog.c`. Done when: the script equals real WinUI. Cheaper substitute: always.
- [ ] Let the program hold or refuse closing, also after a wait in `ui/controls/content_dialog.c`. Done when: a deferral script gives real WinUI's events. Cheaper substitute: closing at once.
- [ ] Refuse a second dialog in the same window by name in `ui/controls/content_dialog.c`. Done when: the second caller receives a named error and the first stays unchanged. Cheaper substitute: two.
- [ ] Scroll content that is too tall and follow a changed window size in `ui/controls/content_dialog.c`. Done when: 320 to 548 units wide match. Cheaper substitute: cutting.
- [ ] Handle Enter, Escape, Tab and arrows between buttons in `ui/controls/content_dialog.c`. Done when: the script `reference/cases/content_dialog.json` gives the events and focus real WinUI gives. Cheaper substitute: pointer only.
- [ ] Give the automation peer in `ui/controls/content_dialog.c`: Window, modal, with its title as the name, with name, state and inventory id. Done when: the dump equals real WinUI's. Cheaper substitute: a name.
- [ ] Mirror right to left, keep a 40 unit touch target and honour reduced animation in `ui/controls/content_dialog.c`. Done when: `tools/check_control.py content_dialog` passes every point of the contract. Cheaper substitute: left to right only.
- [ ] Add the page `samples/gallery/content_dialog.c` and its state matrix in `reference/cases/content_dialog.json`. Done when: the page shows each state and the row passes. Cheaper substitute: a screenshot.
- [ ] Answer each item of §14 of `docs/os-roadmap/08-graphics-ui-TODO-19-fluent-component-library.md` in `docs/os-roadmap-answers.md`. Done when: each has a test, a declared need or a reason. Cheaper substitute: a summary.
- [ ] Expose show, hide and completion. Deliver exactly one Primary, Secondary or None result per successful show. Test separate cancellable button-click and closing deferrals, their event order, parameterised command execution, repeated activation and resumption at each stage. Cheaper substitute is one closing flag.
- [ ] Cover the owner with smoke, block outside presses and owner shortcuts, allow simultaneous dialogs in different windows and restore interaction after dismissal. Test missing and disabled defaults, another focused button, content consuming Enter or Escape and enabled, disabled and missing close buttons. Cheaper substitute is swallowing Escape.
- [ ] Destroy or replace the host from callbacks, replay stale or duplicate completions and inject invalid text, sizes, allocation and peer failures. Verify rollback, cleanup and retry. Cheaper substitute is one successful lifetime.
- [ ] Resize the open dialog both ways with overflow at constrained heights. Keep the actions visible and reach the last content item by keyboard and pointer in a scrollable content child. Preserve the pinned outer viewer's disabled scrollbars. Test capture cancellation, touch, pen hover and leave, access keys, RTL, compact density, independent text scaling, Default theme and reduced motion. Cheaper substitute is one width.
- [ ] Compare explicit accessible names, title fallback, titleless content, truncation, discoverable child actions and disabled invocation refusal with WinUI. Cheaper substitute is checking a role alone.
- [ ] Compile the pinned button spacing GridLength. Test invalid inputs, read and write errors, locks and interrupted generation without losing valid output. Cheaper substitute is valid XAML alone.
- [ ] Capture a real ShowAsync dialog and replay each case through the SDK executable. Compare the actual frames, bounds, ordered events, results, focus and automation in the live job. Plant a mismatch in each comparison. Cheaper substitute is comparing two stored records.
- [ ] Commit: `controls: content dialog`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted. The pushed Build passes on Linux and Windows including every live comparison.

## 16. Info bar

A message in the page with its severity.

**Phase:** 3
**Needs:** windows-host, display-session
**Surface:** yes
**Fidelity:** real WinUI at the commit in `tools/winui/pin.json`, drawn by `reference/`; the limits are in `tests/test_ui.py`.
**Job:** the user is told of a state that lasts.
**Treatment:** WinUI's own states, sizes, timings and focus visual; Selawik or Segoe text in the same rectangle.
**Chrome:** none of its own; the gallery window hosts it.

**Build order:**

1. Compile the template and lay it out in `ui/controls/info_bar.c`. Done when: the rectangles equal real WinUI's dump.
2. Add states, behaviour and the peer in `ui/controls/info_bar.c`. Done when: the recorded script and the automation dump are equal.
3. Show it in `samples/gallery/info_bar.c`. Done when: the state matrix row passes.

- [ ] Compile into `ui/template_data.c` the template `InfoBar` of `controls/dev/InfoBar/InfoBar.xaml` (15 states in the groups SeverityLevels 4, IconStates 3, ? 2, InfoBarVisibility 2, ? 2, ? 2). Done when: the listing names every state and part, and an unknown property is refused. Cheaper substitute: drawing by hand.
- [ ] Draw every state from the theme data in `ui/controls/info_bar.c`, with its cases in `reference/cases/info_bar.json`. Done when: frames equal real WinUI at 100, 150, 200 and 300 percent in light, dark and contrast. Cheaper substitute: one theme.
- [ ] Show informational, success, warning and error with icon and colour in `ui/controls/info_bar.c`. Done when: every state of the template matches. Cheaper substitute: colour only.
- [ ] Wrap text and move the action below when narrow in `ui/controls/info_bar.c`. Done when: heights equal real WinUI's at 50 widths. Cheaper substitute: one line.
- [ ] Close by button or program, with the cause in `ui/controls/info_bar.c`. Done when: three causes are told apart. Cheaper substitute: one.
- [ ] Tell the screen reader when it opens in `ui/controls/info_bar.c`. Done when: the event log equals real WinUI's. Cheaper substitute: silence.
- [ ] Handle Tab, Enter and Space in `ui/controls/info_bar.c`. Done when: the script `reference/scripts/info_bar.json` gives the events and focus real WinUI gives. Cheaper substitute: pointer only.
- [ ] Give the automation peer in `ui/controls/info_bar.c`: StatusBar, with name, state and inventory id. Done when: the dump equals real WinUI's. Cheaper substitute: a name.
- [ ] Mirror right to left, keep a 40 unit touch target and honour reduced animation in `ui/controls/info_bar.c`. Done when: `tools/check_control.py info_bar` passes every point of the contract. Cheaper substitute: left to right only.
- [ ] Add the page `samples/gallery/info_bar.c` and its row in `tests/state_matrix.json`. Done when: the page shows each state and the row passes. Cheaper substitute: a screenshot.
- [ ] Answer each item of §9 of `docs/os-roadmap/08-graphics-ui-TODO-06-widget-dialogs.md` in `docs/os-roadmap-answers.md`. Done when: each has a test, a declared need or a reason. Cheaper substitute: a summary.
- [ ] Commit: `controls: info bar`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

## 17. Tab view

The document tabs of Notepad, Explorer and terminals.

**Phase:** 3
**Needs:** windows-host, display-session
**Surface:** yes
**Fidelity:** real WinUI at the commit in `tools/winui/pin.json`, drawn by `reference/`; the limits are in `tests/test_ui.py`.
**Job:** the user keeps several documents in one window.
**Treatment:** WinUI's own states, sizes, timings and focus visual; Selawik or Segoe text in the same rectangle.
**Chrome:** none of its own; the gallery window hosts it.

**Build order:**

1. Compile the template and lay it out in `ui/controls/tab_view.c`. Done when: the rectangles equal real WinUI's dump.
2. Add states, behaviour and the peer in `ui/controls/tab_view.c`. Done when: the recorded script and the automation dump are equal.
3. Show it in `samples/gallery/tab_view.c`. Done when: the state matrix row passes.

- [ ] Compile into `ui/template_data.c` the templates `TabView` of `controls/dev/TabView/TabView.xaml` (states NormalBottomBorderLine, SingleBottomBorderLine); `TabViewItem` of `controls/dev/TabView/TabView.xaml` (40 states in the groups CommonStates 6, DisabledStates 2, DataVirtualizationStates 2, ReorderHintStates 5, DragStates 11, IconStates 2, TabWidthModes 2, CloseIconStates 2, ? 2, ? 4, ? 2); `TabViewListView` of `controls/dev/TabView/TabView.xaml` (states LeftBottomBorderLineNormal, LeftBottomBorderLineShort, RightBottomBorderLineNormal, RightBottomBorderLineShort, NormalBottomBorderLine, NoBottomBorderLine). Done when: the listing names every state and part, and an unknown property is refused. Cheaper substitute: drawing by hand.
- [ ] Draw every state from the theme data in `ui/controls/tab_view.c`, with its cases in `reference/cases/tab_view.json`. Done when: frames equal real WinUI at 100, 150, 200 and 300 percent in light, dark and contrast. Cheaper substitute: one theme.
- [ ] Draw the selected tab joined to its page, with icon, title and close button in each mode in `ui/controls/tab_view.c`. Done when: every state of the template matches. Cheaper substitute: flat.
- [ ] Size tabs equally, to content or compact, then scroll with buttons in `ui/controls/tab_view.c`. Done when: widths equal real WinUI's for 1 to 100 tabs. Cheaper substitute: one mode.
- [ ] Reorder by drag with the others moving aside in `ui/controls/tab_view.c`. Done when: the list's order and motion match. Cheaper substitute: swapping at the end.
- [ ] Tear a tab out to a new window and drop one from another in `ui/controls/tab_view.c`. Done when: no tab is lost or doubled in 1,000 random drags. Cheaper substitute: inside only.
- [ ] Choose the next tab after a close in `ui/controls/tab_view.c`. Done when: the order equals real WinUI's. Cheaper substitute: the first.
- [ ] Add a tab, and show unsaved state and the tab's own menu in `ui/controls/tab_view.c`. Done when: scripts read back each. Cheaper substitute: none.
- [ ] Show more rows than memory should hold lazily in `ui/controls/tab_view.c`. Done when: 500 tabs keep one live page. Cheaper substitute: all pages.
- [ ] Handle Ctrl-Tab, Ctrl-Shift-Tab, Ctrl-1 to Ctrl-9, Ctrl-T, Ctrl-W and Ctrl-F4 in `ui/controls/tab_view.c`. Done when: the script `reference/scripts/tab_view.json` gives the events and focus real WinUI gives. Cheaper substitute: pointer only.
- [ ] Give the automation peer in `ui/controls/tab_view.c`: Tab with Selection, TabItem with SelectionItem, with name, state and inventory id. Done when: the dump equals real WinUI's. Cheaper substitute: a name.
- [ ] Mirror right to left, keep a 40 unit touch target and honour reduced animation in `ui/controls/tab_view.c`. Done when: `tools/check_control.py tab_view` passes every point of the contract. Cheaper substitute: left to right only.
- [ ] Add the page `samples/gallery/tab_view.c` and its row in `tests/state_matrix.json`. Done when: the page shows each state and the row passes. Cheaper substitute: a screenshot.
- [ ] Answer each item of §17 of `docs/os-roadmap/08-graphics-ui-TODO-19-fluent-component-library.md` and §6 of `docs/os-roadmap/08-graphics-ui-TODO-05-widget-library-core.md` in `docs/os-roadmap-answers.md`. Done when: each has a test, a declared need or a reason. Cheaper substitute: a summary.
- [ ] Commit: `controls: tab view`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

## 18. Navigation view

The pane, its items and the page area of most Windows 11 programs.

**Phase:** 3
**Needs:** windows-host, display-session
**Surface:** yes
**Requested-by:** `impossible/watcher` `1797724608047555-3a1203` (1 open section in Calculator)
**Fidelity:** real WinUI at the commit in `tools/winui/pin.json`, drawn by `reference/`; the limits are in `tests/test_ui.py`.
**Job:** the user moves between the parts of a program.
**Treatment:** WinUI's own states, sizes, timings and focus visual; Selawik or Segoe text in the same rectangle.
**Chrome:** none of its own; the gallery window hosts it.

**Build order:**

1. Compile the template and lay it out in `ui/controls/navigation_view.c`. Done when: the rectangles equal real WinUI's dump.
2. Add states, behaviour and the peer in `ui/controls/navigation_view.c`. Done when: the recorded script and the automation dump are equal.
3. Show it in `samples/gallery/navigation_view.c`. Done when: the state matrix row passes.

- [ ] Compile into `ui/template_data.c` the templates `NavigationView` of `controls/dev/NavigationView/NavigationView.xaml` (27 states in the groups DisplayModeGroup 5, TogglePaneGroup 2, HeaderGroup 2, AutoSuggestGroup 2, PaneStateGroup 2, PaneStateListSizeGroup 2, PaneOverlayGroup 2, TitleBarVisibilityGroup 2, OverflowLabelGroup 2, BackButtonGroup 2, PaneVisibilityGroup 2, PaneSeparatorStates 2); `NavigationViewItem` of `controls/dev/NavigationView/NavigationView_themeresources.xaml` (states Normal, PointerOver, Pressed, Selected, PointerOverSelected, PressedSelected, Enabled, Disabled); `NavigationViewItemPresenter` of `controls/dev/NavigationView/NavigationView_themeresources.xaml` (26 states in the groups PointerStates 6, DisabledStates 2, IconStates 2, InfoBadgeStates 2, ChevronStates 3, PointerChevronStates 9, PaneAndTopLevelItemStates 2); `NavigationViewItemHeader` of `controls/dev/NavigationView/NavigationView.xaml` (states HeaderTextVisible, HeaderTextCollapsed, LeftMode, TopMode). Done when: the listing names every state and part, and an unknown property is refused. Cheaper substitute: drawing by hand.
- [ ] Draw every state from the theme data in `ui/controls/navigation_view.c`, with its cases in `reference/cases/navigation_view.json`. Done when: frames equal real WinUI at 100, 150, 200 and 300 percent in light, dark and contrast. Cheaper substitute: one theme.
- [ ] Switch left, compact, minimal and top by width in `ui/controls/navigation_view.c`. Done when: modes change at real WinUI's widths. Cheaper substitute: one mode.
- [ ] Expand and collapse nested items in place, and in a flyout when compact in `ui/controls/navigation_view.c`. Done when: scripts give equal trees. Cheaper substitute: flat.
- [ ] Move the selection mark between items in `ui/controls/navigation_view.c`. Done when: frames at 10 instants match. Cheaper substitute: jumping.
- [ ] Show header, search, footer, settings and back button in `ui/controls/navigation_view.c`. Done when: each place matches. Cheaper substitute: items only.
- [ ] Move top items to the overflow as width shrinks in `ui/controls/navigation_view.c`. Done when: none is lost. Cheaper substitute: cutting off.
- [ ] Raise item invoked and selection changed, and let the program refuse in `ui/controls/navigation_view.c`. Done when: the event log equals real WinUI's. Cheaper substitute: one event.
- [ ] Hold a badge on an item in `ui/controls/navigation_view.c`. Done when: it shows in each mode. Cheaper substitute: expanded only.
- [ ] Handle arrows, Enter, Space, Home, End, F6 and Alt-Left in `ui/controls/navigation_view.c`. Done when: the script `reference/scripts/navigation_view.json` gives the events and focus real WinUI gives. Cheaper substitute: pointer only.
- [ ] Give the automation peer in `ui/controls/navigation_view.c`: Custom with Selection, ListItem or TabItem with SelectionItem and ExpandCollapse, with name, state and inventory id. Done when: the dump equals real WinUI's. Cheaper substitute: a name.
- [ ] Mirror right to left, keep a 40 unit touch target and honour reduced animation in `ui/controls/navigation_view.c`. Done when: `tools/check_control.py navigation_view` passes every point of the contract. Cheaper substitute: left to right only.
- [ ] Add the page `samples/gallery/navigation_view.c` and its row in `tests/state_matrix.json`. Done when: the page shows each state and the row passes. Cheaper substitute: a screenshot.
- [ ] Answer each item of §15 of `docs/os-roadmap/08-graphics-ui-TODO-19-fluent-component-library.md` in `docs/os-roadmap-answers.md`. Done when: each has a test, a declared need or a reason. Cheaper substitute: a summary.
- [ ] Commit: `controls: navigation view`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

## 19. Expander

A header that shows and hides its content.

**Phase:** 3
**Needs:** windows-host, display-session
**Surface:** yes
**Fidelity:** real WinUI at the commit in `tools/winui/pin.json`, drawn by `reference/`; the limits are in `tests/test_ui.py`.
**Job:** the user opens more detail in place.
**Treatment:** WinUI's own states, sizes, timings and focus visual; Selawik or Segoe text in the same rectangle.
**Chrome:** none of its own; the gallery window hosts it.

**Build order:**

1. Compile the template and lay it out in `ui/controls/expander.c`. Done when: the rectangles equal real WinUI's dump.
2. Add states, behaviour and the peer in `ui/controls/expander.c`. Done when: the recorded script and the automation dump are equal.
3. Show it in `samples/gallery/expander.c`. Done when: the state matrix row passes.

- [ ] Compile into `ui/template_data.c` the template `Expander` of `controls/dev/Expander/Expander.xaml` (states ExpandUp, CollapseDown, ExpandDown, CollapseUp, Down, Up). Done when: the listing names every state and part, and an unknown property is refused. Cheaper substitute: drawing by hand.
- [ ] Draw every state from the theme data in `ui/controls/expander.c`, with its cases in `reference/cases/expander.json`. Done when: frames equal real WinUI at 100, 150, 200 and 300 percent in light, dark and contrast. Cheaper substitute: one theme.
- [ ] Open down and up with the recorded motion in `ui/controls/expander.c`. Done when: frames at 10 instants match. Cheaper substitute: at once.
- [ ] Keep hidden content out of the tab order and the automation tree in `ui/controls/expander.c`. Done when: a Tab script skips it. Cheaper substitute: drawing nothing.
- [ ] Hold a control in the header in `ui/controls/expander.c`. Done when: pressing it does not toggle. Cheaper substitute: toggling always.
- [ ] Handle Space and Enter in `ui/controls/expander.c`. Done when: the script `reference/scripts/expander.json` gives the events and focus real WinUI gives. Cheaper substitute: pointer only.
- [ ] Give the automation peer in `ui/controls/expander.c`: Button with ExpandCollapse, with name, state and inventory id. Done when: the dump equals real WinUI's. Cheaper substitute: a name.
- [ ] Mirror right to left, keep a 40 unit touch target and honour reduced animation in `ui/controls/expander.c`. Done when: `tools/check_control.py expander` passes every point of the contract. Cheaper substitute: left to right only.
- [ ] Add the page `samples/gallery/expander.c` and its row in `tests/state_matrix.json`. Done when: the page shows each state and the row passes. Cheaper substitute: a screenshot.
- [ ] Answer each item of §18 of `docs/os-roadmap/08-graphics-ui-TODO-19-fluent-component-library.md` in `docs/os-roadmap-answers.md`. Done when: each has a test, a declared need or a reason. Cheaper substitute: a summary.
- [ ] Commit: `controls: expander`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

## 20. Items repeater and items view

Many items, few live elements, any layout.

**Phase:** 3
**Needs:** windows-host, display-session
**Surface:** yes
**Fidelity:** real WinUI at the commit in `tools/winui/pin.json`, drawn by `reference/`; the limits are in `tests/test_ui.py`.
**Job:** the user looks through many items.
**Treatment:** WinUI's own states, sizes, timings and focus visual; Selawik or Segoe text in the same rectangle.
**Chrome:** none of its own; the gallery window hosts it.

**Build order:**

1. Compile the template and lay it out in `ui/controls/items_view.c`. Done when: the rectangles equal real WinUI's dump.
2. Add states, behaviour and the peer in `ui/controls/items_view.c`. Done when: the recorded script and the automation dump are equal.
3. Show it in `samples/gallery/items_view.c`. Done when: the state matrix row passes.

- [ ] Compile into `ui/template_data.c` the templates `ItemsView` of `controls/dev/ItemsView/ItemsView.xaml` (no states of its own); `ItemContainer` of `controls/dev/ItemContainer/ItemContainer.xaml` (states UnselectedNormal, UnselectedPointerOver, UnselectedPressed, SelectedNormal, SelectedPointerOver, SelectedPressed, Single, Multiple, Enabled, Disabled). Done when: the listing names every state and part, and an unknown property is refused. Cheaper substitute: drawing by hand.
- [ ] Draw every state from the theme data in `ui/controls/items_view.c`, with its cases in `reference/cases/items_view.json`. Done when: frames equal real WinUI at 100, 150, 200 and 300 percent in light, dark and contrast. Cheaper substitute: one theme.
- [ ] Make and reuse elements for visible items only, in `ui/repeater.c`. Done when: 1,000,000 items keep under 200 live. Cheaper substitute: all.
- [ ] Lay out as stack, uniform grid, flow and lines in `ui/repeater_layout.c`. Done when: rectangles equal real WinUI's for 1,000 random sizes. Cheaper substitute: stack.
- [ ] Keep the view steady when items above change in `ui/controls/items_view.c`. Done when: the first visible item stays. Cheaper substitute: jumping.
- [ ] Select none, single, multiple and extended in `ui/controls/items_view.c`. Done when: 200 recorded scripts give equal selections. Cheaper substitute: single.
- [ ] Animate added, removed and moved items in `ui/controls/items_view.c`. Done when: frames at 10 instants match. Cheaper substitute: at once.
- [ ] Invoke by click, double click or Enter by mode in `ui/controls/items_view.c`. Done when: events equal real WinUI's. Cheaper substitute: click.
- [ ] Handle arrows, Ctrl and Shift with them, Space, Enter, Ctrl-A, Home, End and Page keys in `ui/controls/items_view.c`. Done when: the script `reference/scripts/items_view.json` gives the events and focus real WinUI gives. Cheaper substitute: pointer only.
- [ ] Give the automation peer in `ui/controls/items_view.c`: List with Selection, ListItem with SelectionItem and Invoke, with name, state and inventory id. Done when: the dump equals real WinUI's. Cheaper substitute: a name.
- [ ] Mirror right to left, keep a 40 unit touch target and honour reduced animation in `ui/controls/items_view.c`. Done when: `tools/check_control.py items_view` passes every point of the contract. Cheaper substitute: left to right only.
- [ ] Add the page `samples/gallery/items_view.c` and its row in `tests/state_matrix.json`. Done when: the page shows each state and the row passes. Cheaper substitute: a screenshot.
- [ ] Answer each item of §19 of `docs/os-roadmap/08-graphics-ui-TODO-19-fluent-component-library.md` in `docs/os-roadmap-answers.md`. Done when: each has a test, a declared need or a reason. Cheaper substitute: a summary.
- [ ] Commit: `controls: items repeater and items view`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

## 21. Tree view

Nested items.

**Phase:** 3
**Needs:** windows-host, display-session
**Surface:** yes
**Fidelity:** real WinUI at the commit in `tools/winui/pin.json`, drawn by `reference/`; the limits are in `tests/test_ui.py`.
**Job:** the user works in a hierarchy.
**Treatment:** WinUI's own states, sizes, timings and focus visual; Selawik or Segoe text in the same rectangle.
**Chrome:** none of its own; the gallery window hosts it.

**Build order:**

1. Compile the template and lay it out in `ui/controls/tree_view.c`. Done when: the rectangles equal real WinUI's dump.
2. Add states, behaviour and the peer in `ui/controls/tree_view.c`. Done when: the recorded script and the automation dump are equal.
3. Show it in `samples/gallery/tree_view.c`. Done when: the state matrix row passes.

- [ ] Compile into `ui/template_data.c` the templates `TreeView` of `controls/dev/TreeView/TreeView.xaml` (no states of its own); `TreeViewItem` of `controls/dev/TreeView/TreeViewItem.xaml` (states Normal, PointerOver, Pressed, Selected, Disabled, PointerOverSelected, PressedSelected, SelectedDisabled, ReorderedPlaceholder, TreeViewMultiSelectDisabled, TreeViewMultiSelectEnabledUnselected, TreeViewMultiSelectEnabledSelected, NotDragging, MultipleDraggingPrimary). Done when: the listing names every state and part, and an unknown property is refused. Cheaper substitute: drawing by hand.
- [ ] Draw every state from the theme data in `ui/controls/tree_view.c`, with its cases in `reference/cases/tree_view.json`. Done when: frames equal real WinUI at 100, 150, 200 and 300 percent in light, dark and contrast. Cheaper substitute: one theme.
- [ ] Show only expanded rows of a tree in `ui/controls/tree_view.c`. Done when: 100,000 nodes keep under 200 live. Cheaper substitute: all rows.
- [ ] Expand by chevron, double click, key and program, and load children late in `ui/controls/tree_view.c`. Done when: a slow source is asked once. Cheaper substitute: all at the start.
- [ ] Select single and several with mixed boxes in `ui/controls/tree_view.c`. Done when: parents and children agree in random scripts. Cheaper substitute: leaves only.
- [ ] Drag nodes before, after and into others, never into themselves in `ui/controls/tree_view.c`. Done when: random drags keep every node once. Cheaper substitute: moving up and down.
- [ ] Edit a name in place in `ui/controls/tree_view.c`. Done when: Enter keeps it and Escape returns the old. Cheaper substitute: a dialog.
- [ ] Handle arrows, Home, End, Enter, Space, F2, letters and *  in `ui/controls/tree_view.c`. Done when: the script `reference/scripts/tree_view.json` gives the events and focus real WinUI gives. Cheaper substitute: pointer only.
- [ ] Give the automation peer in `ui/controls/tree_view.c`: Tree, TreeItem with ExpandCollapse and SelectionItem, with name, state and inventory id. Done when: the dump equals real WinUI's. Cheaper substitute: a name.
- [ ] Mirror right to left, keep a 40 unit touch target and honour reduced animation in `ui/controls/tree_view.c`. Done when: `tools/check_control.py tree_view` passes every point of the contract. Cheaper substitute: left to right only.
- [ ] Add the page `samples/gallery/tree_view.c` and its row in `tests/state_matrix.json`. Done when: the page shows each state and the row passes. Cheaper substitute: a screenshot.
- [ ] Answer each item of §2 of `docs/os-roadmap/08-graphics-ui-TODO-06-widget-dialogs.md` in `docs/os-roadmap-answers.md`. Done when: each has a test, a declared need or a reason. Cheaper substitute: a summary.
- [ ] Commit: `controls: tree view`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

## 22. Flip view and pips pager

One item at a time, with dots.

**Phase:** 3
**Needs:** windows-host, display-session
**Surface:** yes
**Fidelity:** real WinUI at the commit in `tools/winui/pin.json`, drawn by `reference/`; the limits are in `tests/test_ui.py`.
**Job:** the user looks at one item after another.
**Treatment:** WinUI's own states, sizes, timings and focus visual; Selawik or Segoe text in the same rectangle.
**Chrome:** none of its own; the gallery window hosts it.

**Build order:**

1. Compile the template and lay it out in `ui/controls/flip_view.c`. Done when: the rectangles equal real WinUI's dump.
2. Add states, behaviour and the peer in `ui/controls/flip_view.c`. Done when: the recorded script and the automation dump are equal.
3. Show it in `samples/gallery/flip_view.c`. Done when: the state matrix row passes.

- [ ] Compile into `ui/template_data.c` the templates `FlipView` of `controls/dev/CommonStyles/FlipView_themeresources.xaml` (no states of its own); `FlipViewItem` of `controls/dev/CommonStyles/FlipViewItem_themeresources.xaml` (no states of its own); `PipsPager` of `controls/dev/PipsPager/PipsPager.xaml` (states PreviousPageButtonVisible, PreviousPageButtonHidden, PreviousPageButtonCollapsed, PreviousPageButtonEnabled, PreviousPageButtonDisabled, NextPageButtonVisible, NextPageButtonHidden, NextPageButtonCollapsed, NextPageButtonEnabled, NextPageButtonDisabled, VerticalOrientationView, HorizontalOrientationView). Done when: the listing names every state and part, and an unknown property is refused. Cheaper substitute: drawing by hand.
- [ ] Draw every state from the theme data in `ui/controls/flip_view.c`, with its cases in `reference/cases/flip_view.json`. Done when: frames equal real WinUI at 100, 150, 200 and 300 percent in light, dark and contrast. Cheaper substitute: one theme.
- [ ] Move by button, swipe, wheel and key, stopping at the ends in `ui/controls/flip_view.c`. Done when: scripts equal real WinUI. Cheaper substitute: buttons.
- [ ] Show buttons on pointer and hide them after a time in `ui/controls/flip_view.c`. Done when: timed frames match. Cheaper substitute: always.
- [ ] Keep only the neighbours live in `ui/controls/flip_view.c`. Done when: 10,000 pictures keep three. Cheaper substitute: all.
- [ ] Draw dots in both directions with more than fit, and wrap when asked in `ui/controls/flip_view.c`. Done when: frames match for 1 to 100 pages. Cheaper substitute: ten.
- [ ] Join dots and view both ways in `ui/controls/flip_view.c`. Done when: either changes the other once. Cheaper substitute: one way.
- [ ] Handle arrows, Home and End in `ui/controls/flip_view.c`. Done when: the script `reference/scripts/flip_view.json` gives the events and focus real WinUI gives. Cheaper substitute: pointer only.
- [ ] Give the automation peer in `ui/controls/flip_view.c`: FlipView with Selection, Menu with Selection for the dots, with name, state and inventory id. Done when: the dump equals real WinUI's. Cheaper substitute: a name.
- [ ] Mirror right to left, keep a 40 unit touch target and honour reduced animation in `ui/controls/flip_view.c`. Done when: `tools/check_control.py flip_view` passes every point of the contract. Cheaper substitute: left to right only.
- [ ] Add the page `samples/gallery/flip_view.c` and its row in `tests/state_matrix.json`. Done when: the page shows each state and the row passes. Cheaper substitute: a screenshot.
- [ ] Answer each item of §19 of `docs/os-roadmap/08-graphics-ui-TODO-19-fluent-component-library.md` in `docs/os-roadmap-answers.md`. Done when: each has a test, a declared need or a reason. Cheaper substitute: a summary.
- [ ] Commit: `controls: flip view and pips pager`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

## 23. Split view

A pane beside or over content.

**Phase:** 3
**Needs:** windows-host, display-session
**Surface:** yes
**Fidelity:** real WinUI at the commit in `tools/winui/pin.json`, drawn by `reference/`; the limits are in `tests/test_ui.py`.
**Job:** the user opens a side pane.
**Treatment:** WinUI's own states, sizes, timings and focus visual; Selawik or Segoe text in the same rectangle.
**Chrome:** none of its own; the gallery window hosts it.

**Build order:**

1. Compile the template and lay it out in `ui/controls/split_view.c`. Done when: the rectangles equal real WinUI's dump.
2. Add states, behaviour and the peer in `ui/controls/split_view.c`. Done when: the recorded script and the automation dump are equal.
3. Show it in `samples/gallery/split_view.c`. Done when: the state matrix row passes.

- [ ] Compile into `ui/template_data.c` the template `SplitView` of `controls/dev/SplitView/SplitView_themeresources.xaml` (states Closed, ClosedCompactLeft, ClosedCompactRight, OpenOverlayLeft, OpenOverlayRight, OpenInlineLeft, OpenInlineRight, OpenCompactOverlayLeft, OpenCompactOverlayRight, OverlayNotVisible, OverlayVisible). Done when: the listing names every state and part, and an unknown property is refused. Cheaper substitute: drawing by hand.
- [ ] Draw every state from the theme data in `ui/controls/split_view.c`, with its cases in `reference/cases/split_view.json`. Done when: frames equal real WinUI at 100, 150, 200 and 300 percent in light, dark and contrast. Cheaper substitute: one theme.
- [ ] Open as overlay, inline, compact overlay and compact inline, left or right in `ui/controls/split_view.c`. Done when: every state of the template matches. Cheaper substitute: overlay.
- [ ] Run the opening motion and reverse it when interrupted in `ui/controls/split_view.c`. Done when: frames at 10 instants match. Cheaper substitute: at once.
- [ ] Close an overlay pane by a press outside and Escape, and return focus in `ui/controls/split_view.c`. Done when: the event log equals real WinUI's. Cheaper substitute: a button.
- [ ] Handle Escape and F6 in `ui/controls/split_view.c`. Done when: the script `reference/scripts/split_view.json` gives the events and focus real WinUI gives. Cheaper substitute: pointer only.
- [ ] Give the automation peer in `ui/controls/split_view.c`: Window for the open overlay pane, with name, state and inventory id. Done when: the dump equals real WinUI's. Cheaper substitute: a name.
- [ ] Mirror right to left, keep a 40 unit touch target and honour reduced animation in `ui/controls/split_view.c`. Done when: `tools/check_control.py split_view` passes every point of the contract. Cheaper substitute: left to right only.
- [ ] Add the page `samples/gallery/split_view.c` and its row in `tests/state_matrix.json`. Done when: the page shows each state and the row passes. Cheaper substitute: a screenshot.
- [ ] Answer each item of §20 of `docs/os-roadmap/08-graphics-ui-TODO-19-fluent-component-library.md` in `docs/os-roadmap-answers.md`. Done when: each has a test, a declared need or a reason. Cheaper substitute: a summary.
- [ ] Commit: `controls: split view`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

## 24. Calendar view

Month, year and decade with one or more chosen days.

**Phase:** 3
**Needs:** windows-host, display-session
**Surface:** yes
**Requested-by:** `impossible/watcher` `1797724608047555-3a1203` (1 open section in Calculator)
**Fidelity:** real WinUI at the commit in `tools/winui/pin.json`, drawn by `reference/`; the limits are in `tests/test_ui.py`.
**Job:** the user chooses days.
**Treatment:** WinUI's own states, sizes, timings and focus visual; Selawik or Segoe text in the same rectangle.
**Chrome:** none of its own; the gallery window hosts it.

**Build order:**

1. Compile the template and lay it out in `ui/controls/calendar_view.c`. Done when: the rectangles equal real WinUI's dump.
2. Add states, behaviour and the peer in `ui/controls/calendar_view.c`. Done when: the recorded script and the automation dump are equal.
3. Show it in `samples/gallery/calendar_view.c`. Done when: the state matrix row passes.

- [ ] Compile into `ui/template_data.c` the templates `CalendarView` of `controls/dev/CommonStyles/CalendarView_themeresources.xaml` (states Normal, Disabled, ViewChanged, ViewChanging, Month, Year, Decade); `CalendarViewDayItem` of `controls/dev/CommonStyles/CalendarView_themeresources.xaml` (no states of its own). Done when: the listing names every state and part, and an unknown property is refused. Cheaper substitute: drawing by hand.
- [ ] Draw every state from the theme data in `ui/controls/calendar_view.c`, with its cases in `reference/cases/calendar_view.json`. Done when: frames equal real WinUI at 100, 150, 200 and 300 percent in light, dark and contrast. Cheaper substitute: one theme.
- [ ] Lay out 2 to 8 weeks with the locale's first day and names in `ui/controls/calendar_view.c`. Done when: dates from 1600 to 9999 stand right. Cheaper substitute: one locale.
- [ ] Zoom between month, year and decade with the recorded motion in `ui/controls/calendar_view.c`. Done when: frames match. Cheaper substitute: at once.
- [ ] Select none, one or several, within limits and around blocked days in `ui/controls/calendar_view.c`. Done when: scripts equal real WinUI. Cheaper substitute: one.
- [ ] Mark today, other months and dots for busy days in `ui/controls/calendar_view.c`. Done when: frames match. Cheaper substitute: today.
- [ ] Use the calendars Windows offers (Gregorian, Hijri, Hebrew, Thai, Japanese and others) in `ui/controls/calendar_view.c`. Done when: 1,000 random dates agree with Windows. Cheaper substitute: Gregorian.
- [ ] Handle arrows, Page Up, Page Down, Home, End, Ctrl-Up and Ctrl-Down in `ui/controls/calendar_view.c`. Done when: the script `reference/scripts/calendar_view.json` gives the events and focus real WinUI gives. Cheaper substitute: pointer only.
- [ ] Give the automation peer in `ui/controls/calendar_view.c`: Calendar with Grid, Table, Selection and Value; DataItem, with name, state and inventory id. Done when: the dump equals real WinUI's. Cheaper substitute: a name.
- [ ] Mirror right to left, keep a 40 unit touch target and honour reduced animation in `ui/controls/calendar_view.c`. Done when: `tools/check_control.py calendar_view` passes every point of the contract. Cheaper substitute: left to right only.
- [ ] Add the page `samples/gallery/calendar_view.c` and its row in `tests/state_matrix.json`. Done when: the page shows each state and the row passes. Cheaper substitute: a screenshot.
- [ ] Answer each item of §8 of `docs/os-roadmap/08-graphics-ui-TODO-19-fluent-component-library.md` in `docs/os-roadmap-answers.md`. Done when: each has a test, a declared need or a reason. Cheaper substitute: a summary.
- [ ] Commit: `controls: calendar view`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

## 25. Colour picker

A colour by spectrum, sliders, numbers or hex.

**Phase:** 3
**Needs:** windows-host, display-session
**Surface:** yes
**Fidelity:** real WinUI at the commit in `tools/winui/pin.json`, drawn by `reference/`; the limits are in `tests/test_ui.py`.
**Job:** the user chooses a colour.
**Treatment:** WinUI's own states, sizes, timings and focus visual; Selawik or Segoe text in the same rectangle.
**Chrome:** none of its own; the gallery window hosts it.

**Build order:**

1. Compile the template and lay it out in `ui/controls/color_picker.c`. Done when: the rectangles equal real WinUI's dump.
2. Add states, behaviour and the peer in `ui/controls/color_picker.c`. Done when: the recorded script and the automation dump are equal.
3. Show it in `samples/gallery/color_picker.c`. Done when: the state matrix row passes.

- [ ] Compile into `ui/template_data.c` the templates `ColorPicker` of `controls/dev/ColorPicker/ColorPicker.xaml` (28 states in the groups ColorSpectrumVisibility 2, ColorPreviewVisibility 2, PreviousColorVisibility 4, ThirdDimensionSliderVisibility 2, AlphaSliderVisibility 2, MoreButtonVisibility 2, TextEntryGridVisibility 2, ColorChannelTextInputVisibility 2, AlphaTextInputVisibility 2, ColorRepresentationSelected 2, HexInputVisibility 2, AlphaEnabledState 2, Orientation 2); `ColorSpectrum` of `controls/dev/ColorPicker/ColorSpectrum.xaml` (states Normal, PointerOver, Pressed, PressedLarge, SelectionEllipseLight, SelectionEllipseDark, BoxSelected, RingSelected, Unfocused, Focused, PointerFocused). Done when: the listing names every state and part, and an unknown property is refused. Cheaper substitute: drawing by hand.
- [ ] Draw every state from the theme data in `ui/controls/color_picker.c`, with its cases in `reference/cases/color_picker.json`. Done when: frames equal real WinUI at 100, 150, 200 and 300 percent in light, dark and contrast. Cheaper substitute: one theme.
- [ ] Convert RGB, HSV and hex in fixed point in `ui/color_math.c`. Done when: 4,096 colours return within 1. Cheaper substitute: doubles.
- [ ] Draw the box and the ring in integers in `ui/controls/color_picker.c`. Done when: frames match within 3 of 255. Cheaper substitute: box.
- [ ] Choose each spectrum's two axes and the third slider in `ui/controls/color_picker.c`. Done when: the six orders match. Cheaper substitute: hue and saturation.
- [ ] Edit alpha over a checker ground in `ui/controls/color_picker.c`. Done when: frames match. Cheaper substitute: opaque.
- [ ] Type hex and numbers with refusals in `ui/controls/color_picker.c`. Done when: a table of 40 texts equals real WinUI. Cheaper substitute: hex.
- [ ] Show new beside old, and fold parts away in `ui/controls/color_picker.c`. Done when: every state of the template matches. Cheaper substitute: all shown.
- [ ] Handle arrows, and Ctrl with arrows for the large step in `ui/controls/color_picker.c`. Done when: the script `reference/scripts/color_picker.json` gives the events and focus real WinUI gives. Cheaper substitute: pointer only.
- [ ] Give the automation peer in `ui/controls/color_picker.c`: Slider with Value that says the colour name, with name, state and inventory id. Done when: the dump equals real WinUI's. Cheaper substitute: a name.
- [ ] Mirror right to left, keep a 40 unit touch target and honour reduced animation in `ui/controls/color_picker.c`. Done when: `tools/check_control.py color_picker` passes every point of the contract. Cheaper substitute: left to right only.
- [ ] Add the page `samples/gallery/color_picker.c` and its row in `tests/state_matrix.json`. Done when: the page shows each state and the row passes. Cheaper substitute: a screenshot.
- [ ] Answer each item of §9 of `docs/os-roadmap/08-graphics-ui-TODO-19-fluent-component-library.md` in `docs/os-roadmap-answers.md`. Done when: each has a test, a declared need or a reason. Cheaper substitute: a summary.
- [ ] Commit: `controls: colour picker`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

## 26. Rating control

A row of stars.

**Phase:** 3
**Needs:** windows-host, display-session
**Surface:** yes
**Fidelity:** real WinUI at the commit in `tools/winui/pin.json`, drawn by `reference/`; the limits are in `tests/test_ui.py`.
**Job:** the user gives a rating.
**Treatment:** WinUI's own states, sizes, timings and focus visual; Selawik or Segoe text in the same rectangle.
**Chrome:** none of its own; the gallery window hosts it.

**Build order:**

1. Compile the template and lay it out in `ui/controls/rating.c`. Done when: the rectangles equal real WinUI's dump.
2. Add states, behaviour and the peer in `ui/controls/rating.c`. Done when: the recorded script and the automation dump are equal.
3. Show it in `samples/gallery/rating.c`. Done when: the state matrix row passes.

- [ ] Compile into `ui/template_data.c` the template `RatingControl` of `controls/dev/RatingControl/RatingControl.xaml` (states Disabled, Placeholder, PointerOverPlaceholder, PointerOverUnselected, Set, PointerOverSet). Done when: the listing names every state and part, and an unknown property is refused. Cheaper substitute: drawing by hand.
- [ ] Draw every state from the theme data in `ui/controls/rating.c`, with its cases in `reference/cases/rating.json`. Done when: frames equal real WinUI at 100, 150, 200 and 300 percent in light, dark and contrast. Cheaper substitute: one theme.
- [ ] Set by press, drag and key, and clear by pressing again in `ui/controls/rating.c`. Done when: scripts equal real WinUI. Cheaper substitute: press.
- [ ] Show a placeholder, read-only and fraction in `ui/controls/rating.c`. Done when: frames match. Cheaper substitute: whole.
- [ ] Use other glyphs and counts in `ui/controls/rating.c`. Done when: frames match for 1 to 10. Cheaper substitute: five stars.
- [ ] Open the larger stars while touched in `ui/controls/rating.c`. Done when: frames match. Cheaper substitute: one size.
- [ ] Handle arrows, Home, End, digits and Enter in `ui/controls/rating.c`. Done when: the script `reference/scripts/rating.json` gives the events and focus real WinUI gives. Cheaper substitute: pointer only.
- [ ] Give the automation peer in `ui/controls/rating.c`: Slider with Value and RangeValue, with name, state and inventory id. Done when: the dump equals real WinUI's. Cheaper substitute: a name.
- [ ] Mirror right to left, keep a 40 unit touch target and honour reduced animation in `ui/controls/rating.c`. Done when: `tools/check_control.py rating` passes every point of the contract. Cheaper substitute: left to right only.
- [ ] Add the page `samples/gallery/rating.c` and its row in `tests/state_matrix.json`. Done when: the page shows each state and the row passes. Cheaper substitute: a screenshot.
- [ ] Answer each item of §11 of `docs/os-roadmap/08-graphics-ui-TODO-19-fluent-component-library.md` in `docs/os-roadmap-answers.md`. Done when: each has a test, a declared need or a reason. Cheaper substitute: a summary.
- [ ] Commit: `controls: rating control`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

## 27. Title bar

> **Started:** 2026-12-21T01:39Z

**Corrected 2026-12-21:** re-planned with `todo-graph.py replan`; the build first began at 2026-12-20T23:36Z; its review chain is kept as `docs/reviews/05-controls/D05-T01-s27-chain1.md`.

**Corrected 2026-12-21:** The first round omitted the required design lens because I left out `--surface`. Its receipt cannot meet the stamp schedule. Keep the original record and all repairs in 604a248. Review the full Title bar implementation from 8486c51 through the new candidate, including the native SDK and WinUI windows, with the design lens. The hosted comparison must check each native button separately because the background of the entire strip can hide a missing button.

The top of a window, drawn by the program.

**Phase:** 3
**Needs:** windows-host, display-session
**Surface:** yes
**Requested-by:** `impossible/calculator` `1797457631408880-1b8d99`, blocked since 2026-12-16 (Calculator Standard `D01 T01 §3`: Title bar control); `impossible/watcher` `1797724556309956-ebced1` (3 open sections across Calculator, Minesweeper, and Sudoku)
**Fidelity:** real WinUI at the commit in `tools/winui/pin.json`, drawn by `reference/`; the limits are in `tests/test_ui.py`.
**Job:** the user knows and moves the window.
**Treatment:** WinUI's own states, sizes, timings and focus visual; Selawik or Segoe text in the same rectangle.
**Chrome:** none of its own; the gallery window hosts it.

**Corrected 2026-12-21:** The pinned `controls/dev/TitleBar/TitleBar.xaml` at lines 195 and 204 uses ordinary Button elements for both Back and PaneToggle. The existing Button implementation in D01 T01 §7 and automation peers in §5 supply their base behaviour. The title bar owns the two icon styles and click events. It uses no RepeatButton, ToggleButton or HyperlinkButton from §6. The authoring contract stores the state matrix and scripts in `reference/cases/title_bar.json`, replacing the obsolete separate matrix and scripts paths. Calculator and Minesweeper both probe this section for caption support.

**Threat model:** Windows 11 x64 and Linux or WSL, portable freestanding C23, C++23 consumers and Python 3. One UI thread per host, multiple windows, reentrant callbacks and cancellation during focus, capture, DPI and activation changes. Treat labels, dimensions, content bounds and input messages as untrusted. Pin template sources and refuse unknown properties or malformed cases. The control writes no files. Generate only in a trusted repository with a single writer and fixed output paths. Reject links and special files, isolate temporary test inputs and use the existing reference store transaction. Keep real input confined to hosted Windows tests.

**Corrected 2026-12-21:** The original checklist assumed a control capture proved native caption behaviour. Add the hosted reference and native integration checks below, with explicit API, drag-region, layout, appearance, input and lifecycle tests from the plan review.

**Corrected 2026-12-21:** Apply the five hosted acceptance checks from the new plan review. The Windows host owns frame changes, native routing and rollback. The gallery owns the interactive content, child focus, tooltip service and synchronization with measured caption height. The portable control owns layout, actions, placement and peer data. Validate the published headers, templates and roadmap alongside the live checks.

**Build order:**

1. Compile the template and lay it out in `ui/controls/title_bar.c`. Done when: the rectangles equal real WinUI's dump.
2. Add states, behaviour and the peer in `ui/controls/title_bar.c`. Done when: the recorded script and the automation dump are equal.
3. Show it in `samples/gallery/title_bar.c`. Done when: the state matrix row passes.

- [x] Compile into `ui/template_data.c` the template `TitleBar` of `controls/dev/TitleBar/TitleBar.xaml` (30 states in the groups BackButtonGroup 3, PaneToggleButtonGroup 3, LeftHeaderGroup 3, IconGroup 3, TitleTextGroup 3, SubtitleTextGroup 3, ContentGroup 3, RightHeaderGroup 3, HeightGroup 2, DisplayModeGroup 2, LeftHeaderSpacingGroup 2). Done when: the listing names every state and part, and an unknown property is refused. Cheaper substitute: drawing by hand.
- [x] Draw every state from the theme data in `ui/controls/title_bar.c`, with its cases in `reference/cases/title_bar.json`. Done when: frames equal real WinUI at 100, 150, 200 and 300 percent in light, dark and contrast. Cheaper substitute: one theme.
- [x] Lay out back, pane button, icon, title, subtitle, content and the space of the window buttons in `ui/controls/title_bar.c`. Done when: every state of the template matches. Cheaper substitute: title.
- [x] Drag, double click, right click and Alt-Space as the system does in `ui/controls/title_bar.c`. Done when: the recorded messages equal a WinUI window's. Cheaper substitute: drag.
- [x] Leave controls in it usable in `ui/controls/title_bar.c`. Done when: dragging in Search leaves the window in place. Verify typing, editing, selection, capture and traversal through the caption and client in both directions. Cheaper substitute: all drags.
- [x] Show the snap choices over the maximise button in `ui/controls/title_bar.c`. Done when: an actual pointer drag moves the window and hovering over Maximise opens the native Windows 11 snap flyout. Verify the visible flyout on a shell that provides snap layouts. Cheaper substitute: none.
- [x] Draw active, inactive, full screen and tablet forms in `ui/controls/title_bar.c`. Done when: frames match. Change standard, tall, tablet and fullscreen presentation in both directions. Verify measured height, drag regions, system button reservation and restored client bounds on the host. Cheaper substitute: active.
- [x] Handle Alt-Space and Alt-Left in `ui/controls/title_bar.c`. Done when: the script in `reference/cases/title_bar.json` gives the events and focus real WinUI gives. Cheaper substitute: pointer only.
- [x] Give the automation peer in `ui/controls/title_bar.c`: TitleBar, with name, state and inventory id. Done when: the dump equals real WinUI's. Cheaper substitute: a name.
- [x] Mirror right to left, keep a 40 unit touch target and honour reduced animation in `ui/controls/title_bar.c`. Done when: `tools/check_control.py title_bar` passes every point of the contract. Cheaper substitute: left to right only.
- [x] Add the page `samples/gallery/title_bar.c` and its state matrix in `reference/cases/title_bar.json`. Done when: the page shows each state and the row passes. Cheaper substitute: a screenshot.
- [x] Answer each item of §22 of `docs/os-roadmap/08-graphics-ui-TODO-19-fluent-component-library.md` in `docs/os-roadmap-answers.md`. Done when: each has a test, a declared need or a reason. Cheaper substitute: a summary.
- [x] Extend the frame through an opt-in public host API in `include/impossible/window.h` and `src/window.c` per roadmap §22. Done when: hosted input proves one caption, correct insets, selective hit testing, resize, minimise, maximise, restore, close veto, system-menu selection and cancellation and native snap availability. Force extension, frame change, rollback and repaint failures. Check restored bounds, routing, a visible caption and retry after failure. Cheaper substitute: returning HTCAPTION across the strip.
- [x] Register a hosted WinUI title bar in `reference/App.xaml.cs` per the control contract. Done when: live CI compares whole-window SDK and WinUI captures, caption bounds, each native button and real input transitions from Search. Missing captures, a missing button, skipped interactions and planted native routing faults fail. Cheaper substitute: an element bitmap.
- [x] Implement nested drag overrides and icon routing in `ui/controls/title_bar.c` per TitleBar.idl lines 47 to 63. Done when: explicit recomputation and automatic refresh handle insertion, movement, disablement, removal, DPI changes, nullable overrides and icon system menu without stale hits. Cheaper substitute: fixed exclusion rectangles.
- [x] Expose the properties, template settings and events from TitleBar.idl lines 12 to 34 in `ui/controls/title_bar.h`. Done when: imported C and C++ callers change both headers, icon, labels, content and button properties at runtime, verify tooltips, accessible child names and focus order and receive exactly one Back or PaneToggle request per keyboard, pointer or automation invocation and none when disabled or hidden. Verify hosted UI Automation focus and invocation on each button. Observe tooltip appearance and dismissal on hover, keyboard focus, disablement and removal. Cheaper substitute: outer peer only.
- [x] Derive compact mode and height independently in `ui/controls/title_bar.c` per TitleBar.cpp lines 163 to 189 and 433 to 439. Done when: shrinking and expanding across the measured threshold hides and restores both labels, adding and removing each slot selects the pinned heights and all spacing clears the caption buttons. Cheaper substitute: forcing states.
- [x] Consume window appearance changes in `src/window.c` per roadmap §22. Done when: the visible backdrop and accent-on-title-bars setting track live activation, theme and contrast changes. Cheaper substitute: static theme colours.
- [x] Exercise input and layout in `tests/test_control_title_bar.py` per the control contract. Done when: mutations fail for touch boundaries and actions, pen tip and barrel, cancellation, Tab and reverse traversal, RTL geometry and navigation, density, independent text and DPI scaling and reduced-motion timing. Cheaper substitute: capability macros.
- [x] Exercise reentrant lifetimes in `tests/test_control_title_bar.py` per the threat model. Done when: hosted tests destroy a window in its callback and interrupt presses by capture loss, focus transfer, activation or DPI changes with no stale, duplicate or cross-window action. Cheaper substitute: one uninterrupted click.
- [x] Commit: `controls: title bar`

**Test checkpoint:** Run `python3 tools/check_control.py title_bar` and `python3 -m unittest tests.test_control_title_bar tests.test_boundary -v` against rebuilt archives. Planted template, geometry, routing and peer faults must fail. Verify real WinUI frames, input, hit testing and accessibility through live CI. The full Build must pass. Send Calculator and Minesweeper adoption requests with the green commit and public API.

> **Verified:** 2026-12-21 | §27 | 5912b91d2dadcc748605a8e4f7c42f89224e5e8a
> **Review:** `docs/reviews/d05-t01-s27.json`

## 28. Media transport controls

The buttons under a video or sound.

**Phase:** 3
**Needs:** windows-host, display-session
**Surface:** yes
**Fidelity:** real WinUI at the commit in `tools/winui/pin.json`, drawn by `reference/`; the limits are in `tests/test_ui.py`.
**Job:** the user controls playing media.
**Treatment:** WinUI's own states, sizes, timings and focus visual; Selawik or Segoe text in the same rectangle.
**Chrome:** none of its own; the gallery window hosts it.

**Build order:**

1. Compile the template and lay it out in `ui/controls/media_transport.c`. Done when: the rectangles equal real WinUI's dump.
2. Add states, behaviour and the peer in `ui/controls/media_transport.c`. Done when: the recorded script and the automation dump are equal.
3. Show it in `samples/gallery/media_transport.c`. Done when: the state matrix row passes.

- [ ] Compile into `ui/template_data.c` the template `MediaTransportControls` of `controls/dev/CommonStyles/MediaTransportControls_themeresources.xaml` (23 states in the groups ControlPanelVisibilityStates 2, MediaStates 5, AudioSelectionAvailablityStates 2, CCSelectionAvailablityStates 2, FocusStates 3, MediaTransportControlMode 2, PlayPauseStates 2, VolumeMuteStates 2, RepeatStates 3). Done when: the listing names every state and part, and an unknown property is refused. Cheaper substitute: drawing by hand.
- [ ] Draw every state from the theme data in `ui/controls/media_transport.c`, with its cases in `reference/cases/media_transport.json`. Done when: frames equal real WinUI at 100, 150, 200 and 300 percent in light, dark and contrast. Cheaper substitute: one theme.
- [ ] Bind to a media session interface in `ui/media.h`. Done when: a fake session receives each action once. Cheaper substitute: a player.
- [ ] Seek with buffered range, time tip and steps in `ui/controls/media_transport.c`. Done when: positions equal real WinUI's. Cheaper substitute: drag.
- [ ] Move secondary buttons to the menu when narrow in `ui/controls/media_transport.c`. Done when: none is lost. Cheaper substitute: cutting off.
- [ ] Choose speed, sound track, captions, repeat and full screen in `ui/controls/media_transport.c`. Done when: each reaches the session. Cheaper substitute: play only.
- [ ] Hide after a time and show on movement, touch or key in `ui/controls/media_transport.c`. Done when: timed scripts equal real WinUI. Cheaper substitute: always.
- [ ] Handle Space, arrows, M, F, Escape and the media keys in `ui/controls/media_transport.c`. Done when: the script `reference/scripts/media_transport.json` gives the events and focus real WinUI gives. Cheaper substitute: pointer only.
- [ ] Give the automation peer in `ui/controls/media_transport.c`: Custom group with named buttons and a Slider, with name, state and inventory id. Done when: the dump equals real WinUI's. Cheaper substitute: a name.
- [ ] Mirror right to left, keep a 40 unit touch target and honour reduced animation in `ui/controls/media_transport.c`. Done when: `tools/check_control.py media_transport` passes every point of the contract. Cheaper substitute: left to right only.
- [ ] Add the page `samples/gallery/media_transport.c` and its row in `tests/state_matrix.json`. Done when: the page shows each state and the row passes. Cheaper substitute: a screenshot.
- [ ] Answer each item of §23 of `docs/os-roadmap/08-graphics-ui-TODO-19-fluent-component-library.md` in `docs/os-roadmap-answers.md`. Done when: each has a test, a declared need or a reason. Cheaper substitute: a summary.
- [ ] Commit: `controls: media transport controls`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

## 29. Classic controls with no modern form

Up-down, IP address, hot key, header, rebar and animation controls that older programs and the OS adapters need, in the modern look. The OS owns the window-class adapters.

**Phase:** 3
**Needs:** windows-host, display-session
**Surface:** yes
**Fidelity:** the classic controls on Windows for behaviour, and the pinned inventory for the look.
**Job:** the user of an older program meets the same look.
**Treatment:** WinUI's own states, sizes, timings and focus visual; Selawik or Segoe text in the same rectangle.
**Chrome:** none of its own; the gallery window hosts it.

**Build order:**

1. Write `ui/controls/up_down.c` with its first item. Done when: the first item below passes.
2. Cover it in `tests/test_ui.py`. Done when: the checks fail on a planted fault.

- [ ] Write the class map in `docs/classic-map.md`: each classic class, the control that draws it and the differences. Done when: every class of the inventory's `classic-controls` is in it. Cheaper substitute: the common ones.
- [ ] Build the up-down and its buddy in `ui/controls/up_down.c`. Done when: recorded steps and wraps equal the classic control's. Cheaper substitute: number box only.
- [ ] Build the IP address field in `ui/controls/ip_address.c`. Done when: typing, dots, limits and paste equal the classic control. Cheaper substitute: a text box.
- [ ] Build the hot key field in `ui/controls/hot_key.c`. Done when: every key combination reads as the classic control reads it. Cheaper substitute: typed text.
- [ ] Build the header and its column drag in `ui/controls/header.c`. Done when: sizes and orders equal the classic control. Cheaper substitute: fixed columns.
- [ ] Build the rebar and pager in `ui/controls/rebar.c`. Done when: bands move, size and wrap as the classic control. Cheaper substitute: a row.
- [ ] Follow dark, accent and contrast in each, in `ui/controls/header.c` and the others. Done when: `tools/check_control.py` passes for each. Cheaper substitute: light only.
- [ ] Give each its peer in `ui/controls/up_down.c` and the others. Done when: roles equal the classic controls' dump. Cheaper substitute: a pane.
- [ ] Answer each item of §24 of `docs/os-roadmap/08-graphics-ui-TODO-19-fluent-component-library.md` in `docs/os-roadmap-answers.md`. Done when: each has a test, a declared need or a reason. Cheaper substitute: a summary.
- [ ] Commit: `controls: classic controls with no modern form`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

## 30. Controls gallery

A program that shows every control, for people and for tests.

**Phase:** 3
**Needs:** windows-host, display-session
**Surface:** yes
**Fidelity:** each shown control has its own; the frame is the navigation view of §18.
**Job:** the user sees and tries every control.
**Treatment:** WinUI's own states, sizes, timings and focus visual; Selawik or Segoe text in the same rectangle.
**Chrome:** none of its own; the gallery window hosts it.

**Build order:**

1. Write `samples/gallery/main.c` with its first item. Done when: the first item below passes.
2. Cover it in `tests/test_gallery.py`. Done when: the checks fail on a planted fault.

- [ ] Build the navigation, search and page register in `samples/gallery/main.c` and add gallery pages (`gallery_page`) for the four Phase-1 controls (`button`, `listview`, `textbox`, `toggle`), removing their `gallery_page` exemption from `PHASE1_DEFERRED_OBLIGATIONS` in `tools/check_control.py`. Done when: every page file made so far is found, shown and searched with zero `gallery_page` deferrals. Cheaper substitute: a list.
- [ ] Switch disabled, right-to-left, theme, accent, contrast, text size and scale per page in `samples/gallery/options.c`. Done when: each switch changes the page at once. Cheaper substitute: the window.
- [ ] Hold each state still in a strip in `samples/gallery/strip.c`. Done when: the matrix reads every state without input. Cheaper substitute: live only.
- [ ] Open a page and state from the command line in `samples/gallery/main.c`. Done when: `gallery button/pressed` shows it. Cheaper substitute: by hand.
- [ ] Show the source that makes each example in `samples/gallery/source.c`. Done when: the text equals the compiled file. Cheaper substitute: typed again.
- [ ] Work by keyboard and by touch alone in `tests/test_gallery.py`. Done when: two scripts visit every page made so far. Cheaper substitute: pointer.
- [ ] Answer each item of §25 of `docs/os-roadmap/08-graphics-ui-TODO-19-fluent-component-library.md` in `docs/os-roadmap-answers.md`. Done when: each has a test, a declared need or a reason. Cheaper substitute: a summary.
- [ ] Commit: `controls: the gallery`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

## 31. Scroll bars

The thin and the full bar over content.

**Phase:** 3
**Needs:** windows-host, display-session
**Surface:** yes
**Requested-by:** `impossible/watcher` `1797724608047555-3a1203` (3 open sections across Calculator, Minesweeper, and Sudoku)
**Fidelity:** real WinUI at the commit in `tools/winui/pin.json`, drawn by `reference/`; the limits are in `tests/test_ui.py`.
**Job:** the user sees where they are and moves.
**Treatment:** WinUI's own states, sizes, timings and focus visual; Selawik or Segoe text in the same rectangle.
**Chrome:** none of its own; the gallery window hosts it.

**Build order:**

1. Compile the template and lay it out in `ui/controls/scroll_bar.c`. Done when: the rectangles equal real WinUI's dump.
2. Add states, behaviour and the peer in `ui/controls/scroll_bar.c`. Done when: the recorded script and the automation dump are equal.
3. Show it in `samples/gallery/scroll_bar.c`. Done when: the state matrix row passes.

- [ ] Compile into `ui/template_data.c` the template `ScrollBar` of `controls/dev/CommonStyles/ScrollBar_themeresources.xaml` (states Normal, Disabled, TouchIndicator, MouseIndicator, NoIndicator, Collapsed, Expanded, ExpandedWithoutAnimation, CollapsedWithoutAnimation). Done when: the listing names every state and part, and an unknown property is refused. Cheaper substitute: drawing by hand.
- [ ] Draw every state from the theme data in `ui/controls/scroll_bar.c`, with its cases in `reference/cases/scroll_bar.json`. Done when: frames equal real WinUI at 100, 150, 200 and 300 percent in light, dark and contrast. Cheaper substitute: one theme.
- [ ] Grow from the thin line when the pointer nears, after the recorded time, and shrink in `ui/controls/scroll_bar.c`. Done when: timed frames match. Cheaper substitute: always full.
- [ ] Size and place the thumb with its least length in `ui/controls/scroll_bar.c`. Done when: 1,000 random ratios equal real WinUI. Cheaper substitute: proportion only.
- [ ] Page by the track, step by arrows and drag, returning when dragged far in `ui/controls/scroll_bar.c`. Done when: scripts equal real WinUI. Cheaper substitute: drag.
- [ ] Lie over content without changing its width, or beside it when asked in `ui/controls/scroll_bar.c`. Done when: text does not reflow. Cheaper substitute: beside.
- [ ] Follow the user's always-show setting in `ui/controls/scroll_bar.c`. Done when: both settings match. Cheaper substitute: one.
- [ ] Give the automation peer in `ui/controls/scroll_bar.c`: ScrollBar with RangeValue, with name, state and inventory id. Done when: the dump equals real WinUI's. Cheaper substitute: a name.
- [ ] Mirror right to left, keep a 40 unit touch target and honour reduced animation in `ui/controls/scroll_bar.c`. Done when: `tools/check_control.py scroll_bar` passes every point of the contract. Cheaper substitute: left to right only.
- [ ] Add the page `samples/gallery/scroll_bar.c` and its row in `tests/state_matrix.json`. Done when: the page shows each state and the row passes. Cheaper substitute: a screenshot.
- [ ] Answer each item of §9 of `docs/os-roadmap/08-graphics-ui-TODO-05-widget-library-core.md` in `docs/os-roadmap-answers.md`. Done when: each has a test, a declared need or a reason. Cheaper substitute: a summary.
- [ ] Commit: `controls: scroll bars`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

## 32. Split, toggle split and drop-down buttons

Buttons with a second part that opens a flyout.

**Phase:** 3
**Needs:** windows-host, display-session
**Surface:** yes
**Fidelity:** real WinUI at the commit in `tools/winui/pin.json`, drawn by `reference/`; the limits are in `tests/test_ui.py`.
**Job:** the user runs the usual action or picks another.
**Treatment:** WinUI's own states, sizes, timings and focus visual; Selawik or Segoe text in the same rectangle.
**Chrome:** none of its own; the gallery window hosts it.

**Build order:**

1. Compile the template and lay it out in `ui/controls/split_button.c`. Done when: the rectangles equal real WinUI's dump.
2. Add states, behaviour and the peer in `ui/controls/split_button.c`. Done when: the recorded script and the automation dump are equal.
3. Show it in `samples/gallery/split_button.c`. Done when: the state matrix row passes.

- [ ] Compile into `ui/template_data.c` the template `SplitButton` of `controls/dev/SplitButton/SplitButton.xaml` (17 states in the groups CommonStates 15, SecondaryButtonPlacementStates 2). Done when: the listing names every state and part, and an unknown property is refused. Cheaper substitute: drawing by hand.
- [ ] Draw every state from the theme data in `ui/controls/split_button.c`, with its cases in `reference/cases/split_button.json`. Done when: frames equal real WinUI at 100, 150, 200 and 300 percent in light, dark and contrast. Cheaper substitute: one theme.
- [ ] Draw two parts with their own hover and press in `ui/controls/split_button.c`. Done when: every state of the template matches. Cheaper substitute: one.
- [ ] Open by the chevron, Alt-Down and F4, without running the first action in `ui/controls/split_button.c`. Done when: the event log equals real WinUI's. Cheaper substitute: both.
- [ ] Toggle the first part in the toggle form in `ui/controls/split_button.c`. Done when: scripts equal real WinUI. Cheaper substitute: no toggle.
- [ ] Turn the drop-down's chevron on press in `ui/controls/split_button.c`. Done when: frames at 10 instants match. Cheaper substitute: still.
- [ ] Handle Space, Enter, Alt-Down, F4 and Escape in `ui/controls/split_button.c`. Done when: the script `reference/scripts/split_button.json` gives the events and focus real WinUI gives. Cheaper substitute: pointer only.
- [ ] Give the automation peer in `ui/controls/split_button.c`: SplitButton with Invoke or Toggle, and ExpandCollapse, with name, state and inventory id. Done when: the dump equals real WinUI's. Cheaper substitute: a name.
- [ ] Mirror right to left, keep a 40 unit touch target and honour reduced animation in `ui/controls/split_button.c`. Done when: `tools/check_control.py split_button` passes every point of the contract. Cheaper substitute: left to right only.
- [ ] Add the page `samples/gallery/split_button.c` and its row in `tests/state_matrix.json`. Done when: the page shows each state and the row passes. Cheaper substitute: a screenshot.
- [ ] Answer each item of §2 of `docs/os-roadmap/08-graphics-ui-TODO-19-fluent-component-library.md` in `docs/os-roadmap-answers.md`. Done when: each has a test, a declared need or a reason. Cheaper substitute: a summary.
- [ ] Commit: `controls: split, toggle split and drop-down buttons`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

## 33. Radio buttons

One choice of a few, alone or as a group in columns.

**Phase:** 3
**Needs:** windows-host, display-session
**Surface:** yes
**Fidelity:** real WinUI at the commit in `tools/winui/pin.json`, drawn by `reference/`; the limits are in `tests/test_ui.py`.
**Job:** the user chooses one of a few.
**Treatment:** WinUI's own states, sizes, timings and focus visual; Selawik or Segoe text in the same rectangle.
**Chrome:** none of its own; the gallery window hosts it.

**Build order:**

1. Compile the template and lay it out in `ui/controls/radio.c`. Done when: the rectangles equal real WinUI's dump.
2. Add states, behaviour and the peer in `ui/controls/radio.c`. Done when: the recorded script and the automation dump are equal.
3. Show it in `samples/gallery/radio.c`. Done when: the state matrix row passes.

- [ ] Compile into `ui/template_data.c` the templates `RadioButton` of `controls/dev/CommonStyles/RadioButton_themeresources.xaml` (states Normal, PointerOver, Pressed, Disabled, Checked, Unchecked, Indeterminate); `RadioButtons` of `controls/dev/RadioButtons/RadioButtons.xaml` (states Normal, Disabled). Done when: the listing names every state and part, and an unknown property is refused. Cheaper substitute: drawing by hand.
- [ ] Draw every state from the theme data in `ui/controls/radio.c`, with its cases in `reference/cases/radio.json`. Done when: frames equal real WinUI at 100, 150, 200 and 300 percent in light, dark and contrast. Cheaper substitute: one theme.
- [ ] Keep one chosen per group name and scope in `ui/controls/radio.c`. Done when: random clicks keep one. Cheaper substitute: per panel.
- [ ] Lay out a group in columns with a header in `ui/controls/radio.c`. Done when: rectangles match for 1 to 20 items. Cheaper substitute: one column.
- [ ] Grow and shrink the dot by state in `ui/controls/radio.c`. Done when: frames at 10 instants match. Cheaper substitute: still.
- [ ] Be one tab stop and choose as focus moves, or not with Ctrl in `ui/controls/radio.c`. Done when: scripts equal real WinUI. Cheaper substitute: each a stop.
- [ ] Handle arrows, Home, End, Space and Ctrl with arrows in `ui/controls/radio.c`. Done when: the script `reference/scripts/radio.json` gives the events and focus real WinUI gives. Cheaper substitute: pointer only.
- [ ] Give the automation peer in `ui/controls/radio.c`: RadioButton with SelectionItem, Group, with name, state and inventory id. Done when: the dump equals real WinUI's. Cheaper substitute: a name.
- [ ] Mirror right to left, keep a 40 unit touch target and honour reduced animation in `ui/controls/radio.c`. Done when: `tools/check_control.py radio` passes every point of the contract. Cheaper substitute: left to right only.
- [ ] Add the page `samples/gallery/radio.c` and its row in `tests/state_matrix.json`. Done when: the page shows each state and the row passes. Cheaper substitute: a screenshot.
- [ ] Answer each item of §2 of `docs/os-roadmap/08-graphics-ui-TODO-05-widget-library-core.md` in `docs/os-roadmap-answers.md`. Done when: each has a test, a declared need or a reason. Cheaper substitute: a summary.
- [ ] Commit: `controls: radio buttons`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

## 34. Group box and separator

Grouping by a heading and card, and by a line. WinUI has neither; the OS design page gives the look.

**Phase:** 3
**Needs:** windows-host, display-session
**Surface:** yes
**Fidelity:** the design page and tokens of the pinned inventory.
**Job:** the user sees what belongs together.
**Treatment:** WinUI's own states, sizes, timings and focus visual; Selawik or Segoe text in the same rectangle.
**Chrome:** none of its own; the gallery window hosts it.

**Build order:**

1. Write `ui/controls/group_box.c` with its first item. Done when: the first item below passes.
2. Cover it in `tests/state_matrix.json`. Done when: the checks fail on a planted fault.

- [ ] Draw heading and card by `docs/design/controls.md` of the pinned inventory in `ui/controls/group_box.c`. Done when: sizes and colours equal its tokens. Cheaper substitute: the classic frame.
- [ ] Draw horizontal and vertical lines with margins in `ui/controls/separator.c`. Done when: one device pixel at every scale. Cheaper substitute: a filled box.
- [ ] Name the group for the screen reader in `ui/controls/group_box.c`. Done when: the peer is a Group and its children carry it. Cheaper substitute: text.
- [ ] Add pages in `samples/gallery/group_box.c` and rows in `tests/state_matrix.json`. Done when: light, dark and contrast pass. Cheaper substitute: light.
- [ ] Answer each item of §6 of `docs/os-roadmap/08-graphics-ui-TODO-06-widget-dialogs.md` in `docs/os-roadmap-answers.md`. Done when: each has a test, a declared need or a reason. Cheaper substitute: a summary.
- [ ] Commit: `controls: group box and separator`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

## 35. Progress bar

How far work is, or that it goes on.

**Phase:** 3
**Needs:** windows-host, display-session
**Surface:** yes
**Fidelity:** real WinUI at the commit in `tools/winui/pin.json`, drawn by `reference/`; the limits are in `tests/test_ui.py`.
**Job:** the user sees that work goes on and how far.
**Treatment:** WinUI's own states, sizes, timings and focus visual; Selawik or Segoe text in the same rectangle.
**Chrome:** none of its own; the gallery window hosts it.

**Build order:**

1. Compile the template and lay it out in `ui/controls/progress_bar.c`. Done when: the rectangles equal real WinUI's dump.
2. Add states, behaviour and the peer in `ui/controls/progress_bar.c`. Done when: the recorded script and the automation dump are equal.
3. Show it in `samples/gallery/progress_bar.c`. Done when: the state matrix row passes.

- [ ] Compile into `ui/template_data.c` the template `ProgressBar` of `controls/dev/ProgressBar/ProgressBar.xaml` (states Normal, Determinate, Updating, UpdatingError, Error, Paused, Indeterminate, IndeterminateError, IndeterminatePaused). Done when: the listing names every state and part, and an unknown property is refused. Cheaper substitute: drawing by hand.
- [ ] Draw every state from the theme data in `ui/controls/progress_bar.c`, with its cases in `reference/cases/progress_bar.json`. Done when: frames equal real WinUI at 100, 150, 200 and 300 percent in light, dark and contrast. Cheaper substitute: one theme.
- [ ] Draw value, paused, error and the moving forms in `ui/controls/progress_bar.c`. Done when: every state of the template matches at 10 instants. Cheaper substitute: value.
- [ ] Move smoothly to a new value in `ui/controls/progress_bar.c`. Done when: frames match. Cheaper substitute: jumping.
- [ ] Ask for no frame while hidden or finished in `ui/controls/progress_bar.c`. Done when: the host sees none. Cheaper substitute: always.
- [ ] Give the automation peer in `ui/controls/progress_bar.c`: ProgressBar with RangeValue, with name, state and inventory id. Done when: the dump equals real WinUI's. Cheaper substitute: a name.
- [ ] Mirror right to left, keep a 40 unit touch target and honour reduced animation in `ui/controls/progress_bar.c`. Done when: `tools/check_control.py progress_bar` passes every point of the contract. Cheaper substitute: left to right only.
- [ ] Add the page `samples/gallery/progress_bar.c` and its row in `tests/state_matrix.json`. Done when: the page shows each state and the row passes. Cheaper substitute: a screenshot.
- [ ] Answer each item of §4 of `docs/os-roadmap/08-graphics-ui-TODO-05-widget-library-core.md` in `docs/os-roadmap-answers.md`. Done when: each has a test, a declared need or a reason. Cheaper substitute: a summary.
- [ ] Commit: `controls: progress bar`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

## 36. Progress ring

A ring for the same.

**Phase:** 3
**Needs:** windows-host, display-session
**Surface:** yes
**Fidelity:** real WinUI at the commit in `tools/winui/pin.json`, drawn by `reference/`; the limits are in `tests/test_ui.py`.
**Job:** the user sees that work goes on.
**Treatment:** WinUI's own states, sizes, timings and focus visual; Selawik or Segoe text in the same rectangle.
**Chrome:** none of its own; the gallery window hosts it.

**Build order:**

1. Compile the template and lay it out in `ui/controls/progress_ring.c`. Done when: the rectangles equal real WinUI's dump.
2. Add states, behaviour and the peer in `ui/controls/progress_ring.c`. Done when: the recorded script and the automation dump are equal.
3. Show it in `samples/gallery/progress_ring.c`. Done when: the state matrix row passes.

- [ ] Compile into `ui/template_data.c` the template `ProgressRing` of `controls/dev/ProgressRing/ProgressRing.xaml` (states Inactive, DeterminateActive, Active). Done when: the listing names every state and part, and an unknown property is refused. Cheaper substitute: drawing by hand.
- [ ] Draw every state from the theme data in `ui/controls/progress_ring.c`, with its cases in `reference/cases/progress_ring.json`. Done when: frames equal real WinUI at 100, 150, 200 and 300 percent in light, dark and contrast. Cheaper substitute: one theme.
- [ ] Draw an arc with round ends for each value in `ui/controls/progress_ring.c`. Done when: 25 percent spans 90 degrees at 16 to 128 units. Cheaper substitute: a polygon.
- [ ] Run the endless form by the pinned curve in `ui/controls/progress_ring.c`. Done when: frames at 20 instants match within the corner limit. Cheaper substitute: a plain turn.
- [ ] Become a still ring with reduced animation in `ui/controls/progress_ring.c`. Done when: the first frame is the last. Cheaper substitute: spinning.
- [ ] Ask for no frame while inactive in `ui/controls/progress_ring.c`. Done when: the host sees none. Cheaper substitute: always.
- [ ] Give the automation peer in `ui/controls/progress_ring.c`: ProgressBar with RangeValue, with name, state and inventory id. Done when: the dump equals real WinUI's. Cheaper substitute: a name.
- [ ] Mirror right to left, keep a 40 unit touch target and honour reduced animation in `ui/controls/progress_ring.c`. Done when: `tools/check_control.py progress_ring` passes every point of the contract. Cheaper substitute: left to right only.
- [ ] Add the page `samples/gallery/progress_ring.c` and its row in `tests/state_matrix.json`. Done when: the page shows each state and the row passes. Cheaper substitute: a screenshot.
- [ ] Answer each item of §10 of `docs/os-roadmap/08-graphics-ui-TODO-19-fluent-component-library.md` in `docs/os-roadmap-answers.md`. Done when: each has a test, a declared need or a reason. Cheaper substitute: a summary.
- [ ] Commit: `controls: progress ring`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

## 37. Password box

Text that is hidden and wiped.

**Phase:** 3
**Needs:** windows-host, display-session
**Surface:** yes
**Fidelity:** real WinUI at the commit in `tools/winui/pin.json`, drawn by `reference/`; the limits are in `tests/test_ui.py`.
**Job:** the user enters a secret.
**Treatment:** WinUI's own states, sizes, timings and focus visual; Selawik or Segoe text in the same rectangle.
**Chrome:** none of its own; the gallery window hosts it.

**Build order:**

1. Compile the template and lay it out in `ui/controls/password_box.c`. Done when: the rectangles equal real WinUI's dump.
2. Add states, behaviour and the peer in `ui/controls/password_box.c`. Done when: the recorded script and the automation dump are equal.
3. Show it in `samples/gallery/password_box.c`. Done when: the state matrix row passes.

- [ ] Compile into `ui/template_data.c` the template `PasswordBox` of `controls/dev/CommonStyles/PasswordBox_themeresources.xaml` (states Disabled, Normal, PointerOver, Focused, ButtonVisible, ButtonCollapsed). Done when: the listing names every state and part, and an unknown property is refused. Cheaper substitute: drawing by hand.
- [ ] Draw every state from the theme data in `ui/controls/password_box.c`, with its cases in `reference/cases/password_box.json`. Done when: frames equal real WinUI at 100, 150, 200 and 300 percent in light, dark and contrast. Cheaper substitute: one theme.
- [ ] Draw one dot per character and nothing else in `ui/controls/password_box.c`. Done when: no glyph of the text is drawn unless shown. Cheaper substitute: drawing both.
- [ ] Show while the button is held, by mode in `ui/controls/password_box.c`. Done when: scripts equal real WinUI. Cheaper substitute: a toggle.
- [ ] Refuse copy, cut and drag in `ui/controls/password_box.c`. Done when: the clipboard stays as it was, and a drop target receives no data object. Cheaper substitute: the clipboard only.
- [ ] Wipe the buffer on change, clear and close in `ui/controls/password_box.c`. Done when: the bytes are seen zero in the built program. Cheaper substitute: freeing.
- [ ] Turn off the input method and say that Caps Lock is on in `ui/controls/password_box.c`. Done when: both are seen. Cheaper substitute: neither.
- [ ] Handle the editing keys without copy and cut in `ui/controls/password_box.c`. Done when: the script `reference/scripts/password_box.json` gives the events and focus real WinUI gives. Cheaper substitute: pointer only.
- [ ] Give the automation peer in `ui/controls/password_box.c`: Edit with Value that is never readable, with name, state and inventory id. Done when: the dump equals real WinUI's. Cheaper substitute: a name.
- [ ] Mirror right to left, keep a 40 unit touch target and honour reduced animation in `ui/controls/password_box.c`. Done when: `tools/check_control.py password_box` passes every point of the contract. Cheaper substitute: left to right only.
- [ ] Add the page `samples/gallery/password_box.c` and its row in `tests/state_matrix.json`. Done when: the page shows each state and the row passes. Cheaper substitute: a screenshot.
- [ ] Answer each item of §4 of `docs/os-roadmap/08-graphics-ui-TODO-19-fluent-component-library.md` in `docs/os-roadmap-answers.md`. Done when: each has a test, a declared need or a reason. Cheaper substitute: a summary.
- [ ] Commit: `controls: password box`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

## 38. Rich edit box

Styled text that can be edited.

**Phase:** 3
**Needs:** windows-host, display-session
**Surface:** yes
**Fidelity:** real WinUI at the commit in `tools/winui/pin.json`, drawn by `reference/`; the limits are in `tests/test_ui.py`.
**Job:** the user writes styled text.
**Treatment:** WinUI's own states, sizes, timings and focus visual; Selawik or Segoe text in the same rectangle.
**Chrome:** none of its own; the gallery window hosts it.

**Build order:**

1. Compile the template and lay it out in `ui/controls/rich_edit.c`. Done when: the rectangles equal real WinUI's dump.
2. Add states, behaviour and the peer in `ui/controls/rich_edit.c`. Done when: the recorded script and the automation dump are equal.
3. Show it in `samples/gallery/rich_edit.c`. Done when: the state matrix row passes.

- [ ] Compile into `ui/template_data.c` the template `RichEditBox` of `controls/dev/CommonStyles/RichEditBox_themeresources.xaml` (states Disabled, Normal, PointerOver, Focused). Done when: the listing names every state and part, and an unknown property is refused. Cheaper substitute: drawing by hand.
- [ ] Draw every state from the theme data in `ui/controls/rich_edit.c`, with its cases in `reference/cases/rich_edit.json`. Done when: frames equal real WinUI at 100, 150, 200 and 300 percent in light, dark and contrast. Cheaper substitute: one theme.
- [ ] Hold runs and paragraphs with bold, italic, underline, font, size, colour, links, lists and alignment in `ui/rich_text.c`. Done when: random edits equal a plain model. Cheaper substitute: one style.
- [ ] Change style by key and command, for the selection and the next typing in `ui/controls/rich_edit.c`. Done when: scripts equal real WinUI. Cheaper substitute: selection only.
- [ ] Read and write RTF safely in `ui/rtf.c`. Done when: 200 files round trip with WordPad's meaning, and a 120 second native fuzz run finds nothing. Cheaper substitute: plain text.
- [ ] Copy and paste as RTF and text in `ui/controls/rich_edit.c`. Done when: another program keeps the styles. Cheaper substitute: text.
- [ ] Hold pictures in text in `ui/controls/rich_edit.c`. Done when: a picture moves with its line. Cheaper substitute: none.
- [ ] Undo styles and text as one history in `ui/controls/rich_edit.c`. Done when: 200 steps agree. Cheaper substitute: text only.
- [ ] Handle the editing key table with Ctrl-B, Ctrl-I and Ctrl-U in `ui/controls/rich_edit.c`. Done when: the script `reference/scripts/rich_edit.json` gives the events and focus real WinUI gives. Cheaper substitute: pointer only.
- [ ] Give the automation peer in `ui/controls/rich_edit.c`: Edit and Document with Text, with name, state and inventory id. Done when: the dump equals real WinUI's. Cheaper substitute: a name.
- [ ] Mirror right to left, keep a 40 unit touch target and honour reduced animation in `ui/controls/rich_edit.c`. Done when: `tools/check_control.py rich_edit` passes every point of the contract. Cheaper substitute: left to right only.
- [ ] Add the page `samples/gallery/rich_edit.c` and its row in `tests/state_matrix.json`. Done when: the page shows each state and the row passes. Cheaper substitute: a screenshot.
- [ ] Answer each item of §4 of `docs/os-roadmap/08-graphics-ui-TODO-19-fluent-component-library.md` in `docs/os-roadmap-answers.md`. Done when: each has a test, a declared need or a reason. Cheaper substitute: a summary.
- [ ] Commit: `controls: rich edit box`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

## 39. Spelling marks

Wrong words underlined, with suggestions, from a speller the host gives.

**Phase:** 3
**Needs:** windows-host, display-session
**Surface:** yes
**Fidelity:** real WinUI at the commit in `tools/winui/pin.json`, drawn by `reference/`; the limits are in `tests/test_ui.py`.
**Job:** the user sees and corrects wrong words.
**Treatment:** WinUI's own states, sizes, timings and focus visual; Selawik or Segoe text in the same rectangle.
**Chrome:** none of its own; the gallery window hosts it.

**Build order:**

1. Write `ui/spelling.c` with its first item. Done when: the first item below passes.
2. Cover it in `tests/test_ui.py`. Done when: the checks fail on a planted fault.

- [ ] Ask the host for wrong ranges off the window's work in `ui/spelling.c`. Done when: typing 10,000 words never waits. Cheaper substitute: at once.
- [ ] Draw the marks in `ui/spelling.c`. Done when: frames match real WinUI. Cheaper substitute: a line.
- [ ] Offer suggestions, ignore and add in the text menu in `ui/spelling.c`. Done when: each changes the text or the list. Cheaper substitute: replace.
- [ ] Add the COM functions Windows' speller needs to tier 2 in `abi/tiers.json`, with what the OS must give. Done when: the import check passes at tier 2 and refuses tier 1. Cheaper substitute: an unchecked call.
- [ ] Fill the speller callback from Windows in `src/spell.c`. Done when: marks equal a WinUI text box's for 500 sentences, and a correction, an ignored and an added word each work through the text menu. Cheaper substitute: none.
- [ ] Work without a speller in `ui/spelling.c`. Done when: nothing is marked and no menu entry shows. Cheaper substitute: a crash.
- [ ] Give marks to the screen reader in `ui/spelling.c`. Done when: the text annotations equal real WinUI's. Cheaper substitute: drawing.
- [ ] Commit: `controls: spelling marks`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

## 40. Auto-suggest and search box

A text box with suggestions and a search form.

**Phase:** 3
**Needs:** windows-host, display-session
**Surface:** yes
**Fidelity:** real WinUI at the commit in `tools/winui/pin.json`, drawn by `reference/`; the limits are in `tests/test_ui.py`.
**Job:** the user finds by typing.
**Treatment:** WinUI's own states, sizes, timings and focus visual; Selawik or Segoe text in the same rectangle.
**Chrome:** none of its own; the gallery window hosts it.

**Build order:**

1. Compile the template and lay it out in `ui/controls/auto_suggest.c`. Done when: the rectangles equal real WinUI's dump.
2. Add states, behaviour and the peer in `ui/controls/auto_suggest.c`. Done when: the recorded script and the automation dump are equal.
3. Show it in `samples/gallery/auto_suggest.c`. Done when: the state matrix row passes.

- [ ] Compile into `ui/template_data.c` the template `AutoSuggestBox` of `controls/dev/AutoSuggestBox/AutoSuggestBox_themeresources.xaml` (states Landscape, Portrait). Done when: the listing names every state and part, and an unknown property is refused. Cheaper substitute: drawing by hand.
- [ ] Draw every state from the theme data in `ui/controls/auto_suggest.c`, with its cases in `reference/cases/auto_suggest.json`. Done when: frames equal real WinUI at 100, 150, 200 and 300 percent in light, dark and contrast. Cheaper substitute: one theme.
- [ ] Open for typed text only, after the typing pause in `ui/controls/auto_suggest.c`. Done when: a programmed change opens nothing. Cheaper substitute: always.
- [ ] Fill the box while moving through suggestions and return the typed text in `ui/controls/auto_suggest.c`. Done when: scripts equal real WinUI. Cheaper substitute: keeping it.
- [ ] Raise suggestion chosen and query submitted once each, in order in `ui/controls/auto_suggest.c`. Done when: the log equals real WinUI's. Cheaper substitute: one event.
- [ ] Place the list above when there is no room below in `ui/controls/auto_suggest.c`. Done when: 100 positions match. Cheaper substitute: below.
- [ ] Show a late answer only for the text it was asked for in `ui/controls/auto_suggest.c`. Done when: random delays never show an old list. Cheaper substitute: the last answer.
- [ ] Handle Up, Down, Enter, Escape and Tab in `ui/controls/auto_suggest.c`. Done when: the script `reference/scripts/auto_suggest.json` gives the events and focus real WinUI gives. Cheaper substitute: pointer only.
- [ ] Give the automation peer in `ui/controls/auto_suggest.c`: Group with Invoke, Edit and List, with name, state and inventory id. Done when: the dump equals real WinUI's. Cheaper substitute: a name.
- [ ] Mirror right to left, keep a 40 unit touch target and honour reduced animation in `ui/controls/auto_suggest.c`. Done when: `tools/check_control.py auto_suggest` passes every point of the contract. Cheaper substitute: left to right only.
- [ ] Add the page `samples/gallery/auto_suggest.c` and its row in `tests/state_matrix.json`. Done when: the page shows each state and the row passes. Cheaper substitute: a screenshot.
- [ ] Answer each item of §6 of `docs/os-roadmap/08-graphics-ui-TODO-19-fluent-component-library.md` in `docs/os-roadmap-answers.md`. Done when: each has a test, a declared need or a reason. Cheaper substitute: a summary.
- [ ] Commit: `controls: auto-suggest and search box`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

## 41. Menu bar

The row of menus at the top.

**Phase:** 3
**Needs:** windows-host, display-session
**Surface:** yes
**Fidelity:** real WinUI at the commit in `tools/winui/pin.json`, drawn by `reference/`; the limits are in `tests/test_ui.py`.
**Job:** the user finds every action of a program.
**Treatment:** WinUI's own states, sizes, timings and focus visual; Selawik or Segoe text in the same rectangle.
**Chrome:** none of its own; the gallery window hosts it.

**Build order:**

1. Compile the template and lay it out in `ui/controls/menu_bar.c`. Done when: the rectangles equal real WinUI's dump.
2. Add states, behaviour and the peer in `ui/controls/menu_bar.c`. Done when: the recorded script and the automation dump are equal.
3. Show it in `samples/gallery/menu_bar.c`. Done when: the state matrix row passes.

- [ ] Compile into `ui/template_data.c` the templates `MenuBar` of `controls/dev/MenuBar/MenuBar.xaml` (no states of its own); `MenuBarItem` of `controls/dev/MenuBar/MenuBarItem.xaml` (states Normal, PointerOver, Pressed, Selected). Done when: the listing names every state and part, and an unknown property is refused. Cheaper substitute: drawing by hand.
- [ ] Draw every state from the theme data in `ui/controls/menu_bar.c`, with its cases in `reference/cases/menu_bar.json`. Done when: frames equal real WinUI at 100, 150, 200 and 300 percent in light, dark and contrast. Cheaper substitute: one theme.
- [ ] Open by click, then follow the pointer along the bar in `ui/controls/menu_bar.c`. Done when: scripts equal real WinUI. Cheaper substitute: a click each.
- [ ] Enter by Alt and F10, show access keys, and leave by Escape to where focus was in `ui/controls/menu_bar.c`. Done when: the focus log equals real WinUI's. Cheaper substitute: click.
- [ ] Run accelerators while closed in `ui/controls/menu_bar.c`. Done when: every command's key works. Cheaper substitute: open only.
- [ ] Fold into one button when narrow in `ui/controls/menu_bar.c`. Done when: no menu is lost. Cheaper substitute: cutting off.
- [ ] Handle Alt, F10, arrows, letters, Enter and Escape in `ui/controls/menu_bar.c`. Done when: the script `reference/scripts/menu_bar.json` gives the events and focus real WinUI gives. Cheaper substitute: pointer only.
- [ ] Give the automation peer in `ui/controls/menu_bar.c`: MenuBar, MenuItem with Invoke and ExpandCollapse, with name, state and inventory id. Done when: the dump equals real WinUI's. Cheaper substitute: a name.
- [ ] Mirror right to left, keep a 40 unit touch target and honour reduced animation in `ui/controls/menu_bar.c`. Done when: `tools/check_control.py menu_bar` passes every point of the contract. Cheaper substitute: left to right only.
- [ ] Add the page `samples/gallery/menu_bar.c` and its row in `tests/state_matrix.json`. Done when: the page shows each state and the row passes. Cheaper substitute: a screenshot.
- [ ] Answer each item of §4 of `docs/os-roadmap/08-graphics-ui-TODO-06-widget-dialogs.md` in `docs/os-roadmap-answers.md`. Done when: each has a test, a declared need or a reason. Cheaper substitute: a summary.
- [ ] Commit: `controls: menu bar`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

## 42. Command bar flyout

The floating bar on selected text or an item.

**Phase:** 3
**Needs:** windows-host, display-session
**Surface:** yes
**Fidelity:** real WinUI at the commit in `tools/winui/pin.json`, drawn by `reference/`; the limits are in `tests/test_ui.py`.
**Job:** the user acts on what is selected.
**Treatment:** WinUI's own states, sizes, timings and focus visual; Selawik or Segoe text in the same rectangle.
**Chrome:** none of its own; the gallery window hosts it.

**Build order:**

1. Compile the template and lay it out in `ui/controls/command_bar_flyout.c`. Done when: the rectangles equal real WinUI's dump.
2. Add states, behaviour and the peer in `ui/controls/command_bar_flyout.c`. Done when: the recorded script and the automation dump are equal.
3. Show it in `samples/gallery/command_bar_flyout.c`. Done when: the state matrix row passes.

- [ ] Compile into `ui/template_data.c` the template `CommandBarFlyoutCommandBar` of `controls/dev/CommandBarFlyout/CommandBarFlyout_themeresources.xaml` (20 states in the groups CommonStates 2, DisplayModeStates 3, ExpansionStates 3, AvailableCommandsStates 3, ? 5, ? 2, PrimaryLabelStates 2). Done when: the listing names every state and part, and an unknown property is refused. Cheaper substitute: drawing by hand.
- [ ] Draw every state from the theme data in `ui/controls/command_bar_flyout.c`, with its cases in `reference/cases/command_bar_flyout.json`. Done when: frames equal real WinUI at 100, 150, 200 and 300 percent in light, dark and contrast. Cheaper substitute: one theme.
- [ ] Show a primary row and a secondary list, opened or closed in `ui/controls/command_bar_flyout.c`. Done when: every state of the template matches. Cheaper substitute: a menu.
- [ ] Open expanded on right click and small on selection in `ui/controls/command_bar_flyout.c`. Done when: scripts equal real WinUI. Cheaper substitute: one way.
- [ ] Fit the row to the work area and move the rest in `ui/controls/command_bar_flyout.c`. Done when: none is lost. Cheaper substitute: cutting off.
- [ ] Use it in text boxes for cut, copy, paste and style in `ui/controls/command_bar_flyout.c`. Done when: each entry is enabled as in real WinUI. Cheaper substitute: a menu.
- [ ] Handle arrows, Tab, Enter and Escape in `ui/controls/command_bar_flyout.c`. Done when: the script `reference/scripts/command_bar_flyout.json` gives the events and focus real WinUI gives. Cheaper substitute: pointer only.
- [ ] Give the automation peer in `ui/controls/command_bar_flyout.c`: Menu or ToolBar with Invoke, with name, state and inventory id. Done when: the dump equals real WinUI's. Cheaper substitute: a name.
- [ ] Mirror right to left, keep a 40 unit touch target and honour reduced animation in `ui/controls/command_bar_flyout.c`. Done when: `tools/check_control.py command_bar_flyout` passes every point of the contract. Cheaper substitute: left to right only.
- [ ] Add the page `samples/gallery/command_bar_flyout.c` and its row in `tests/state_matrix.json`. Done when: the page shows each state and the row passes. Cheaper substitute: a screenshot.
- [ ] Answer each item of §13 of `docs/os-roadmap/08-graphics-ui-TODO-19-fluent-component-library.md` in `docs/os-roadmap-answers.md`. Done when: each has a test, a declared need or a reason. Cheaper substitute: a summary.
- [ ] Commit: `controls: command bar flyout`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

## 43. Teaching tip

A callout that points at something.

**Phase:** 3
**Needs:** windows-host, display-session
**Surface:** yes
**Fidelity:** real WinUI at the commit in `tools/winui/pin.json`, drawn by `reference/`; the limits are in `tests/test_ui.py`.
**Job:** the user is shown something new.
**Treatment:** WinUI's own states, sizes, timings and focus visual; Selawik or Segoe text in the same rectangle.
**Chrome:** none of its own; the gallery window hosts it.

**Build order:**

1. Compile the template and lay it out in `ui/controls/teaching_tip.c`. Done when: the rectangles equal real WinUI's dump.
2. Add states, behaviour and the peer in `ui/controls/teaching_tip.c`. Done when: the recorded script and the automation dump are equal.
3. Show it in `samples/gallery/teaching_tip.c`. Done when: the state matrix row passes.

- [ ] Compile into `ui/template_data.c` the template `TeachingTip` of `controls/dev/TeachingTip/TeachingTip.xaml` (32 states in the groups LightDismissStates 2, ButtonsStates 4, ContentStates 2, CloseButtonLocations 2, IconStates 2, HeroContentPlacementStates 2, PlacementStates 14, TitleBlockStates 2, SubtitleBlockStates 2). Done when: the listing names every state and part, and an unknown property is refused. Cheaper substitute: drawing by hand.
- [ ] Draw every state from the theme data in `ui/controls/teaching_tip.c`, with its cases in `reference/cases/teaching_tip.json`. Done when: frames equal real WinUI at 100, 150, 200 and 300 percent in light, dark and contrast. Cheaper substitute: one theme.
- [ ] Place it by 13 placements with its tail in `ui/controls/teaching_tip.c`. Done when: 300 targets give real WinUI's rectangle and tail. Cheaper substitute: below.
- [ ] Show title, subtitle, icon, picture, action and close in `ui/controls/teaching_tip.c`. Done when: every state of the template matches. Cheaper substitute: text.
- [ ] Follow a moving target and close when it leaves in `ui/controls/teaching_tip.c`. Done when: scripts equal real WinUI. Cheaper substitute: staying.
- [ ] Dismiss lightly or not in `ui/controls/teaching_tip.c`. Done when: both event logs match. Cheaper substitute: one.
- [ ] Run the opening and closing motion in `ui/controls/teaching_tip.c`. Done when: frames at 10 instants match. Cheaper substitute: at once.
- [ ] Handle F6, Tab, Enter and Escape in `ui/controls/teaching_tip.c`. Done when: the script `reference/scripts/teaching_tip.json` gives the events and focus real WinUI gives. Cheaper substitute: pointer only.
- [ ] Give the automation peer in `ui/controls/teaching_tip.c`: Window or Pane, with name, state and inventory id. Done when: the dump equals real WinUI's. Cheaper substitute: a name.
- [ ] Mirror right to left, keep a 40 unit touch target and honour reduced animation in `ui/controls/teaching_tip.c`. Done when: `tools/check_control.py teaching_tip` passes every point of the contract. Cheaper substitute: left to right only.
- [ ] Add the page `samples/gallery/teaching_tip.c` and its row in `tests/state_matrix.json`. Done when: the page shows each state and the row passes. Cheaper substitute: a screenshot.
- [ ] Answer each item of §14 of `docs/os-roadmap/08-graphics-ui-TODO-19-fluent-component-library.md` in `docs/os-roadmap-answers.md`. Done when: each has a test, a declared need or a reason. Cheaper substitute: a summary.
- [ ] Commit: `controls: teaching tip`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

## 44. Info badge

A dot, number or icon on another element.

**Phase:** 3
**Needs:** windows-host, display-session
**Surface:** yes
**Fidelity:** real WinUI at the commit in `tools/winui/pin.json`, drawn by `reference/`; the limits are in `tests/test_ui.py`.
**Job:** the user sees that something is new.
**Treatment:** WinUI's own states, sizes, timings and focus visual; Selawik or Segoe text in the same rectangle.
**Chrome:** none of its own; the gallery window hosts it.

**Build order:**

1. Compile the template and lay it out in `ui/controls/info_badge.c`. Done when: the rectangles equal real WinUI's dump.
2. Add states, behaviour and the peer in `ui/controls/info_badge.c`. Done when: the recorded script and the automation dump are equal.
3. Show it in `samples/gallery/info_badge.c`. Done when: the state matrix row passes.

- [ ] Compile into `ui/template_data.c` the template `InfoBadge` of `controls/dev/InfoBadge/InfoBadge_themeresources.xaml` (states Dot, Icon, FontIcon, Value). Done when: the listing names every state and part, and an unknown property is refused. Cheaper substitute: drawing by hand.
- [ ] Draw every state from the theme data in `ui/controls/info_badge.c`, with its cases in `reference/cases/info_badge.json`. Done when: frames equal real WinUI at 100, 150, 200 and 300 percent in light, dark and contrast. Cheaper substitute: one theme.
- [ ] Draw dot, number and icon in the five colours in `ui/controls/info_badge.c`. Done when: every state matches in each colour. Cheaper substitute: dot.
- [ ] Grow with the number and shorten large ones in `ui/controls/info_badge.c`. Done when: widths equal real WinUI's for 0 to 99,999. Cheaper substitute: clipping.
- [ ] Attach to a corner of any element in `ui/controls/info_badge.c`. Done when: rectangles match in both directions. Cheaper substitute: a fixed place.
- [ ] Add its value to the owner's name in `ui/controls/info_badge.c`. Done when: the dump equals real WinUI's. Cheaper substitute: silence.
- [ ] Give the automation peer in `ui/controls/info_badge.c`: Text within its owner, with name, state and inventory id. Done when: the dump equals real WinUI's. Cheaper substitute: a name.
- [ ] Mirror right to left, keep a 40 unit touch target and honour reduced animation in `ui/controls/info_badge.c`. Done when: `tools/check_control.py info_badge` passes every point of the contract. Cheaper substitute: left to right only.
- [ ] Add the page `samples/gallery/info_badge.c` and its row in `tests/state_matrix.json`. Done when: the page shows each state and the row passes. Cheaper substitute: a screenshot.
- [ ] Answer each item of §11 of `docs/os-roadmap/08-graphics-ui-TODO-19-fluent-component-library.md` in `docs/os-roadmap-answers.md`. Done when: each has a test, a declared need or a reason. Cheaper substitute: a summary.
- [ ] Commit: `controls: info badge`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

## 45. Person picture

A round picture, initials or a figure.

**Phase:** 3
**Needs:** windows-host, display-session
**Surface:** yes
**Fidelity:** real WinUI at the commit in `tools/winui/pin.json`, drawn by `reference/`; the limits are in `tests/test_ui.py`.
**Job:** the user recognises a person.
**Treatment:** WinUI's own states, sizes, timings and focus visual; Selawik or Segoe text in the same rectangle.
**Chrome:** none of its own; the gallery window hosts it.

**Build order:**

1. Compile the template and lay it out in `ui/controls/person_picture.c`. Done when: the rectangles equal real WinUI's dump.
2. Add states, behaviour and the peer in `ui/controls/person_picture.c`. Done when: the recorded script and the automation dump are equal.
3. Show it in `samples/gallery/person_picture.c`. Done when: the state matrix row passes.

- [ ] Compile into `ui/template_data.c` the template `PersonPicture` of `controls/dev/PersonPicture/PersonPicture.xaml` (states Photo, Initials, NoPhotoOrInitials, Group, NoBadge, BadgeWithoutImageSource, BadgeWithImageSource). Done when: the listing names every state and part, and an unknown property is refused. Cheaper substitute: drawing by hand.
- [ ] Draw every state from the theme data in `ui/controls/person_picture.c`, with its cases in `reference/cases/person_picture.json`. Done when: frames equal real WinUI at 100, 150, 200 and 300 percent in light, dark and contrast. Cheaper substitute: one theme.
- [ ] Draw a picture, or initials, or the group and person figures in `ui/controls/person_picture.c`. Done when: every state of the template matches. Cheaper substitute: a picture.
- [ ] Make initials from names of every script in `ui/controls/person_picture.c`. Done when: a table of 100 names equals real WinUI. Cheaper substitute: first letters.
- [ ] Show a badge with number, glyph or picture in `ui/controls/person_picture.c`. Done when: frames match. Cheaper substitute: none.
- [ ] Give the automation peer in `ui/controls/person_picture.c`: Text with the name and badge, with name, state and inventory id. Done when: the dump equals real WinUI's. Cheaper substitute: a name.
- [ ] Mirror right to left, keep a 40 unit touch target and honour reduced animation in `ui/controls/person_picture.c`. Done when: `tools/check_control.py person_picture` passes every point of the contract. Cheaper substitute: left to right only.
- [ ] Add the page `samples/gallery/person_picture.c` and its row in `tests/state_matrix.json`. Done when: the page shows each state and the row passes. Cheaper substitute: a screenshot.
- [ ] Answer each item of §11 of `docs/os-roadmap/08-graphics-ui-TODO-19-fluent-component-library.md` in `docs/os-roadmap-answers.md`. Done when: each has a test, a declared need or a reason. Cheaper substitute: a summary.
- [ ] Commit: `controls: person picture`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

## 46. Selector bar and segmented control

Switching between a few views.

**Phase:** 3
**Needs:** windows-host, display-session
**Surface:** yes
**Fidelity:** real WinUI at the commit in `tools/winui/pin.json`, drawn by `reference/`; the limits are in `tests/test_ui.py`.
**Job:** the user switches view.
**Treatment:** WinUI's own states, sizes, timings and focus visual; Selawik or Segoe text in the same rectangle.
**Chrome:** none of its own; the gallery window hosts it.

**Build order:**

1. Compile the template and lay it out in `ui/controls/selector_bar.c`. Done when: the rectangles equal real WinUI's dump.
2. Add states, behaviour and the peer in `ui/controls/selector_bar.c`. Done when: the recorded script and the automation dump are equal.
3. Show it in `samples/gallery/selector_bar.c`. Done when: the state matrix row passes.

- [ ] Compile into `ui/template_data.c` the templates `SelectorBar` of `controls/dev/SelectorBar/SelectorBar.xaml` (no states of its own); `SelectorBarItem` of `controls/dev/SelectorBar/SelectorBar.xaml` (states UnselectedNormal, UnselectedPointerOver, UnselectedPressed, SelectedNormal, SelectedPointerOver, SelectedPressed, Enabled, Disabled). Done when: the listing names every state and part, and an unknown property is refused. Cheaper substitute: drawing by hand.
- [ ] Draw every state from the theme data in `ui/controls/selector_bar.c`, with its cases in `reference/cases/selector_bar.json`. Done when: frames equal real WinUI at 100, 150, 200 and 300 percent in light, dark and contrast. Cheaper substitute: one theme.
- [ ] Slide the selection line between items in `ui/controls/selector_bar.c`. Done when: frames at 10 instants match. Cheaper substitute: jumping.
- [ ] Join segments with their corners, one or several chosen in `ui/controls/selector_bar.c`. Done when: frames equal the OS design page. Cheaper substitute: buttons.
- [ ] Be one tab stop in `ui/controls/selector_bar.c`. Done when: scripts equal real WinUI. Cheaper substitute: each a stop.
- [ ] Hold icons, text and both in `ui/controls/selector_bar.c`. Done when: frames match. Cheaper substitute: text.
- [ ] Handle arrows, Home, End and Space in `ui/controls/selector_bar.c`. Done when: the script `reference/scripts/selector_bar.json` gives the events and focus real WinUI gives. Cheaper substitute: pointer only.
- [ ] Give the automation peer in `ui/controls/selector_bar.c`: Tab or RadioButton with SelectionItem, with name, state and inventory id. Done when: the dump equals real WinUI's. Cheaper substitute: a name.
- [ ] Mirror right to left, keep a 40 unit touch target and honour reduced animation in `ui/controls/selector_bar.c`. Done when: `tools/check_control.py selector_bar` passes every point of the contract. Cheaper substitute: left to right only.
- [ ] Add the page `samples/gallery/selector_bar.c` and its row in `tests/state_matrix.json`. Done when: the page shows each state and the row passes. Cheaper substitute: a screenshot.
- [ ] Answer each item of §21 of `docs/os-roadmap/08-graphics-ui-TODO-19-fluent-component-library.md` in `docs/os-roadmap-answers.md`. Done when: each has a test, a declared need or a reason. Cheaper substitute: a summary.
- [ ] Commit: `controls: selector bar and segmented control`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

## 47. Breadcrumb bar

The path to here.

**Phase:** 3
**Needs:** windows-host, display-session
**Surface:** yes
**Fidelity:** real WinUI at the commit in `tools/winui/pin.json`, drawn by `reference/`; the limits are in `tests/test_ui.py`.
**Job:** the user goes back up a path.
**Treatment:** WinUI's own states, sizes, timings and focus visual; Selawik or Segoe text in the same rectangle.
**Chrome:** none of its own; the gallery window hosts it.

**Build order:**

1. Compile the template and lay it out in `ui/controls/breadcrumb.c`. Done when: the rectangles equal real WinUI's dump.
2. Add states, behaviour and the peer in `ui/controls/breadcrumb.c`. Done when: the recorded script and the automation dump are equal.
3. Show it in `samples/gallery/breadcrumb.c`. Done when: the state matrix row passes.

- [ ] Compile into `ui/template_data.c` the templates `BreadcrumbBar` of `controls/dev/Breadcrumb/BreadcrumbBar.xaml` (no states of its own); `BreadcrumbBarItem` of `controls/dev/Breadcrumb/BreadcrumbBar.xaml` (states Inline, EllipsisDropDown, Normal, PointerOver, Pressed, Disabled, Default, DefaultRTL, LastItem, Ellipsis, EllipsisRTL). Done when: the listing names every state and part, and an unknown property is refused. Cheaper substitute: drawing by hand.
- [ ] Draw every state from the theme data in `ui/controls/breadcrumb.c`, with its cases in `reference/cases/breadcrumb.json`. Done when: frames equal real WinUI at 100, 150, 200 and 300 percent in light, dark and contrast. Cheaper substitute: one theme.
- [ ] Fold the first items into a menu when narrow in `ui/controls/breadcrumb.c`. Done when: six in a width for three show the ellipsis and the last three. Cheaper substitute: cutting off.
- [ ] Raise the pressed item with its index in `ui/controls/breadcrumb.c`. Done when: events equal real WinUI. Cheaper substitute: the text.
- [ ] Open a menu of siblings at a chevron when the program gives them in `ui/controls/breadcrumb.c`. Done when: choosing one raises it once. Cheaper substitute: none.
- [ ] Turn to an editable path on a press in the empty space when asked in `ui/controls/breadcrumb.c`. Done when: Enter keeps it and Escape returns. Cheaper substitute: no editing.
- [ ] Handle Left, Right, Home, End, Enter and Alt-Down in `ui/controls/breadcrumb.c`. Done when: the script `reference/scripts/breadcrumb.json` gives the events and focus real WinUI gives. Cheaper substitute: pointer only.
- [ ] Give the automation peer in `ui/controls/breadcrumb.c`: Button with Invoke, in a list, with name, state and inventory id. Done when: the dump equals real WinUI's. Cheaper substitute: a name.
- [ ] Mirror right to left, keep a 40 unit touch target and honour reduced animation in `ui/controls/breadcrumb.c`. Done when: `tools/check_control.py breadcrumb` passes every point of the contract. Cheaper substitute: left to right only.
- [ ] Add the page `samples/gallery/breadcrumb.c` and its row in `tests/state_matrix.json`. Done when: the page shows each state and the row passes. Cheaper substitute: a screenshot.
- [ ] Answer each item of §16 of `docs/os-roadmap/08-graphics-ui-TODO-19-fluent-component-library.md` in `docs/os-roadmap-answers.md`. Done when: each has a test, a declared need or a reason. Cheaper substitute: a summary.
- [ ] Commit: `controls: breadcrumb bar`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

## 48. Settings card and settings expander

The row every settings page is made of. WinUI has none; the Windows Community Toolkit and the OS design page give the look.

**Phase:** 3
**Needs:** windows-host, display-session
**Surface:** yes
**Fidelity:** the Settings records and metrics of the pinned inventory.
**Job:** the user changes one setting.
**Treatment:** WinUI's own states, sizes, timings and focus visual; Selawik or Segoe text in the same rectangle.
**Chrome:** none of its own; the gallery window hosts it.

**Build order:**

1. Write `ui/controls/settings_card.c` with its first item. Done when: the first item below passes.
2. Cover it in `tests/state_matrix.json`. Done when: the checks fail on a planted fault.

- [ ] Lay out icon, title, description and a control in `ui/controls/settings_card.c`. Done when: sizes equal the pinned inventory's metrics. Cheaper substitute: a panel.
- [ ] Make the whole card press when it navigates in `ui/controls/settings_card.c`. Done when: Enter, Space and press raise it once. Cheaper substitute: the chevron.
- [ ] Wrap the control below when narrow in `ui/controls/settings_card.c`. Done when: the change comes at the recorded width. Cheaper substitute: squeezing.
- [ ] Nest cards in an expander in `ui/controls/settings_expander.c`. Done when: hidden cards leave the tab order. Cheaper substitute: a list.
- [ ] Join cards in a group with first, middle and last corners in `ui/controls/settings_card.c`. Done when: frames match the inventory. Cheaper substitute: gaps.
- [ ] Take the card's title as the control's name in `ui/controls/settings_card.c`. Done when: a toggle in it reads as its title. Cheaper substitute: on.
- [ ] Add pages in `samples/gallery/settings_card.c` and rows in `tests/state_matrix.json`. Done when: every state passes. Cheaper substitute: light.
- [ ] Answer each item of §18 of `docs/os-roadmap/08-graphics-ui-TODO-19-fluent-component-library.md` in `docs/os-roadmap-answers.md`. Done when: each has a test, a declared need or a reason. Cheaper substitute: a summary.
- [ ] Commit: `controls: settings card and expander`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

## 49. Grid view

Tiles that wrap.

**Phase:** 3
**Needs:** windows-host, display-session
**Surface:** yes
**Fidelity:** real WinUI at the commit in `tools/winui/pin.json`, drawn by `reference/`; the limits are in `tests/test_ui.py`.
**Job:** the user looks through tiles.
**Treatment:** WinUI's own states, sizes, timings and focus visual; Selawik or Segoe text in the same rectangle.
**Chrome:** none of its own; the gallery window hosts it.

**Build order:**

1. Compile the template and lay it out in `ui/controls/grid_view.c`. Done when: the rectangles equal real WinUI's dump.
2. Add states, behaviour and the peer in `ui/controls/grid_view.c`. Done when: the recorded script and the automation dump are equal.
3. Show it in `samples/gallery/grid_view.c`. Done when: the state matrix row passes.

- [ ] Compile into `ui/template_data.c` the templates `GridView` of `dxaml/xcp/dxaml/themes/generic.xaml` (no states of its own); `GridViewItem` of `controls/dev/CommonStyles/GridViewItem_themeresources.xaml` (no states of its own); `GridViewHeaderItem` of `dxaml/xcp/dxaml/themes/generic.xaml` (no states of its own). Done when: the listing names every state and part, and an unknown property is refused. Cheaper substitute: drawing by hand.
- [ ] Draw every state from the theme data in `ui/controls/grid_view.c`, with its cases in `reference/cases/grid_view.json`. Done when: frames equal real WinUI at 100, 150, 200 and 300 percent in light, dark and contrast. Cheaper substitute: one theme.
- [ ] Wrap tiles by rows or columns with equal or own sizes in `ui/controls/grid_view.c`. Done when: rectangles equal real WinUI's. Cheaper substitute: equal.
- [ ] Keep group headers in view while scrolling in `ui/controls/grid_view.c`. Done when: positions match. Cheaper substitute: scrolling away.
- [ ] Select with boxes on hover and touch, by rectangle drag too in `ui/controls/grid_view.c`. Done when: 100 scripts give equal selections. Cheaper substitute: click.
- [ ] Reorder by drag and carry several out in `ui/controls/grid_view.c`. Done when: the order and data match. Cheaper substitute: one.
- [ ] Load more near the end in `ui/controls/grid_view.c`. Done when: 50,000 tiles keep under 200 live. Cheaper substitute: all.
- [ ] Handle arrows, Page keys, Home, End, Ctrl-A, Space and Enter in `ui/controls/grid_view.c`. Done when: the script `reference/scripts/grid_view.json` gives the events and focus real WinUI gives. Cheaper substitute: pointer only.
- [ ] Give the automation peer in `ui/controls/grid_view.c`: List with Selection and Scroll, ListItem, with name, state and inventory id. Done when: the dump equals real WinUI's. Cheaper substitute: a name.
- [ ] Mirror right to left, keep a 40 unit touch target and honour reduced animation in `ui/controls/grid_view.c`. Done when: `tools/check_control.py grid_view` passes every point of the contract. Cheaper substitute: left to right only.
- [ ] Add the page `samples/gallery/grid_view.c` and its row in `tests/state_matrix.json`. Done when: the page shows each state and the row passes. Cheaper substitute: a screenshot.
- [ ] Answer each item of §19 of `docs/os-roadmap/08-graphics-ui-TODO-19-fluent-component-library.md` in `docs/os-roadmap-answers.md`. Done when: each has a test, a declared need or a reason. Cheaper substitute: a summary.
- [ ] Commit: `controls: grid view`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

## 50. List view groups, reorder and columns

The list view of the first controls, completed, with the details form of older programs.

**Phase:** 3
**Needs:** windows-host, display-session
**Surface:** yes
**Fidelity:** real WinUI at the commit in `tools/winui/pin.json`, drawn by `reference/`; the limits are in `tests/test_ui.py`.
**Job:** the user works with rows.
**Treatment:** WinUI's own states, sizes, timings and focus visual; Selawik or Segoe text in the same rectangle.
**Chrome:** none of its own; the gallery window hosts it.

**Build order:**

1. Compile the template and lay it out in `ui/controls/list_view_more.c`. Done when: the rectangles equal real WinUI's dump.
2. Add states, behaviour and the peer in `ui/controls/list_view_more.c`. Done when: the recorded script and the automation dump are equal.
3. Show it in `samples/gallery/list_view_more.c`. Done when: the state matrix row passes.

- [ ] Compile into `ui/template_data.c` the templates `ListViewItem` of `controls/dev/CommonStyles/ListViewItem_themeresources.xaml` (28 states in the groups CommonStates 6, DisabledStates 2, MultiSelectStates 2, DataVirtualizationStates 2, ReorderHintStates 5, DragStates 11); `ListViewHeaderItem` of `dxaml/xcp/dxaml/themes/generic.xaml` (no states of its own); `ListView` of `dxaml/xcp/dxaml/themes/generic.xaml` (no states of its own). Done when: the listing names every state and part, and an unknown property is refused. Cheaper substitute: drawing by hand.
- [ ] Draw every state from the theme data in `ui/controls/list_view_more.c`, with its cases in `reference/cases/list_view_more.json`. Done when: frames equal real WinUI at 100, 150, 200 and 300 percent in light, dark and contrast. Cheaper substitute: one theme.
- [ ] Group rows with headers that stay in `ui/controls/list_view_more.c`. Done when: positions equal real WinUI. Cheaper substitute: scrolling away.
- [ ] Reorder by drag and carry rows out in `ui/controls/list_view_more.c`. Done when: random drags keep every row once. Cheaper substitute: one.
- [ ] Swap rows in with the swipe form of D05 T02 §5 in `ui/controls/list_view_more.c`. Done when: a script reveals and runs a command. Cheaper substitute: none.
- [ ] Show columns with sort, size, order and choice in `ui/controls/list_view_more.c`. Done when: recorded scripts equal the classic details view. Cheaper substitute: fixed.
- [ ] Edit a cell or name in place in `ui/controls/list_view_more.c`. Done when: Enter keeps and Escape returns. Cheaper substitute: a dialog.
- [ ] Switch details, list, tiles and icons in `ui/controls/list_view_more.c`. Done when: selection stays. Cheaper substitute: a new list.
- [ ] Handle arrows, Ctrl and Shift with them, F2, letters, Enter and Delete in `ui/controls/list_view_more.c`. Done when: the script `reference/scripts/list_view_more.json` gives the events and focus real WinUI gives. Cheaper substitute: pointer only.
- [ ] Give the automation peer in `ui/controls/list_view_more.c`: List or DataGrid with Selection, Grid and Table, with name, state and inventory id. Done when: the dump equals real WinUI's. Cheaper substitute: a name.
- [ ] Mirror right to left, keep a 40 unit touch target and honour reduced animation in `ui/controls/list_view_more.c`. Done when: `tools/check_control.py list_view_more` passes every point of the contract. Cheaper substitute: left to right only.
- [ ] Add the page `samples/gallery/list_view_more.c` and its row in `tests/state_matrix.json`. Done when: the page shows each state and the row passes. Cheaper substitute: a screenshot.
- [ ] Answer each item of §1 of `docs/os-roadmap/08-graphics-ui-TODO-06-widget-dialogs.md` in `docs/os-roadmap-answers.md`. Done when: each has a test, a declared need or a reason. Cheaper substitute: a summary.
- [ ] Commit: `controls: list view groups, reorder and columns`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

## 51. Semantic zoom

From all items to their groups and back.

**Phase:** 3
**Needs:** windows-host, display-session
**Surface:** yes
**Fidelity:** real WinUI at the commit in `tools/winui/pin.json`, drawn by `reference/`; the limits are in `tests/test_ui.py`.
**Job:** the user jumps to a group.
**Treatment:** WinUI's own states, sizes, timings and focus visual; Selawik or Segoe text in the same rectangle.
**Chrome:** none of its own; the gallery window hosts it.

**Build order:**

1. Compile the template and lay it out in `ui/controls/semantic_zoom.c`. Done when: the rectangles equal real WinUI's dump.
2. Add states, behaviour and the peer in `ui/controls/semantic_zoom.c`. Done when: the recorded script and the automation dump are equal.
3. Show it in `samples/gallery/semantic_zoom.c`. Done when: the state matrix row passes.

- [ ] Compile into `ui/template_data.c` the template `SemanticZoom` of `dxaml/xcp/dxaml/themes/generic.xaml` (states ZoomInView, ZoomOutView, ZoomOutButtonVisible, ZoomOutButtonHidden). Done when: the listing names every state and part, and an unknown property is refused. Cheaper substitute: drawing by hand.
- [ ] Draw every state from the theme data in `ui/controls/semantic_zoom.c`, with its cases in `reference/cases/semantic_zoom.json`. Done when: frames equal real WinUI at 100, 150, 200 and 300 percent in light, dark and contrast. Cheaper substitute: one theme.
- [ ] Change by pinch, Ctrl and wheel, key and button in `ui/controls/semantic_zoom.c`. Done when: scripts equal real WinUI. Cheaper substitute: a button.
- [ ] Land on the chosen group in `ui/controls/semantic_zoom.c`. Done when: the group's first item stands at the start. Cheaper substitute: the top.
- [ ] Run both motions in `ui/controls/semantic_zoom.c`. Done when: frames at 10 instants match. Cheaper substitute: at once.
- [ ] Handle Ctrl-plus, Ctrl-minus and Escape in `ui/controls/semantic_zoom.c`. Done when: the script `reference/scripts/semantic_zoom.json` gives the events and focus real WinUI gives. Cheaper substitute: pointer only.
- [ ] Give the automation peer in `ui/controls/semantic_zoom.c`: SemanticZoom with Toggle, with name, state and inventory id. Done when: the dump equals real WinUI's. Cheaper substitute: a name.
- [ ] Mirror right to left, keep a 40 unit touch target and honour reduced animation in `ui/controls/semantic_zoom.c`. Done when: `tools/check_control.py semantic_zoom` passes every point of the contract. Cheaper substitute: left to right only.
- [ ] Add the page `samples/gallery/semantic_zoom.c` and its row in `tests/state_matrix.json`. Done when: the page shows each state and the row passes. Cheaper substitute: a screenshot.
- [ ] Answer each item of §19 of `docs/os-roadmap/08-graphics-ui-TODO-19-fluent-component-library.md` in `docs/os-roadmap-answers.md`. Done when: each has a test, a declared need or a reason. Cheaper substitute: a summary.
- [ ] Commit: `controls: semantic zoom`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

## 52. Two-pane view and splitter

Two panes that stand beside, above or alone, and a line to size them.

**Phase:** 3
**Needs:** windows-host, display-session
**Surface:** yes
**Fidelity:** real WinUI at the commit in `tools/winui/pin.json`, drawn by `reference/`; the limits are in `tests/test_ui.py`.
**Job:** the user works in two places at once.
**Treatment:** WinUI's own states, sizes, timings and focus visual; Selawik or Segoe text in the same rectangle.
**Chrome:** none of its own; the gallery window hosts it.

**Build order:**

1. Compile the template and lay it out in `ui/controls/two_pane_view.c`. Done when: the rectangles equal real WinUI's dump.
2. Add states, behaviour and the peer in `ui/controls/two_pane_view.c`. Done when: the recorded script and the automation dump are equal.
3. Show it in `samples/gallery/two_pane_view.c`. Done when: the state matrix row passes.

- [ ] Compile into `ui/template_data.c` the template `TwoPaneView` of `controls/dev/TwoPaneView/TwoPaneView.xaml` (states ViewMode_LeftRight, ViewMode_RightLeft, ViewMode_TopBottom, ViewMode_BottomTop, ViewMode_OneOnly, ViewMode_TwoOnly). Done when: the listing names every state and part, and an unknown property is refused. Cheaper substitute: drawing by hand.
- [ ] Draw every state from the theme data in `ui/controls/two_pane_view.c`, with its cases in `reference/cases/two_pane_view.json`. Done when: frames equal real WinUI at 100, 150, 200 and 300 percent in light, dark and contrast. Cheaper substitute: one theme.
- [ ] Choose wide, tall or single by size, with a first pane in `ui/controls/two_pane_view.c`. Done when: every state of the template matches. Cheaper substitute: wide.
- [ ] Drag the splitter within limits, by key too, and double click to reset in `ui/controls/two_pane_view.c`. Done when: positions follow a recorded script. Cheaper substitute: drag.
- [ ] Remember nothing by itself, but tell each change in `ui/controls/two_pane_view.c`. Done when: the program reads the size back. Cheaper substitute: a file.
- [ ] Keep focus when a pane goes away in `ui/controls/two_pane_view.c`. Done when: it moves to the pane that stays. Cheaper substitute: lost.
- [ ] Handle arrows on the splitter and F6 in `ui/controls/two_pane_view.c`. Done when: the script `reference/scripts/two_pane_view.json` gives the events and focus real WinUI gives. Cheaper substitute: pointer only.
- [ ] Give the automation peer in `ui/controls/two_pane_view.c`: Thumb with Transform, Group for each pane, with name, state and inventory id. Done when: the dump equals real WinUI's. Cheaper substitute: a name.
- [ ] Mirror right to left, keep a 40 unit touch target and honour reduced animation in `ui/controls/two_pane_view.c`. Done when: `tools/check_control.py two_pane_view` passes every point of the contract. Cheaper substitute: left to right only.
- [ ] Add the page `samples/gallery/two_pane_view.c` and its row in `tests/state_matrix.json`. Done when: the page shows each state and the row passes. Cheaper substitute: a screenshot.
- [ ] Answer each item of §20 of `docs/os-roadmap/08-graphics-ui-TODO-19-fluent-component-library.md` in `docs/os-roadmap-answers.md`. Done when: each has a test, a declared need or a reason. Cheaper substitute: a summary.
- [ ] Commit: `controls: two-pane view and splitter`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

## 53. Date and time pickers

The fields that open a calendar or rolling columns.

**Phase:** 3
**Needs:** windows-host, display-session
**Surface:** yes
**Requested-by:** `impossible/watcher` `1797724608047555-3a1203` (1 open section in Calculator)
**Fidelity:** real WinUI at the commit in `tools/winui/pin.json`, drawn by `reference/`; the limits are in `tests/test_ui.py`.
**Job:** the user enters a date or time.
**Treatment:** WinUI's own states, sizes, timings and focus visual; Selawik or Segoe text in the same rectangle.
**Chrome:** none of its own; the gallery window hosts it.

**Build order:**

1. Compile the template and lay it out in `ui/controls/date_time_pickers.c`. Done when: the rectangles equal real WinUI's dump.
2. Add states, behaviour and the peer in `ui/controls/date_time_pickers.c`. Done when: the recorded script and the automation dump are equal.
3. Show it in `samples/gallery/date_time_pickers.c`. Done when: the state matrix row passes.

- [ ] Compile into `ui/template_data.c` the templates `CalendarDatePicker` of `controls/dev/CommonStyles/CalendarDatePicker_themeresources.xaml` (states Normal, PointerOver, Pressed, Disabled, Unfocused, PointerFocused, Focused, Unselected, Selected, TopHeader, LeftHeader); `DatePicker` of `controls/dev/CommonStyles/DatePicker_themeresources.xaml` (states Normal, Disabled, HasDate, HasNoDate); `TimePicker` of `controls/dev/CommonStyles/TimePicker_themeresources.xaml` (states Normal, Disabled, HasTime, HasNoTime); `LoopingSelectorItem` of `controls/dev/CommonStyles/DateTimePickerFlyout_themeresources.xaml` (states Normal, Expanded, Selected, PointerOver, Pressed). Done when: the listing names every state and part, and an unknown property is refused. Cheaper substitute: drawing by hand.
- [ ] Draw every state from the theme data in `ui/controls/date_time_pickers.c`, with its cases in `reference/cases/date_time_pickers.json`. Done when: frames equal real WinUI at 100, 150, 200 and 300 percent in light, dark and contrast. Cheaper substitute: one theme.
- [ ] Build the endless column with wheel, drag, snap and typing in `ui/controls/looping_selector.c`. Done when: positions equal real WinUI. Cheaper substitute: a list.
- [ ] Order day, month, year, hour, minute and half by locale in `ui/controls/date_time_pickers.c`. Done when: 50 locales equal Windows. Cheaper substitute: one.
- [ ] Accept, cancel and clear in `ui/controls/date_time_pickers.c`. Done when: the event log equals real WinUI's. Cheaper substitute: accept.
- [ ] Keep limits, steps and no value in `ui/controls/date_time_pickers.c`. Done when: a table of 40 cases passes. Cheaper substitute: no limits.
- [ ] Open the calendar flyout on the chosen date and close on choice in `ui/controls/date_time_pickers.c`. Done when: scripts equal real WinUI. Cheaper substitute: staying open.
- [ ] Handle arrows, Page keys, Home, End, Enter, Escape and digits in `ui/controls/date_time_pickers.c`. Done when: the script `reference/scripts/date_time_pickers.json` gives the events and focus real WinUI gives. Cheaper substitute: pointer only.
- [ ] Give the automation peer in `ui/controls/date_time_pickers.c`: Group and Button with Invoke and Value, with name, state and inventory id. Done when: the dump equals real WinUI's. Cheaper substitute: a name.
- [ ] Mirror right to left, keep a 40 unit touch target and honour reduced animation in `ui/controls/date_time_pickers.c`. Done when: `tools/check_control.py date_time_pickers` passes every point of the contract. Cheaper substitute: left to right only.
- [ ] Add the page `samples/gallery/date_time_pickers.c` and its row in `tests/state_matrix.json`. Done when: the page shows each state and the row passes. Cheaper substitute: a screenshot.
- [ ] Answer each item of §8 of `docs/os-roadmap/08-graphics-ui-TODO-19-fluent-component-library.md` in `docs/os-roadmap-answers.md`. Done when: each has a test, a declared need or a reason. Cheaper substitute: a summary.
- [ ] Commit: `controls: date and time pickers`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

## 54. Status bar

Panes along the bottom. WinUI has none; the OS design page gives the look.

**Phase:** 3
**Needs:** windows-host, display-session
**Surface:** yes
**Fidelity:** the design page and tokens of the pinned inventory.
**Job:** the user sees the state of the document.
**Treatment:** WinUI's own states, sizes, timings and focus visual; Selawik or Segoe text in the same rectangle.
**Chrome:** none of its own; the gallery window hosts it.

**Build order:**

1. Write `ui/controls/status_bar.c` with its first item. Done when: the first item below passes.
2. Cover it in `tests/state_matrix.json`. Done when: the checks fail on a planted fault.

- [ ] Lay out panes with fixed, content and filling widths in `ui/controls/status_bar.c`. Done when: widths equal a table of 40 cases. Cheaper substitute: one text.
- [ ] Hold text, icon, progress and a button in `ui/controls/status_bar.c`. Done when: each works by key and pointer. Cheaper substitute: text.
- [ ] Trim and show the whole in a tooltip in `ui/controls/status_bar.c`. Done when: a trimmed pane has one. Cheaper substitute: cutting.
- [ ] Tell changed text politely in `ui/controls/status_bar.c`. Done when: the peer raises one event per change. Cheaper substitute: silence.
- [ ] Show the size grip when the window can be sized, in `ui/controls/status_bar.c`. Done when: dragging it sizes the window. Cheaper substitute: none.
- [ ] Add pages in `samples/gallery/status_bar.c` and rows in `tests/state_matrix.json`. Done when: every state passes. Cheaper substitute: light.
- [ ] Answer each item of §5 of `docs/os-roadmap/08-graphics-ui-TODO-06-widget-dialogs.md` in `docs/os-roadmap-answers.md`. Done when: each has a test, a declared need or a reason. Cheaper substitute: a summary.
- [ ] Commit: `controls: status bar`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

## 55. State matrix

Every control, state, theme and scale compared as rows of one table; each control adds its own row.

**Phase:** 3
**Needs:** windows-host, display-session
**Surface:** no

**Build order:**

1. Write `build/state-matrix/` with its first item. Done when: the first item below passes.
2. Cover it in `tests/test_state_matrix.py`. Done when: the checks fail on a planted fault.

- [ ] Read rows of control, state, theme, scale and direction in `tests/test_state_matrix.py` and retrofit the remaining Phase-1 control points (`states`, `mirroring`, `density`, `themes`, `text_size`, `matrix_row`, `test_file`) on `button`, `listview`, `textbox`, and `toggle`, retiring `PHASE1_DEFERRED_OBLIGATIONS` in `tools/check_control.py` so `--all --strict` exits 0. Done when: a missing cell of a listed control fails and zero Phase-1 exemptions remain. Cheaper substitute: a list of frames.
- [ ] Compare frames, rectangles and automation dumps with `tests/reference/`. Done when: a planted one pixel shift fails with its cell named. Cheaper substitute: by eye.
- [ ] Measure text contrast of 4.5 to 1, and 3 to 1 for large text and marks, in `tests/test_state_matrix.py`. Done when: a planted weak colour fails. Cheaper substitute: trusting the theme.
- [ ] Check colour is never the only sign in `tests/test_state_matrix.py`. Done when: a planted colour-only error state fails. Cheaper substitute: review.
- [ ] Write one report of differences as pictures in `build/state-matrix/`. Done when: a failing cell shows ours, real and difference. Cheaper substitute: numbers.
- [ ] Finish within 5 minutes in `tools/build.py` by running cells side by side. Done when: the time is printed and kept to. Cheaper substitute: a night run.
- [ ] Answer each item of §26 of `docs/os-roadmap/08-graphics-ui-TODO-19-fluent-component-library.md` in `docs/os-roadmap-answers.md`. Done when: each has a test, a declared need or a reason. Cheaper substitute: a summary.
- [ ] Commit: `controls: the state matrix`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

## Verification

- The gallery shows every control, and the state matrix passes on Windows.
- `python3 scripts/todo-graph.py validate` and `python3 scripts/todo-graph.py plan --check` pass.
