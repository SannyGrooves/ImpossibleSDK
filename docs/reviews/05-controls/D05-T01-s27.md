## Plan self-check:

1. Compare every state, measured part rectangle, event order, focus, frame and peer with live WinUI. Mutate a resource, drop an inset, route a content press as drag and corrupt the peer id. Require each affected gate to fail.
2. Return failure for invalid layout inputs without replacing the previous layout. Cancel capture on host loss. Generator and reference failures must name the failed path or property and exit nonzero. Test malformed input followed by clean regeneration, preserving previous valid artifacts on failed writes.
3. Keep the portable bar responsible for content and routing. The window manager owns caption buttons, resizing, snap, system menus and drag. Exclude interactive children from dragging even when the bar mirrors or resizes.
4. Use tools/check_control.py title_bar and reference/cases/title_bar.json under docs/control-contract.md. Match both applications' tools/sdk_needs.json caption checks. Preserve the existing im_window_set_title_bar_height contract for hosts without a bar.
5. TitleBar.xaml lines 195 and 204 instantiate ordinary Button elements. TitleBar.cpp handles clicks. Reuse D01 T01 §7, D05 T01 §5 and D07 T01 §1. src/window.c at WM_NCHITTEST currently treats the whole strip as caption.
6. Add opt-in host support and keep default window behaviour and older control templates intact. Regenerate against the exact pinned checkout. Do not change historical receipts or app pins.
7. Cover empty labels, malformed text, null content, zero and extreme bounds, overlapping and clipped rectangles, repeated parts, missing states and unknown properties. Check both text directions, fractional scales and disabled back navigation.
8. Single-writer template generation uses fixed repository paths. Isolate test generation in temporary directories. Use existing reference store publication and contention tests. Keep per-window state isolated under reentrant activation, capture cancellation and destruction.
9. Build portable C and C++ imports under WSL. Exercise native hit tests, negative monitor coordinates, DPI and system commands in isolated Windows tests. Keep process trees bounded under the existing private desktop launcher.
10. Accept no output paths from application content. Use the pinned Git archive and trusted repository roots for generated sources. Refuse unexpected links, junctions and special files before writing. Test rejection without changing the target.
11. Bind states and layout to pinned TitleBar.xaml, interaction to TitleBar.cpp and inventory.json, native behaviour to the host and roadmap §22 and the gallery matrix to docs/control-contract.md. Each item names its implementation path, observable result and cheaper substitute.
12. Fail closed on missing reference captures or failed live comparison. Exercise invalid then valid input, loss of focus during press, teardown and reattachment, generator refusal then retry and reference publication failure recovery. Preserve native fallback on unhandled hits.
13. The model covers Windows 11 x64, Linux and WSL, Python 3 and freestanding C23 with C++23 consumers. Treat text, bounds and host events as untrusted. One UI thread owns a host. Generation is serialized, special files refused and test inputs isolated.

## Plan review: astra (`gpt-6.3-astra` via `codex`)

- Writer: codex
- Writer model: gpt-6
- Run: 2026-12-20T23:36:12Z
- Candidate: 8486c51a9a46f97d6932f456ffcd240393ce279e
- Effort: medium
- Lenses: plan
- Lines: 20
- Digest: 96048d565594cb8e

1. **P1.** The Windows host cannot deliver the planned caption behaviour. §27 lines 1035-1038, 1047. Path: Calculator hosts the control and a user presses a title-bar button or search field. Evidence: traced `src/window.c:826-831,1769-1781,2472` excludes the entire strip from client input, returns `HTCAPTION` throughout it and creates a standard overlapped window. `AGENTS.md:16` forbids Windows calls in `ui/`. Add the public host integration, native frame extension, caption insets, selective hit testing and native window-manager routing. Prove one caption, working interactive regions, resizing, minimise, maximise, restore, close with veto, system-menu selection and cancellation, and snap availability on the actual hosted window. A portable drawing implementation cannot establish these results.

2. **P1.** The live reference cannot establish native caption fidelity as specified. §27 lines 1029-1031, 1034-1041, 1047. Path: CI compares a rendered TitleBar element while the SDK window has duplicate chrome or broken native caption routing. Evidence: traced `reference/App.xaml.cs:643-645,1515-1526` constructs controls by reflection and captures a `FrameworkElement` through `RenderTargetBitmap`. The reference has no TitleBar-specific window setup. Add a hosted WinUI reference window with custom title-bar registration, native caption geometry and whole-window capture, real input and observable window-state transitions. Require live CI to reject missing captures, unexecuted interactions and planted native caption faults.

3. **P1.** Drag-region updates and overrides are missing. §27 lines 1035-1037. Path: an app inserts, removes, moves or disables a nested interactive child after initial layout, or the window changes DPI. Evidence: traced pinned `controls/dev/TitleBar/TitleBar.idl:47-63` exposes automatic refresh, explicit recomputation and nullable drag-region overrides. `TitleBar.cpp:685-717,753-805,823-839` updates and clears passthrough regions and examines nested content. Implement those semantics, including the separate icon region at `TitleBar.cpp:722-748`. Test changed and removed regions, nested overrides, icon system-menu behaviour and stale coordinates. A single stationary search-box press cannot detect these failures.

4. **P2.** The public control surface and button behaviour are incomplete. §27 lines 1023, 1030, 1035, 1040-1041. Path: an app supplies header actions, disables Back or uses keyboard and assistive technology to invoke PaneToggle. Evidence: traced pinned `controls/dev/TitleBar/TitleBar.idl:12-34` declares separate left and right headers, content, icon source, visibility and enabled properties, template settings and two request events. `TitleBar.cpp:264-275,863-904` wires the events, accessible names and tooltips. Specify the public C API and C++ consumer proof, both header slots, runtime property changes, accessible child names, tooltips, focus order and exactly-once invocation. Test hidden and disabled suppression, keyboard activation and child automation actions. The outer peer dump alone cannot prove them.

5. **P2.** Static state coverage misses responsive layout transitions. §27 lines 1033-1035, 1039. Path: a user narrows and widens a window containing search or tabs, or the app removes its last header. Evidence: traced pinned `controls/dev/TitleBar/TitleBar.cpp:163-189,433-439` derives compact display mode from measured content and independently derives height from all three slots. Add shrink-and-expand tests across the measured threshold, restoration of title and subtitle, insertion and removal of each slot, both permitted heights, spacing changes and caption clearance. Matching separately forced template states would pass with broken transition logic.

6. **P2.** Backdrop and accent-setting consumption have no behavioural acceptance test. §27 lines 1034, 1039, 1044. Path: a user enables accent colours on title bars or changes appearance while the window is open. Evidence: traced `docs/os-roadmap/08-graphics-ui-TODO-19-fluent-component-library.md:352` requires backdrop visibility and the accent option. `docs/guide/first-window.md:50` describes native dark-mode synchronization. Add the applicable Windows appearance consumers and verify live changes across activation, contrast and theme transitions. A roadmap answer or fixed light/dark frame does not establish setting consumption.

7. **P2.** The mechanical checker cannot prove the promised interaction and accessibility behaviour. §27 lines 1040-1043, 1047. Path: touch, pen, RTL, compact-density or reduced-motion users encounter a control whose implementation declares support but behaves incorrectly. Evidence: traced `tools/check_control.py:631-637,685-693` accepts a touch-size macro and handler presence, and checks source markers for density. `docs/control-contract.md:15-23,30` requires runtime proof. Add executable tests for actual touch hit boundaries and actions, pen tip and barrel input, capture cancellation, Tab and reverse traversal, mirrored geometry and navigation, compact density, independent text and DPI scaling, and reduced-motion timing. Plant behavioural faults in these paths.

8. **P2.** Reentrant cancellation and multiple-window isolation are declared but untested. §27 lines 1025, 1036-1040, 1047. Path: a Back callback closes its window, a second window activates during capture, or a DPI change interrupts a press. Evidence: traced `src/window.c:1784-1793` already guards against lifecycle changes during callbacks. Require equivalent title-bar lifetime handling and hosted tests for callback destruction, capture loss, focus transfer, activation and DPI changes, including no stale action, duplicate event or cross-window routing.

LENS plan: findings
HIGHEST: P1
PLAN: gaps
OVERALL: needs-attention

## Writer note: plan corrections

- Planned: 1, native frame extension and selective input in c135cc1
- Planned: 2, whole-window WinUI reference and failure cases in c135cc1
- Planned: 3, nested drag regions and explicit refresh in c135cc1
- Planned: 4, public properties, buttons and consumer tests in c135cc1
- Planned: 5, independent height and display transitions in c135cc1
- Planned: 6, live appearance consumers in c135cc1
- Planned: 7, behavioural input and layout mutations in c135cc1
- Planned: 8, lifetime and window isolation tests in c135cc1

## Round 1: astra (`gpt-6.3-astra` via `codex`)

- Writer: codex
- Writer model: gpt-6
- Run: 2026-12-21T01:04:55Z
- Candidate: c982d3b3589c6a800292ae3e9c063097a02cdf05
- Effort: medium
- Lenses: adversarial, integration, source-defect, consistency, quality, optimization
- Lines: 81
- Digest: aa1ec3f62da2ac06

## adversarial: needs-attention

1. **P1.** Reentrant focus cancellation can resurrect a cancelled press.  
   Path: An automation focus listener transfers focus or closes the control while the user presses Back or Pane.  
   Evidence: traced `ui/controls/title_bar.c:399-402`, `ui/peer.c:926-931`, `ui/peer_events.c:80` and `ui/controls/button.c:352-356`. `set_focus` synchronously raises an automation event before the button receives pointer-down. The outer handler resumes without checking whether cancellation or destruction occurred. Register a focus listener that sends `IM_INPUT_FOCUS_LOST`, press Back, then release inside it. The resumed handler arms the cancelled press and permits a Back request.

2. **P2.** Generated-file verification accepts linked outputs.  
   Path: A developer runs the generator's `--check` mode against a checkout containing a linked generated file.  
   Evidence: traced `tools/winui/resources.py:393` and `tools/winui/templates.py:2789`. Both verification paths follow links through `is_file()` and `read_text()`. Replace a generated file with a symlink to an identical regular file. Verification accepts it despite the explicit requirement to reject links. The checks in `write_generated` apply only when writing.

## integration: needs-attention

3. **P1.** The gallery loses captured client releases inside the caption.  
   Path: Run `gallery.exe --title-bar`, press the ordinary gallery button, drag into the caption and release there.  
   Evidence: traced `samples/gallery/main.c:572-590` and `ui/input.c:910-945`. The gallery checks only caption-button capture. It returns early for events inside the caption even when the title bar declines them. The client router never receives the release that clears its capture. The same routing defect affects cancellation delivered with coordinates inside the caption.

4. **P2.** Keyboard traversal cannot return to the caption from ordinary controls.  
   Path: Tab through Back and Pane into the first gallery control, then press Shift+Tab.  
   Evidence: traced `samples/gallery/main.c:583-590`, `ui/input.c:1119-1133` and `ui/focus.c:449-459`. Once a client control has focus, the gallery stops forwarding Tab to the caption. The client focus manager wraps within its own tree, which excludes both caption buttons. Reverse traversal reaches the last client control instead of Pane.

5. **P2.** Caption hover survives pointer departure.  
   Path: Hover Back, then move directly into the native drag area or outside the window.  
   Evidence: traced `src/window.c:1984-1998`, `src/host.c:377-451`, `samples/gallery/main.c:569` and `ui/controls/title_bar.c:405-421`. Windows emits `IM_POINTER_LEAVE`, but the conversion function declines it and the gallery returns immediately. No caption handler clears the previous hover. Moving into non-client space supplies no subsequent client move to correct it.

## source-defect: needs-attention

6. **P2.** Layout omits the pinned leading padding column.  
   Path: Display the normal left-to-right title bar with zero native left inset and Back visible.  
   Evidence: traced `ui/template_data.c:664`, `ui/theme_data.c:6671` and `ui/controls/title_bar.c:142-157`. The compiled template reserves `TitleBarLeftPaddingWidth`, equal to 2 DIPs. Arrangement starts directly at the native inset and applies only the button margin. The test at `tests/test_control_title_bar.py:100` consequently accepts a Back hit at 2 DIPs, where the pinned padding and margin together require 4 DIPs.

7. **P2.** The reference and SDK render different icon and search content.  
   Path: Run the state matrix with `IconSource: "App"` and `Content: "Search"`.  
   Evidence: traced `reference/App.xaml.cs:921-934`, `tests/fixtures/control_shots.c:808-818` and `samples/gallery/title_bar.c:11-21`. WinUI receives a solid rectangle icon and an ordinary TextBox. The SDK receives a calculator icon and adds a search glyph. These are different source inputs, so the comparison cannot establish fidelity for either element.

8. **P2.** The implementation rejects the contract's 300% text scale.  
   Path: An SDK caller supplies `text_scale=300` for the independently scaled accessibility case.  
   Evidence: traced `docs/control-contract.md:23`, `ui/controls/title_bar.c:131` and `ui/theme.h:50`. The update rejects anything above 225%. The shared scaling helper also clamps to 225%. The candidate needs to reconcile this existing SDK limit with the governing contract. Rendering at 300% DPI with 100% text does not exercise that requirement.

## consistency: needs-attention

9. **P2.** Density is accepted without applying density resources.  
   Path: Switch a title bar between standard and compact density while retaining the same content and window width.  
   Evidence: traced `ui/controls/title_bar.c:130-195`, `docs/control-contract.md:21` and `tests/test_control_title_bar.py:175-179`. Density participates only in validation. The test asserts unchanged height and button width, so removing compact-density behaviour would still satisfy it. The mechanical check at `tools/check_control.py:691-694` accepts the mere presence of the identifier.

10. **P2.** The caption consumes Ctrl+Tab as ordinary Tab.  
    Path: Focus Back in an application using Ctrl+Tab to switch documents, then press Ctrl+Tab.  
    Evidence: traced `ui/controls/title_bar.c:359-369` and `ui/input.c:1119`. The caption advances focus and consumes the shortcut. The shared input router explicitly excludes Ctrl and Alt from ordinary Tab traversal.

## quality: needs-attention

11. **P1.** The hosted comparison never captures an SDK window.  
    Path: Run the live title-bar test with a defect in the SDK's native frame extension, caption placement or native button rendering.  
    Evidence: traced `tests/test_live.py:4110-4123,4169-4183` and `reference/Caption.cs:69-80`. The test captures the WinUI window, checks its own native bounds and colours, crops its client strip, then compares that crop against `control-shots.exe`. The SDK side is a portable rendering with no native frame. A missing or duplicated SDK caption cannot be detected by this comparison. The separate native hit-test fixture does not compare the two windows.

12. **P1.** The live automation and interaction assertions inspect only WinUI.  
    Path: Break SDK Back invocation, accessible naming, focus transitions or system-menu routing and run `test_live_title_bar`.  
    Evidence: traced `tests/test_live.py:4151-4168` and `reference/Script.cs:798-816`. The test reads automation and event records exclusively from the reference manifest. It never obtains the corresponding SDK records. The reference also explicitly adds an accelerator and focuses Back before invoking Alt+Left, preventing the test from establishing the actual focus transition from another control.

13. **P2.** The state matrix can pass without exercising the requested SDK state.  
    Path: Run a matrix case whose requested state differs from the state derived from its properties.  
    Evidence: traced `tests/fixtures/control_shots.c:798-818`, `tests/test_ui.py:3691-3698` and `tests/test_live.py:4156-4162`. The fixture validates that a state name exists but never checks which state the SDK actually entered. All deactivated state names become one global inactive flag. The live assertion verifies only the reference state. The SDK can select the wrong state group without failing that assertion.

14. **P2.** The gallery's search box is a disposable drawing.  
    Path: Open `gallery.exe --title-bar` and attempt to exercise the promised interactive search slot.  
    Evidence: traced `samples/gallery/main.c:510-528` and `samples/gallery/title_bar.c:7-13,37-51`. The hosted gallery supplies no content slot. The separate gallery page creates, paints and destroys its TextBox during each draw. It retains no editing state and receives no routed keyboard or pointer events. The gallery therefore cannot demonstrate that a real search box remains usable in the extended caption.

## optimization: needs-attention

15. **P3.** Every client pointer move invalidates and rebuilds the caption.  
    `samples/gallery/main.c:583-586,553-555` and `ui/controls/title_bar.c:134-135,273-281`. Move the mouse repeatedly across an otherwise idle client area below the caption. Each event requests a 4096-by-256 repaint, even when caption hover, focus and content remain unchanged. Painting repeats text measurement and peer synchronization. The trace establishes redundant work, but no measured frame-time target was available.

Verification was read-only against `c982d3b3589c6a800292ae3e9c063097a02cdf05`. The TODO resolver succeeded. `python3 tools/check_control.py title_bar` could not create a temporary directory in the read-only sandbox. Windows live execution was unavailable. Findings are based on static traces, including the committed compiled template and theme data. I could not independently inspect the upstream checkout.

LENS adversarial: findings
LENS integration: findings
LENS source-defect: findings
LENS consistency: findings
LENS quality: findings
LENS optimization: findings
HIGHEST: P1
OVERALL: needs-attention

## Writer note: round 1

The following repairs are in 604a248. The live comparison remains due on the merged candidate.

- Implemented: gap 1, publish focus after arming a press so a synchronous focus listener can cancel it. The planted early notification leaves a pressed button and fails the test.
- Implemented: gap 2, share regular-file and parent checks between verification and publication in both generators. Matching hardlinks and symlinks now fail verification.
- Implemented: gap 3, keep captured client releases and cancellations on the original route. The gallery walk checks both inside the caption.
- Implemented: gap 4, traverse both directions between the caption and the client focus manager. Shift+Tab from the first client control reaches Pane.
- Implemented: gap 5, clear hover on client leave and repaint changed controls.
- Disputed: gap 6, controls/dev/TitleBar/TitleBar.cpp lines 443 to 479 overwrite both XAML column widths with the physical window insets in flow order. A zero left inset leaves the 2 DIP button margin alone. Insets of 0 and 7 put Back at 2 and 9. Adding the template default again failed the boundary test.
- Implemented: gap 7, load the same calculator and search artwork in the reference and SDK and package those inputs with the Windows and VM builds.
- Implemented: gap 8, measure and draw explicit text scales through 300 percent independently of DPI. The Windows appearance snapshot retains its own system limit.
- Implemented: gap 9, select the compact header spacing resource and its corresponding visual state. Ignoring density fails the icon position check.
- Implemented: gap 10, leave Ctrl+Tab for the application.
- Implemented: gap 11, capture the SDK gallery frame and compare its geometry, client strip and system button pixels with the hosted WinUI window. A real 144 DPI capture exposed transparent caption ink on glass. The presenter now supplies opaque alpha for ordinary canvases.
- Implemented: gap 12, compare the SDK peer, focus and action records with WinUI starting from Search. Exercise caption right-click, Alt+Space, maximize, restore and closing the window inside the Pane callback.
- Implemented: gap 13, check the kit state machine after drawing. Requesting BackButtonCollapsed from a visible button fails.
- Implemented: gap 14, route pointer, text, keyboard and automation through the persistent gallery TextBox in the content slot.
- Implemented: gap 15, skip idle client moves outside the bar and reuse layout until its inputs change.

The portable driver passed before mutation and detected all 22 planted defects. The private Windows gallery walk also rejected a press that survived deactivation before the routing fix. The C++23 caller passed against both engine providers.
