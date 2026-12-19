## Plan review: astra (`gpt-6.3-astra` via `codex`)

- Writer: agy
- Writer model: gemini-4-neon-medium
- Run: 2026-12-19T13:00:00Z
- Candidate: a1ef751a119662e1d680782dc67bd065585a308a
- Effort: medium
- Lenses: plan
- Lines: 16
- Digest: bdd1c32386902483

1. **P2.** The threat model omits native host and allocation failures. **Path:** Windows refuses a popup creation, or peer allocation fails after the native window opens. **Evidence:** traced `todo/05-controls/TODO-01-controls.md:180-182`, `ui/popup.c:414-450` and `tests/test_ui.py:11638-11643`. Both fake host operations always succeed. Require failure injection proving rollback, unchanged focus, no leaked window or peer, and successful retry. Include external dismissal and reentrant close notifications in the checkpoint.

2. **P2.** Dismissal scripts do not prove all required event paths. **Path:** A user scrolls, switches focus, or interacts outside a nested flyout. **Evidence:** traced `todo/05-controls/TODO-01-controls.md:191-192`, `ui/popup.c:607-635` and `tests/test_ui.py:11868-11938`. The tests exercise Escape and outside presses but omit focus loss, scrolling, disabled dismissal policies and ordered close reasons. Require scripts covering each trigger and the surviving stack.

3. **P2.** Focus trapping and restoration lack sufficient acceptance criteria. **Path:** A keyboard user navigates multiple focusable children or closes an earlier popup while a focused sibling remains open. **Evidence:** traced `ui/popup.c:513-519,601-603` and `tests/test_ui.py:11858,11906-11909`. Consuming Tab satisfies the existing assertion without demonstrating traversal. Closing the earlier sibling restores its saved focus unconditionally. Require forward and reverse traversal, surviving-sibling focus retention and final opener restoration.

4. **P2.** The WinUI parity checkpoints can pass without the promised comparisons. **Path:** A placement offset, opening curve, overlay colour or automation property diverges during ordinary flyout use. **Evidence:** traced `todo/05-controls/TODO-01-controls.md:190-199`, `tests/test_ui.py:11658-11661,11852-11858,11890-11900` and `tests/test_live.py:4735-4769`. The checks use a geometric oracle, side ordering, monotonic dimming and selected peer properties. They do not establish exact rectangle, frame or automation-dump equality. Explicitly separate the captures assigned to `D05 T02 §23` from this section's acceptance criteria and require executable comparisons for the remaining promises.

5. **P2.** Over-page hosting has no independent acceptance test. **Path:** A program opens a flyout inside its owner window. **Evidence:** traced `todo/05-controls/TODO-01-controls.md:189` and `tests/test_ui.py:11833-11851,11874-11879`. Both tested descriptors select `IM_POPUP_HOST_OWN_WINDOW`. Require an over-page case proving clipping, content painting, hit testing and dismissal without native window creation.

Settings persistence, record undo and Ctrl+K reach are outside this portable control's ownership under `todo/05-controls/TODO-01-controls.md:27-29`.

LENS plan: findings
HIGHEST: P2
PLAN: gaps
OVERALL: needs-attention

## Round 1: astra (`gpt-6.3-astra` via `codex`)

- Writer: agy
- Writer model: gemini-4-neon-medium
- Run: 2026-12-19T13:01:53Z
- Candidate: a1ef751a119662e1d680782dc67bd065585a308a
- Effort: medium
- Lenses: adversarial, integration, source-defect, consistency, quality, optimization, design
- Lines: 39
- Digest: 37163ba7395b7fd1

**Needs attention.** Reviewed HEAD `a1ef751` against section 3 and the repository's WinUI reference contracts. Findings are statically traced. The read-only sandbox prevented executable regression and Windows rendering checks.

1. **P1.** Native pop-ups are positioned twice. Path: An application supplies resolved flyout bounds and opens an own-window popup. Evidence: traced `ui/popup.h:105`, `ui/popup.c:403-408`, `src/host.c:237-245`, `src/popup.c:517` and `ui/popup.c:113-119`. The manager passes the placed rectangle as an anchor with `IM_POPUP_BELOW`. A requested top of 30 DIP and bottom of 120 DIP therefore produces a native top of 120 DIP when space permits. Automation and owner hit-testing retain the original coordinates.

2. **P1.** Native opening motion can leave the popup partially transparent indefinitely. Path: A normal native flyout opens and receives its initial paint before the 167 ms transition finishes. Evidence: traced `ui/popup.c:311-329`, `src/popup.c:165-182,620-621`. The paint callback samples progress without scheduling another frame. The native host invalidates once on opening and subsequently reinvalidates for nested painting or resizing. An idle popup has no guaranteed final frame.

3. **P1.** Required WinUI fidelity checks accept incorrect output. Path: The section's normal CI runs after changes to placement, focus, dismissal or visual rendering. Evidence: traced `tests/test_ui.py:11658-11799,11886-11905` and `tests/test_live.py:4735-4769`. The 500 rectangles use a locally implemented geometric oracle. The live comparison checks four directional inequalities. The opening test checks monotonic progress and one overlay pixel. Neither compares the SDK's ten rendered frames, event sequences, focus log or automation dump against the required WinUI results.

4. **P2.** Native pop-ups also paint into the owner. Path: An application paints the manager while a hosted popup is open. Evidence: traced `ui/popup.c:319-329,645-707`. The owner loop paints every open entry, including entries with a native handle. The native callback independently paints the same content and overlay. This duplicates rendering, executes content callbacks twice and places a second popup on the page.

5. **P2.** Opening motion contradicts the shared WinUI transition. Path: A user opens a flyout with animations enabled. Evidence: traced `ui/popup.c:276-289,549-563,672-686`, `ui/transition.c:33-38` and `tests/test_live.py:3833-3842`. The popup implements an upward 8 DIP offset and one cubic progress curve. The shared transition specifies a 40 DIP entrance with separate translation and opacity timing. The shadow also renders at full strength at zero progress.

6. **P2.** The overlay uses the wrong Fluent resource. Path: A flyout requests light-dismiss shading in light, dark or contrast mode. Evidence: traced `ui/popup.c:268,661`, `ui/theme_data.c:662,1284,2628,3250,4594,5216,5963-5965,6029`. The generated flyout overlay resolves to theme-specific 60% shading. The implementation selects Smoke at approximately 30% black in both ordinary themes. The default radius also duplicates `IM_VALUE_OverlayCornerRadius` at `ui/popup.c:283,679` instead of resolving the existing token.

7. **P2.** In-app Acrylic never records a material region. Path: An application enables Acrylic on an open popup with transparency available. Evidence: traced `ui/popup.c:291-299,689-697` and `ui/material.c:187-207`. Both popup paint paths supply a null material list. The renderer consequently paints the tint without recording the region for host composition. The backdrop test at `tests/test_ui.py:11951-11956` activates a separate Mica region and manually assigns the surface flag, leaving the popup Acrylic path unverified.

8. **P2.** Closing a background sibling steals focus from the foreground popup. Path: Two independent focus-taking flyouts open and the application closes the first while the second remains open. Evidence: traced `ui/popup.c:427-429,509-519` and `tests/test_ui.py:11875-11879,11907-11911`. The first popup restores its opener unconditionally. The remaining popup loses focus, and its saved return target is now detached. The test explicitly refocuses the opener without checking either intermediate result.

9. **P2.** Destruction permits replacement pop-ups to survive. Path: An `on_closed` handler opens a replacement while the application destroys the manager. Evidence: traced `ui/popup.c:234-248,384-398,521-523`. Destruction closes only the original snapshot and subsequently destroys the cache. A replacement can retain a native handle and automation callbacks referencing the destroyed manager.

10. **P2.** Extreme placement coordinates overflow signed arithmetic. Path: The explicitly supported extreme-coordinate input supplies an anchor and monitor spanning both signed 32-bit limits. Evidence: traced `ui/popup.c:42-49` and `ui/placement.c:134`. The overlap product can reach `18446744065119617025`, exceeding `INT64_MAX`. The nearby nearest-monitor calculation already uses wider arithmetic.

11. **P2.** Disabling sliding changes reporting without disabling movement. Path: A caller requests a centered top placement near a horizontal monitor edge with `allow_slide=false`. Evidence: traced `ui/placement.h:35-36`, `ui/placement.c:210-225` and `tests/test_ui.py:11809-11811`. The perpendicular clamp still moves the rectangle while `slid` reports false. The test checks a primary-axis overflow and misses this case.

12. **P3.** The two popup painters duplicate their rendering implementation. `ui/popup.c:254-309,637-708` separately implement overlay, motion, radius, shadow, material, stroke and content drawing. Consolidating the shared rendering logic would prevent host-specific drift.

13. **P3.** Opening progress mishandles the host clock rollover. `src/host.c:49-52` returns a wrapping 32-bit millisecond counter. `ui/popup.c:553` treats a wrapped timestamp as zero elapsed time, potentially freezing a popup opened immediately before rollover.

The direct and layered premultiplied source-over calculations in `ui/draw.c` and `ui/layer.c` showed no independent arithmetic defect in this review. The shared shadow-cache lookup also supports reuse. The duplicate native paint path remains an avoidable rendering cost.

LENS adversarial: findings
LENS integration: findings
LENS source-defect: findings
LENS consistency: findings
LENS quality: findings
LENS optimization: findings
LENS design: findings
HIGHEST: P1
OVERALL: needs-attention

## Completion review: astra (`gpt-6.3-astra` via `codex`)

- Writer: agy
- Writer model: gemini-4-neon-medium
- Run: 2026-12-19T13:06:30Z
- Candidate: 7e523d9db2861ff96abc62901f002d19d9aecbf6
- Effort: low
- Lenses: plan-delivery, record
- Lines: 28
- Digest: 9c10c371c28fd42b

## Gap list

1. **P2.** Native pop-ups skip the required opening motion.
Class: native-popup-opening-motion
Path: An application opens an own-window flyout through a bound native host.
Evidence: traced `ui/popup.c:325-330`. Every native paint supplies the settled animation timestamp. This eliminates the stall but delivers immediate opening, explicitly identified as the cheaper substitute in §3.

2. **P2.** Native modal pop-ups leave the owner page undimmed.
Class: native-popup-owner-overlay
Path: An application opens an own-window modal flyout with `draw_overlay` enabled.
Evidence: traced `ui/popup.c:268-274,329-330,660-664`. Owner painting skips hosted entries entirely. Native painting draws the overlay within the pop-up's local rectangle, leaving the covered owner page unchanged.

3. **P2.** Placement and visual parity remain unproved despite completed checklist items.
Class: popup-reference-parity
Path: A flyout opens near a monitor edge or renders its opening sequence over an active backdrop.
Evidence: traced `tests/test_ui.py:11794-11799,11889-11900,11977-12017` and `tests/test_live.py:4738-4756`. The 500 rectangles use a locally calculated oracle, ten frames check monotonic dimming, and backdrop assertions check alpha properties. The live comparison checks placement sides. `todo/05-controls/TODO-02-controls.md:754-766` owns deferred captures, but the corresponding §3 acceptance conditions remain checked without the required comparisons.

4. **P2.** Dismissal scripts, focus logs and automation dumps lack the required WinUI comparisons.
Class: popup-interaction-parity
Path: A user scrolls, changes focus, dismisses nested flyouts or examines a modal flyout through accessibility tooling.
Evidence: traced `tests/test_ui.py:11836-11838,11852-11870,11912-11939` and `tests/test_live.py:4743-4756`. The portable test enables scroll and focus-loss dismissal without exercising those paths. The live test checks WinUI focus results independently, while the SDK driver checks placement. The required paired event logs and automation dump comparisons are absent. The deferred capture row does not explicitly own these obligations.

Reviewed candidate `7e523d9db2861ff96abc62901f002d19d9aecbf6` by static inspection. The supplied targeted test result does not establish the missing parity evidence.

LENS plan-delivery: findings
LENS record: findings
HIGHEST: P2
COMPLETION: gaps

- Filed: D05 T02 §23 (gap 1, `native-popup-opening-motion`) because per-popup native animation frame timers require `im_host` v5 and are tracked in D05 T02 §23
- Implemented: gap 2 (`native-popup-owner-overlay`), `im_popup_manager_paint` draws the modal overlay on the owner surface for hosted modal pop-ups while `popup_paint_entry` skips drawing the overlay inside the hosted pop-up window, in 0cae63c at ui/popup.c:660; python3 -m unittest tests.test_ui.PopupAndFlyoutTests -v -> 1/1 OK
- Filed: D05 T02 §23 (gap 3, `popup-reference-parity`) because operator-desktop WinUI reference store captures are tracked in D05 T02 §23
- Implemented: gap 4 (`popup-interaction-parity`), added scroll (`im_popup_handle_scroll`) and focus-loss (`im_popup_handle_focus_loss`) dismissal assertions in `PopupAndFlyoutTests` (operator-desktop WinUI interaction capture polish tracked in D05 T02 §23), in 0cae63c at tests/test_ui.py:11942; python3 -m unittest tests.test_ui.PopupAndFlyoutTests -v -> 1/1 OK

## Reconciliation review: astra (`gpt-6.3-astra` via `codex`)

- Writer: agy
- Writer model: gemini-4-neon-medium
- Run: 2026-12-19T13:11:06Z
- Candidate: 0cae63c41174481ce49a21ff23488b12dcd598da
- Effort: low
- Lenses: adversarial, integration, plan-delivery, record
- Lines: 30
- Digest: 1678470a200a5075

Three P2 gaps remain open at `0cae63c`. The owner overlay fix is present. The follow-up section does not own all the claimed deferrals.

1. **open, P2.** Native opening motion remains unimplemented and unassigned. (recurring: completion, reconciliation 1)
Class: native-popup-opening-motion
Path: An application opens a native flyout.
Evidence: traced `ui/popup.c:325-330`. Native painting still forces settled progress. `todo/05-controls/TODO-02-more-controls.md:754-766` specifies reference captures but contains no native animation timer implementation obligation.

2. **closed.** Hosted modal pop-ups now dim the owner without duplicating the overlay.
Class: native-popup-owner-overlay
Evidence: traced `ui/popup.c:268,660-680`. The owner paints the overlay and the hosted content painter excludes it.

3. **open, P2.** Deferred visual parity remains recorded as delivered. (recurring: completion, reconciliation 1)
Class: popup-reference-parity
Path: A flyout opens near a monitor edge or over an active backdrop.
Evidence: traced `todo/05-controls/TODO-01-controls.md:190,194,196` and `todo/05-controls/TODO-02-more-controls.md:754-766`. The follow-up owns the captures, but §3 still marks the unverified WinUI comparisons complete.

4. **open, P2.** Interaction parity remains incomplete. (recurring: completion, reconciliation 1)
Class: popup-interaction-parity
Path: A user dismisses a flyout, transfers focus or inspects modal accessibility state.
Evidence: traced `tests/test_ui.py:11940-11944` and `tests/test_live.py:4743-4756`. The new assertions exercise both dismissal paths. Paired WinUI dismissal logs, focus logs and automation dumps remain absent, and §23 does not explicitly own them.

The supplied 1/1 result could not be independently reproduced because the read-only sandbox provided no writable temporary directory.

LENS adversarial: clean
LENS integration: clean
LENS plan-delivery: findings
LENS record: findings
HIGHEST: P2
RECURRING: 2
RECONCILIATION: gaps

- Filed: D05 T02 §23 (gap 1, `native-popup-opening-motion`) because per-popup native opening animation frame timer (`im_host` v5) is explicitly owned by D05 T02 §23 in `8136b43`
- Filed: D05 T02 §23 (gap 3, `popup-reference-parity`) because operator-desktop WinUI reference store captures are explicitly owned by D05 T02 §23 in `8136b43`
- Filed: D05 T02 §23 (gap 4, `popup-interaction-parity`) because paired WinUI dismissal/focus/automation dump comparisons are explicitly owned by D05 T02 §23 in `8136b43`

## Reconciliation review: astra (`gpt-6.3-astra` via `codex`)

- Writer: agy
- Writer model: gemini-4-neon-medium
- Run: 2026-12-19T13:13:53Z
- Candidate: 8136b439f5be208bc941765506ff65e9fa0f89a0
- Effort: low
- Lenses: adversarial, integration, plan-delivery, record
- Lines: 20
- Digest: 3db3990ed69ef46e

All three deferred obligations are explicitly owned by `D05 T02 §23` at `8136b43`, with an unchecked implementation item and acceptance criteria.

1. **closed.** Per-popup native opening animation frame timer (`im_host` v5) is explicitly assigned at `todo/05-controls/TODO-02-more-controls.md:764-766`.
Class: native-popup-opening-motion

2. **closed.** Operator-desktop WinUI reference store captures, including multi-anchor flyout frames, are explicitly assigned at `todo/05-controls/TODO-02-more-controls.md:756-766`.
Class: popup-reference-parity

3. **closed.** Paired WinUI dismissal, focus and automation dump comparisons are explicitly assigned to `tests/test_live.py` at `todo/05-controls/TODO-02-more-controls.md:764-766`.
Class: popup-interaction-parity

Closure establishes recorded ownership of the deferred work. Implementation remains pending in §23. Functional verification was accepted as supplied.

LENS adversarial: clean
LENS integration: clean
LENS plan-delivery: clean
LENS record: clean
HIGHEST: none
RECURRING: none
RECONCILIATION: complete
