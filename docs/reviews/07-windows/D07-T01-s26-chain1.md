## Plan review: none

- Writer: agy
- Writer model: gemini-4-neon-medium
- Run: 2026-12-18T11:18:33Z
- Candidate: ea532110c4126d24634eaa60c9c34fd554a730aa
- Effort: medium
- Lenses: plan
- Skipped: astra (incomplete: no final plan verdict line)
- Lines: 68
- Digest: 6ea9933993eae39e

**§26 needs revision before implementation.** The proposed threat model covers the main request, but misses capture ownership changes, delayed leave notifications after release, and device-specific pointer fallback behaviour.

1. **P2.** A delayed mouse leave can clear hover after re-entry.

   **Path:** A user drags outside, returns inside and releases before a queued `WM_MOUSELEAVE` is dispatched. The proposed release handler re-arms tracking, then the old notification clears the fresh arm and emits a false leave.

   **Evidence:** traced `todo/07-windows/TODO-01-windows-services.md:708-713`, `src/window.c:787-819`. Windows [posts WM_MOUSELEAVE and cancels tracking when generated](https://learn.microsoft.com/en-us/windows/win32/inputdev/wm-mouseleave). The proposed boolean alone cannot distinguish a delayed notification from the current exit.

   Specify how stale notifications are reconciled with current client occupancy. Test delayed delivery after inside release, outside release followed by a queued leave, and rapid re-entry. Assert event counts and subsequent tracking.

2. **P2.** Uncaptured button-up can release another window's capture.

   **Path:** Another window or owned popup takes capture during a drag, or an `IM_POINTER_UP` callback transfers capture. A subsequent `WM_LBUTTONUP` reaches the original window.

   **Evidence:** traced `src/window.c:800-819`, `src/popup.c:236-257`, `tests/fixtures/test_windows.c:699-702,1700-1708`. The window handler calls `ReleaseCapture()` unconditionally, including after the event callback. The proposed release logic adds tracking and leave decisions without establishing that this window still owns capture.

   Require capture ownership and window-liveness checks after callbacks. Test unmatched up, capture transfer, callback-driven transfer, and close during up. Preserve the existing cancellation semantics without releasing the new owner's capture or synthesizing duplicate leave events.

3. **P2.** Pointer-query failure can misclassify a held pointer or invalid ID.

   **Path:** A pen or touch leaves while Windows cannot supply pointer information, or an external message supplies an invalid pointer ID carrying contact or cancellation flags.

   **Evidence:** traced `src/pointer.c:99-108,145-157,245-259,270-284`. The native query zeroes the sample before `GetPointerType`, so failure can produce mouse kind. Existing decoding combines cancellation sources but does not currently consume the message's contact flag. [WM_POINTERLEAVE exposes contact state in wParam](https://learn.microsoft.com/en-us/windows/win32/inputmsg/wm-pointerleave).

   Define cancellation precedence, contact suppression from either source, and the fallback when device identity is unavailable. Test failed queries, conflicting flags, canceled-plus-contact, invalid IDs, and unavailable pen details. Verify that an unknown pointer cannot clear mouse hover accidentally.

4. **P2.** Touch termination and mouse-originated pointer leave have no explicit delivery contract.

   **Path:** A touch contact ends inside the window, or Windows delivers a mouse-originated `WM_POINTERLEAVE` alongside conventional mouse tracking.

   **Evidence:** traced `src/pointer.c:160-187,258-283`, `include/impossible/window.h:34-39,85-95`, `src/window.c:820-834`. Windows documents [pointer leave on contact termination and mouse-originated delivery](https://learn.microsoft.com/en-us/windows/win32/inputmsg/wm-pointerleave). The proposed non-contact rule treats these cases like pen proximity loss.

   Specify which devices generate leave, whether touch termination generates a separate leave, and how mouse identity and duplicate delivery are handled. Test touch-up followed by leave, pen hover loss, mouse-originated pointer leave, and simultaneous independent pointer IDs.

5. **P2.** The ABI preservation check can pass after field offsets change.

   **Path:** An implementation inserts padding or another field into `im_event` while retaining the existing field order. Previously compiled C and C++ callers then read incorrect fields.

   **Evidence:** traced `tests/fixtures/test_windows.c:28-47`, `tests/test_boundary.py:884-903`, `include/impossible/window.h:79-98`. Existing assertions predominantly compare relative field order. They cannot prove §26's promised preservation of every offset.

   Require exact baseline offsets, structure size and alignment in both languages, plus all enum values through `16`. Plant a layout mutation that preserves field order and verify rejection.

6. **P3.** Mouse leave payload semantics are incomplete.

   `src/window.c:610` initializes coordinates from `lParam`, but `WM_MOUSELEAVE` supplies no usable coordinates. Define the coordinate convention, mouse ID, device kind, modifiers and nonzero timestamp required by `include/impossible/window.h:81-95`. Test both native leave and synthesized outside-release leave.

7. **P3.** Client-boundary and tracking failure tests need more precision.

   `src/window.c:734-745` converts part of the geometric client rectangle into `HTCAPTION`. Specify the intended result when releasing over that strip. Test negative coordinates, exact right/bottom boundaries, client-rectangle lookup failure, failed tracking followed by retry, and the actual `TRACKMOUSEEVENT` size, flags and target HWND.

8. **P3.** Popup and portable-input scope needs an explicit decision.

   `src/popup.c:212-285` has independent mouse and pointer dispatch. `src/host.c:322-390` translates window events into portable input. Neither receives the proposed behaviour automatically. State whether §26 is restricted to top-level `im_window` callbacks. If so, document that boundary and test that entering an owned popup clears owner hover without disturbing popup capture. Update the decoder contract in `include/impossible/pointer.h:36-39` as well.

9. **P3.** Focus and secondary-button regression coverage is absent.

   `src/window.c:655-670,787-819,892-895` separates activation, focus loss and left-button capture. Test deactivation, focus loss, owned-popup activation, and movement with right or middle buttons held. Preserve existing event semantics. Adding right/middle button capture would expand the current public contract and is unnecessary for this request.

10. **P3.** The completion criteria need executable negative checks.

   `todo/07-windows/TODO-01-windows-services.md:712-717` names broad checks and two mutations. `tests/test_boundary.py:1088-1098` skips native execution without a Windows host, and `tools/check_imports.py:332-343` requires a program and tier. Require actual Windows fixture execution, production import verification through `tests/test_parts.py:3689-3765`, and mutations covering capture suppression, failed-arm retry, cancellation precedence, duplicate delivery and ABI drift.

**Threat model verdict:** Extend it with delayed notifications after capture ends, capture transfer and unmatched release, pointer-query failure independent of invalid IDs, and mouse/touch-originated leave sequences. The existing platform and caller scope is sufficient.

Static plan review only. No files changed or native tests executed.

LENS plan: findings
HIGHEST: P2

## Plan review: none

- Writer: agy
- Writer model: gemini-4-neon-medium
- Run: 2026-12-18T11:33:56Z
- Candidate: fae3e6454243239bad936ddc8f870dfdf63787d5
- Effort: medium
- Lenses: plan
- Skipped: astra (incomplete: no final plan verdict line)
- Lines: 39
- Digest: 395b3a74814e6b94

The folded plan at `fae3e64` addresses all ten prior findings in intent, but four gaps remain. The proposed threat model also needs to cover queue preservation and re-entrancy during stale-message removal.

1. **P2.** Stale-message removal can consume an external quit request.

   **Path:** An application posts `WM_QUIT` before the proposed `PeekMessageW(..., PM_REMOVE)` drain runs during pointer re-entry or inside release.

   **Evidence:** traced `todo/07-windows/TODO-01-windows-services.md:711`, `src/window.c:1172-1181,1235-1240`, `tests/fixtures/test_windows.c:2344-2364`. [PeekMessageW retrieves WM_QUIT regardless of message-range filters](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-peekmessagew). The existing SDK contract preserves external quit requests and their exact exit codes.

   Require preservation of zero and nonzero quit requests during the drain, with native regression tests.

2. **P2.** The stale-message drain introduces an unguarded re-entrancy point.

   **Path:** Windows dispatches a pending sent message during `PeekMessageW`. Its callback closes the window or transfers capture before the original handler resumes arming.

   **Evidence:** traced `todo/07-windows/TODO-01-windows-services.md:711-712`, `src/window.c:787-819`. [PeekMessageW dispatches pending nonqueued messages](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-peekmessagew). The correction requires liveness checks after `IM_POINTER_UP`, but leaves this additional dispatch point unguarded.

   Require state identity, liveness and capture ownership revalidation after the drain. Test callback-driven closure and capture transfer during draining.

3. **P2.** A known pen loses its leave event when both detail queries fail.

   **Path:** `GetPointerType` identifies a pen, but `GetPointerPenInfo` and `GetPointerInfo` both fail during proximity exit. The application retains stale pen hover.

   **Evidence:** traced `src/pointer.c:110-113,145-157,245-256`, `todo/07-windows/TODO-01-windows-services.md:713-716`. The existing decoder deliberately preserves pen identity and falls back to message coordinates. The proposed unconditional `!have` rejection conflates unavailable details with unknown device identity.

   Distinguish known pen identity from failed type identification. Require fallback coordinates, unavailable metadata handling and a nonzero timestamp, with tests for both failure classes.

4. **P2.** Required regression cases remain outside the executable completion criteria.

   **Path:** An implementation passes the listed Windows tests and mutations despite releasing transferred capture, accepting stale leave notifications, emitting incorrect payloads or mishandling simultaneous pointer IDs.

   **Evidence:** traced `docs/reviews/07-windows/D07-T01-s26.md:21,29,37,45,57,61` against `todo/07-windows/TODO-01-windows-services.md:711-720,724-732`. The corrections describe several behaviours without requiring their corresponding prior-review tests.

   Explicitly require delayed delivery after inside and outside release, rapid re-entry with subsequent tracking, unmatched up, capture transfer before and during callbacks, close during up, conflicting pointer flags, invalid IDs, unavailable pen details, touch termination, independent pointer IDs, exact leave payloads and client-rectangle lookup failure. Require assertions on event counts, ordering and retained capture ownership.

Static review of the specified commit only. No files changed or native tests executed.

LENS plan: findings
HIGHEST: P2
PLAN: gaps

## Plan review: none

- Writer: agy
- Writer model: gemini-4-neon-medium
- Run: 2026-12-18T11:37:05Z
- Candidate: 0282432e135994e930757edcb4e8f4e52735c4e0
- Effort: medium
- Lenses: plan
- Skipped: astra (incomplete: no final plan verdict line)
- Lines: 35
- Digest: 377306771c9625e4

**§26 remains incomplete at HEAD `0282432`.** The corrections address most prior findings, but three P2 gaps remain.

1. **P2.** Rapid re-entry can still deliver a stale leave.

   **Path:** The pointer exits and returns before Windows dispatches the queued `WM_MOUSELEAVE`. A new `WM_MOUSEMOVE` reaches the window while its recorded `mouse_inside` remains true.

   **Evidence:** traced `todo/07-windows/TODO-01-windows-services.md:711`, `src/window.c:850-875`, `tests/fixtures/test_windows.c:2575-2582`. The drain runs only when `mouse_inside` is false. The regression starts after a previously delivered leave has already cleared that flag. It misses the outstanding original notification.

   Require reconciliation while the previous arm is still recorded, with a regression proving zero false leaves and successful subsequent tracking.

2. **P2.** The fixed threat model omits queue preservation and drain re-entrancy.

   **Path:** An application posts an external quit request, or Windows dispatches a pending sent message that closes the window or changes capture during stale-message removal.

   **Evidence:** traced `todo/07-windows/TODO-01-windows-services.md:708,721`, `docs/reviews/07-windows/D07-T01-s26.md:96-110`. Correction (11) specifies handling, but the candidate-bound threat model omits both conditions. [PeekMessageW documents synchronous message dispatch and WM_QUIT retrieval](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-peekmessagew).

   Add both conditions explicitly to the locked threat model.

3. **P2.** Required regression assertions remain incomplete.

   **Path:** A regression removes post-drain liveness checks, mishandles capture transfer during draining, or breaks client-rectangle lookup failure handling while the listed completion checks remain green.

   **Evidence:** traced `docs/reviews/07-windows/D07-T01-s26.md:110,120-126`, `todo/07-windows/TODO-01-windows-services.md:717-727,729-734`, `tests/fixtures/test_windows.c:2575-2594,2617-2643`. The plan does not explicitly require drain-triggered closure and capture transfer, failed `GetClientRect`, or event-order assertions. The quit test also does not exercise retrieval of `WM_QUIT` between the two peek operations.

   Require executable assertions for these paths, including retained capture ownership, exact callback ordering, no post-close delivery and preservation of both quit codes.

4. **P3.** The pen fallback rules contradict each other.

   `todo/07-windows/TODO-01-windows-services.md:713,722` requires unconditional rejection on `!have` in correction (3), while correction (12) requires delivery for a known pen without details. Consolidate these into one ordered decision rule matching `src/pointer.c:245-286`.

Static plan review only. No files changed or native tests executed.

LENS plan: findings
HIGHEST: P2
PLAN: gaps

## Plan review: astra (`gpt-6.3-astra` via `codex`)

- Writer: agy
- Writer model: gemini-4-neon-medium
- Run: 2026-12-18T11:39:21Z
- Candidate: b49e02bfa5414fa16589ab0137f3fb56c2e1cf94
- Effort: medium
- Lenses: plan
- Lines: 40
- Digest: eacac4461930e7d3

**Plan gaps remain at HEAD `b49e02b`.** The revised threat model is adequate. Rapid re-entry reconciliation and the ordered pen fallback rule address the previous findings.

1. **P2.** Drain re-entrancy lacks executable regression coverage.

   **Path:** A pending sent message closes the window or transfers capture during `PeekMessageW`.

   **Evidence:** traced `todo/07-windows/TODO-01-windows-services.md:721`, `src/window.c:853-869,911-935`, `tests/fixtures/test_windows.c:2580-2607,2671-2679,2805-2816`. The tests exercise closure and capture transfer during callbacks, but never during the drain itself.

   Require both drain-triggered cases, asserting no post-close delivery, no inappropriate re-arming and retained capture ownership.

2. **P2.** Quit preservation tests cannot detect removal of the repost branch.

   **Path:** Synchronous message dispatch changes the queue between `PM_NOREMOVE` and `PM_REMOVE`, causing the second peek to retrieve `WM_QUIT`.

   **Evidence:** traced `src/window.c:89-95`, `tests/fixtures/test_windows.c:2597-2607`. Both quit codes are posted before the first peek. Neither case forces the second peek to retrieve quit, so deleting `PostQuitMessage` can escape detection.

   Require deterministic coverage of that branch for both exit codes and a mutation that removes reposting.

3. **P2.** Client-rectangle lookup failure remains untested.

   **Path:** `GetClientRect` fails during captured release, leaving the application dependent on the conservative outside-release classification to clear hover.

   **Evidence:** traced `todo/07-windows/TODO-01-windows-services.md:717,725-730`, `src/window.c:128-137`, `tests/fixtures/test_windows.c:2630-2656`. The fixture requires successful rectangle retrieval and tests only geometric boundaries.

   Require a failed lookup with exactly one `IM_POINTER_UP` followed by one `IM_POINTER_LEAVE`, without re-arming.

4. **P2.** Outside-release ordering can pass with a missing up event.

   **Path:** A regression suppresses `IM_POINTER_UP` on an outside release while still delivering leave.

   **Evidence:** traced `tests/fixtures/test_windows.c:2494,2624,2640-2652`. `last_up_seq < last_leave_seq` can compare the previous release's up sequence against the current leave. The loop checks the leave count but never requires a fresh up.

   Require exactly one additional up and leave per iteration, with both sequence numbers belonging to that iteration.

Static plan review only. No files changed or Windows tests executed.

LENS plan: findings
HIGHEST: P2
PLAN: gaps
OVERALL: needs-attention

## Round 1: astra (`gpt-6.3-astra` via `codex`)

- Writer: agy
- Writer model: gemini-4-neon-medium
- Run: 2026-12-18T11:42:21Z
- Candidate: af17e9ebd9b886485691596f3a073b1362368447
- Effort: medium
- Lenses: adversarial, integration, source-defect, consistency, quality, optimization
- Lines: 50
- Digest: 690f5213d7a575d7

Round 1 reviewed HEAD `af17e9ebd9b886485691596f3a073b1362368447` against §26 and all 11 folded findings. Two blocking defects remain. This was a read-only review. I traced the implementation and tests without rerunning Windows executables.

### Adversarial

1. **P2.** A synchronous leave during release draining can deliver duplicate or false leave events.

   **Path:** A captured drag releases while another thread sends `WM_MOUSELEAVE` synchronously during stale-message draining.

   **Evidence:** Traced `src/window.c:925-944`. The release clears `mouse_captured` before draining but retains `mouse_inside`. [PeekMessageW dispatches incoming nonqueued messages](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-peekmessagew), so the handler at `src/window.c:890-903` can emit a leave immediately. An outside release then emits a second leave, while an inside release has already emitted an incorrect leave before re-arming.

   Suppress native leave delivery during release reconciliation and test synchronous leave injection for both release locations.

### Integration

2. **P2.** Popup capture acquired during draining bypasses the capture guard.

   **Path:** An owned popup receives `WM_LBUTTONDOWN` during the owner's release drain.

   **Evidence:** Traced `src/popup.c:222-225` and `src/window.c:932-944`. The popup acquires native capture without updating `g_capture_owner`. The owner consequently passes its post-drain guard and re-arms tracking or emits a stale leave. The transfer regression at `tests/fixtures/test_windows.c:2862-2874` exercises only another top-level window.

   Check actual thread capture ownership using `GetCapture`, with the corresponding Tier 1 declaration, and exercise popup takeover during draining.

### Source-defect

3. **P3.** The public decoder documentation incorrectly generalizes failed queries.

   `include/impossible/pointer.h:39-42` says failed queries return false. A known pen whose detail queries fail deliberately returns true with fallback coordinates at `src/pointer.c:274-294`. Distinguish failed device identification from unavailable pen details.

### Consistency

Clean. The enum extension, ABI expectations, import declarations and top-level event scope follow the section contract.

### Quality

4. **P3.** The cancellation regression exercises only sample-based cancellation.

   `tests/fixtures/test_windows.c:2821-2828` supplies contact through `wParam` and cancellation through the sample. Removing the `wParam` cancellation check at `src/pointer.c:252` would survive this case. Add a canceled `wParam` case with unavailable pointer details and verify cancellation takes precedence.

### Optimization

Clean. The per-move drain is explicitly required by the folded contract. No measured performance target miss was established.

LENS adversarial: findings
LENS integration: findings
LENS source-defect: findings
LENS consistency: clean
LENS quality: findings
LENS optimization: clean
HIGHEST: P2
OVERALL: needs-attention

## Completion review: astra (`gpt-6.3-astra` via `codex`)

- Writer: agy
- Writer model: gemini-4-neon-medium
- Run: 2026-12-18T12:51:45Z
- Candidate: 3e16f72f8e1586060761cb093fcc9cf3c8a15da5
- Effort: low
- Lenses: plan-delivery, record
- Lines: 29
- Digest: 1259e2d432091337

## Part 1. Plan delivery

1. **Delivered.** Tier 1 declaration, public event value 16, preserved ABI, C23 and C++23 layout assertions.
2. **Missing-in-scope.** Mouse tracking, retry, capture preservation, release ordering and pen decoding are implemented, but nested drain re-entrancy can still produce false or duplicate leave events.
3. **Delivered.** Native regression tests and planted-fault checks cover the specified scenarios, including all four Round 1 corrections.
4. **Delivered.** Commit `319807c` implements the requested feature. Subsequent commits contain the corrections.

## Part 2. Record

The supplied proof history follows the repository’s permitted targeted-rerun policy. I verified the candidate source and test definitions. GitHub API access was unavailable, so I could not independently confirm Windows CI results.

## Gap list

1. **P2.** Nested mouse movement clears the outer drain’s leave suppression.
   
   Class: nested-leave-drain
   
   Path: During captured release, synchronous sent messages dispatch `WM_MOUSEMOVE` followed by `WM_MOUSELEAVE` while the outer `PeekMessageW` drain remains active.
   
   Evidence: Traced `src/window.c:873-887,897-901,945-958`. The nested move sets `draining_mouse_leave` and unconditionally clears it upon returning from its own drain. The outer release drain consequently loses suppression. The subsequent synchronous leave can emit an incorrect inside-release leave or duplicate the outside-release leave. Preserve the previous drain state across nested calls and regress both release locations.

2. **P3.** The section correction record understates the folded requirements.
   
   `todo/07-windows/TODO-01-windows-services.md:710` describes ten findings but enumerates eleven, including quit preservation and drain re-entrancy. Correct the count.

LENS plan-delivery: findings
LENS record: findings
HIGHEST: P2
COMPLETION: gaps

## Completion gap fixes implemented (bf2b488)

- Implemented: gap 1, replaced boolean draining_mouse_leave with re-entrancy-safe drain_mouse_leave_depth counter across nested WM_MOUSEMOVE and WM_LBUTTONUP drains and added nested WM_MOUSEMOVE + synchronous WM_MOUSELEAVE regressions for both inside and outside release, in bf2b488 at src/window.c:876; test_multi_window_popups_errors_frame_and_icons + test_pointer_leave_planted_faults (baseline + 8/8 mutations) + test_theme_resources_accent_and_contrast -> ok (5 tests in 33.9s)
- Implemented: gap 2, appended dated correction note noting 11 folded items on line 710 without altering the promised contract text, in bf2b488 at todo/07-windows/TODO-01-windows-services.md:710; todo-graph.py plan --sync -> ok

## Reconciliation review: astra (`gpt-6.3-astra` via `codex`)

- Writer: agy
- Writer model: gemini-4-neon-medium
- Run: 2026-12-18T12:54:19Z
- Candidate: bf2b4886f76eb6ab39686853cf046da4fe080ebb
- Effort: low
- Lenses: adversarial, integration, plan-delivery, record
- Lines: 19
- Digest: b145cd016ddbaa4f

1. **closed.** Nested mouse movement preserves outer drain suppression.

   Class: nested-leave-drain

   Both drain paths maintain nesting depth and check window identity before decrementing (`src/window.c:877-881,945-949`). Native leave delivery requires zero depth at line 900. Mode 5 exercises both release locations and checks event counts and re-arming (`tests/fixtures/test_windows.c:2827-2844`).

2. **closed.** Folded requirement count corrected.

   The dated correction at `todo/07-windows/TODO-01-windows-services.md:710` explicitly records eleven items, matching the numbered requirements through line 721.

I independently inspected `bf2b488` and its regression definitions. The five passing tests and eight successful mutation checks are supplied evidence and were not independently rerun.

LENS adversarial: clean
LENS integration: clean
LENS plan-delivery: clean
LENS record: clean
HIGHEST: none
RECURRING: none
RECONCILIATION: complete
