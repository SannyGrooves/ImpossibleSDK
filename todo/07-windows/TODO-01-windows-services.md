---
schema_version: 1
id: windows-services
domain: 07-windows
status: active
title: "TODO-01 -- Windows Services"
---

# TODO-01 -- Windows Services

> **Goal:** The Windows layer gives Impossible UI and programs every service they need from the system, each through one small header and only through functions in `abi/tiers.json`.

> **Current state:** Measured 2026-12-11 at `b369cc1`. `src/window.c` runs one window at a time via `im_window_run` (handling pointer move/down/up/cancel/wheel, touch, key down/up, text input, DPI changes, system theme changes, and DWM backdrops), and `src/host.c` binds `im_host` (v3) to one `im_window` with no pop-up callbacks. Tiers 2 and 3 name clipboard, dropped files, file watching, starting programs and sound functions, and no code uses them yet.

## Inputs

- `abi/tiers.json`: each function added here is a deliberate change, and work for Impossible OS.
- `todo/01-interface/TODO-01-first-controls.md` §8: the callback table these services fill.
- -> XREF: D09 T05 §2 -- the input method interface an outside toolkit uses, delivered by `src/ime.c`
- -> XREF: D09 T05 §3 -- the provider an outside toolkit fills, read by the screen reader bridge

## Outcome

- Every service works in a program built for its tier and is refused below it.
- Each service has a fake in the tests, so that controls are tested without Windows.

**Adjacency:** all=not-applicable (services hold no records of their own; program settings belong to each program)

**Adjacency rationale:** The settings part keeps what a program gives it; the program decides what that is.

## Implementation Order

| Order | Section | Deliverable | Depends On | Status |
| ----- | ------- | ----------- | ---------- | ------ |
| 1 | §1 | Several windows and pop-up windows | D01 T01 §6 | [x] |
| 2 | §2 | Clipboard | D01 T01 §8 | [x] |
| 3 | §3 | System appearance and user settings | D01 T01 §8, D01 T01 §14 | [x] |
| 4 | §4 | Touch, pen and touchpad | D01 T01 §6 | [x] |
| 5 | §5 | Input methods | D01 T01 §7 | [ ] |
| 6 | §6 | Dropping into a window | §1 | [ ] |
| 7 | §7 | Dragging out of a window | §2, §6 | [ ] |
| 8 | §8 | Screen reader bridge | D05 T01 §5 | [ ] |
| 9 | §9 | Screen reader text | §8, D05 T01 §9 | [ ] |
| 10 | §10 | Worker threads | D01 T01 §6, §17 | [ ] |
| 11 | §11 | Watching files | §10 | [ ] |
| 12 | §12 | Sound playback | §10 | [ ] |
| 13 | §13 | Sound recording | §12 | [ ] |
| 14 | §14 | Program settings | D03 T01 §5 | [ ] |
| 15 | §15 | Starting programs and opening links | D01 T01 §8 | [ ] |
| 16 | §16 | Pictures on the clipboard and in drags | §2, §6, §7, D02 T01 §3, D02 T01 §5, D06 T01 §10 | [ ] |
| 17 | §17 | Threads and locks for C programs | -- | [x] |
| 18 | §18 | Durable document saving | D06 T01 §3 | [ ] |
| 19 | §19 | Services sample program | §18 | [ ] |
| 20 | §20 | Streaming file reader with sharing-violation status | -- | [x] |
| 21 | §21 | Clipboard fixture P3 polish | §2 | [ ] |
| 22 | §22 | Window activation state and redraw on changes | §1 | [x] |
| 23 | §23 | Per-user storage, file guard and read OOM | -- | [x] |
| 24 | §24 | Retain logical client size across monitor DPI moves | §1 | [x] |
| 25 | §25 | Live logical client resize for open top-level windows | §1 | [x] |
| 26 | §26 | Window client pointer-leave event | §1 | [x] |
| 27 | §27 | File test observers, disk-full and im_move OOM | §23 | [x] |
| 28 | §28 | Cancellable user window close callback | §1 | [x] |
| 29 | §29 | Native capture cancellation for open windows | §1, §26 | [x] |
| 30 | §30 | Atomic multi-file and directory publication | §23, §27 | [x] |
| 31 | §31 | Dark-mode native title bar | §1 | [x] |
| 32 | §32 | Private desktop test launcher | §1, §24 | [x] |
| 33 | §33 | Local private visual test page | §32, §31, D05 T01 §14 | [ ] |
| 34 | §34 | Mouse buttons, held mask and double-click | §1, §29 | [x] |
| 35 | §35 | CI-only real keyboard and mouse input tests | §32, §33 | [ ] |

## 1. Several windows and pop-up windows

> **Started:** 2026-12-11T14:55Z

Menus, tooltips and dialogs leave their window, so the layer runs more than one.

**Corrected 2026-12-11 (plan review):** Folded all 11 Astra plan-review findings into the build order below: register `src/popup.c` in `_im_sdk_win_sources` (`cmake/ImpossibleSDK.cmake`) and hand-linked fixtures; defer window teardown when `im_window_close` is called inside `paint`/`event`/`tick`; give pop-ups `paint`/`event`/`on_dismiss` callbacks and owner-bound generational handles; keep per-window draw failure isolated from shared-loop termination; read destination-monitor DPI via `GetDpiForWindow` on the positioned hidden pop-up under `PerMonitorV2` (zero `shcore.dll` dependency); specify exact screen-pixel/client-DIP placement, oversized work-area clamping, and resize/move/focus/close dismissal; gate v4 `im_host` callbacks strictly by version and size; promote `gdi32!DeleteObject` from Tier 5 to Tier 1 and test each new import individually; verify observable min-client-size, native state read-back, `WM_NCHITTEST` custom title-bar strip, and `HICON` replacement/clear/leak-free ownership; and assign distinct `im_window_error` codes with post-allocation rollback + retry testing.

**Phase:** 2
**Needs:** windows-host, display-session
**Surface:** no

**Build order:**

1. Update `abi/tiers.json` Tier 1 (`functions`: `user32.dll` `ClientToScreen`, `CreateIconIndirect`, `DestroyIcon`, `GetActiveWindow`, `GetWindow`, `MonitorFromPoint`, `MonitorFromRect`, `SendMessageW`; `gdi32.dll` `CreateBitmap`, and promote `DeleteObject` from Tier 5 to Tier 1; zero `shcore.dll` dependency because `PerMonitorV2` provides destination-monitor DPI via already-allowed `GetDpiForWindow`), register `src/popup.c` in `_im_sdk_win_sources` (`cmake/ImpossibleSDK.cmake`) and `parts.json` `windows_layer`, register `ui/popup.c` in `parts.json` `ui`, and update hand-linked fixtures (`tests/test_boundary.py`, `tests/test_ui.py`) and `tests/fixtures/header_cxx.cpp`. Done when: `tools/check_parts.py` passes and each new Tier 1 import is individually refused at Tier 0 and accepted at Tier 1.
2. Extend `include/impossible/window.h` and `src/window.c` for multi-window lifecycle on one thread (`im_window_open`, `im_window_close`, `im_window_run_loop`, `im_window_open_count`, keeping `im_window_run` as a compatible one-window wrapper so `samples/window/main.c`, `docs/guide/first-window.md`, `docs/guide/drawing.md`, and `tests/fixtures/reopen.c` stay intact), callback-reentrant close (`dispatch_depth` defers `DestroyWindow` + `HeapFree(state)` + `VirtualFree(buffer)` until `paint`/`event`/`tick` unwinds), isolated per-window draw failure (never posting thread-wide quit while siblings run; `im_window_run_loop` returns `false` on empty/nested/`GetMessageW < 0`/non-zero external quit and only posts quit when the last open window closes while in the loop), distinct named errors (`im_window_error`, `im_window_error_name`, `im_window_last_error`, `window->last_error` cleared on open/close, distinct codes for null window, invalid size, missing paint, already open, class register, OOM, create failed, draw failed, not open, owner not open, loop active), and observable per-window frame controls (`min_width`/`min_height` client DIPs converted to outer tracking size in `WM_GETMINMAXINFO`, `im_window_set_state`/`im_window_get_state` reading native `WS_MINIMIZE`/`WS_MAXIMIZE`, `title_bar_height` via `WM_NCHITTEST` only upgrading `HTCLIENT` so resize borders/caption buttons/client input stay intact, and `im_window_set_icon_rgba` updating `ICON_SMALL`+`ICON_BIG` with `HICON` ownership, failure preservation, clear-to-default, and leak-free replacement). Done when: 100 simultaneous windows open/close cleanly, self-close in `paint`/`event` and draw failure in window A leave sibling B running, post-allocation creation failure rolls back and retries, and frame/icon checks pass.
3. Implement portable integer pop-up placement in `ui/popup.{h,c}` (zero floats, zero OS calls, zero libc; `im_popup_place` over arbitrary monitor arrays with negative origins, taskbar work areas, per-monitor DPI scales, round-to-nearest sizing, largest-overlap/nearest-center monitor selection, opposite-side flip, and oversized work-area clamping), native owned non-activating pop-ups in `src/popup.c` (`im_popup_open`/`im_popup_move`/`im_popup_close` with `paint`/`event`/`on_dismiss` callbacks, owner-bound generational `im_popup_handle` rejecting stale moves/closes, `WS_POPUP` + `WS_EX_NOACTIVATE | WS_EX_TOOLWINDOW`, hidden pre-position `GetDpiForWindow` destination-DPI query, `SW_SHOWNOACTIVATE`, `WM_MOUSEACTIVATE -> MA_NOACTIVATE`, and automatic dismissal on owner `WM_MOVE`, `WM_SIZE`, `WM_ACTIVATE(WA_INACTIVE)`, `WM_CLOSE`, or `WM_DESTROY`), and version/size-gated v4 `im_host` pop-up callbacks in `ui/host.{h,c}` and `src/host.c` (`IM_HOST_VERSION = 4u`, `popup_open`/`popup_move`/`popup_close` appended after `system_palette`, exact `im_host_require` names, safe zero-handle failure outputs, open refused when `popup_close` absent, per-window `im_host` context, and fake-host coverage in `tests/fixtures/test_host.c`), updating `docs/guide/first-window.md` and `docs/guide/drawing.md`. Done when: clicking inside a pop-up delivers pointer events to the pop-up while `GetActiveWindow()` stays the owner, stale handles cannot affect new pop-ups, owner move/resize/focus-loss/close dismisses every pop-up, `ui/popup.c` matches exact multi-monitor mixed-DPI rectangles, and `tools/site/build.py --check` passes.
4. Add `tests/fixtures/test_windows.c` (`test-windows` in `CMakeLists.txt`), extend `tests/fixtures/test_host.c` and `tests/fixtures/header_cxx.cpp`, and wire tests into `tests/test_boundary.py`, `tests/test_seed.py`, and `tests/test_ui.py` covering every requirement above plus planted reversions. Done when: `tools/check_parts.py`, `tools/site/build.py --check`, targeted suites, `bosun run -- python3 tools/build.py`, and CI `build.yml` exit 0.

- [x] Run any number of windows on one thread in `src/window.c`. Done when: opening and closing 100 windows leaves none behind. Cheaper substitute: one window.
- [x] Open an owned pop-up without taking focus in `src/popup.c`. Done when: the owner stays drawn active and the pop-up is above it. Cheaper substitute: a child area.
- [x] Add its functions to tier 1 in `abi/tiers.json` with what the OS must give. Done when: the import check passes and a lower tier is refused. Cheaper substitute: an unchecked call.
- [x] Place it by monitor work area and scale in `src/popup.c`. Done when: a pop-up at each edge of two monitors with different scales is whole. Cheaper substitute: the first monitor.
- [x] Close pop-ups when the owner moves, loses focus or closes, in `src/popup.c`. Done when: a recorded script leaves none. Cheaper substitute: a timer.
- [x] Report a window that could not be made in `include/impossible/window.h`. Done when: a planted failure reaches the program by name. Cheaper substitute: a silent return.
- [x] Give per-window minimum size, state, icon and title-bar area in `include/impossible/window.h`. Done when: snapping, maximising and restoring keep the content right. Cheaper substitute: a fixed frame.
- [x] Commit: `windows: several windows and pop-ups`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

> **Verified:** 2026-12-11 | §1 | 77ad08e7ef6cb7bf1b66c729b97982a0613057b5
> **Review:** `docs/reviews/d07-t01-s1.json`

## 2. Clipboard

> **Started:** 2026-12-11T20:35Z

Text, file lists and private formats, safely. Pictures are §16.

**Corrected 2026-12-11 (plan review):** Folded all 6 Opus 5.5 pre-plan checks and all 8 Astra plan-review findings into the build order below: (1) validate, register, allocate, fill and unlock both `HGLOBAL` blocks before `EmptyClipboard`, leaving the prior clipboard untouched on preparation failure, freeing only unowned handles on `SetClipboardData` failure, and returning distinct `IM_CLIPBOARD_ERR_PARTIAL` when the first format publishes and the second fails; (2) preserve every enumerated format ID in `im_clipboard_format_info` with a standard `CF_*` table, `GetClipboardFormatNameW`, deterministic `"Format #<id>"` fallback, and explicit `size_available` distinguishing unavailable non-memory/delayed-render sizes from 0-byte blocks; (3) document and test `im_host_clipboard_get_utf8` byte-length/NUL/exact/truncation/retry-after-replacement/empty-vs-absent/non-BMP 10M-character contract exchanged via temp file; (4) make `im_win_host_add_clipboard(struct im_host *host)` single-owner (deriving owner from `host->ctx`, validating `version >= 2 && size >= IM_HOST_V2_SIZE`, preserving all existing callbacks, falling back to a lazy `HWND_MESSAGE` helper window when unbound or closed); (5) route public `im_clipboard_get_files` through the strict `GlobalSize`-bounded `DROPFILES` validator supporting both `fWide=1` and `fWide=0` plus CI live malformed-block tests and bidirectional Windows PowerShell 5.1 `Set-Clipboard -Path` / `Get-Clipboard -Format FileDropList` tests; (6) test both short-hold recovery (~150 ms succeeds) and sustained-hold timeout (< 1 s returns `IM_CLIPBOARD_ERR_BUSY`) with explicit ready synchronization; (7) default `test-clipboard` to pure non-mutating mode runnable on Ubuntu and Windows, and gate `--live-clipboard` on explicit `IMPOSSIBLE_LIVE_CLIPBOARD=1` set only in hosted `windows-latest` CI; and (8) register each file alongside its creation and test a linked `im_win_host_add_clipboard` consumer accepted at Tier 2 and refused at Tier 1.

**Phase:** 2
**Needs:** windows-host, display-session
**Surface:** no

**Build order:**

1. Add the 5 missing Tier 2 functions to `abi/tiers.json` (`user32.dll`: `EnumClipboardFormats`, `GetClipboardFormatNameW`, `RegisterClipboardFormatW`; `kernel32.dll`: `GlobalSize`, `GlobalFree`), create `include/impossible/clipboard.h` and `src/clipboard.c`, and register them in the same step in `_im_sdk_win_sources` (`cmake/ImpossibleSDK.cmake`), `parts.json` `windows_layer`, and `tests/fixtures/header_cxx.cpp`, plus document the new public API in `docs/guide/` (and sync `README.md`). Implement pure UTF-8/UTF-16LE conversion, `CF_UNICODETEXT` validation, `DROPFILES` (`fWide=1` and `fWide=0`) bounds-checked parsing/building, standard `CF_*` format name lookup, owner-HWND (`im_window *` or lazy `HWND_MESSAGE`) management, bounded busy-clipboard retry (< 1 s -> `IM_CLIPBOARD_ERR_BUSY`), pre-empty preparation with `IM_CLIPBOARD_ERR_PARTIAL` handling, `im_clipboard_list_formats` with `size_available`, and Tier 2 `im_win_host_add_clipboard(struct im_host *)`. Done when: `tools/check_parts.py` and `tools/site/build.py --check` pass, Tier 1 host binaries stay Tier 1, and a linked `im_win_host_add_clipboard` consumer passes Tier 2 and is refused at Tier 1.
2. Create `tests/fixtures/test_clipboard.c` (defaulting to pure mode with 40 planted bad blocks, UTF-8/UTF-16LE edge cases, non-BMP 10M-char conversion, format-name mapping, and `im_win_host_add_clipboard` validation; plus `--live-clipboard` and `--hold-ms` modes for CI) and register `test-clipboard` (`CONSOLE TIER 2`) in `CMakeLists.txt`. Wire pure tests (executable on both Ubuntu and Windows without touching any desktop clipboard) into `tests/test_ui.py` and per-symbol + linked-consumer Tier 1/2 checks into `tests/test_seed.py`, and enable `IMPOSSIBLE_LIVE_CLIPBOARD=1` on `windows-latest` in `.github/workflows/build.yml` so CI runs and verifies every live OS clipboard scenario (0 to 10M-char cross-process round trip via `im_host_clipboard_get_utf8`/`set_utf8`, mixed-clipboard format enumeration including `CF_BITMAP`, bidirectional Windows PowerShell 5.1 file-list interop, live malformed `CF_HDROP` rejection + clipboard reopen, private+text fallback + partial-publication fault injection, and synchronized short-hold + sustained-hold busy-clipboard waits). Done when: targeted tests, `tools/check_parts.py`, `tools/site/build.py --check`, `bosun run -- python3 tools/build.py`, and CI `build.yml` exit 0.

- [x] Read and write Unicode text in `src/clipboard.c`. Done when: text of 0 to 10 million characters round trips with another program. Cheaper substitute: one size.
- [x] Keep every format another program offers readable by name and size in `src/clipboard.c`. Done when: the list equals the one Windows gives. Cheaper substitute: known formats.
- [x] Read and write file lists in `src/clipboard.c`. Done when: files copied in Explorer arrive with their paths. Cheaper substitute: text paths.
- [x] Offer a private format with a plain-text form beside it in `src/clipboard.c`. Done when: a program that knows neither receives the text. Cheaper substitute: one format.
- [x] Add its functions to tier 2 in `abi/tiers.json` with what the OS must give. Done when: the import check passes and a lower tier is refused. Cheaper substitute: an unchecked call.
- [x] Wait a bounded time for a busy clipboard in `src/clipboard.c`. Done when: a program holding it open gives a named error in under a second. Cheaper substitute: an endless loop.
- [x] Refuse sizes and offsets that do not fit in `src/clipboard.c`. Done when: a table of 40 planted bad blocks is refused. Cheaper substitute: trusting the block.
- [x] Commit: `windows: clipboard`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

> **Verified:** 2026-12-12 | §2 | c0be7fef7b69b85c54ea7423e4850c5e28107481
> **Review:** `docs/reviews/d07-t01-s2.json`

## 3. System appearance and user settings

> **Started:** 2026-12-12T00:43Z

Theme, accent, contrast, text size, reduced animation, caret rate, double-click time and scroll lines, read at start and followed while running.

**Corrected 2026-12-12 (plan review):** Folded all 10 GPT-6.3 Astra plan-review findings and all 6 Opus 5.5 advice points into the build order below: (1) connect `im_resources_scale_text_size` / `im_resources_apply_text_scale` end-to-end through `ui/tree.{h,c}`, `ui/text.{h,c}`, and `ui/paragraph.{h,c}` so effective font size drives measurement, wrapping, arrangement, and glyph drawing, invalidating layout on scale change and recomputing from original base `font_size` on return to 100% while leaving icons, padding, margins, and borders unscaled and honouring `IsTextScaleFactorEnabled`; (2) add a live WinUI comparison test `test_live_text_scale_layout_matches_winui` in `tests/test_live.py` (run by the `live` job of `build.yml`) comparing actual text rectangles, wrapping, and baselines at 100%, 125%, 150%, 175%, and 225% independently of display DPI, plus a planted wrong-scaling failure check; (3) update `samples/window/main.c` to render visible accent-coloured chrome, contrast-aware panel/border, and scalable text driven by `im_host_appearance` on startup and `IM_THEME_CHANGED`, and verify pixel change + restoration without reopening; (4) wire `reduced_animation` to `im_states_set_reduced_motion` and `im_transition_set_reduced_motion`, add live focused-caret rate refresh (`im_caret_blink_refresh_rate`), and translate `IM_THEME_CHANGED` to `IM_INPUT_APPEARANCE_CHANGED` in `src/host.c` (`im_win_event_to_input`); (5) specify exact startup defaults, absent-key fallbacks (`EnableTransparency=true`, `TextScaleFactor=100` clamped `100..225`), exceptional valid values (`GetCaretBlinkTime()==INFINITE -> UINT32_MAX` steady, `SPI_GETWHEELSCROLLLINES==WHEEL_PAGESCROLL -> UINT32_MAX`, `0 -> 0`), atomic last-complete-snapshot preservation and retry on transient read failures, and shared publication across `im_host_appearance`, `im_host_system_palette`, and `im_host_transparency_enabled`; (6) wire `double_click_ms` and `scroll_lines` into `ui/input.{h,c}` (`im_input_apply_appearance`, multi-click timing threshold, and wheel line/zero/page-scroll helper) with control-level wiring noted for `D05 T01 §2` and `§20`; (7) enforce full v5 `im_host` compatibility (`IM_HOST_VERSION=5u`, `IM_HOST_V5_SIZE`, exact-name `im_host_require("appearance")`, oversized v4 / truncated v5 / absent callback / NULL output refusals, safe defaults on missing/failed callback); (8) register `src/appearance.c` in `cmake/ImpossibleSDK.cmake`, `parts.json` `windows_layer`, `tests/fixtures/header_cxx.cpp`, and hand-linked `tests/test_boundary.py` fixtures, and migrate `tests/test_ui.py`'s direct `window.c` palette-sync harness to the new snapshot interface while keeping all fallback/retry/partial-damage assertions; (9) route `im_win_appearance_ops` through real Win32 decoding and `WM_SETTINGCHANGE`/`WM_SYSCOLORCHANGE`/`WM_DWMCOLORIZATIONCOLORCHANGED` dispatch, testing each setting independently, unchanged broadcasts, two open windows, cache visibility inside the callback, and reverse changes; and (10) add `GetCaretBlinkTime`, `GetDoubleClickTime`, and `SystemParametersInfoW` to Tier 1 `user32.dll` in `abi/tiers.json` with per-symbol Tier 0 refusal and Tier 1 acceptance tests in `tests/test_seed.py`.

**Phase:** 2
**Needs:** windows-host, display-session
**Surface:** no

**Build order:**

1. Add `GetCaretBlinkTime`, `GetDoubleClickTime`, and `SystemParametersInfoW` to Tier 1 `user32.dll` in `abi/tiers.json`. Define portable `im_appearance`, `im_appearance_defaults`, and `im_appearance_equal` in `ui/theme.h`; bump `IM_HOST_VERSION` to `5u` (`IM_HOST_V5_SIZE`, `appearance` callback, `im_host_appearance`, exact-name `im_host_require("appearance")`) in `ui/host.{h,c}`; add `im_resources_scale_text_size`, `im_resources_type_ramp_scaled`, `im_resources_apply_text_scale`, and `im_resources_apply_appearance` in `ui/resources.{h,c}`; add `text_scale_disabled` / `effective_font_size` and `IsTextScaleFactorEnabled` handling in `ui/tree.{h,c}`; connect scaled text styles in `ui/text.{h,c}` and `ui/paragraph.{h,c}`; add `im_caret_blink_refresh_rate` in `ui/caret.{h,c}`; and add `IM_INPUT_APPEARANCE_CHANGED` + `im_input_apply_appearance` (double-click threshold and wheel scroll-lines/zero/page-scroll helper) in `ui/input.{h,c}`. Done when: portable `ui/` compiles cleanly with zero OS/float/libc calls and text scaling 100..225 percent reaches measurement, wrapping, arrangement, and glyph drawing without scaling icons, padding, margins, or borders.
2. Create public Tier 1 `include/impossible/appearance.h` and `src/appearance.c` (registered in `cmake/ImpossibleSDK.cmake`, `parts.json` `windows_layer`, `tests/fixtures/header_cxx.cpp`, and `tests/test_boundary.py`), moving and extending `im_win_read_system_settings` into `im_win_read_appearance_with_ops` (`im_win_appearance_ops` seam in `src/window_state.h`), handling absent keys, clamping `100..225`, `INFINITE` caret blink, `WHEEL_PAGESCROLL`/0 scroll lines, and atomic snapshot preservation + retry. Update `src/window.c` (`sync_window_appearance` on open and on `WM_SETTINGCHANGE`/`WM_SYSCOLORCHANGE`/`WM_DWMCOLORIZATIONCOLORCHANGED`), wire `host->caret_blink_ms`, `host->appearance`, and `IM_THEME_CHANGED -> IM_INPUT_APPEARANCE_CHANGED` in `src/host.c` (sharing one published snapshot with `system_palette` and `transparency_enabled`), update `samples/window/main.c` to render accent, contrast, and scalable text live on startup and `IM_THEME_CHANGED`, and update `docs/guide/drawing.md` and `tests/test_parts.py` `want_hw`. Done when: `tools/header_check.py`, `tools/check_parts.py`, and `tools/site/build.py --check` pass, and each of the 3 new Tier 1 functions is individually refused at Tier 0 and accepted at Tier 1.
3. Extend `tests/fixtures/test_host.c` with fixed-value host defaults, v5 host compatibility/refusal tests, full `im_win_appearance_ops` native decoding + live `WM_SETTINGCHANGE`/`WM_SYSCOLORCHANGE`/`WM_DWMCOLORIZATIONCOLORCHANGED` dispatch tests (each setting independently, unchanged broadcast, two open windows, in-callback cache visibility, reverse change, transient failure + retry), reduced-animation and live focused-caret refresh tests, double-click timing and scroll-lines tests, text-scale 100..225 percent repeated-change/opt-out/icon-unchanged tests, and live sample pixel-change + restoration test; migrate `tests/test_ui.py`'s direct `window.c` palette-sync harness; add per-symbol Tier 0/1 checks in `tests/test_seed.py`; and add `test_live_text_scale_layout_matches_winui` in `tests/test_live.py` with a planted wrong-scaling failure check. Done when: targeted tests, mutation check, `bosun run -- python3 tools/build.py`, and CI `build.yml` (including `live`) exit 0.

- [x] Read each value in `src/appearance.c`. Done when: a table of changed settings reads back equal. Cheaper substitute: defaults.
- [x] Follow changes while running in `src/appearance.c`. Done when: switching theme, accent, contrast and scale in Windows restyles the sample without a restart. Cheaper substitute: at start only.
- [x] Apply the text size setting in `ui/resources.c`. Done when: 100 to 225 percent match real WinUI's layout. Cheaper substitute: a scale of everything.
- [x] Add the functions to `abi/tiers.json`. Done when: a tier 0 program that uses one is refused. Cheaper substitute: an unchecked call.
- [x] Give fixed values to tests in `tests/fixtures/test_host.c`. Done when: no test depends on the machine's settings. Cheaper substitute: the machine.
- [x] Commit: `windows: appearance and user settings`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

> **Verified:** 2026-12-12 | §3 | 73002f737636214114ee5ed697983fdd5c8e1af1
> **Review:** `docs/reviews/d07-t01-s3.json`

## 4. Touch, pen and touchpad

Contacts, pressure and precise scrolling reach the engine as one kind of event.

**Phase:** 2
**Needs:** windows-host, display-session
**Surface:** no

**Build order:**

1. Write `abi/tiers.json` with its first item. Done when: the first item below passes.
2. Cover it in `tests/test_ui.py`. Done when: the checks fail on a planted fault.

- [x] Add `GetPointerType`, `GetPointerInfo`, `GetPointerTouchInfo` and `GetPointerPenInfo` to tier 1 in `abi/tiers.json` with what the OS must give, and register `src/pointer.c` and `ui/gesture.c` in `cmake/ImpossibleSDK.cmake`, `parts.json` and explicit boundary compile lists. Done when: a tier 1 consumer using those imports passes the import check and tier 0 refuses specifically those imports. Cheaper substitute: an unchecked call.
- [x] Receive pointer messages for touch and pen in `src/pointer.c`, wired into both `src/window.c` and `src/popup.c` (returning 0 on handled `WM_POINTER*` to prevent duplicate mouse synthesis, with injectable `im_win_pointer_ops` portable fake). Done when: a recorded two-finger script gives the events real WinUI gives across windows and pop-ups. Cheaper substitute: mouse messages.
- [x] Carry contact id, device kind (mouse/touch/pen), validity mask, pressure, tilt, eraser/barrel/inverted flags and timestamps append-only in `include/impossible/window.h` and `ui/input.h`, translated through `im_win_event_to_input` (gracefully zeroing unavailable pen fields without dropping contacts). Done when: a planted pen script reads back equal at the receiving control. Cheaper substitute: position only.
- [x] Read high-resolution vertical and horizontal wheel and touchpad distances in `src/pointer.c` and accumulate signed fractional distances in `ui/input.c` (honouring direction reversals, `scroll_lines == 0`, and page-scroll). Done when: small steps produce smooth intermediate increments that add up to the same distance as whole detents. Cheaper substitute: whole lines.
- [x] Recognise tap, double tap, hold (with host-scheduled deadline timer), drag and pinch in `ui/gesture.c`, arbitrated with `im_input_router` so consumed hold/drag/pinch suppress ordinary clicks. Done when: recorded scripts give real WinUI's gestures and times in `tests/test_live.py`. Cheaper substitute: tap only.
- [x] Run scroll inertia and its over-scroll bounce in `ui/gesture.c` driven by host frame callbacks with bounds, interruption on fresh input and clean settle. Done when: positions at 10 instants agree with real WinUI within 2 units in `tests/test_live.py`. Cheaper substitute: stopping at once.
- [x] Cancel a contact cleanly when the system takes it (`POINTER_MESSAGE_FLAG_CANCELED` on update or up, `WM_POINTERCAPTURECHANGED`, or target removal), in `src/pointer.c`, `ui/input.c` and `ui/gesture.c`, preserving any other simultaneous contact. Done when: no control stays pressed, no late click/hold/inertia fires, and the remaining contact and next interaction work. Cheaper substitute: waiting for up.
- [x] Commit: `windows: touch, pen and touchpad`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

> **Verified:** 2026-12-16 | §4 | a751f93bc3d43b771836a5b61d492ba11656c749
> **Review:** `docs/reviews/d07-t01-s4.json`

## 5. Input methods

Japanese, Chinese, Korean and other text that is composed before it is entered.

**Phase:** 3
**Needs:** windows-host, display-session
**Surface:** no

**Build order:**

1. Write `src/ime.c` with its first item. Done when: the first item below passes.
2. Cover it in `tests/test_ui.py`. Done when: the checks fail on a planted fault.

- [ ] Receive composition text, its clauses and its cursor in `src/ime.c`. Done when: recorded Japanese, Chinese and Korean sessions give the text the user committed. Cheaper substitute: committed text only.
- [ ] Draw composition underlines inline in `ui/controls/textbox.c`. Done when: frames match real WinUI for each clause kind. Cheaper substitute: a separate box.
- [ ] Place the candidate window at the caret in `src/ime.c`. Done when: it follows scrolling, scaling and moving. Cheaper substitute: a corner.
- [ ] Reconvert a selection and cancel a composition in `src/ime.c`. Done when: the text returns exactly. Cheaper substitute: losing it.
- [ ] Turn it off for password boxes in `src/ime.c`. Done when: no composition starts there. Cheaper substitute: on always.
- [ ] Add the functions to `abi/tiers.json` with what the OS must give. Done when: the import check passes at tier 1. Cheaper substitute: an unchecked call.
- [ ] Commit: `windows: input methods`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

## 6. Dropping into a window

Files and text dropped from other programs, with the effect shown while dragging.

**Phase:** 3
**Needs:** windows-host, display-session
**Surface:** no

**Build order:**

1. Write `src/drop.c` with its first item. Done when: the first item below passes.
2. Cover it in `tests/test_ui.py`. Done when: the checks fail on a planted fault.

- [ ] Accept dropped files in `src/drop.c`. Done when: 1,000 files with long names arrive whole. Cheaper substitute: the first file.
- [ ] Add the OLE start, drop target and data functions to tier 2 in `abi/tiers.json` with what the OS must give. Done when: a tier 1 program that uses one is refused. Cheaper substitute: an unchecked call.
- [ ] Accept dropped text through an OLE drop target written in C in `src/drop.c`. Done when: text from another program arrives. Cheaper substitute: files only.
- [ ] Route enter, over, leave and drop to elements in `ui/drop.c`. Done when: the element under the pointer decides the effect. Cheaper substitute: the window decides.
- [ ] Refuse what no element accepts in `ui/drop.c`. Done when: the pointer shows it and nothing changes. Cheaper substitute: ignoring it later.
- [ ] Scroll lists while dragging at their edge in `ui/drop.c`. Done when: a script reaches the last row. Cheaper substitute: no scrolling.
- [ ] Commit: `windows: dropping into a window`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

## 7. Dragging out of a window

Dragging elements inside a program and out to others.

**Phase:** 3
**Needs:** windows-host, display-session
**Surface:** no

**Build order:**

1. Write `ui/drag.c` with its first item. Done when: the first item below passes.
2. Cover it in `tests/test_ui.py`. Done when: the checks fail on a planted fault.

- [ ] Start a drag after the system distance in `ui/drag.c`. Done when: smaller moves stay clicks. Cheaper substitute: any move.
- [ ] Draw the dragged element and its effect text in `ui/drag.c`. Done when: frames match real WinUI's drag visual. Cheaper substitute: a cursor.
- [ ] Offer files and text through an OLE data object written in C in `src/drag.c`. Done when: Explorer and Notepad receive them. Cheaper substitute: inside only.
- [ ] Render the data when it is asked for in `src/drag.c`. Done when: a file of 1 GB is not read before the drop. Cheaper substitute: reading first.
- [ ] Cancel with Escape and on a lost window in `src/drag.c`. Done when: nothing is moved and no object stays. Cheaper substitute: a half move.
- [ ] Add the OLE drag source functions to `abi/tiers.json` at tier 2 with what the OS must give. Done when: a tier 1 program that uses one is refused. Cheaper substitute: an unchecked call.
- [ ] Commit: `windows: dragging out of a window`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

## 8. Screen reader bridge

UI Automation providers, written in C over the engine's own automation peers, so that Narrator and other tools read every control.

**Phase:** 3
**Needs:** windows-host, display-session
**Surface:** no
**Requested-by:** `impossible/calculator` `1797449013595087-eab635`, blocked since 2026-12-16 (Calculator Standard `D01 T01 §3`: native UI Automation provider in `src/uia.c` for accessible role, enabled state, focus, value and invocation)

**Build order:**

1. Write `src/uia.c` with its first item. Done when: the first item below passes.
2. Cover it in `tests/test_ui.py`. Done when: the checks fail on a planted fault.

- [ ] Return the window's root provider in `src/uia.c`. Done when: Inspect shows the tree of the gallery. Cheaper substitute: a title.
- [ ] Give fragments, rectangles, hit tests and focus in `src/uia_fragment.c`. Done when: the dump equals the peers' tree. Cheaper substitute: a flat list.
- [ ] Give the Invoke, Toggle, Value, RangeValue, ExpandCollapse, Selection, SelectionItem, Scroll, ScrollItem, Grid, GridItem, Table, TableItem, ItemContainer, VirtualizedItem, Drag, DropTarget, Window and Transform patterns in `src/uia_patterns.c`. Done when: a Windows client works a fixture of every pattern, a table cell's row, column and header among them. Cheaper substitute: Invoke only.
- [ ] Raise property, structure, focus and notification events in `src/uia_events.c`. Done when: a listening client receives each exactly once. Cheaper substitute: none.
- [ ] Survive a client that keeps an element after its window closes, in `src/uia.c`. Done when: 1,000 random closings give the documented error and no crash. Cheaper substitute: freeing at once.
- [ ] Cost nothing while no client listens, in `src/uia.c`. Done when: the idle program makes no provider. Cheaper substitute: always.
- [ ] Add the functions to `abi/tiers.json` at tier 1 with what the OS must give. Done when: the import check passes. Cheaper substitute: an unchecked call.
- [ ] Commit: `windows: the screen reader bridge`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

## 9. Screen reader text

Reading, moving and selecting in text by screen reader.

**Phase:** 3
**Needs:** windows-host, display-session
**Surface:** no

**Build order:**

1. Write `src/uia_text.c` with its first item. Done when: the first item below passes.
2. Cover it in `tests/test_ui.py`. Done when: the checks fail on a planted fault.

- [ ] Give the Text and Text2 patterns in `src/uia_text.c`. Done when: a client reads by character, word, line, paragraph and document. Cheaper substitute: whole text.
- [ ] Give attributes (font, size, weight, colour, link, spelling error) in `src/uia_text.c`. Done when: a table of 30 runs reads back equal. Cheaper substitute: none.
- [ ] Give rectangles and selection, both ways, in `src/uia_text.c`. Done when: a client's selection shows and the user's is read. Cheaper substitute: reading only.
- [ ] Tell typed and composed text as it changes in `src/uia_text.c`. Done when: Narrator's event log equals the one for a WinUI text box. Cheaper substitute: a whole-text event.
- [ ] Hide password text in `src/uia_text.c`. Done when: no pattern returns it. Cheaper substitute: masking on screen only.
- [ ] Commit: `windows: screen reader text`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

## 10. Worker threads

Work off the window thread, with results posted back and a clean stop.

**Phase:** 3
**Needs:** windows-host
**Surface:** no
**Requested-by:** `impossible/isotone` (`1796044187853684-d1e898`, UI message post to the window's thread; threads and locks shipped in `D07 T01 §17` `bc7940b`)

**Build order:**

1. Write `abi/tiers.json` with its first item. Done when: the first item below passes.
2. Cover it in `tests/test_worker.py`. Done when: the checks fail on a planted fault.

- [ ] Add its functions to tier 1 in `abi/tiers.json` with what the OS must give. Done when: the import check passes and a lower tier is refused. Cheaper substitute: an unchecked call.
- [ ] Start, stop and wait for workers in `src/worker.c`. Done when: 1,000 starts and stops leave no thread. Cheaper substitute: a thread per call.
- [ ] Post a result to the window's thread in order in `src/worker.c`. Done when: 100,000 posts from eight threads arrive once each. Cheaper substitute: a shared variable.
- [ ] Cancel at any moment in `src/worker.c`. Done when: random cancels leave no lock, memory or thread. Cheaper substitute: waiting for the end.
- [ ] Drop results for a closed window in `src/worker.c`. Done when: closing during work never calls a freed window. Cheaper substitute: a flag.
- [ ] Guard runtime DLL loaders in `src/host.c` (`resolve_reg_get_value` and `win_thread_uses_turkic_casing`) with a single-run initializer so concurrent first-use calls load each library once (P3 filed from `D01 T01 §6` Reconciliation 5; publication is already race-free). Done when: concurrent first-use loads the DLL once. Cheaper substitute: per-thread redundant `LoadLibraryW`.
- [ ] Test under a thread checker in `tests/test_worker.py`. Done when: a native build with thread checking finds nothing. Cheaper substitute: one run.
- [ ] Commit: `windows: worker threads`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

## 11. Watching files

Know when a file or folder changes.

**Phase:** 3
**Needs:** windows-host
**Surface:** no

**Build order:**

1. Write `abi/tiers.json` with its first item. Done when: the first item below passes.
2. Cover it in `tests/test_ui.py`. Done when: the checks fail on a planted fault.

- [ ] Add its functions to tier 2 in `abi/tiers.json` with what the OS must give. Done when: the import check passes and a lower tier is refused. Cheaper substitute: an unchecked call.
- [ ] Watch a folder with and without its children in `src/watch.c`. Done when: 10,000 random changes are all told or an overflow is told. Cheaper substitute: a timer.
- [ ] Join rapid changes in `src/watch.c`. Done when: one save by each of five editors gives one change. Cheaper substitute: every event.
- [ ] Recover when the folder goes away and returns in `src/watch.c`. Done when: removing a drive gives a named state. Cheaper substitute: silence.
- [ ] Stop at once in `src/watch.c`. Done when: closing leaves no handle. Cheaper substitute: at exit.
- [ ] Commit: `windows: watching files`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

## 12. Sound playback

Sound out through tier 3 with steady buffers.

**Phase:** 4
**Needs:** windows-host
**Surface:** no

**Build order:**

1. Write `abi/tiers.json` with its first item. Done when: the first item below passes.
2. Cover it in `tests/test_ui.py`. Done when: the checks fail on a planted fault.

- [ ] Add its functions to tier 3 in `abi/tiers.json` with what the OS must give. Done when: the import check passes and a lower tier is refused. Cheaper substitute: an unchecked call.
- [ ] Open a device and format, or name why not, in `src/sound_out.c`. Done when: no device, a busy one and a bad format are told apart. Cheaper substitute: one error.
- [ ] Feed buffers from a callback in `src/sound_out.c`. Done when: a 10 minute sine recorded through a loop has no gap. Cheaper substitute: blocking writes.
- [ ] Pause, resume, stop and seek in `src/sound_out.c`. Done when: positions stay within 10 ms of the clock. Cheaper substitute: restarting.
- [ ] Mix several sources with volume in fixed point in `parts/mix/mix.c`. Done when: the sum equals exact arithmetic with saturation. Cheaper substitute: one source.
- [ ] Change rate in `parts/mix/resample.c`. Done when: noise stays under minus 90 dB for a sweep. Cheaper substitute: nearest sample.
- [ ] Follow a device that is removed in `src/sound_out.c`. Done when: playing goes on with the next one or stops with a name. Cheaper substitute: a hang.
- [ ] Commit: `windows: sound playback`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

## 13. Sound recording

Sound in through tier 3.

**Phase:** 4
**Needs:** windows-host, display-session
**Surface:** no

**Build order:**

1. Write `src/sound_in.c` with its first item. Done when: the first item below passes.
2. Cover it in `tests/test_ui.py`. Done when: the checks fail on a planted fault.

- [ ] Open a device and format, or name why not, in `src/sound_in.c`. Done when: no device and a refused permission are told apart. Cheaper substitute: one error.
- [ ] Deliver buffers in order in `src/sound_in.c`. Done when: 10 minutes have no gap or repeat. Cheaper substitute: best effort.
- [ ] Give levels while recording in `parts/mix/level.c`. Done when: a known tone reads its exact peak. Cheaper substitute: a moving average.
- [ ] Stop without losing the last buffer in `src/sound_in.c`. Done when: the recorded length equals the time within one buffer. Cheaper substitute: dropping it.
- [ ] Commit: `windows: sound recording`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

## 14. Program settings

Where each program keeps its settings, with one safe way to write them.

**Phase:** 4
**Needs:** windows-host
**Surface:** no

**Build order:**

1. Write `src/settings.c` with its first item. Done when: the first item below passes.
2. Cover it in `tests/test_ui.py`. Done when: the checks fail on a planted fault.

- [ ] Find the program's own folder in `src/settings.c`. Done when: two programs never share one. Cheaper substitute: beside the program.
- [ ] Read and write typed values with defaults in `src/settings.c`. Done when: every type and an unknown key survive a round trip. Cheaper substitute: text only.
- [ ] Replace the file safely in `src/settings.c`. Done when: killing the program at any moment leaves the old or the new file. Cheaper substitute: writing in place.
- [ ] Set a damaged file aside and start in `src/settings.c`. Done when: every cut-off prefix starts cleanly and the old file is kept. Cheaper substitute: deleting it.
- [ ] Move settings between versions in `src/settings.c`. Done when: a file of each older version loads. Cheaper substitute: starting over.
- [ ] Let two running copies agree in `src/settings.c`. Done when: both copies' changes to different keys remain. Cheaper substitute: the last writer wins.
- [ ] Commit: `windows: program settings`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

## 15. Starting programs and opening links

Open a file, a folder or a link with the user's own program, and start a program with arguments.

**Phase:** 4
**Needs:** windows-host
**Surface:** no

**Build order:**

1. Write `src/launch.c` with its first item. Done when: the first item below passes.
2. Cover it in `tests/test_ui.py`. Done when: the checks fail on a planted fault.

- [ ] Open `https`, `mailto` and files by the user's choice in `src/launch.c`. Done when: each opens and a refused scheme is named. Cheaper substitute: any text.
- [ ] Refuse schemes outside the program's list in `src/launch.c`. Done when: a table of 40 hostile links starts nothing. Cheaper substitute: passing it on.
- [ ] Start a program with arguments quoted exactly in `src/launch.c`. Done when: 10,000 random argument lists arrive equal. Cheaper substitute: joining with spaces.
- [ ] Add its functions to tier 2 in `abi/tiers.json` with what the OS must give. Done when: the import check passes and a lower tier is refused. Cheaper substitute: an unchecked call.
- [ ] Read its output and end, with a time limit, in `src/launch.c`. Done when: a program that never ends is stopped with its children. Cheaper substitute: waiting.
- [ ] Give the opened file to a running copy of the program in `src/instance.c`. Done when: opening a second file shows it in the first window. Cheaper substitute: a second copy always.
- [ ] Commit: `windows: starting programs and links`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

## 16. Pictures on the clipboard and in drags

Pictures between programs, through the SDK's own readers and writers.

**Phase:** 4
**Needs:** windows-host, display-session
**Surface:** no

**Build order:**

1. Write `src/clipboard_picture.c` with its first item. Done when: the first item below passes.
2. Cover it in `tests/test_ui.py`. Done when: the checks fail on a planted fault.

- [ ] Write PNG and bitmap forms in `src/clipboard_picture.c`. Done when: Paint and a browser receive the pixels, transparency where they keep it. Cheaper substitute: a bitmap.
- [ ] Read PNG and every bitmap form Windows gives in `src/clipboard_picture.c`. Done when: 40 recorded blocks give the right pixels. Cheaper substitute: one.
- [ ] Refuse a picture beyond the caller's limit or with wrong sizes in `src/clipboard_picture.c`. Done when: planted blocks are refused before any allocation. Cheaper substitute: trusting the header.
- [ ] Take and give pictures in drags in `src/drag_picture.c`. Done when: another program receives one and gives one. Cheaper substitute: the clipboard only.
- [ ] Make the bytes only when they are asked for in `src/clipboard_picture.c`. Done when: copying a 100 megapixel picture returns at once. Cheaper substitute: at copying.
- [ ] Commit: `windows: pictures on the clipboard and in drags`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

## 17. Threads and locks for C programs

> **Started:** 2026-12-06T14:44Z

**Corrected 2026-12-06:** re-planned with `todo-graph.py replan`; the build first began at 2026-12-05T23:13Z; its review chain is kept as `docs/reviews/07-windows/D07-T01-s17-chain1.md`.

A C program, and a toolkit such as Isotone's `isotone::core::Tasks`, needs threads, locks, condition variables, one-time initialisation, thread-local keys and clocks from the SDK's base, without a Windows header. Today they exist only inside the `cxx` part (`parts/cxx/threading.c`, `D09 T01 §4`), behind libc++'s private names, and that file calls 20 Windows functions itself. This section moves every native call into base behind a public C interface and makes the `cxx` part a client with no Windows import, so there is one implementation. Requested by Isotone (`D01 T18 §1`, Heliograph `1796044187853684-d1e898`); the post to the window's thread is `§10`.

**Corrected 2026-12-05:** the plan review (`docs/reviews/07-windows/D07-T01-s17-chain1.md`) found the first draft left the library wiring, the adapter's Windows access, object lifetimes, thread ownership, the synchronization proofs, the timeout contract, the moved `cxx` tests, the Linux proof pass and the fake unowned. The items below now specify each.

**Contract (defaults, industry standard; changing one later is an interface break):**

- Results are `im_status` values from `include/impossible/thread.h`: `IM_STATUS_OK` (0), `IM_ERR_NO_MEMORY`, `IM_ERR_NO_RESOURCES` (the system refused a thread or exhausted TLS keys), `IM_ERR_TIMEOUT`, `IM_ERR_NOT_OWNER`, `IM_ERR_BUSY` (destroying a held mutex), `IM_ERR_DEADLOCK` (self-join), `IM_ERR_INVALID` (an empty or consumed handle, a null argument). No function aborts.
- `im_mutex`, `im_cond` and `im_once` are caller-owned structs of opaque `uintptr_t` words with static initialisers `IM_MUTEX_INIT`, `IM_COND_INIT` and `IM_ONCE_INIT`; no native value is visible and no `void *` is stored. `im_mutex_destroy` and `im_cond_destroy` are legal only with no owner and no waiter, free what the backend allocated lazily, and leave the object equal to its initialiser so it may be used again. An object is not copied or moved after first use.
- A mutex is not recursive; unlocking or waiting with a mutex the caller does not hold returns `IM_ERR_NOT_OWNER` and changes nothing.
- `im_cond_wait_ms` takes a relative timeout in milliseconds on a monotonic clock, `0` meaning poll and `IM_WAIT_FOREVER` (`UINT32_MAX`) meaning no timeout; any finite value up to `UINT32_MAX - 1` waits at least that long when returning `IM_ERR_TIMEOUT`, split into steps so it never becomes an infinite wait. It returns with the mutex held when the caller held it on entry (verified by a foreign wait leaving the original owner able to unlock). libc++'s absolute wall-clock deadline stays in the `cxx` adapter, which converts it and rechecks the wall clock.
- `im_thread_start` returns an owned `struct im_thread *` with single-owner exclusive-access semantics: `im_thread_join` and `im_thread_detach` require exclusive access, consume the handle, set the caller's pointer to `NULL`, and invalidate any alias; repeated consumption through the cleared owner variable or `NULL` returns `IM_ERR_INVALID`. The callback's `IM_CONTEXT void *` belongs to the caller and must live until the callback returns. A failed start returns `IM_ERR_NO_MEMORY` (control block) or `IM_ERR_NO_RESOURCES` (system thread) and leaks nothing; joining the calling thread returns `IM_ERR_DEADLOCK`; a failed system wait or close keeps the handle owned so the call can be retried.
- Base also gives `im_thread_id` (a non-zero 64-bit process-unique number that is never reused for every SDK-started thread via `im_thread_start` and for every host-created thread while FLS is available; on Windows Tier 0, identity and TLS slots are backed by FLS so a host that switches Windows fibers on one OS thread observes per-fiber FLS state; under Tier 0 with no `OpenThread`, `GetThreadTimes`, or PE static `.tls`, host-created threads calling `im_thread_id` during FLS exhaustion use a zero-allocation static 256-slot fallback table keyed by `(native_tid, TEB StackBase)` with no heap leak, while an exited host thread's slot can match a later host thread reusing both native TID and stack base, and overflow beyond 256 slots uses a high-bit native TID that can change on FLS recovery or match another overflow caller reusing that native TID on any stack, all documented in `include/impossible/thread.h` and on the site reference; mutex ownership in `im_mutex` and libc++ `recursive_mutex` uses live native thread identity via `im_os_mutex_owner_id` and `__im_mutex_is_owned` and never depends on FLS or `im_thread_id`, verified across FLS exhaustion and recovery), `im_thread_yield`, `im_thread_sleep_ms`, process-lifetime thread-local keys with a destructor run at thread exit (`im_tls_create`, `im_tls_get`, `im_tls_set`, no destroy operation so components create once and reuse, returning `IM_ERR_NO_RESOURCES` when exhausted, tested on both backends), `im_clock_monotonic_ns` (arbitrary monotonic origin), and `im_clock_wall_ns` (the only clock using the 1970 UTC Unix epoch, verified against an independent host wall-clock reading within 60 s), because libc++ needs each of them.
- The fake for this service (the file's Outcome) is the POSIX backend moved from `parts/cxx/threading.c`: it runs the same public interface on Linux under the thread checker with no Windows, and it gives tests a one-shot `fail_create` hook so the first start fails with zero leaks and the second succeeds without manual reset.

**Phase:** 3
**Needs:** windows-host
**Surface:** no

**Build order:**

1. Write `include/impossible/thread.h` and `src/thread.c`, and build them into `ImpossibleSDK`. Done when: a C program and a C++23 program link against base alone and call every function.
2. Move the `cxx` part onto it. Done when: the `D09 T01 §4` behaviour tests pass and `parts/cxx/threading.c` has no Windows import and no Windows-layer exemption.
3. Prove the public interface in `tests/test_thread.py`, on Windows and under the thread checker on Linux. Done when: each planted fault below fails its test.

- [x] Declare the contract above in `include/impossible/thread.h` with a comment on every function and type, no Windows type and every untyped pointer marked. Done when: `tools/header_check.py` passes and the header compiles as C23 and C++23 with C linkage. Cheaper substitute: exposing `parts/cxx/threading_abi.h`.
- [x] Move the OS backend of `parts/cxx/threading.c` (its tier 0 Windows calls and its POSIX host) into `src/thread.c` and implement the public functions on it, adding no function to `abi/tiers.json`. Done when: `tools/check_imports.py --tier 0` accepts a C program that uses every function. Cheaper substitute: a new tier.
- [x] Add `src/thread.c` to `_im_sdk_win_sources` of `ImpossibleSDK` in `cmake/ImpossibleSDK.cmake` and to `windows_layer` in `parts.json`. Done when: a C fixture and a C++23 fixture that do not compile `src/thread.c` themselves link against `ImpossibleSDK` and run, and `python3 tools/check_parts.py` passes. Cheaper substitute: compiling the source into each fixture.
- [x] Rebuild `parts/cxx/threading.c` as an adapter over the public functions: libc++'s mutex, recursive mutex (owner and depth over `im_mutex`), condition variable (absolute deadline converted, wall clock rechecked), once, thread, thread id, sleep, yield and TLS keys. Done when: `nm` shows `parts/cxx/threading.c` and `parts/cxx/tls.c` import no `__imp_im$` symbol and every undefined symbol they keep is a base function. Cheaper substitute: delegating locks only.
- [x] Remove `parts/cxx/threading.c` from `windows_layer` in `parts.json`, from the `-include im_private.h` sources and `ImpossibleWinImports` link in `cmake/ImpossibleSDK.cmake`, and from the allowed set in `tools/check_parts.py`, which accepts the base thread symbols instead. Done when: `tests/test_seed.py`'s Windows-layer list drops it and a planted Windows call in it fails `python3 tools/check_parts.py`. Cheaper substitute: keeping the exemption.
- [x] Move the `D09 T01 §4` tests in `tests/test_parts.py` to the new owner: compile `src/thread.c` with the adapter, plant the foreign-unlock mutation in `src/thread.c`, and add `include/impossible/thread.h` and `src/thread.c` to the checker cache inputs in `tools/check_parts.py`. Done when: every behaviour assertion of those tests is kept and the mutation still fails them. Cheaper substitute: deleting the moved assertions.
- [x] Test `im_mutex` through the public interface in `tests/fixtures/thread_test.c`: try-lock succeeds when free and fails under contention, a foreign unlock returns `IM_ERR_NOT_OWNER`, and eight threads doing 100,000 lock rounds give the counted total. Done when: making `im_mutex_unlock` a no-op fails the test within its watchdog. Cheaper substitute: one thread.
- [x] Test `im_cond` in `tests/fixtures/thread_test.c`: a predicate wait releases and retakes the mutex, a signal wakes a worker known to be waiting, a broadcast wakes all eight waiting workers, and waiting without the mutex returns `IM_ERR_NOT_OWNER`. Done when: replacing broadcast with one signal fails the test. Cheaper substitute: counting totals only.
- [x] Test timed waits in `tests/fixtures/thread_test.c` with the backend's clock hook: a 10 ms wait times out after at least 10 ms of monotonic time, an early signal returns `IM_STATUS_OK`, a zero wait polls, the mutex is held on every return, and a `UINT32_MAX - 1` wait is split into steps, not made infinite. Done when: a wait that returns `IM_ERR_TIMEOUT` at once fails the test. Cheaper substitute: one sleep.
- [x] Test `im_once` in `tests/fixtures/thread_test.c`: eight threads racing see its routine run once and all observe the value it published. Done when: a once that runs the routine twice fails the test. Cheaper substitute: one caller.
- [x] Test thread ownership in `tests/fixtures/thread_test.c`: detach while the callback still runs, join after it finished, a consumed handle refused, self-join refused, an injected start failure leaking nothing, and 1,000 start and join cycles leaving no handle or control block. Done when: a join that does not free the control block fails the allocation count. Cheaper substitute: start and join only.
- [x] Test destroy and reuse in `tests/fixtures/thread_test.c`: a mutex and condition variable created, used, destroyed and used again from their initialisers, and `im_tls_create` destructors running at thread exit. Done when: a destroy that leaves lazily allocated memory fails the allocation count. Cheaper substitute: never destroying.
- [x] Run the fixture on Windows in `tests/test_thread.py`, and natively on Linux under ThreadSanitizer, registered in the Linux pass of `tools/prove.py`. Done when: the thread checker reports nothing, the test asserts it ran instrumented, and the mutation runs stop their whole process group at a watchdog and report which step stalled. Cheaper substitute: one run on Windows.
- [x] Document the header on the site's API reference through `tools/site/build.py`. Done when: every function in `include/impossible/thread.h` is listed with its comment and `python3 tools/site/build.py --check` passes. Cheaper substitute: header comments only.
- [x] Commit: `base: threads and locks for C programs`

**Corrected 2026-12-05 (build):** libc++ headers now include `<impossible/thread.h>`, so the hand-run libc++ compiles in `tools/check_parts.py` and `tests/test_parts.py` add `include/`, and the C++ public-interface check accepts base's own headers under `include/impossible/`. The adapter's test hooks moved into base's `im_cond_wait_ms` and `im_thread_sleep_ms`, so `parts/cxx/threading.c` includes nothing from `src/`. **Corrected 2026-12-06 (build):** `include/impossible/file.h` already defines enumerator `IM_OK` in `im_result`, so `im_status` in `include/impossible/thread.h` names its zero value `IM_STATUS_OK` so both headers compile together in C and C++. **Corrected 2026-12-06 (replan):** operator approved scoping host-thread FLS-exhaustion fallback in `im_thread_id` to Tier 0 limits (no new Tier 0 imports in `abi/tiers.json`) and keeping mutex ownership independent of FLS (`docs/reviews/07-windows/D07-T01-s17-chain1.md`), with outstanding replan work to switch libc++ `recursive_mutex` to `__im_mutex_is_owned()`, document both Tier 0 fallback limits in `include/impossible/thread.h`, make `fail_create` one-shot, add `fail_tls_create`, check foreign `im_cond_wait` and `wall_ns` accuracy, and require specific `FAIL: <msg>` diagnostics for every planted fault in `tests/test_thread.py`.

**Test checkpoint:** `python3 tools/build.py` exits 0 (with execution records for both Windows `WindowsBuild` and Linux `ThreadSanitizerHost` on the candidate), `python3 tools/check_parts.py` passes, and `tests/test_thread.py` fails with the expected `FAIL:` diagnostic when `im_mutex_unlock` does nothing or any planted fault runs.

> **Verified:** 2026-12-06 | §17 | 684743863f2d816ca3f1a8f02ad46a2001200591
> **Review:** `docs/reviews/d07-t01-s17.json`

## 18. Durable document saving

A document editor saves safely only if base gives it the file operations a crash-safe save is built from, without Windows headers. Requested by Isotone (`D01 T19 §1`, shipping move in `D01 T28 §1`, Heliograph `1796044569697899-d99c22`) for `isotone::core::Save`.

**Phase:** 4
**Needs:** windows-host
**Surface:** no

**Build order:**

1. Add the functions to `abi/tiers.json` and declare them in `include/impossible/file.h`. Done when: the import check accepts a program that uses them.
2. Prove a save survives a crash at every step in `tests/test_save.py`. Done when: the checks fail on a planted fault.

- [ ] Add the file functions a durable save needs (exclusive create, share modes, handle rename, delete on close, flush, volume information) to tier 1 in `abi/tiers.json` with what Impossible OS must give. Done when: `tools/check_imports.py` accepts the fixture at tier 1 and refuses it at tier 0. Cheaper substitute: an unchecked call.
- [ ] Create a file only if it does not exist, with the security of the folder it is made in, in `src/file.c`. Done when: a second create of the same name returns an exists error and the new file's access list equals its folder's inherited one. Cheaper substitute: create-or-truncate.
- [ ] Open a file held for reading by others and writing by no one in `src/file.c`. Done when: a second writer is refused while the handle is open and readers succeed. Cheaper substitute: no sharing control.
- [ ] Rename an open file by its handle without replacing an existing name in `src/file.c`. Done when: a rename onto an existing name returns an exists error and leaves both files intact. Cheaper substitute: rename by path with replace.
- [ ] Mark an open file to be deleted when its last handle closes in `src/file.c`. Done when: the file is gone after close, and still present after the mark is cleared. Cheaper substitute: deleting by path afterwards.
- [ ] Flush a file and its parent folder to stable storage in `src/file.c`. Done when: both calls succeed on NTFS and the folder flush returns a clear unsupported code where Windows refuses it. Cheaper substitute: flushing the file only.
- [ ] Report whether a file's volume is durable (NTFS or ReFS against FAT, exFAT or a network share) in `src/file.c`. Done when: each kind is reported right on a test volume of that kind or its recorded reply. Cheaper substitute: assuming NTFS.
- [ ] Declare these in `include/impossible/file.h` with no Windows type and error codes for every refusal. Done when: `tools/header_check.py` passes and the header compiles as C23 and C++23. Cheaper substitute: returning bool.
- [ ] Prove a write-new, flush, rename save in `tests/test_save.py` with a process killed at each step, using `D06 T01 §3`'s streaming SHA-256 to check content. Done when: after every kill the document is either the old or the new bytes, never a mix. Cheaper substitute: one uninterrupted save.
- [ ] Commit: `base: durable document saving`

**Test checkpoint:** `python3 tools/build.py` exits 0 and `tests/test_save.py` fails when the flush before rename is removed.

## 19. Services sample program

Filed from `D07 T01 §17` completion review (`docs/reviews/07-windows/D07-T01-s17.md`) so the file-closeout `samples/services/` deliverable has an owned, stampable section.

**Phase:** 4
**Needs:** windows-host
**Surface:** no

**Build order:**

1. Build `samples/services/` exercising each Windows service through public SDK headers at its documented tier. Done when: `tools/check_imports.py` passes and the sample compiles cleanly.
2. Run `samples/services/` on Windows and on the Linux POSIX fakes in `python3 tools/build.py`. Done when: both host runs exit 0.

- [ ] Build a runnable services sample program in `samples/services/` exercising each Windows service (`§1` through `§18`) through the public SDK headers with no Windows import outside `src/`. Done when: `samples/services/` compiles and links at the documented tier and passes `tools/check_imports.py`. Cheaper substitute: header-only compile check.
- [ ] Run `samples/services/` on Windows and run the same service tests against the POSIX fakes on Linux. Done when: both Windows and fake-host runs pass in `python3 tools/build.py`. Cheaper substitute: fake-only run.
- [ ] Commit: `samples: runnable Windows services sample`

**Test checkpoint:** `python3 tools/build.py` exits 0 and `samples/services/` runs cleanly on both Windows and the fakes.

## 20. Streaming file reader with sharing-violation status

Isotone's `isotone::core::count_log_records_at_or_above` needs to open and stream-read log files in bounded chunks through base without Windows headers while distinguishing `ERROR_SHARING_VIOLATION` and `ERROR_ACCESS_DENIED` immediately (without `im_read`'s 2-second retry loop). Requested by Isotone (`D01 T02 §1`, shipping move in `D01 T28 §1`, Heliograph `1796562377610476-92ea42`).

**Phase:** 3
**Needs:** windows-host
**Surface:** no

**Build order:**

1. Declare `IM_SHARING_VIOLATION`, `IM_ACCESS_DENIED`, `im_file_reader`, `im_file_reader_open`, `im_file_reader_read`, and `im_file_reader_close` in `include/impossible/file.h` and implement them in `src/file.c` with `docs/guide/text-and-files.md` updated. Done when: `tools/header_check.py`, `tools/check_parts.py`, and `tools/site/build.py --check` pass and `im_read` / `im_write` wait behavior is unchanged.
2. Add `file-reader-test` (`CMakeLists.txt`, `tests/fixtures/file_reader_test.c`), `file-reader-wait` instrumentation (extending `tests/fixtures/file_wait.c` pattern), and `tests/test_file_reader.py`. Done when: `python3 tools/prove.py .` on Windows runs the new native cases and `tests/test_seed.py` wait cases (not skipped), proving live-log sharing, bounded streaming, ownership/close, immediate refusal (1 open, 0 sleeps), and independent planted-fault refusal.

- [x] Append `IM_SHARING_VIOLATION` and `IM_ACCESS_DENIED` to `im_result` (preserving `IM_OK == 0`, `IM_EXISTS == 1`, `IM_MISSING == 2`, `IM_TOO_LARGE == 3`, `IM_FAILED == 4` and making the two new values distinct and `>= 5`) and declare opaque `im_file_reader`, `im_file_reader_open(const char *path, im_file_reader **out)`, `im_file_reader_read(im_file_reader *reader, IM_MEMORY void *buffer, size_t capacity, size_t *bytes_read)`, and `im_file_reader_close(im_file_reader *reader)` in `include/impossible/file.h` with `IM_MEMORY` and doc comments. Specify ownership and error contracts: `im_file_reader_open` zeroes `*out` on entry when non-NULL and leaves `*out == NULL` on every failure; `im_file_reader_read` sets `*bytes_read = 0` when non-NULL, returns `IM_OK` with `*bytes_read > 0` on data, `IM_OK` with `*bytes_read == 0` on EOF or `capacity == 0`, and non-`IM_OK` with `*bytes_read == 0` on read failure or invalid arguments; `im_file_reader_close` closes the handle, frees the reader, and treats `NULL` as a no-op. Done when: `tools/header_check.py` passes and compile-time assertions verify all seven `im_result` values in C23 and C++23. Cheaper substitute: collapsing sharing/access errors into `IM_FAILED` or reordering `im_result`.
- [x] Implement `why_stream()`, `im_file_reader_open`, `im_file_reader_read`, and `im_file_reader_close` in `src/file.c`, leaving `why()`, `im_read`, and `im_write` unchanged. `im_file_reader_open` uses `CreateFileW` with `GENERIC_READ`, `FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE`, `OPEN_EXISTING`, `FILE_FLAG_SEQUENTIAL_SCAN`, and zero retries, capturing `GetLastError()` before `im_free` cleanup; `im_file_reader_read` reads no contents on open, clamps each `ReadFile` to `min(capacity, 0x100000)` into the caller's buffer, returns `IM_OK` with `*bytes_read = 0` on `ERROR_BROKEN_PIPE` or 0 bytes read, and returns `why_stream(GetLastError())` immediately on any other `ReadFile` failure. Done when: live-log reads with an open append writer, rename-while-open, bounded chunking, and immediate refusals pass while `tests/test_seed.py` held-file tests stay green. Cheaper substitute: reusing `im_read`'s 2-second wait loop, buffering the whole file, or omitting `FILE_SHARE_WRITE | FILE_SHARE_DELETE`.
- [x] Document `IM_SHARING_VIOLATION`, `IM_ACCESS_DENIED`, and the streaming reader in `docs/guide/text-and-files.md` (`reviewed=2026-12-06`): update the whole-file statement at the top, update the result table, show an `im_file_reader_open` / `im_file_reader_read` / `im_file_reader_close` loop that consumes `*bytes_read` bytes and distinguishes read failure from EOF, and explain which operations wait (`im_read`, `im_write`) vs fail immediately (`im_file_reader_open`, `im_file_reader_read`). Done when: `python3 tools/site/build.py --check` passes. Cheaper substitute: leaving the guide incomplete or stale.
- [x] Add `file-reader-test` (`CMakeLists.txt`, `tests/fixtures/file_reader_test.c`), `ReadFile`/`CreateFileW`/`Sleep` instrumentation (extending `tests/fixtures/file_wait.c` or a sibling `file-reader-wait` fixture), and `tests/test_file_reader.py` verifying: live-log read with append writer open and rename-while-open, empty file, multi-chunk + short final read with `ReadFile` request-size and zero-read-on-open checks, locked second chunk returning `IM_FAILED` with `*bytes_read == 0` immediately, held file (`IM_SHARING_VIOLATION`, 1 open, 0 sleeps), directory (`IM_ACCESS_DENIED`, 1 open, 0 sleeps), missing file (`IM_MISSING`), invalid arguments and `capacity == 0`, early close and close-after-failure releasing the handle for immediate exclusive reopen in the same process, Tier 0 import check, C23/C++23 enum value assertions, and independent planted-fault tests for both `ERROR_SHARING_VIOLATION` and `ERROR_ACCESS_DENIED`. Done when: `python3 tools/prove.py .` runs on Windows without skipping the native or legacy wait suites and fails specifically on each planted fault. Cheaper substitute: WSL-only run or happy-path read only.
- [x] Commit: `base: streaming file reader with sharing-violation status`

**Test checkpoint:** `python3 tools/prove.py .` exits 0 with native Windows execution of `tests/test_file_reader.py` and `tests/test_seed.py` wait tests, `python3 tools/header_check.py` and `python3 tools/site/build.py --check` pass, and each independent planted-fault test (`ERROR_SHARING_VIOLATION -> IM_FAILED` and `ERROR_ACCESS_DENIED -> IM_FAILED`) fails with its expected status diagnostic.

> **Verified:** 2026-12-07 | §20 | c60249eedf635f0fc544d5f5c5b9d130c656b4bd
> **Review:** `docs/reviews/d07-t01-s20.json`

## 21. Clipboard fixture P3 polish

Filed from `D07 T01 §2` reconciliation (`docs/reviews/07-windows/D07-T01-s2.md`, `HIGHEST: P3`) to clean up two fixture error-handling edges and confirm the phase-run record note.

**Phase:** 99
**Needs:** windows-host
**Surface:** no

**Build order:**

1. Check the readiness-file write return value and free the unpublished `HGLOBAL` if `GlobalLock` fails in `tests/fixtures/test_clipboard.c`. Done when: both error paths return failure cleanly with zero handle leak.
2. Confirm `docs/phase-runs/2026-12-12-phase-2.md` attributes `D07 T01 §2`'s completion review to candidate `3d49cdc` (recorded in `4791214`). Done when: the run log matches `docs/reviews/07-windows/D07-T01-s2.md`.

- [ ] Check the readiness-file write result at `tests/fixtures/test_clipboard.c` and return failure immediately if signal creation fails. Done when: a failed ready-file write exits non-zero instead of timing out the parent test. Cheaper substitute: ignoring the return value.
- [ ] Free the `GlobalAlloc` handle when `GlobalLock` returns NULL in `tests/fixtures/test_clipboard.c`. Done when: `GlobalFree` runs on the lock-failure path before returning error. Cheaper substitute: freeing only inside the lock-success branch.
- [ ] Confirm `docs/phase-runs/2026-12-12-phase-2.md` cites candidate `3d49cdc` (recorded in `4791214`) for `D07 T01 §2`'s completion review. Done when: the run log matches the findings file.
- [ ] Commit: `tests: clipboard fixture P3 polish`

**Test checkpoint:** `python3 -B -m unittest tests.test_ui.ClipboardTests` exits 0 and `python3 scripts/todo-graph.py validate` exits 0.

## 22. Window activation state and redraw on changes

Expose native window active/inactive state on `im_window` at first paint and on both activate and deactivate edges with redraw events, including owned pop-up behaviour, so programs can draw inactive surfaces and captions without calling Windows directly.

**Requested-by:** impossible/minesweeper 1797477114792535-092eba; impossible/calculator 1797479510061984-90ae35, blocked since 2026-12-17; impossible/sudoku 1797491544057994-3129c9
**Phase:** 2
**Needs:** windows-host, display-session
**Surface:** no
**Threat model:** Windows 10/11 x64 (`user32.dll` Tier 1, single UI thread) with C23/C++23 callers; no filesystem objects or concurrent writers; inputs are native Win32 `WM_ACTIVATE` / `ShowWindow` messages (including cross-process foreground switches, minimized `WA_ACTIVE` with `HIWORD(wParam) != 0`, non-activating owned pop-up HWNDs, re-entrant `im_window_close` from `event`, and NULL or closed `im_window *` pointers).

**Build order:**

1. Declare `IM_WINDOW_ACTIVE_CHANGED`, `im_event.active`, `im_window.active`, and `im_window_is_active(const im_window *window)` in `include/impossible/window.h` (preserving all existing enum values and field positions, documenting active as "this window or one of its owned pop-ups is the active window") and implement them in `src/window_state.h`, `src/window.c`, and `src/popup.c`: add `opening`, monotonic `activation_epoch` (bumped ONLY when `window->active` genuinely changes, never on duplicate notifications so a nested duplicate `SIZE_MINIMIZED` or `WA_INACTIVE` never suppresses an enclosing genuine transition), and monotonic `instance_id` to `im_window_state` in `src/window_state.h` so nested genuine activations (inside `on_dismiss`, `IM_WINDOW_FOCUS_LOST`, or `IM_THEME_CHANGED` palette retry) supersede an outer transition and prevent stale `IM_WINDOW_ACTIVE_CHANGED` delivery or state overwrite; record initial native active state (`(GetActiveWindow() == handle || im_win_popup_is_owned_hwnd(window, GetActiveWindow())) && (GetWindowLongPtrW(handle, GWL_STYLE) & WS_MINIMIZE) == 0`) quietly during `im_window_open` (`ShowWindow`) without firing `event()` on the opening window before `im_window_open` returns (and sync `window->active` before invoking `window->paint` if a sibling callback pumps a re-entrant `WM_PAINT` while `opening` is true; capture `paint_active`, `activation_epoch`, and `invalidate_fail_seq` before invoking `window->paint` (tracking `paint_depth` and `nested_paint_occurred` in `im_window_state` so any nested `paint()` renders `full_redraw = true` into its own temporary `VirtualAlloc` backing buffer instead of freeing or replacing the outer `window->buffer`, and sets `nested_paint_occurred = true` on the enclosing paint) so a nested activation, resize, partial repaint, or invalidation failure inside `paint` never dangles `canvas.pixels`, loses backing-buffer pixel coherence, or lets stale completion record the newer active state or clear `partial_active_dirty` / `redraw_retry_pending`, and whenever a live outer `paint` finishes with `nested_paint_occurred`, `activation_epoch != paint_epoch`, OR changed client dimensions/DPI (`GetClientRect`/`GetDpiForWindow` differs from entry `canvas`) skip stale completion, leave `window->painted = false`, and schedule a fresh full-client invalidation after `EndPaint` so stale outer pixels cannot stand after any nested paint or satisfy `im_window_run(window, true)` prematurely; update `painted_active = paint_active`, `painted_epoch = paint_epoch`, and clear `partial_active_dirty` ONLY on a successful full-client paint whose epoch, dimensions/DPI, and fail sequence still match and with no nested paint, while setting `partial_active_dirty = true` whenever a partial paint runs with `paint_active != painted_active` or a full paint's epoch shifted; and if `im_window_open` completes with `window->painted && (!window->state->has_full_paint || window->state->partial_active_dirty || window->state->painted_epoch != window->state->activation_epoch || window->active != window->state->painted_active)` it resets `window->painted = false` and schedules a full-client repaint without firing a pre-return activation event, and `im_window_run(window, one_frame)` (in BOTH `one_frame == true` and `one_frame == false` modes) reserves `g_in_run_loop = true` BEFORE calling `im_window_open` (releasing it on every opening failure so a sibling's synchronous deactivation callback during `ShowWindow` cannot recursively enter `im_window_run_loop` or `im_window_run`), captures `(saved_st, saved_id)` after `im_window_open`, validates `window->state == saved_st && saved_st->instance_id == saved_id` across its `STARTUPINFO`-minimized or `SW_HIDE`-hidden `ShowWindow(handle, SW_SHOWNOACTIVATE)` restoration (when `one_frame` and `(GetWindowLongPtrW(handle, GWL_STYLE) & (WS_MINIMIZE | WS_VISIBLE)) != WS_VISIBLE`), message loop, and exit cleanup (never closing or corrupting a replacement reopened window, replacing BOTH SDK `PostQuitMessage(0)` calls in `finish_window_teardown` and `WM_DESTROY` (`src/window.c:78-85,534-558`) with `if (g_in_run_loop) PostMessageW(NULL, IM_MSG_LOOP_WAKE, 0, 0);` posted whenever a window tears down regardless of remaining `g_open_windows` AND re-posted via private `im_win_maybe_wake_loop()` (`src/window_state.h`) on BOTH owner `procedure` exit (`src/window.c`) and `popup_proc` exit (`src/popup.c`) whenever `g_in_run_loop` is active and either `g_open_windows == 0` or the active `im_window_run` target `(g_run_window, g_run_state, g_run_id)` is no longer live/matching, failed, or (when `one_frame`) satisfies the shared `one_frame_is_settled()` or `one_frame_is_terminal()` predicate so a nested message pump inside a sibling or pop-up callback cannot consume the wake or corrective paint and strand `GetMessageW`, removing the obsolete `PeekMessageW(..., WM_QUIT, WM_QUIT, PM_REMOVE)` drains from both `im_window_run_loop` and `im_window_run`, and updating the exact Tier-1 `hello-window.exe` import snapshot in `tests/test_parts.py` (`test_c_samples_import_tables_unchanged`) for the replaced imports (`GetActiveWindow`, `PostMessageW` added; `PeekMessageW`, `PostQuitMessage` removed) while retaining Tier 1 enforcement so SDK loop exits never collide with or consume external zero or nonzero `PostQuitMessage` quits and `im_window_run` wakes immediately even when a surviving sibling keeps `g_open_windows > 0`), records local `one_frame_settled`, `orig_painted`, and `orig_failed` booleans captured from the original `(saved_st, saved_id)` instance (updated before teardown in `finish_window_teardown` whenever the active `g_run_window`/`g_run_id` tears down so a replacement window's `im_window_open` resetting `window->painted`/`window->failed` never alters the original run's return value), terminates with `fail(window)` / returning `false` with `IM_WINDOW_ERR_DRAW_FAILED` via the shared `one_frame_is_terminal()` predicate whenever `st->redraw_retry_pending && !st->redraw_retry_posted` (retry exhaustion or `PostMessageW` failure), OR `(GetWindowLongPtrW(handle, GWL_STYLE) & (WS_MINIMIZE | WS_VISIBLE)) != WS_VISIBLE` (minimized or hidden during the loop before settlement), OR `GetClientRect` reports empty client dimensions (`right <= 0 || bottom <= 0`), so `one_frame` never blocks indefinitely in `GetMessageW`, and requires `one_frame ? one_frame_settled : orig_painted` and `!orig_failed` for success (where `one_frame_is_settled()` requires `window->painted && !st->redraw_retry_pending && !st->partial_active_dirty && st->has_full_paint && st->painted_epoch == st->activation_epoch && st->painted_active == window->active && current_client_w == window->last_width && current_client_h == window->last_height && current_scale == window->last_scale && current_client_w > 0 && current_client_h > 0`, with `im_window_run_loop` owning any `WM_QUIT` it retrieves and returning `false` on nonzero `wParam` per `include/impossible/window.h:176`, and `im_window_run` returning `false` on `WM_QUIT` if unsettled or nonzero `wParam` while never draining unretrieved `WM_QUIT` messages from the queue)), rejecting `closing || close_pending` BEFORE `ShowWindow` in `im_window_set_state` (`IM_WINDOW_ERR_NOT_OPEN`, returning `false`) and validating both `window->state == st && st->instance_id == saved_id` and `!st->closing && !st->close_pending` after `ShowWindow` in both `im_window_open` and `im_window_set_state` (returning `false` without corrupting a replacement reopened window, setting `window->active = false` and setting `window->last_error = IM_WINDOW_ERR_NOT_OPEN` ONLY when `!window->failed` (and restoring `window->last_error = IM_WINDOW_ERR_DRAW_FAILED` at the end of `finish_window_teardown` whenever `window->failed` is true so a setter called from `on_dismiss` during teardown cannot erase the terminal draw error), and in `im_window_set_state` snapshotting a monotonic `invalidate_fail_seq` counter on `im_window_state` before `ShowWindow` so any nested `InvalidateRect` failure during `ShowWindow` sets `window->last_error = IM_WINDOW_ERR_DRAW_FAILED` and causes `im_window_set_state` to return `false` even if a nested setter overwrote `last_error` in between); populate `event.active` on every event delivery path (`send()` and `sync_window_palette()` in `src/window.c`, plus every owned pop-up event callback in `src/popup.c` from `im_window_is_active(owner)`, revalidating `slot->in_use && !slot->close_pending && slot->event` after `SetCapture` in `src/popup.c` `WM_LBUTTONDOWN` and guarding `popup_paint()` (`src/popup.c`) so a dismissed or close-pending pop-up (`!slot->in_use || slot->close_pending`) validates its native update region via `BeginPaint`/`EndPaint` without invoking `slot->paint`, and tracking `paint_depth` / `nested_paint_occurred` on `im_popup_slot` so nested pop-up painting uses a temporary `VirtualAlloc` buffer instead of freeing `slot->buffer` and reschedules a coherent full repaint on outer unwind if a nested paint or resize occurred); on external `WM_ACTIVATE(WA_INACTIVE)` publish `window->active = false` and clear `pending_high_surrogate = 0u` BEFORE dismissing owned pop-ups and BEFORE dispatching `IM_WINDOW_FOCUS_LOST` (delivered once per external deactivation whenever the owner is not closing, tracking `(focus_loss_in_flight, focus_loss_epoch)` in `im_window_state` so a nested duplicate `WA_INACTIVE` during `on_dismiss` with the same `activation_epoch` shares the outer pending focus-loss delivery instead of double-firing, while a second genuine deactivation after nested reactivation (new `activation_epoch`), independent `WM_KILLFOCUS`, and outer focus-loss after genuine nested reactivation all deliver normally with the current `event.active`) and `IM_WINDOW_ACTIVE_CHANGED` (suppressed if `activation_epoch` changed during dismissal/focus-loss) (while independent `WM_KILLFOCUS` retains the previous `window->active`); guard `send()`, `sync_window_palette()`, `paint()` (on a closing window or after a palette-retry close, validate the native update region via `BeginPaint`/`EndPaint` without invoking `window->paint` so nested message loops drain cleanly instead of spinning on `WM_PAINT`), `WM_TIMER` / `IM_MSG_FRAME_WAKE` (suppressing `window->tick` on closing owners), `im_window_request_frame()`, `im_window_invalidate()`, `im_window_invalidate_rects()`, and `im_window_set_backdrop()` (returning `false` with unchanged damage/backdrop/frame bookkeeping and zero native invalidation when closing or close-pending), `WM_SIZE` after pop-up dismissal and restore sync, and every post-callback step in `WM_ACTIVATE` (including after `im_win_popup_dismiss_for_owner`, `IM_WINDOW_FOCUS_LOST`, and palette retry), routing every owner `InvalidateRect` call site in `src/window.c` through a single helper (`window_invalidate_native`) instrumented by private `src/window_state.h` test accessors (`im_win_test_reset_closing_invalidates`, `im_win_test_closing_invalidates`, per-window `im_win_test_reset_full_invalidates(im_window *)` / `im_win_test_full_invalidates(const im_window *)`, `im_win_test_fail_next_invalidate`, `im_win_test_fail_next_post`, and `im_win_test_set_after_show_hook`) that sets `window->last_error = IM_WINDOW_ERR_DRAW_FAILED` and `redraw_retry_pending = true` (cleared ONLY by a successful full-client `InvalidateRect(handle, NULL, FALSE)`, never by a partial invalidation or by `paint()`) and self-schedules a bounded `PostMessageW(handle, IM_MSG_REDRAW_RETRY, ...)` retry (up to 4 attempts, falling back to next-message/paint retry if `PostMessageW` fails; every full-client retry unconditionally resets `pending_count = 0; pending_overflow = true;` before calling `window_invalidate_native(window, handle, NULL)`) if `InvalidateRect` returns `FALSE` on a live window, so a closing window receives zero further owner `event`/`paint`/`InvalidateRect` calls while still delivering each remaining owned pop-up's mandatory once-only `on_dismiss` callback and a failed live-window redraw never silently disappears; handle `WA_ACTIVE` and `WA_CLICKACTIVE` (suppressing minimized `HIWORD(wParam) != 0`), publish `window->active = false` and bump `activation_epoch` on `WM_SIZE(SIZE_MINIMIZED)` BEFORE dismissing owned pop-ups (checking `activation_epoch` after dismissal so nested restoration supersedes the outer minimize), and re-sync against `(GetActiveWindow() == handle || im_win_popup_is_owned_hwnd(window, GetActiveWindow())) && (GetWindowLongPtrW(handle, GWL_STYLE) & WS_MINIMIZE) == 0` on `WM_SIZE` for `SIZE_RESTORED` and `SIZE_MAXIMIZED` through the same deduplicated transition mechanism; snapshot `(index, generation)` handles in `im_win_popup_dismiss_for_owner` (`src/popup.c`) before closing so a replacement pop-up opened during nested reactivation inside `on_dismiss` survives; deduplicate repeated transitions so `IM_WINDOW_ACTIVE_CHANGED` fires once per genuine state change; always discard pending partial damage (`pending_count = 0; pending_overflow = true;`) and call `InvalidateRect(handle, NULL, FALSE)` on both transitions even when the handler records partial damage or returns `false` or is `NULL`; preserve non-activating owned pop-up exclusion on `WM_ACTIVATE`; and reset `window->active = false` on close and reopen. Done when: `tools/header_check.py`, `tools/check_parts.py`, and `tools/site/build.py --check` pass (behavioral activation acceptance is proved in step 2).
2. Add native Windows tests in `tests/fixtures/test_windows.c` (run by `tests/test_boundary.py`, strictly Tier 1 imports with no `SetActiveWindow`) covering: initial `active` vs `((GetActiveWindow() == hwnd || im_win_popup_is_owned_hwnd(w, GetActiveWindow())) && im_window_get_state(w) != IM_WINDOW_MINIMIZED)` before and at first paint for `im_window_open(..., true)` and `false` (including a direct owned-popup branch assertion via `im_win_test_native_active_for_hwnd(w, popup_hwnd)` so removing `im_win_popup_is_owned_hwnd` from the native-state predicate fails the test, no pre-return `event()` call on the opening window, sibling-callback regressions pumping a full inactive `WM_PAINT` plus an interior-only active `WM_PAINT` during `ShowWindow` both ending active and reversing back to inactive before `ShowWindow` returns, an `im_window_run(window, true)` regression proving the one-frame runner waits for the corrective settled full-client repaint when (i) activation shifts during `ShowWindow` (driven deterministically via `im_win_test_set_after_show_hook`, asserting the transition occurred before the corrective repaint, including an inactive-active-inactive reversal with NO intervening partial paint where `painted_epoch != activation_epoch` still requires a corrective repaint, plus a resize-after-opening-paint case with unchanged activation requiring a fresh full paint at the new client geometry), (ii) activation shifts during the first ordinary paint after opening (including when a nested callback consumes the corrective `WM_PAINT` and `im_win_maybe_wake_loop()` wakes `im_window_run` with no unrelated message), and (iii) failed activation invalidation combines with queued partial damage before retry recovery, plus `im_window_run(window, true)` terminal-failure regressions for retry exhaustion, `PostMessageW` failure, mid-loop `im_window_set_state(..., IM_WINDOW_MINIMIZED)`, mid-loop `ShowWindow(hwnd, SW_HIDE)`, and native resize to empty client dimensions (`0x0`) before settlement (each returning `false` with `IM_WINDOW_ERR_DRAW_FAILED` without injecting another message), early close and external `PostQuitMessage(0)` / nonzero `PostQuitMessage(7)` between activation and corrective repaint (verifying `im_window_run` returns `false`, and asserting queue read-back preserves unretrieved zero and nonzero `WM_QUIT` exit codes across last-window teardown/reopen without breaking `im_window_run_loop`'s zero-vs-nonzero return contract), and `im_win_test_fail_next_draw(1)` during re-entrant `ShowWindow` paint in both `im_window_open` and `im_window_set_state` (including with an owned pop-up whose `on_dismiss` calls `im_window_set_title_bar_height`, preserving `IM_WINDOW_ERR_DRAW_FAILED`), and nested-paint regressions (including completed nested `WM_PAINT` with activation change, a separate nested-resize + nested-paint case with unchanged activation, AND a nested partial-paint case with unchanged activation and dimensions asserting persistent `window->buffer` pixel coherence after the settled full-client repaint) proving `canvas.pixels` stays valid, stale outer paint completion leaves `painted = false` and triggers a fresh full-client repaint to settle the frame, and never clears newer activation damage or retry state, plus close-and-reopen regressions inside both `im_window_run(window, true)` and `im_window_run(window, false)` (including painted original replaced by unpainted window returning `true`, and failed original replaced by painted window returning `false`) verifying the replacement window survives uncorrupted, completes a subsequent `im_window_run_loop()` with a scheduled frame without inheriting any SDK quit, preserves overlapping external zero and nonzero `PostQuitMessage` quits during last-window teardown and reopen across both `im_window_run` and `im_window_run_loop`, and wakes `im_window_run` promptly when an activation callback closes the run window while a surviving sibling remains open and idle with no unrelated posted message (including when a sibling callback OR a pop-up callback drains the initial `IM_MSG_LOOP_WAKE` inside a nested `PeekMessageW` loop before returning)), plus a separate `test-windows.exe --minimized-startup` invocation (dispatched at the top of `im_main` via `GetCommandLineW` before existing tests, extending `_run_kill_tree(..., startupinfo=None)` at `tests/test_boundary.py:24` to forward `startupinfo` only under native Windows Python `sys.platform == "win32"` with `STARTF_USESHOWWINDOW` / `SW_SHOWMINIMIZED`, while keeping the ordinary `test-windows.exe` run active on both Windows and WSL interop) asserting `im_window_get_state(&w) == IM_WINDOW_MINIMIZED` and `active == false` immediately after `im_window_open(&w, true)`, correct activation at the first visible restored paint, and printing a distinct `test-windows minimized-startup OK` marker, plus a separate `test-windows.exe --minimized-one-frame` invocation under `SW_SHOWMINIMIZED` and `test-windows.exe --hidden-one-frame` invocation under `SW_HIDE` (each using `im_win_test_set_after_show_hook` to assert `WS_MINIMIZE` / `!WS_VISIBLE` BEFORE automatic restoration, then verifying a visible non-minimized full paint without external restoration and printing `test-windows minimized-one-frame OK` / `test-windows hidden-one-frame OK`, with a planted fault disabling restoration failing both); real Tier-1 activation switching between two owner windows via `ShowWindow(..., SW_SHOW)` / `im_window_open(..., true)`, minimizing an initially active window via `WM_SIZE(SIZE_MINIMIZED)` without intervening `WA_INACTIVE` (asserting `active == false` already published inside `on_dismiss`, exactly one inactive transition, a nested-duplicate-minimize variant inside `on_dismiss` preserving exactly one inactive transition and full redraw, and a nested-restoration variant where `on_dismiss` restores the window with no stale outer transition), and restoring to both `IM_WINDOW_NORMAL` (`SIZE_RESTORED`) and `IM_WINDOW_MAXIMIZED` (`SIZE_MAXIMIZED`) matching `((GetActiveWindow() == hwnd || im_win_popup_is_owned_hwnd(w, GetActiveWindow())) && im_window_get_state(w) != IM_WINDOW_MINIMIZED)` with single transition and full-client repaint; `WA_INACTIVE` (both sibling HWND and `lParam == 0` NULL-destination cross-process deactivation asserting `active == false`, owned pop-up dismissal, `IM_WINDOW_FOCUS_LOST`, `IM_WINDOW_ACTIVE_CHANGED(active=false)`, and full-client redraw), `WA_ACTIVE`, and `WA_CLICKACTIVE`; suppressed minimized `WA_ACTIVE` and `WA_CLICKACTIVE` (both with `HIWORD(wParam) != 0`, asserting zero activation event or full redraw) and deduplicated repeated notifications; `event->active == window->active == im_window_is_active(window) == expected` tested in BOTH `expected == true` and `expected == false` states on pointer/key, theme (`IM_THEME_CHANGED`), activation, and all five owned pop-up event callback sites in `src/popup.c` (`WM_MOUSEMOVE`, `WM_LBUTTONDOWN`, `WM_LBUTTONUP`, `WM_CAPTURECHANGED` `IM_POINTER_CANCEL`, and `WM_MOUSEWHEEL` decoded pointer event, each asserted independently in both active and inactive states, plus a capture-transfer dismissal regression where the previous capture owner's `IM_POINTER_CANCEL` dismisses the receiving pop-up during `WM_LBUTTONDOWN` and asserts zero subsequent `IM_POINTER_DOWN` delivery, plus an activation-driven `im_popup_move` enlargement during live pop-up paint verifying `canvas.pixels` lifetime and final pixel coherence, with planted constant-true and constant-false faults); full-client repaint (`canvas.full_redraw == true`, `canvas.dirty_count == 1`, single full-client dirty rect `[0, 0, width, height)`, AND `im_win_test_full_invalidates(target) >= 1` proving `InvalidateRect(target_hwnd, NULL, FALSE)` actually succeeded on the target window specifically) after draining prior paint for `NULL` and `false`-returning handlers (including with pre-queued opposite-corner partial damage before both edges), partially damaging `true` handlers that invalidate two disjoint opposite-corner rectangles on both edges, AND a separate interior-only partial-damage handler (`[16, 16, 48, 48)`) on both edges; legacy `IM_WINDOW_FOCUS_LOST` on external deactivate asserting `active == false` already published inside `on_dismiss` and `IM_WINDOW_FOCUS_LOST`, plus independent `WM_KILLFOCUS` retaining previous `active`; directed `WM_ACTIVATE(WA_INACTIVE, popup_hwnd)` leaving owner active and pop-up open with zero `IM_WINDOW_FOCUS_LOST` or `IM_WINDOW_ACTIVE_CHANGED` deliveries, unchanged `pending_high_surrogate`, and `im_win_test_full_invalidates(&owner) == 0` (with a planted fault emitting focus loss failing the test); nested reactivation inside `on_dismiss` / `IM_WINDOW_FOCUS_LOST` (via directed nested `SendMessageW(owner, WM_ACTIVATE, WA_ACTIVE, 0)` or genuine sibling switch, including triggering deactivation from inside popup 1's `event` callback so popup 1 stays in deferred teardown and forces a replacement pop-up opened in `on_dismiss` into a higher slot index while popup 2 is also dismissed, asserting both original dismissals run once, pumping an outstanding `WM_PAINT` on dismissed popup 1 inside `on_dismiss` validates the region with zero subsequent `slot->paint` callbacks while the replacement pop-up survives open and usable, a second variant where popup 1's `on_dismiss` closes popup 2 and reuses popup 2's slot index with a new generation also leaves the replacement open when the outer loop checks the snapshotted `(index, old_generation)`, nested `IM_WINDOW_ACTIVE_CHANGED(active=true)` is observed, legacy `IM_WINDOW_FOCUS_LOST` is still delivered once (with `event->active == true` in the `on_dismiss` reactivation variant and `event->active == false` in the `IM_WINDOW_FOCUS_LOST` reactivation variant), zero trailing stale `IM_WINDOW_ACTIVE_CHANGED(active=false)`, final `active == true`, a high surrogate delivered during nested reactivation in `on_dismiss` survives outer unwind and pairs with a subsequent low surrogate into the expected `IM_TEXT_INPUT` scalar, a nested duplicate `SendMessageW(owner, WM_ACTIVATE, WA_INACTIVE, 0)` inside `on_dismiss` preserves exactly one `IM_WINDOW_ACTIVE_CHANGED(active=false)`, full-client invalidation, and `IM_WINDOW_FOCUS_LOST` (so bumping `activation_epoch` on duplicate deactivation fails the test), an inactive-active-inactive nested sequence inside `on_dismiss` delivers both genuine `IM_WINDOW_FOCUS_LOST` events with final `active == false` and zero stale activation events, and reverting to live slot iteration or index-only snapshots fails the test) and nested activation inside `IM_THEME_CHANGED` palette retry (via `im_win_set_appearance_ops`) superseding the outer transition with no stale `IM_WINDOW_ACTIVE_CHANGED`; two-popup re-entrant close where popup 1's `on_dismiss` closes the owner during external deactivate, verifying popup 2 still receives its once-only `on_dismiss` and calling `im_window_invalidate`, `im_window_invalidate_rects`, `im_window_set_backdrop`, and `im_window_set_state` on the closing owner from popup 2's `on_dismiss` all return `false` (`IM_WINDOW_ERR_NOT_OPEN` for `im_window_set_state`, with a surviving sibling's activation unchanged) with unchanged damage/backdrop bookkeeping while the closing owner gets zero further owner events/paints and zero post-close invalidation attempts observed via `im_win_test_closing_invalidates() == 0`; re-entrant `im_window_close` from `WM_SIZE` restore, `IM_WINDOW_FOCUS_LOST`, `IM_WINDOW_ACTIVE_CHANGED` on both edges and restore sync, `im_window_set_state(..., IM_WINDOW_NORMAL)` (verifying `false`, `IM_WINDOW_ERR_NOT_OPEN`, inactive state, and usable surviving sibling), `IM_THEME_CHANGED` palette retry during activation dispatch and paint, a sibling's deactivate callback closing a newly opening window during `ShowWindow` (verifying `im_window_open` returns `false` with `IM_WINDOW_ERR_NOT_OPEN`, closed window reports inactive, open count is 1, and surviving sibling stays usable), a sibling's synchronous deactivate callback during `im_window_run`'s `ShowWindow` attempting recursive `im_window_run_loop()` and `im_window_run(&w2, false)` (verifying both return `false`, `im_window_last_error(&w2) == IM_WINDOW_ERR_LOOP_ACTIVE`, and `g_in_run_loop` is released on opening failure), and immediate close-and-reopen of the same `im_window` struct during `ShowWindow` in `im_window_open` / `im_window_set_state` (verifying the replacement window's active state and open count are preserved uncorrupted); and NULL/closed queries plus closing an active `im_window`, verifying `window.active == false`, and reopening the same struct with `activate = false` to verify inactive first paint. and a structural check in `tests/test_boundary.py` asserting that `src/window.c` contains exactly one `InvalidateRect(` call site (inside `window_invalidate_native`), plus planted `im_win_test_fail_next_invalidate` / `im_win_test_fail_next_post` tests covering: (a) a direct activation transition with `im_win_test_fail_next_invalidate(1)` (single invalidation site, proving `IM_WINDOW_ERR_DRAW_FAILED` is recorded, the bounded `PostMessageW` self-scheduled retry completes the full-client repaint by draining the message queue with no unrelated message injected, and disabling `IM_MSG_REDRAW_RETRY` fails the test), (b) retry exhaustion (`im_win_test_fail_next_invalidate(5)` stopping after 4 bounded attempts with `IM_WINDOW_ERR_DRAW_FAILED` and `redraw_retry_pending` retained, followed by a subsequent message with `InvalidateRect` succeeding that completes the full-client repaint and clears `redraw_retry_pending`), (c) `PostMessageW` failure fallback (`im_win_test_fail_next_invalidate(1)` + `im_win_test_fail_next_post(1)` completing on the next message, plus partial-invalidation/partial-paint survival tests for interior-only damage, pre-queued opposite-corner damage, and opposite-corner damage queued AFTER the intervening partial paint before retry recovery, proving none discharges `redraw_retry_pending` and the recovered paint sees `full_redraw == true`, `dirty_count == 1`, and full-client `[0, 0, width, height)` repainting the interior), (d) `im_window_set_state` with `im_win_test_fail_next_invalidate(1)` and a nested `im_window_set_title_bar_height` callback (proving `im_window_set_state` still returns `false` with `IM_WINDOW_ERR_DRAW_FAILED` via `invalidate_fail_seq` and completes the repaint), (e) two independent bounded nested-message-drain runs where an activation callback closes a window with an outstanding update region and ONE live matching frame request (run 1 armed only with `im_window_request_frame(&w1, 0)` for `IM_MSG_FRAME_WAKE`, run 2 armed only with `im_window_request_frame(&w2, 10)` for `WM_TIMER`, each dispatched with its live matching `frame_token`, verifying `BeginPaint`/`EndPaint` validates the region with zero `window->paint` invocations, zero `window->tick` invocations across each path so removing either closing guard independently fails its run, `im_window_request_frame` returns `false`, the queue drains, teardown completes, and the sibling remains usable), and (f) C23 (`test_windows.c`) and C++23 (`tests/test_boundary.py`) compile-time assertions for preserved `im_event_kind` values `0..14`, `IM_WINDOW_ACTIVE_CHANGED == 15`, all legacy `im_event` field offsets (`kind` through `wheel_is_precise`, with `offsetof(im_event, active) > offsetof(im_event, wheel_is_precise)`) and all legacy `im_window` field offsets (`title` through `last_error`, with `offsetof(im_window, active) > offsetof(im_window, last_error)`), plus calling `im_window_is_active` from C++23 (with a planted insertion before an existing field failing the build). Done when: tests pass on Windows and fail on planted faults (preserving `pending_count`/`pending_overflow` while calling `InvalidateRect`, omitting the full-client `InvalidateRect` while resetting bookkeeping, or calling `InvalidateRect` directly or through the helper on a closing owner).

- [x] Expose `bool active` on `im_window` and `bool im_window_is_active(const im_window *window)` (readable at first paint and on every event, false when NULL or closed) plus `IM_WINDOW_ACTIVE_CHANGED` and `bool active` on `im_event` in `include/impossible/window.h`, `src/window.c`, and `src/popup.c`, populating `event.active` on every event delivery path (`send()`, `sync_window_palette()`, and owned pop-up callbacks). Done when: first paint, deactivate, reactivate, ordinary/theme events, and pop-up events all observe exact agreement across `event->active`, `window->active`, and `im_window_is_active(window)` while preserving existing `im_event_kind` and `im_event` layouts. Cheaper substitute: focus-loss only or omitting pop-up or theme event paths.
- [x] Emit `IM_WINDOW_ACTIVE_CHANGED` once per genuine active/inactive transition (`WA_INACTIVE`, `WA_ACTIVE`, `WA_CLICKACTIVE`, suppressing minimized `HIWORD(wParam) != 0` with `WM_SIZE` restore sync and deduplicating repeated notifications), preserve `IM_WINDOW_FOCUS_LOST` on external deactivate and independent `WM_KILLFOCUS`, force full-client invalidation on both edges even when `event` is NULL, returns `false`, or queues partial damage, preserve non-activating owned pop-up exclusion, and guard re-entrant `im_window_close` after every callback-capable step (`on_dismiss`, `IM_WINDOW_FOCUS_LOST`, `IM_WINDOW_ACTIVE_CHANGED`, and synchronous `ShowWindow` returning `false` with `IM_WINDOW_ERR_NOT_OPEN`). Done when: all matrix cases, full-client `canvas.full_redraw` / dirty bounds, owned-HWND exclusion, and all re-entrant close paths with zero follow-up callbacks and surviving sibling pass under Tier 1 imports. Cheaper substitute: deactivate only, skipping partial-damage override, or leaving post-dismiss callbacks unguarded.
- [x] Update `docs/guide/first-window.md` (`reviewed=2026-12-17`) and API reference comments and verify with `tools/site/build.py --check`, `tools/header_check.py`, and Windows tests in `tests/fixtures/test_windows.c` (`tests/test_boundary.py`). Done when: all checks pass and a planted suppression of either edge fails the test. Cheaper substitute: untested header fields.
- [x] Commit: `windows: expose window activation state and redraw on changes`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the activation test in `tests/fixtures/test_windows.c` fails when either deactivate or reactivate redraw is suppressed.

> **Verified:** 2026-12-18 | §22 | 9f72dbdc50ec3501b345be430a5434664851a5e1
> **Review:** `docs/reviews/d07-t01-s22.json`

## 23. Per-user storage, file guard and read OOM

> **Started:** 2026-12-18T03:50Z

Provide per-user local application data folder resolution/creation, a cross-process crash-released exclusive file transaction guard keyed by path with bounded wait, observable write/flush/replace fault boundaries for Windows tests, and a distinct out-of-memory status (`IM_NO_MEMORY`) from `im_read` so programs can coordinate safe save recovery without treating OOM or inaccessible files as damaged.

**Corrected 2026-12-18 (plan review):** Folded all 12+7 Astra plan-review findings into the build order below: (1) use a reserved unambiguous staging name `<basename>.imtx-<8hex_tid>-<16hex_qpc>-<8hex_seq>.part`, reject lock acquisition on destinations matching the reserved `.imtx-...part` or `.lock` namespaces (`IM_INVALID`), reject `im_write` callers supplying a `unique` starting with `imtx-`, and in `im_file_lock_clean_abandoned` match only exact guarded-writer staging files, skip directories/reparse points, preserve overlapping basenames (`settings.backup`), unrelated `.part` files and active writers, and test partial cleanup failure with one held staging file (`IM_SHARING_VIOLATION` + exact `removed_count`) followed by recovery; (2) fail closed on `GetFileAttributesW` errors and reparse points component-by-component across ALL ancestor directories, target, sidecar, and staging paths for both `im_app_data_dir` and `im_file_lock_acquire` (documenting the fixed Tier 0 import-budget boundary on concurrent directory substitution); (3) reject Windows path aliases in `im_file_lock_acquire` (trailing spaces, trailing dots, and 8.3 short-name `~<digits>` components -> `IM_INVALID`) so two processes cannot bypass exclusive locking through alternate spellings; (4) embed `.imtest` (`im_file_test_marker`) directly in `src/file.c` under `IM_FILE_TEST_HOOKS` AND force retention under `--gc-sections` via `target_link_options(ImpossibleFileTest INTERFACE -Wl,-u,im_file_test_marker)`, making `ImpossibleFileTest` (`EXCLUDE_FROM_ALL`, compiling `src/file.c` and `src/text.c` with `IM_FILE_TEST_HOOKS=1` and `target_link_libraries(ImpossibleFileTest PUBLIC ImpossibleSDK)`) available to external CMake consumers with an external-consumer test proving both hook execution under `--gc-sections` and shipping refusal by both `check_imports.py` and `app_build.py`; (5) inject `im_read` OOM at the REAL allocation boundary inside `src/text.c` (`im_wide` and `im_add_bytes` under `IM_FILE_TEST_HOOKS`) across all four boundaries (path conversion, initial buffer, buffer growth after successful reads, and empty-file NUL allocation) while preserving `im_read_input`'s documented `IM_FAILED` contract; (6) add real two-process read-modify-write version-check contention with byte-for-byte read-back, quarantine under the same lock, `replace=false` (`IM_EXISTS`), empty/multi-chunk writes, and byte-for-byte destination preservation (and continued absence of missing destinations) after every write/flush/replace fault; (7) enforce strict UTF-8 and full Windows single-component validation for `app_name` (including reserved device names with extensions and superscript digits, forbidden chars, controls, trailing space/dot, positive 128-byte limit) and test `LOCALAPPDATA` precedence, `USERPROFILE\AppData\Local` fallback, long env values, empty-variable fallback, concurrent folder creation, and non-directory/junction refusal at every level without CWD fallback; (8) store a resolved owned path in `im_file_lock`, enforce exact `timeout_ms == 0` single attempt and monotonic deadline on `ERROR_SHARING_VIOLATION` only (immediate return on permanent errors), and confirm `TerminateProcess` completion via `WaitForSingleObject`; and (9) add `<impossible/file_test.h>` to `tests/fixtures/header_cxx.cpp`, run `test_public_and_part_headers_compile_as_cxx23_with_extern_c_guards`, and refresh all three affected guide pages (`docs/guide/text-and-files.md`, `docs/guide/own-program.md`, `docs/guide/drawing.md`).

**Requested-by:** impossible/minesweeper 1797479294276426-fab1f9; impossible/calculator 1797480648103685-307e5f, blocked since 2026-12-17; impossible/calculator 1797480793963444-5b5fc8, blocked since 2026-12-17; impossible/sudoku 1797490285981216-11292f
**Phase:** 2
**Needs:** windows-host
**Surface:** no
**Threat model:** Windows 10/11 x64 (`kernel32.dll` Tier 0 only, zero new `abi/tiers.json` imports) with C23/C++23 callers and concurrent multi-process writers on NTFS; ordinary disk/allocation failures, partial/zero writes, persistent access/sharing denials, overlapping staging namespaces (`settings` vs `settings.backup`), path aliases (relative paths across `SetCurrentDirectory`, `/` vs `\`), untrusted/malformed `app_name` inputs (malformed UTF-8, empty, `.`/`..`, separators `/`/`\`, drive colons, Windows reserved device names with extensions or superscript digits, trailing spaces/dots, control chars, > 128 bytes), crashed/killed lock holders (`TerminateProcess`), abandoned `.imtx-*.part` staging files, reparse-point/junction targets checked fail-closed via `GetFileAttributesW` (noting that under the fixed Tier 0 import budget without handle-relative NT opens, concurrent directory substitution between attribute check and open is outside Tier 0 kernel guarantees), and external CMake test-library consumption vs shipping rejection enforced via `.imtest` embedded directly in `src/file.c` under `IM_FILE_TEST_HOOKS`.

**Build order:**

1. Extend `include/impossible/file.h` (append `IM_NO_MEMORY = 7`, `IM_BUSY = 8`, `IM_INVALID = 9` to `im_result` preserving `0..6`; declare `im_app_data_dir(const char *app_name, char **out_path)`, opaque `im_file_lock`, `im_file_lock_acquire(const char *path, uint32_t timeout_ms, im_file_lock **out)`, `im_file_lock_release(im_file_lock *lock)`, `im_file_lock_write(im_file_lock *lock, const IM_MEMORY void *data, size_t length, bool replace)`, and `im_file_lock_clean_abandoned(im_file_lock *lock, size_t *removed_count)`) and add test-only header `include/impossible/file_test.h` (`im_file_fault_kind`, `im_file_test_stats`, `im_file_test_reset`, `im_file_test_fail_next`, `im_file_test_get_stats`), registering `ImpossibleFileTest` unconditionally in `cmake/ImpossibleSDK.cmake` (compiled with `IM_FILE_TEST_HOOKS=1` and embedding `.imtest` directly inside `src/file.c` so any binary pulling file hooks retains `.imtest` even outside `impossible_add_test_program`, while `ImpossibleSDK` compiles `src/file.c` without `IM_FILE_TEST_HOOKS`) and adding `#include <impossible/file_test.h>` to `tests/fixtures/header_cxx.cpp`. Implement all functions in `src/file.c` at Tier 0 (zero new `abi/tiers.json` imports): `im_read` zeroes `*data`/`*length` on entry when non-NULL, returns `IM_INVALID` on NULL `path`/`data`/`length`, and returns `IM_NO_MEMORY` on all four allocation boundaries (path conversion, initial buffer, buffer growth, empty-file NUL allocation) while `im_read_input` preserves `IM_FAILED` on OOM and `im_file_reader_*` stays unchanged; `im_app_data_dir` validates `app_name` strictly (valid UTF-8, `1..128` bytes, no `.`/`..`/separators/forbidden chars/controls/trailing space or dot/Windows reserved device names including extensions and superscript digits), resolves `LOCALAPPDATA` with dynamic `GetEnvironmentVariableW` sizing (falling back to `USERPROFILE\AppData\Local` only when `LOCALAPPDATA` is unset/empty, refusing missing or relative roots with zero CWD fallback), fails closed on any non-directory or reparse point at root/intermediate/target levels, creates missing folders, and returns newly allocated UTF-8 `*out_path`; `im_file_lock_acquire` resolves relative paths against `GetCurrentDirectoryW`, normalizes `/` to `\`, fails closed on reparse points on parent/target/sidecar, opens `<resolved>.lock` exclusively (`CreateFileW(..., GENERIC_WRITE, 0, NULL, OPEN_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL)`) with `timeout_ms == 0` single-attempt or monotonic `ms_now()` bounded retry on `ERROR_SHARING_VIOLATION` only (`IM_BUSY` on timeout, immediate return on permanent errors); `im_file_lock_write` stages to `<resolved>.imtx-<8hex_tid>-<16hex_qpc>-<8hex_seq>.part` with `CREATE_NEW` collision retry, loops on short writes, fails on zero-byte writes, flushes, and replaces atomically (respecting `replace=false` -> `IM_EXISTS`), cleaning up staging on ordinary failures while preserving it on `IM_FILE_FAULT_ABANDON_BEFORE_REPLACE`; `im_file_lock_clean_abandoned` matches ONLY exact `<basename>.imtx-<8hex>-<16hex>-<8hex>.part` regular non-reparse files, skips directories/reparse points/overlapping basenames/unrelated `.part` files, increments `*removed_count` per actual deletion, and returns the first deletion error if any fails. Update `docs/guide/text-and-files.md` (`reviewed=2026-12-18`). Done when: `tools/header_check.py`, `tools/check_parts.py`, `tools/check_imports.py`, `tests.test_parts.PortableParts.test_public_and_part_headers_compile_as_cxx23_with_extern_c_guards`, and `tools/site/build.py --check` pass.
2. Add `file-storage-test` (`CMakeLists.txt`, `impossible_add_test_program`, linking `ImpossibleFileTest` before `ImpossibleSDK`) and `tests/fixtures/file_storage_test.c` plus `tests/test_file_storage.py` verifying on native Windows: C23/C++23 compile and exact enum value assertions (`0..9`), Tier 0 import check on shipping consumer, external CMake consumer (outside `impossible_add_test_program`) proving shipping counterpart links cleanly without `.imtest` and refuses `im_file_test_*` at link time while test-harness counterpart links `ImpossibleFileTest`, executes all fault hooks, retains `.imtest`, and is refused by both `check_imports.py` and `app_build.py` (with a mutation removing `.imtest` from `src/file.c` failing the check), `im_read` returning `IM_NO_MEMORY` at all four allocation boundaries (path, initial buffer, growth after partial read, empty-file allocation) with cleared outputs, closed handles, and clean subsequent read while `im_read_input` preserves `IM_FAILED`, `im_app_data_dir` covering `LOCALAPPDATA` precedence, `USERPROFILE` fallback, both-missing refusal, relative-root refusal, non-directory/junction refusal at intermediate/target levels with untouched external sentinel, distinct folders for two app names, and all invalid `app_name` cases, `im_file_lock` covering two-process read-modify-write version-increment contention with byte-for-byte read-back, quarantine under the same lock, `replace=false` (`IM_EXISTS`), empty and multi-chunk (> 1 MiB) writes, relative-path survival across `SetCurrentDirectory`, `timeout_ms == 0` single attempt, bounded wait `IM_BUSY`, permanent `IM_ACCESS_DENIED` immediate return, `TerminateProcess` + `WaitForSingleObject` crash release, exact-pattern `im_file_lock_clean_abandoned` preserving `settings.backup.imtx-...part`, `settings.manual.part`, and directories/reparse points, and independent fault-boundary verification (`IM_FILE_FAULT_WRITE`, `IM_FILE_FAULT_WRITE_SHORT`, `IM_FILE_FAULT_WRITE_ZERO`, `IM_FILE_FAULT_FLUSH`, `IM_FILE_FAULT_REPLACE`, `IM_FILE_FAULT_ABANDON_BEFORE_REPLACE`, `IM_FILE_FAULT_STAGE_EXISTS`) asserting per-boundary counters, downstream suppression, staging cleanup vs preservation, repeatability, and planted-fault mutations. Done when: tests pass on Windows and fail on planted faults.

- [x] Add `IM_NO_MEMORY` to `im_result` in `include/impossible/file.h` (preserving all existing enum values) and return it from `im_read` in `src/file.c` when buffer or path allocation fails instead of collapsing to `IM_FAILED`. Done when: an injected allocation failure in `im_read` returns `IM_NO_MEMORY` and existing error codes remain unchanged. Cheaper substitute: returning `IM_FAILED`.
- [x] Add per-user local application data folder resolution and creation in `include/impossible/file.h` and `src/file.c` so programs resolve an isolated per-app folder under the user's local app-data root without Windows headers. Done when: two app names resolve distinct folders created on disk and reject invalid/traversal names. Cheaper substitute: current working directory.
- [x] Add a cross-process, crash-released exclusive file transaction guard keyed by path with bounded wait in `include/impossible/file.h` and `src/file.c`, coordinating read, version check, damaged quarantine, distinct per-process staging paths, abandoned-write recovery, and atomic replace. Done when: two competing processes serialize cleanly, a killed holder releases the guard for the waiter, and bounded wait returns a clear timeout/busy status. Cheaper substitute: in-process mutex or lock file left behind after crash.
- [x] Add test-only fault injection or instrumentation hooks (excluded from shipping targets) to exercise failed write, flush, and replacement boundaries individually in Windows tests, and update `docs/guide/text-and-files.md`. Done when: each fault boundary is verified independently on Windows, shipping targets reject test hooks, and `tools/site/build.py --check` passes. Cheaper substitute: happy-path save test only.
- [x] Commit: `base: per-user storage, exclusive file transaction guard and read OOM status`

**Test checkpoint:** `python3 tools/build.py` exits 0 and each planted fault (OOM collapsing to `IM_FAILED`, dropped lock serialization, unrecovered abandoned write, or bypassed flush/replace fault boundary) fails its test.

> **Verified:** 2026-12-18 | §23 | 702bdfc174e99462732bfc458746c2bfa4c687fd
> **Review:** `docs/reviews/d07-t01-s23.json`

## 24. Retain logical client size across monitor DPI moves

> **Started:** 2026-12-18T15:52Z

Round DPI-scaled client extents cleanly instead of truncating in `src/window.c`, and preserve the requested logical DIP client size across monitor DPI moves (`WM_DPICHANGED`) while honouring user resizes, maximisation, and restored state.

**Requested-by:** impossible/minesweeper 1797546811518384-1957c0
**Phase:** 2
**Needs:** windows-host
**Surface:** no
**Threat model:** Windows 10/11 x64 (`user32.dll` Tier 1, zero new `abi/tiers.json` imports) with per-monitor DPI v2 windows moving across monitors (e.g. 144 -> 96 -> 144 DPI); odd logical DIP sizes (such as 427 by 541 DIP) whose half-pixel scaled extents drift downward under truncation or raw `WM_DPICHANGED` suggested outer rects, user resizes updating the preserved logical extent while internal DPI refits must not overwrite it, maximized or minimized windows moving across DPIs without losing their window state and applying the preserved logical extent when restored, `WM_GETMINMAXINFO` minimum-size enforcement at the new DPI, and re-entrant `im_window_close` inside `IM_DPI_CHANGED`.

**Corrected 2026-12-18 (plan review):** Folds all 6 Astra plan-review findings from `docs/reviews/07-windows/D07-T01-s24.md`: (1) use `effective_window_dpi` in `WM_GETMINMAXINFO` and `im_window_set_min_size` and test destination-DPI minimums (frame overhead, single constrained axis, restore below minimum); (2) add a private test-only frame-overhead shift seam in `src/window_state.h`/`src/window.c` and a `dpi_single_pass` mutation in `tests/test_boundary.py` so removing pass 2 fails exit 9; (3) make `fit_client_for_dpi` return `bool`, unwind `dpi_change_depth`, preserve `logical_width`/`logical_height`, and retain `pending_dpi_fit_on_restore` for retry when `GetWindowRect`/`GetClientRect`/`SetWindowPos` fails (tested with injected failures and recovery); (4) test compound transitions (`maximized -> minimized -> DPI1 -> maximized -> DPI2 -> restore -> user resize`); (5) track `dpi_fit_gen` and re-check `(st, sid, !closing, !close_pending, dpi_fit_gen == my_gen, normal state)` between passes, tested with pop-up `on_dismiss` maximizing the owner during pass 0 and restoring to preserved logical size; (6) test physical resizes at 144 DPI (`503x617` px -> `335x411` DIP and `505x619` px -> `337x413` DIP) distinguishing rounding from truncation, with distinct exit code 9 for all DPI mutations.

**Build order:**

1. Fix DPI client-size rounding and logical client-extent preservation in `src/window_state.h` and `src/window.c` (half-up rounding `dip_to_px`/`px_to_dip`, tracking `logical_width`/`logical_height`/`current_dpi`/`dpi_change_depth`/`pending_dpi_fit_on_restore` with `current_dpi` as the single source of truth after open and a test-only initial-open DPI override used only before `current_dpi` is set, two-pass `fit_client_for_dpi` using existing Tier 1 `GetWindowRect`/`GetClientRect`/`SetWindowPos` with zero new `abi/tiers.json` imports and checking `(st, sid, !closing, !close_pending)` between passes, recomputing the target outer rect on `WM_DPICHANGED` from the preserved logical DIP client extent anchored at the suggested outer rect's top-left rather than accepting the suggested outer size verbatim, checking `pending_dpi_fit_on_restore` BEFORE updating `logical_width`/`logical_height` on `SIZE_RESTORED` so restoring after a maximized/minimized DPI move never overwrites the saved logical size with the previous-DPI restore pixels, and while maximized/minimized keeping the window state intact and deferring the logical-size refit until restore). Note limit: CI runs on a single 96 DPI display so `WM_DPICHANGED` tests use fabricated messages where OS non-client frame thickness does not change between passes. Done when: moving a window with an odd DIP size (such as 427 by 541 DIP) across 144 -> 96 -> 144 DPI preserves the exact rounded client extent (`641x812 -> 427x541 -> 641x812`) without drifting down.
2. Add native Windows regression tests in `tests/fixtures/test_windows.c` and planted-fault mutations in `tests/test_boundary.py` exercising odd logical DIP sizes (427x541) across 144, 96, and 144 DPI via `GetClientRect` with deliberately shrunk suggested rects (off by >= 2 px) while asserting top-left anchor preservation, user resize (503x617) across DPIs, maximized (144 -> 96 -> restore to exact logical size) and minimized DPI moves with deferred restore refit, re-entrant close both inside `IM_DPI_CHANGED` and via an owned pop-up `on_dismiss` during DPI resize, plus verifying `tests/fixtures/test_window_input.c` (`tests/test_ui.py`). Done when: tests pass and fail when truncation or raw `WM_DPICHANGED` suggested-rect acceptance is restored.

- [x] Round scaled client extents at edges and preserve the logical DIP client extent across `WM_DPICHANGED` monitor moves in `src/window.c` while honouring user resizes, maximisation, and restored state. Done when: moving a 427 by 541 DIP window across 144 -> 96 -> 144 DPI preserves the logical client extent (`GetClientRect`) without drifting to 425 by 539 at 96 DPI. Cheaper substitute: accepting the suggested outer rect verbatim or truncating scaled DIPs.
- [x] Add regression tests in `tests/fixtures/test_windows.c` and `tests/test_boundary.py` covering odd logical client sizes across 144, 96, and 144 DPI, user resizes, and maximised/restored transitions. Done when: `python3 tools/build.py` exits 0 and reverting the fix fails the test. Cheaper substitute: testing even 96-DPI-only sizes.
- [x] Commit: `win: retain logical client size across monitor DPI moves`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the DPI move regression test fails when `src/window.c` truncates scaled client sizes or accepts the raw `WM_DPICHANGED` suggested rect.

> **Verified:** 2026-12-18 | §24 | 102c395c1c03648d14b74f66ec3fb63e871c9c26
> **Review:** `docs/reviews/d07-t01-s24.json`

## 25. Live logical client resize for open top-level windows

> **Started:** 2026-12-18T17:19Z

Add `im_window_set_client_size` (logical DIPs) to `include/impossible/window.h` and `src/window.c` so an open top-level window can switch between page layouts (such as Standard 320x481, Scientific 474x528, and Date 360x352/360x382) with DPI-aware client dimensions, reliable failure status, resize/redraw notification, and an unchanged window on refusal.

**Requested-by:** impossible/calculator 1797548056709367-630357
**Phase:** 2
**Needs:** windows-host
**Surface:** no
**Threat model:** Windows 10/11 x64 (`user32.dll` Tier 1, zero new `abi/tiers.json` imports) with C23/C++23 callers resizing open top-level windows at arbitrary monitor DPIs (96, 144, 192 DPI); invalid inputs (`NULL` window, closed/unopened window, non-positive or > 32767 logical DIPs, dimensions below `min_width`/`min_height`), maximized or minimized windows that must not be mutated or forced out of their display state, native `GetWindowRect`/`GetClientRect`/`SetWindowPos` failures leaving logical and native extents unchanged, re-entrant `im_window_close` or state changes (e.g. owned pop-up `on_dismiss` maximizing or closing the owner) during `SetWindowPos`/`WM_SIZE`, same-size calls still triggering a redraw, and subsequent `WM_DPICHANGED` moves preserving the newly requested logical extent.

**Corrected 2026-12-18 (plan review):** Folds all 5 Astra plan-review findings from `docs/reviews/07-windows/D07-T01-s25.md`: (1) snapshot `prev_outer` before fitting and roll back native geometry inside `dpi_change_depth` on pass-0 or pass-1 native failure (leaving `logical_width`/`height` untouched and setting `IM_WINDOW_ERR_DRAW_FAILED`, tested with pass-1 fault injection via negative skip-count in `im_win_test_set_dpi_fit_faults`); (2) verify exact `GetClientRect` pixel read-back (`actual.right == target_cw && actual.bottom == target_ch`) before committing logical dimensions, rolling back and refusing with `IM_WINDOW_ERR_INVALID_SIZE` when Windows native tracking constraints prevent reaching the target (tested with `1x1` DIP); (3) check `st->invalidate_fail_seq` after resize and explicit same-size `window_invalidate_full`, rolling back geometry and returning `false` with `IM_WINDOW_ERR_DRAW_FAILED` on redraw failure (tested on both resize and same-size calls); (4) check `(st, sid, !closing, !close_pending, dpi_fit_gen == my_gen, normal state)` before committing or rolling back so superseding nested `im_window_set_client_size`, `WM_DPICHANGED`, or maximize callbacks are never overwritten (tested for all three); (5) test an isolated same-size call after draining paints asserting a fresh full-client paint (`resize_skip_redraw` fails exit 10), include 192 DPI (`320x481 -> 640x962`), and assert exact `im_window_last_error` on every refusal.

**Build order:**

1. Declare `bool im_window_set_client_size(im_window *window, int width_dip, int height_dip);` in `include/impossible/window.h` (zero new `abi/tiers.json` imports, preserving existing `im_window` and `im_window_error` ABI) and implement it in `src/window.c`: validate `window != NULL`, live open state (`IM_WINDOW_ERR_NOT_OPEN`), `1 <= width_dip, height_dip <= 32767`, `min_width`/`min_height` bounds, and normal non-maximized/non-minimized display state (`IM_WINDOW_ERR_INVALID_SIZE`) BEFORE any mutation; size via two-pass `fit_client_for_dpi` at `effective_window_dpi` preserving top-left position (`SWP_NOMOVE`), leaving `st->logical_width`/`st->logical_height` untouched and returning `false` (`IM_WINDOW_ERR_DRAW_FAILED` / `IM_WINDOW_ERR_NOT_OPEN` / `IM_WINDOW_ERR_INVALID_SIZE`) on native failure or re-entrant close/state change; on success update `st->logical_width`/`st->logical_height`, clear `pending_dpi_fit_on_restore`, ensure a full-client redraw is scheduled even on same-size calls, and set `IM_WINDOW_OK`. Update `docs/guide/first-window.md` (`reviewed=2026-12-18`). Done when: `tools/header_check.py`, `tools/check_parts.py`, `tools/check_imports.py`, and `tools/site/build.py --check` pass.
2. Add native Windows regression tests in `tests/fixtures/test_windows.c` (distinct exit code 10) and planted-fault mutations in `tests/test_boundary.py` verifying Standard 320x481 -> Scientific 474x528 -> Standard 320x481 and Date 360x352 -> 360x382 at 96 and 144 DPI (including `GetClientRect`, top-left preservation, `WM_PAINT` `canvas->width`/`height`/`full_redraw`, and post-resize `WM_DPICHANGED` preservation), all refusal paths with zero mutation (NULL, closed, non-positive, > 32767, below min size, maximized, minimized, injected native fit failures, re-entrant pop-up close/maximize), and 4 planted-fault mutations (`resize_ignore_dpi`, `resize_skip_min_refusal`, `resize_skip_max_refusal`, `resize_skip_redraw`) all failing exit 10. Done when: tests pass and fail on planted faults. **Corrected 2026-12-18:** On `windows-latest` headless CI (1024x768 virtual display, `SM_CYMAXTRACK` ~788 px), `WS_OVERLAPPEDWINDOW` clamps outer heights above ~788 px, so 96 DPI tests the exact Calculator sequence (`320x481 -> 474x528 -> 320x481 -> 360x352 -> 360x382`), 144 DPI tests the scaled round-trip within `SM_CYMAXTRACK` (`320x441 -> 474x428 -> 320x441 -> 360x352 -> 360x382`), and 192 DPI tests `320x301` (`640x602` px).

- [x] Declare and implement `im_window_set_client_size` in `include/impossible/window.h` and `src/window.c` taking logical DIP width and height, returning reliable status, updating DPI-aware client dimensions and triggering resize/redraw on success, and leaving the window unchanged on refusal. Done when: an open top-level window resizes cleanly across 320x481, 474x528, 360x352, and 360x382 DIPs and refuses invalid/closed/non-positive sizes without mutation. Cheaper substitute: ignoring DPI or mutating size on refusal.
- [x] Add regression tests in `tests/fixtures/test_windows.c` and `tests/test_boundary.py` and update `docs/guide/first-window.md` for `im_window_set_client_size`. Done when: `python3 tools/build.py` and `tools/site/build.py --check` exit 0 and reverting the resize or refusal guard fails the test. Cheaper substitute: compile-only check.
- [x] Commit: `win: add im_window_set_client_size for live logical client resize`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the resize test fails when client sizing ignores DPI, skips redraw, or mutates the window on refusal.

> **Verified:** 2026-12-18 | §25 | ff69a1960fddf7fc1db9c6d37da83b81f1eb6651
> **Review:** `docs/reviews/d07-t01-s25.json`

## 26. Window client pointer-leave event

> **Started:** 2026-12-18T15:33Z

**Corrected 2026-12-18:** re-planned with `todo-graph.py replan`; the build first began at 2026-12-18T11:16Z; its review chain is kept as `docs/reviews/07-windows/D07-T01-s26-chain1.md`.

Expose `IM_POINTER_LEAVE` in `include/impossible/window.h` and implement Windows client-area leave tracking (`TrackMouseEvent`, `WM_MOUSELEAVE`, re-arming, held-pointer drag/re-entry preservation, and pen proximity) in `src/window.c`, `src/pointer.c`, and `abi/tiers.json` so programs can clear hover state reliably on fast pointer departures without calling Windows directly.

**Requested-by:** impossible/minesweeper 1797560308415050-7d3f96
**Phase:** 2
**Needs:** windows-host, display-session
**Surface:** no
**Threat model:** Windows 10/11 x64 (`user32.dll` Tier 1, single UI thread) with C23/C++23 callers; untrusted or adversarial message sequences include fast pointer exits without capture, `TrackMouseEvent` returning `FALSE`, delayed queued `WM_MOUSELEAVE` arriving after re-entry (both while `mouse_inside` is false and rapid re-entry while `mouse_inside` is still true) or inside/outside release, external `WM_QUIT` (0 and nonzero) sitting in the queue during `PeekMessageW` stale-leave draining, synchronous sent-message re-entrancy during `PeekMessageW` closing the window or transferring capture, synthetic or out-of-order `WM_MOUSELEAVE` arriving while mouse capture is held, unmatched `WM_LBUTTONUP` or capture transfer during `IM_POINTER_UP` callbacks, held-pointer drags leaving and re-entering or releasing outside the interactive client rect (including over a custom `HTCAPTION` title-bar strip), `WM_POINTERLEAVE` (`0x024A`) arriving for hovering pens, in-contact pens/touches, canceled pointers, mouse-originated leaves, touch terminations, known pens with unavailable detail queries, or failed `GetPointerType` / invalid pointer IDs, and re-entrant `im_window_close` inside `IM_POINTER_LEAVE` or `IM_POINTER_UP` callbacks.

**Corrected 2026-12-18 (plan review):** Folds all 10 Astra plan-review findings from `docs/reviews/07-windows/D07-T01-s26.md`: **Corrected 2026-12-18:** 11 folded items including quit preservation and drain re-entrancy.
(1) Stale/delayed `WM_MOUSELEAVE` reconciliation: track `mouse_inside` and `mouse_leave_armed` on `im_window_state`; cancel pending `TME_LEAVE` (`TME_LEAVE | TME_CANCEL`) on `WM_LBUTTONDOWN` capture, drain any queued stale `WM_MOUSELEAVE` for `handle` via `PeekMessageW` on every uncaptured `WM_MOUSEMOVE` (resetting `mouse_leave_armed = false` and re-arming if a stale leave was drained, covering rapid exit + re-entry while `mouse_inside` is still true) and on `WM_LBUTTONUP`, and suppress `WM_MOUSELEAVE` when `!mouse_inside` or `mouse_captured`.
(2) Capture ownership and post-callback liveness on `WM_LBUTTONUP`: snapshot `had_capture = (st && st->mouse_captured)` and `(st, sid)` before `send(IM_POINTER_UP)`; after `send`, re-verify window liveness and `had_capture && st->mouse_captured` before calling `ReleaseCapture()`, never releasing another window's or popup's capture on unmatched `WM_LBUTTONUP` or callback-driven capture transfer, and only synthesizing outside-release `IM_POINTER_LEAVE` (strictly after `IM_POINTER_UP`) or re-arming inside when this window actually owned and released capture and remains live.
(3) `WM_POINTERLEAVE` (`0x024A`) ordered decision rule in `src/pointer.c`: do not clobber `out->kind` to `IM_POINTER_KIND_MOUSE` when `GetPointerType` fails; evaluate in strict order: (a) `canceled` from `wParam` or `sample` -> emit `IM_TOUCH_CANCEL`; (b) `in_contact` from `wParam` or `sample` -> return `false`; (c) `sample.kind != IM_POINTER_KIND_PEN` (including failed `GetPointerType` leaving sentinel `IM_POINTER_KIND_TOUCH`, touch termination, or mouse-originated leave) -> return `false`; (d) `IM_POINTER_KIND_PEN` -> emit `IM_POINTER_LEAVE` (using `sample` coordinates and pen metadata when `have` is true, or fallback `lParam` client coordinates, `pointer_valid_mask == 0`, and `pointer_now_ms()` when `GetPointerType` returned `PT_PEN` but detail queries failed).
(4) Device-specific `WM_POINTERLEAVE` contract: only `IM_POINTER_KIND_PEN` proximity/hover exit emits `IM_POINTER_LEAVE`; `IM_POINTER_KIND_TOUCH` and `IM_POINTER_KIND_MOUSE` return `false` (touch-up already delivered `IM_TOUCH_UP`; mouse leave is owned exclusively by `TrackMouseEvent`/`WM_MOUSELEAVE` and outside `WM_LBUTTONUP`). Document in `include/impossible/pointer.h`.
(5) Exact C23 and C++23 ABI checks: assert exact `im_event_kind` values `0..16`, exact `offsetof(im_event, ...)` for every field, plus exact `sizeof(im_event)` and alignment in both `tests/fixtures/test_windows.c` and `tests/test_boundary.py`.
(6) Explicit `IM_POINTER_LEAVE` payload semantics: native `WM_MOUSELEAVE` delivers `x=0, y=0, pointer_id=0, pointer_kind=IM_POINTER_KIND_MOUSE, mods=current_mods(), timestamp_ms!=0, active=window->active`; outside-release `WM_LBUTTONUP` delivers the client-space release `(x, y)` with the same mouse identity and nonzero timestamp; pen `WM_POINTERLEAVE` delivers client `(x, y)`, `pointer_id`, `IM_POINTER_KIND_PEN`, pen metadata, and nonzero timestamp.
(7) Client-boundary & `HTCAPTION` strip precision: treat `(x, y)` as inside on `WM_LBUTTONUP` only when `GetClientRect` succeeds with positive dimensions and `0 <= x < rc.right && caption_h <= y < rc.bottom` (where `caption_h` is the scaled `title_bar_height` strip); test negative coordinates, exact right/bottom boundaries, `HTCAPTION` strip release, `TRACKMOUSEEVENT` field inspection (`cbSize`, `dwFlags`, `hwndTrack`), and failed `TrackMouseEvent` retry.
(8) Scope boundary: `IM_POINTER_LEAVE` is scoped to top-level `im_window` callbacks (`src/window.c`, `src/pointer.c`); `src/popup.c` and `src/host.c` (`im_win_event_to_input`) stay unchanged, documented in `docs/guide/first-window.md`, with a test verifying entering an owned popup clears owner hover without disturbing popup capture. **Corrected 2026-12-18:** `src/popup.c` adds the read-only `im_win_popup_any_captured()` helper so top-level capture release checks never disturb owned-popup capture; popup event delivery stays unchanged.
(9) Focus/activation/secondary-button regressions: test `WM_ACTIVATE(WA_INACTIVE)`, `WM_KILLFOCUS`, owned-popup activation, and right/middle button movement + leave without changing capture semantics.
(10) Executable negative checks: verify on Windows with `tests/test_boundary.py` (`test-windows.exe`), `tests/test_parts.py` (`want_hw` updated with `TrackMouseEvent`, `PeekMessageW`, and `PostQuitMessage` at Tier 1), and planted-fault mutations covering leave suppression, missing re-arm, capture suppression, failed-arm retry, cancel precedence, duplicate mouse `WM_POINTERLEAVE`, and ABI layout drift.
(11) `WM_QUIT` preservation and re-entrancy during `drain_stale_mouse_leave`: inspect with `PM_NOREMOVE` before `PM_REMOVE` and re-post any retrieved `WM_QUIT` with `PostQuitMessage((int)stale.wParam)` (preserving both 0 and nonzero exit codes, exercised both before `PM_NOREMOVE` and between `PM_NOREMOVE` and `PM_REMOVE` plus a `no_quit_repost` mutation), and revalidate `(st, sid, !closing, !close_pending, !mouse_captured, g_capture_owner == NULL)` after every drain before arming or sending `IM_POINTER_LEAVE`, tested with rapid re-entry, drain-triggered closure and capture transfer, `GetClientRect` lookup failure on captured release, per-iteration fresh `IM_POINTER_UP` strictly before `IM_POINTER_LEAVE` ordering, unmatched up, capture transfer, and `WM_QUIT(0)`/`WM_QUIT(7)` preservation.

**Build order:**

1. Add `TrackMouseEvent` to `abi/tiers.json` Tier 1 (`user32.dll`) and `want_hw` in `tests/test_parts.py`, append `IM_POINTER_LEAVE` (`16`) to `im_event_kind` in `include/impossible/window.h` (preserving all existing `im_event_kind` values `0..15` and `im_event` field offsets), add `mouse_leave_armed` plus a test-only `TrackMouseEvent` hook seam to `src/window_state.h`, implement client-area leave tracking (`TrackMouseEvent(TME_LEAVE)` on `WM_MOUSEMOVE` when not captured, `WM_MOUSELEAVE` clearing `mouse_leave_armed` and emitting `IM_POINTER_LEAVE` unless captured, held-pointer drag/re-entry preservation with `WM_LBUTTONUP` re-arming inside or emitting `IM_POINTER_LEAVE` outside, `WM_CAPTURECHANGED` clearing `mouse_leave_armed`, and `WM_POINTERLEAVE` `0x024A` decoding in `src/pointer.c` emitting `IM_POINTER_LEAVE` on hover/proximity exit, suppressing while `in_contact`, and emitting `IM_TOUCH_CANCEL` when canceled) in `src/window.c` and `src/pointer.c`, and update `docs/guide/first-window.md` (`reviewed=2026-12-18`). Done when: `tools/header_check.py`, `tools/check_parts.py`, `tools/check_imports.py`, and `tools/site/build.py --check` pass.
2. Add native Windows tests in `tests/fixtures/test_windows.c` and `tests/test_boundary.py` proving client-exit `IM_POINTER_LEAVE` delivery, one-shot arming and re-arming after re-entry, `TrackMouseEvent` failure retry, held-pointer drag/re-entry preservation and outside-release `IM_POINTER_LEAVE`, pen proximity leave vs in-contact suppression vs cancel via `WM_POINTERLEAVE`, re-entrant close inside `IM_POINTER_LEAVE`, Tier 1 import enforcement, and C23/C++23 layout assertions. Done when: tests pass on Windows and fail on planted faults.

- [x] Add `TrackMouseEvent` to `abi/tiers.json` Tier 1 and declare `IM_POINTER_LEAVE` in `include/impossible/window.h` preserving all existing enum values and struct layouts. Done when: `tools/header_check.py`, `tools/check_imports.py`, and C23/C++23 layout assertions pass. Cheaper substitute: omitting `abi/tiers.json` or reusing `IM_POINTER_CANCEL`.
- [x] Implement client-area leave tracking (`TrackMouseEvent` / `WM_MOUSELEAVE`), re-arming on subsequent moves, held-pointer preservation for drag and re-entry, and pen proximity leave handling in `src/window.c`, updating `docs/guide/first-window.md`. Done when: fast pointer departures emit `IM_POINTER_LEAVE`, re-entry re-arms tracking, held drags keep capture/buttons intact, and `tools/site/build.py --check` passes. Cheaper substitute: one-shot tracking without re-arming or clearing held drags on leave.
- [x] Add native Windows regression tests in `tests/fixtures/test_windows.c` and `tests/test_boundary.py` covering client exit, re-entry re-arming, held-pointer drag/re-entry, pen proximity, and Tier 1 import checks. Done when: `python3 tools/build.py` exits 0 and suppressing `WM_MOUSELEAVE` or re-arming fails the test. Cheaper substitute: compile-only check.
- [x] Commit: `win: add IM_POINTER_LEAVE client exit tracking`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the pointer-leave test in `tests/fixtures/test_windows.c` fails when leave tracking or re-arming is suppressed.

> **Verified:** 2026-12-18 | §26 | 9a79c7c01090f890624b5b848ad6d6030e1eb2f7
> **Review:** `docs/reviews/d07-t01-s26.json`

## 27. File test observers, disk-full and im_move OOM

> **Started:** 2026-12-18T17:41Z

Extend `D07 T01 §23` (`include/impossible/file.h`, `include/impossible/file_test.h`, `src/file.c`) with distinct `IM_NO_MEMORY` reporting in `im_move` on wide-path allocation failure, an independent `IM_FILE_FAULT_DISK_FULL` fault hook after a partial staging write, and a test-only `im_file_test_set_observer` callback firing synchronously at staging creation, after writing before flush, after flush before replacement, and after publication before return so multi-process crash-kill tests can synchronize at every transaction boundary while keeping all test hooks exclusive to `ImpossibleFileTest`.

**Requested-by:** impossible/calculator 1797581979587338-33e9b1; impossible/sudoku 1797587050617943-ab4851
**Phase:** 2
**Needs:** windows-host
**Surface:** no
**Threat model:** Windows 10/11 x64 (`kernel32.dll` Tier 0 only, zero new `abi/tiers.json` imports) with C23/C++23 callers and concurrent multi-process writers on NTFS; `im_move` encountering NULL paths (`IM_INVALID`) or wide-path allocation failure on either valid path (`IM_NO_MEMORY`) without moving or mutating source/destination, partial staging writes interrupted by disk-full (`IM_FILE_FAULT_DISK_FULL`) leaving the target untouched and cleaning up the partial staging file without calling flush or replace, child processes killed (`TerminateProcess`) while holding `im_file_lock` at each of the four synchronous `im_file_test_set_observer` boundaries (after stage create, after write before flush, after flush before replace, after publish before return) verifying target bytes, OS crash lock release, and `im_file_lock_clean_abandoned` recovery, and shipping binaries refusing `ImpossibleFileTest` / `.imtest` hooks at both link and `check_imports.py`/`app_build.py` time.

**Corrected 2026-12-18 (plan review):** Folds all 5 Astra plan-review findings from `docs/reviews/07-windows/D07-T01-s27.md`: (1) prove `IM_FILE_FAULT_DISK_FULL` writes a nonempty, strictly partial prefix (`part / 2u` when `part > 1u`) before failing via `im_file_test_stats.disk_full_partial_bytes` (appended preserving fields `0..5`), cover 1-byte and delayed multi-chunk injection (`after_calls > 0`), assert `IM_FAILED`, and reject a mutation skipping the partial write; (2) capture observer-time `im_file_test_get_stats()` counters and staging/target file contents across all four boundaries, verify ordered single firing `[1,2,3,4]`, zero later notifications after failure or `IM_EXISTS`, and reject mutations relocating observer calls; (3) add an observer-only external CMake shipping consumer verifying unresolved `im_file_test_set_observer` against `ImpossibleSDK` plus `.imtest` refusal against `ImpossibleFileTest`; (4) extend C23 and C++23 probes to register typed `im_file_test_observer`, pin `IM_FILE_FAULT_DISK_FULL == 9` and `IM_FILE_TX_* == 1..4`, verify context identity and reset/unregistration, and extend `g_ft_armed`/`g_ft_after` arrays and bounds to `1..9`; (5) validate `NULL` `from`/`to` before either `im_wide` call (`IM_INVALID` even with `IM_FILE_FAULT_READ_ALLOC` armed), preserve `IM_EXISTS` without replacement, and verify retry succeeds after each one-shot allocation fault.

**Build order:**

1. Update `include/impossible/file.h` (document `im_move` returning `IM_INVALID` on NULL path and `IM_NO_MEMORY` on wide-path allocation failure without moving), `include/impossible/file_test.h` (append `IM_FILE_FAULT_DISK_FULL = 9` preserving `0..8`, add `im_file_tx_stage` enum `1..4`, `im_file_test_observer` typedef with `IM_CONTEXT void *user`, and `im_file_test_set_observer`), and `src/file.c` (implement `im_move` `IM_INVALID`/`IM_NO_MEMORY`, `IM_FILE_FAULT_DISK_FULL` writing a partial staging prefix then failing before flush/replace and deleting the partial stage, and synchronous `im_file_test_set_observer` firing at all four boundaries in `write_staged_file` and cleared by `im_file_test_reset`, keeping all hooks under `IM_FILE_TEST_HOOKS`, Tier 0, and `.imtest` shipping refusal intact), plus update `docs/guide/text-and-files.md` (`reviewed=2026-12-18`). Done when: `tools/header_check.py`, `tools/check_parts.py`, `tools/check_imports.py`, and `tools/site/build.py --check` pass.
2. Extend `tests/fixtures/file_storage_test.c` and `tests/test_file_storage.py` to test both `im_move` wide-path OOM failures (`from` and `to`) with source/destination untouched plus NULL path refusal, `IM_FILE_FAULT_DISK_FULL` after a partial staging write (verifying `flush_calls == 0`, `replace_calls == 0`, target unchanged, partial stage deleted), parent-synchronized child kill (`TerminateProcess`) at each of the four observer boundaries verifying exact bytes, crash lock release, and `im_file_lock_clean_abandoned` cleanup, shipping refusal, and planted-fault mutations covering `im_move` OOM, `IM_FILE_FAULT_DISK_FULL`, and observer firing. Done when: tests pass on Windows and fail on planted faults.

- [x] Return `IM_NO_MEMORY` distinctly in `im_move` on either valid path's wide-string allocation failure without moving, and document it in `include/impossible/file.h`. Done when: both path OOM faults return `IM_NO_MEMORY` and leave source/destination untouched. Cheaper substitute: returning `IM_FAILED`.
- [x] Add `IM_FILE_FAULT_DISK_FULL` (after a partial stage write) and `im_file_test_set_observer` (firing at staging creation, post-write pre-flush, post-flush pre-replace, and post-publish pre-return) exclusively under `ImpossibleFileTest` (`IM_FILE_TEST_HOOKS`). Done when: a parent process can block and kill a child at each boundary and verify bytes, crash lock release, and abandoned-stage cleanup while shipping builds stay clean. Cheaper substitute: post-return counters only.
- [x] Extend `tests/fixtures/file_storage_test.c`, `tests/test_file_storage.py`, and `docs/guide/text-and-files.md`. Done when: `python3 tools/build.py` and `tools/site/build.py --check` exit 0 and planted faults fail. Cheaper substitute: compile-only check.
- [x] Commit: `base: file test transaction observers, disk-full fault and im_move OOM`

**Test checkpoint:** `python3 tools/build.py` exits 0 and `tests/test_file_storage.py` fails when `im_move` OOM status, `IM_FILE_FAULT_DISK_FULL`, or any observer boundary is reverted.

> **Verified:** 2026-12-18 | §27 | 73c65d6bdd18f1fb7d1d345f78905e9fbefa86e5
> **Review:** `docs/reviews/d07-t01-s27.json`

## 28. Cancellable user window close callback

> **Started:** 2026-12-18T18:15Z

Add an optional `on_close` callback to `im_window` (`include/impossible/window.h`, `src/window.c`) that runs on user close requests (title-bar close button, system menu Close, Alt+F4 / `WM_CLOSE`) and vetoes teardown when it returns `false` so applications can keep the live window and unsaved session open for retry on failed saves, while explicit programmatic `im_window_close` still closes unconditionally.

**Requested-by:** impossible/sudoku 1797587050631349-a99068
**Phase:** 2
**Needs:** windows-host, display-session
**Surface:** no
**Threat model:** Windows 10/11 x64 (`user32.dll` Tier 1, zero new `abi/tiers.json` imports) with C23/C++23 callers; user close requests delivered via `WM_CLOSE` or `WM_SYSCOMMAND(SC_CLOSE)` (title-bar X, system menu Close, Alt+F4) when `on_close` is `NULL` (default close), returns `false` (veto keeping window live, paintable, responsive, and owned pop-ups intact), or returns `true` (teardown); re-entrant `WM_CLOSE` delivered while `on_close` is in flight guarded by `st->in_on_close` so `on_close` never recurses; `on_close` calling `im_window_close(window)` directly without double-teardown; `WM_CLOSE` arriving on a window that is already closing/close_pending suppressed; explicit programmatic `im_window_close` always bypassing `on_close`; and appending `on_close` at the end of `im_window` preserving zero-default initialization and every existing field offset.

**Corrected 2026-12-18 (plan review):** Folds all 5 Astra plan-review findings from `docs/reviews/07-windows/D07-T01-s28.md`: (1) test same-window veto -> retry -> allow sequence (`call_count` 1 -> 2, preserved state, clean teardown proving `in_on_close` clears after veto); (2) test `WM_SYSKEYDOWN(VK_F4, Alt)` both handled (`event` returns `true`, suppressing `on_close`) and unhandled (`event` returns `false`, reaching `on_close` once via `DefWindowProcW`); (3) test `WM_CLOSE` suppression during both programmatic owner teardown (owned pop-up `on_dismiss` sending `WM_CLOSE`) and `close_pending` draw-failure state (`call_count == 0`, preserved `last_error`, single teardown); (4) test `on_close` calling `im_window_close(window)` and returning both `false` and `true` (asserting explicit close precedence, single popup dismissal, `IM_WINDOW_OK` preserved, `open_count == 0`); (5) update the `im_window` header ownership comment and add C11/C++23 assertions for pre-change x64 offsets, `on_close` appended position/signature, and omitted-field `NULL` initialization in `tests/test_boundary.py`.

**Build order:**

1. Append optional `bool (*on_close)(struct im_window *window);` at the end of `im_window` in `include/impossible/window.h` (zero-default compatible; zero new `abi/tiers.json` imports), add `bool in_on_close;` to `src/window_state.h`, wire `WM_CLOSE` in `src/window.c` to invoke `on_close` with liveness and re-entrancy (`in_on_close`) guards and veto teardown when it returns `false` while keeping programmatic `im_window_close` unconditional, and update `docs/guide/first-window.md` (`reviewed=2026-12-18`). Done when: `tools/header_check.py`, `tools/check_parts.py`, `tools/check_imports.py`, and `tools/site/build.py --check` pass.
2. Add native Windows regression tests in `tests/fixtures/test_windows.c` (distinct exit code 11) and planted-fault mutations in `tests/test_boundary.py` verifying `WM_CLOSE` and `WM_SYSCOMMAND(SC_CLOSE)` veto (`on_close` returning `false` keeps window alive, paintable, and responsive with owned pop-up intact), re-entrant `WM_CLOSE` suppression, re-entrant `im_window_close` inside `on_close`, allow (`on_close` returning `true`), `NULL` default behavior, explicit `im_window_close` bypass, and planted-fault mutations (`close_ignore_veto`, `close_allow_reentrant_on_close`) failing exit 11. Done when: tests pass on Windows and fail on planted faults.

- [x] Append `on_close` to `im_window` in `include/impossible/window.h` and intercept `WM_CLOSE` in `src/window.c` so returning `false` vetoes user close (title bar, system menu, Alt+F4) without tearing down the window while returning `true` or `NULL` closes normally and `im_window_close` always closes. Done when: vetoed user close keeps the window open and responsive and `im_window_close` tears it down cleanly. Cheaper substitute: destroying the window before notifying the app.
- [x] Add regression tests in `tests/fixtures/test_windows.c` and `tests/test_boundary.py` and update `docs/guide/first-window.md`. Done when: `python3 tools/build.py` and `tools/site/build.py --check` exit 0 and reverting `WM_CLOSE` veto fails the test. Cheaper substitute: compile-only check.
- [x] Commit: `win: add cancellable on_close callback for user close requests`

**Test checkpoint:** `python3 tools/build.py` exits 0 and `tests/fixtures/test_windows.c` fails when `WM_CLOSE` ignores `on_close` returning `false`.

> **Verified:** 2026-12-18 | §28 | 2e46be1e759d4c758bbc7200a02f575e3b5fb11f
> **Review:** `docs/reviews/d07-t01-s28.json`

## 29. Native capture cancellation for open windows

> **Started:** 2026-12-18T20:36Z

Expose `bool im_window_cancel_capture(im_window *window);` in `include/impossible/window.h` and implement it in `src/window.c` (with Tier 1 `GetCapture` in `abi/tiers.json`) so an application can release only this window's active capture on page or mode transitions, coordinating `capture_gen`, queued releases, callbacks, and leave tracking without ever stealing another window's or pop-up's capture.

**Requested-by:** impossible/calculator 1797625883834032-969b0c
**Phase:** 3
**Needs:** windows-host, display-session
**Surface:** no
**Threat model:** Windows 10/11 x64 (`user32.dll` Tier 1 with `GetCapture` added to `abi/tiers.json`, preserving `im_window` ABI and all existing x64 offsets) with C23/C++23 callers; `NULL`, closed, or closing/close_pending windows returning `false` without mutating global capture state; uncaptured windows returning `false` with `IM_WINDOW_OK` without calling `ReleaseCapture()` and without stealing a second top-level window's or owned pop-up's active Win32 capture (`GetCapture() != handle`); active capture on `window` released synchronously with `capture_gen++` so any queued `WM_LBUTTONUP` from the cancelled generation never releases a later re-acquired capture; `releasing_capture` suppressing spurious `WM_CAPTURECHANGED` `IM_POINTER_CANCEL` callbacks during explicit cancellation while preserving `IM_POINTER_CANCEL` for external capture loss; stale `WM_MOUSELEAVE` drained and hover/leave tracking reconciled (`arm_mouse_leave` when cursor is inside interactive client, `IM_POINTER_LEAVE` when cursor is outside and `mouse_inside` was true, respecting liveness guards if a callback closes or re-captures the window).

**Corrected 2026-12-18 (plan review):** Folds all 6 Astra plan-review findings from `docs/reviews/07-windows/D07-T01-s29.md`: (1) drain already-queued `WM_LBUTTONUP` messages for `handle` via `PeekMessageW(..., WM_LBUTTONUP, WM_LBUTTONUP, PM_REMOVE)` inside `im_window_cancel_capture` alongside `capture_gen++` so a posted old release never releases a later re-acquired capture (tested with `PostMessageW(WM_LBUTTONUP)` -> cancel -> synchronous `WM_LBUTTONDOWN` -> pump -> genuine `WM_LBUTTONUP`); (2) track per-window active touch/pen contact IDs in `im_window_state` (`active_pointer_ids`/`suppressed_pointer_ids`) so `im_window_cancel_capture` cancels active single pen and concurrent touch contacts and suppresses their stale `WM_POINTERUPDATE`/`WM_POINTERUP`/`WM_POINTERCAPTURECHANGED` until a new `WM_POINTERDOWN`; (3) explicitly add Tier 1 `GetCapture` to `abi/tiers.json` (`user32.dll`) while keeping `sizeof(im_window) == 408` and all 7 x64 offsets unchanged; (4) require all three mouse ownership conditions (`st->mouse_captured && g_capture_owner == st && GetCapture() == handle`) before calling `ReleaseCapture()`, testing zero `IM_POINTER_CANCEL` on explicit cancel, 1 on subsequent external loss, and untouched capture for sibling window, owned pop-up, and independently acquired same-HWND `SetCapture`; (5) reconcile hover via `GetCursorPos` + `ScreenToClient` + `point_in_interactive_client` after balanced `drain_mouse_leave_depth` and liveness checks, emitting `IM_POINTER_LEAVE` once on cursor-query failure if `mouse_inside` was true; (6) preserve prior fatal `last_error` on `close_pending`, set `IM_WINDOW_ERR_NOT_OPEN` on closed/unopened, `IM_WINDOW_OK` on uncaptured, and roll back SDK ownership with `IM_WINDOW_ERR_DRAW_FAILED` on `ReleaseCapture()` failure (tested with `im_win_test_set_cancel_capture_faults` and 4 planted-fault mutations failing exit 12).

**Build order:**

1. Declare `bool im_window_cancel_capture(im_window *window);` in `include/impossible/window.h` (zero new `abi/tiers.json` imports, preserving `im_window` ABI) and implement it in `src/window.c` and `src/pointer.c`: release only this window's mouse/pen/touch capture, advance `capture_gen` so queued `WM_LBUTTONUP` releases from the cancelled generation do not release a later capture, call `ReleaseCapture()` only when `GetCapture() == handle` (never stealing another window's capture), reconcile leave/hover tracking cleanly, and update `docs/guide/first-window.md`. Done when: `tools/header_check.py`, `tools/check_parts.py`, `tools/check_imports.py`, and `tools/site/build.py --check` pass. **Corrected 2026-12-18:** adds Tier 1 `GetCapture` to `abi/tiers.json` (`user32.dll`) and tracks per-window touch/pen contact IDs in `src/window_state.h` and `src/window.c`.
2. Add native Windows regression tests in `tests/fixtures/test_windows.c` and planted-fault mutations in `tests/test_boundary.py` proving real Win32 capture release on `window`, non-interference with a second window's active capture, `capture_gen` protection against stale queued releases, pen/touch capture cancellation, hover/leave reconciliation, and NULL/closed/uncaptured no-op behavior. Done when: tests pass on Windows and fail on planted faults.

- [x] Declare and implement `im_window_cancel_capture` in `include/impossible/window.h`, `src/window.c`, and `src/pointer.c` releasing only this window's mouse/pen/touch capture, coordinating `capture_gen`, queued releases, and leave tracking without stealing another window's capture. Done when: real Win32 capture on this window is released cleanly while another window's capture stays intact. Cheaper substitute: calling `ReleaseCapture()` unconditionally.
- [x] Add regression tests in `tests/fixtures/test_windows.c` and `tests/test_boundary.py` and update `docs/guide/first-window.md`. Done when: targeted tests and four-shard CI pass and planted faults fail. Cheaper substitute: mock-only test.
- [x] Commit: `win: add im_window_cancel_capture for safe per-window capture release`

**Test checkpoint:** Targeted Windows window/boundary tests pass, planted faults fail, and four-shard `build.yml` CI passes.

> **Verified:** 2026-12-19 | §29 | 2d5f92af3f874f15489123c8249d3932259f482e
> **Review:** `docs/reviews/d07-t01-s29.json`

## 30. Atomic multi-file and directory publication

> **Started:** 2026-12-18T22:57Z

Add `im_publish_entry` and `im_publish_dir` in `include/impossible/file.h`, `src/file.c`, and `include/impossible/file_test.h` (adding `RemoveDirectoryW` to `abi/tiers.json` Tier 0 `kernel32.dll`) so callers can publish related files (such as PNG + `layout.json`) together, atomically, into a fresh nonexistent destination directory without deleting foreign replacements or leaving a partial pair on short write, full disk, occupied, or locked files, with `ImpossibleFileTest` stage faults on each output.

**Requested-by:** impossible/calculator 1797625883834032-969b0c
**Phase:** 3
**Needs:** windows-host
**Surface:** no
**Threat model:** Windows 10/11 x64 (`kernel32.dll` Tier 0, adding only `RemoveDirectoryW` to `abi/tiers.json`) with C23/C++23 callers; `NULL`/empty/duplicate (case-insensitive on NTFS)/traversal/reserved/reparse-point entry names or destination paths refused with `IM_INVALID` or `IM_ACCESS_DENIED`; existing destination file, directory, or foreign replacement created concurrently between staging and publish refused with `IM_EXISTS` via `MoveFileExW(w_stage, w_dest, MOVEFILE_WRITE_THROUGH)` (never `MOVEFILE_REPLACE_EXISTING`) without ever deleting or modifying `dir_path`; unique private sibling staging directory (`<resolved>.imtx-<tid>-<qpc>-<seq>.dir`) created exclusively with `CreateDirectoryW` collision retry; every entry written exclusively (`CREATE_NEW`), fully written and `FlushFileBuffers`-flushed with per-output `ImpossibleFileTest` faults (`IM_FILE_FAULT_WRITE`, `IM_FILE_FAULT_WRITE_SHORT`, `IM_FILE_FAULT_WRITE_ZERO`, `IM_FILE_FAULT_FLUSH`, `IM_FILE_FAULT_DISK_FULL`, `IM_FILE_FAULT_REPLACE`, `IM_FILE_FAULT_ABANDON_BEFORE_REPLACE`) and synchronous observers; any failure before publish deletes only staged files and calls `RemoveDirectoryW` on the private staging directory leaving zero partial output at `dir_path`; shipping builds link cleanly with zero `.imtest` section.

**Corrected 2026-12-19 (plan review):** Folds all 7 Astra plan-review findings from `docs/reviews/07-windows/D07-T01-s30.md`: (1) re-verifies `check_not_reparse_w` on staging dir and ancestors before each entry write, before publish, and before cleanup (refusing to delete any substituted reparse point, matching `im_file_lock_write`'s documented Tier 0 path-based scope in `docs/guide/text-and-files.md`), tested with observer-driven substitution + untouched sentinel; (2) uses bounded `passing()` retries on `DeleteFileW`/`RemoveDirectoryW` during rollback, continues removing all remaining owned entries if one is held, preserves `IM_FILE_FAULT_ABANDON_BEFORE_REPLACE` as intentional staging retention, and exposes `im_publish_dir_clean_abandoned(const char *dir_path, size_t *removed_count)` for crash/post-lock recovery (tested with a real held handle + recovery after release); (3) defines exact public signatures (`im_publish_entry{const char *name; const IM_MEMORY void *data; size_t length;}`, `im_publish_dir(const char *dir_path, const im_publish_entry *entries, size_t count)`, `im_publish_dir_clean_abandoned`), allows 0-byte entries (`length == 0`), refuses `NULL`/empty/`count == 0`/`length > 0 && !data` before creating staging with zero filesystem mutations; (4) validates every entry name as a single safe component (no `/`, `\`, `:`, control chars, `.`, `..`, trailing spaces/dots, DOS device names with/without extension, 8.3 short names, `*.lock`, `*.imtx-*.part`, `*.imtx-*.dir`), rejects ASCII case-insensitive duplicates upfront and Unicode NTFS collisions via `CREATE_NEW` -> `IM_INVALID`, and reserves `*.imtx-*.dir`; (5) adds output-index-targeted `im_file_test_fail_next_output(im_file_fault_kind kind, size_t output_index, uint32_t after_calls)` in `include/impossible/file_test.h` independent of multi-chunk/short/empty predecessors, testing both output 0 and output 1 across `WRITE`, `WRITE_SHORT`, `WRITE_ZERO`, `FLUSH`, `DISK_FULL`, plus `REPLACE`/`ABANDON_BEFORE_REPLACE` at the single commit boundary; (6) asserts destination absence at every pre-commit observer boundary, exact byte read-back of both outputs, collision retry preserving foreign `.dir`, sibling enumeration after failures, competing publishers, occupied file/dir, and planted faults; (7) adds C23 and C++23 linking consumers calling `im_publish_dir` + `im_publish_dir_clean_abandoned`, verifies `RemoveDirectoryW` is the sole Tier 0 addition, and verifies shipping clean vs instrumented `--gc-sections` refusal by both `check_imports.py` and `app_build.py`.

**Build order:**

1. Add `RemoveDirectoryW` to Tier 0 `kernel32.dll` in `abi/tiers.json`, declare `im_publish_entry` and `im_publish_dir` in `include/impossible/file.h`, implement `im_publish_dir` in `src/file.c` (validating `dir_path`, ancestors, reparse points, and all entry names including case-insensitive duplicates; staging into a unique sibling `<resolved>.imtx-<tid>-<qpc>-<seq>.dir`; writing and flushing each entry with `ImpossibleFileTest` per-output faults and observers; publishing atomically with `MoveFileExW(..., MOVEFILE_WRITE_THROUGH)` without `MOVEFILE_REPLACE_EXISTING`; cleaning up only the private staging directory on failure), and update `docs/guide/text-and-files.md`. Done when: `tools/header_check.py`, `tools/check_parts.py`, `tools/check_imports.py`, and `tools/site/build.py --check` pass.
2. Add native Windows regression tests in `tests/fixtures/file_storage_test.c` and `tests/test_file_storage.py` covering multi-file atomic publication (PNG + JSON pair), C23/C++23 ABI checks, invalid/duplicate/traversal entry names, reparse-point refusal, short write, `IM_FILE_FAULT_DISK_FULL` on output 0 and output 1, flush/replace/abandon faults, occupied/foreign destination refusal without deleting foreign files (including concurrent TOCTOU creation via observer), and shipping `.imtest` refusal. Done when: tests pass on Windows and fail on planted faults.

- [x] Declare and implement atomic multi-file / directory publication in `include/impossible/file.h` and `src/file.c` with `ImpossibleFileTest` per-output stage faults in `include/impossible/file_test.h`. Done when: a multi-file pair publishes all-or-nothing without deleting foreign replacements or leaving partial files on disk-full, short write, or locked/occupied destinations. Cheaper substitute: sequential unguarded writes.
- [x] Add regression tests in `tests/fixtures/file_storage_test.c` and `tests/test_file_storage.py` and update `docs/guide/text-and-files.md`. Done when: targeted file storage tests and four-shard CI pass and planted faults fail. Cheaper substitute: single-file test only.
- [x] Commit: `base: add atomic multi-file directory publication with per-output test faults`

**Test checkpoint:** Targeted file storage tests pass, planted faults fail, and four-shard `build.yml` CI passes.

> **Verified:** 2026-12-19 | §30 | d81312aed73e759a7c25b0aea675f73adde7949e
> **Review:** `docs/reviews/d07-t01-s30.json`

## 31. Dark-mode native title bar

> **Started:** 2026-12-18T23:34Z

Apply `DWMWA_USE_IMMERSIVE_DARK_MODE` (attribute 20) in `src/window.c` so every SDK window's native frame and title bar matches its dark or light appearance from the first frame shown without a white flash, updates live on `IM_THEME_CHANGED`, supports explicit light/dark override for apps with their own theme setting (Calculator, Minesweeper, Sudoku), leaves high-contrast frames to the system, and degrades gracefully when the attribute is unsupported.

**Requested-by:** impossible/watcher 1797628361281498-7596f1
**Phase:** 3
**Needs:** windows-host, display-session
**Surface:** no
**Threat model:** Windows 10/11 x64 (`dwmapi.dll` `DwmSetWindowAttribute` already in `abi/tiers.json` Tier 1 `resolved`, zero new `abi/tiers.json` imports) with C23/C++23 callers; `im_window_theme_mode` (`IM_WINDOW_THEME_AUTO = 0`, `IM_WINDOW_THEME_LIGHT = 1`, `IM_WINDOW_THEME_DARK = 2`) appended at the end of `im_window` preserving zero-default initialization (`AUTO`) and every existing x64 field offset; `im_window_set_theme_mode(window, mode)` rejecting `NULL` window, invalid enum values, or closing/non-live open windows with `false` without mutating state; `DWMWA_USE_IMMERSIVE_DARK_MODE` (20) applied before `ShowWindow` so the first visible frame has no white title-bar flash, re-applied on `IM_THEME_CHANGED` / `sync_window_palette` and on live `im_window_set_theme_mode`; high contrast (`appearance.high_contrast == true`) leaving the frame to the system (never forcing dark `TRUE` and clearing any previously forced `TRUE` back to `FALSE`); missing `dwmapi.dll` or unsupported attribute `HRESULT` ignored cleanly with `IM_WINDOW_OK`; UI-thread safety and re-entrancy preserved across open/reopen/close.

**Corrected 2026-12-19 (plan review):** Folds all 6 Astra plan-review findings from `docs/reviews/07-windows/D07-T01-s31.md`: (1) uses `palette.theme == IM_CONTRAST` (not nonexistent `high_contrast`) and tracks `last_frame_system_theme` in `im_window_state` so high contrast clears attribute 20 even during accent-fallback reads without publishing a mixed `last_appearance`, and restores attribute 20 on equal-snapshot recovery after contrast exit; (2) updates both C23 and C++23 ABI probes in `tests/test_boundary.py` to `sizeof(im_window) == 416` with `offsetof(im_window, theme_mode) == 408` while preserving every prior offset assertion, verifying enum values, zero-init, and `im_window_set_theme_mode` linkage, and documenting caller rebuild in `docs/guide/first-window.md`; (3) separates supported-host `DwmGetWindowAttribute(hwnd, 20)` read-back (never counting an unexecuted assertion as a pass) from deterministic injected missing-module / missing-proc / failed-HRESULT tests and adds light-system forced-dark visual/read-back verification; (4) adds `im_win_test_set_before_show_hook` immediately before `ShowWindow` in `src/window.c` verifying AUTO dark and forced dark before show for activating and non-activating opens, plus a planted-fault mutation moving application after show (exit 13); (5) defines and tests pre-open/reopen persistence, closing-window refusal (`IM_WINDOW_ERR_NOT_OPEN`), wrong-thread refusal, direct invalid `theme_mode` field handling (treated as `AUTO`), `last_error` semantics, nested `IM_THEME_CHANGED` setter calls, closing callbacks, replacement windows, and sibling window isolation; (6) applies `apply_native_frame_theme` directly in `im_window_set_theme_mode` (bypassing equal-snapshot early return) for immediate forced-light -> forced-dark -> AUTO restoration, override retention across system changes, contrast exit restoration, and `NULL`/handled event callbacks, with separate planted-fault mutations for post-show application, omitted `sync_window_palette` sync, stale AUTO restoration, and omitted contrast clearing.

**Build order:**

1. Add `im_window_theme_mode` (`IM_WINDOW_THEME_AUTO = 0`, `IM_WINDOW_THEME_LIGHT = 1`, `IM_WINDOW_THEME_DARK = 2`), append `im_window_theme_mode theme_mode;` at the end of `im_window`, and declare `bool im_window_set_theme_mode(im_window *window, im_window_theme_mode mode);` in `include/impossible/window.h`; implement `apply_native_frame_theme` in `src/window.c` sharing the existing cached `dwmapi.dll` `DwmSetWindowAttribute` loader (zero new `abi/tiers.json` imports), calling it before `ShowWindow`, in `sync_window_palette` on appearance/theme changes, and in `im_window_set_theme_mode`, skipping dark override in high contrast (clearing any previously forced dark state) and ignoring unsupported `HRESULT` cleanly; update `docs/guide/first-window.md`. Done when: `tools/header_check.py`, `tools/check_parts.py`, `tools/check_imports.py`, and `tools/site/build.py --check` pass.
2. Add native Windows regression tests in `tests/fixtures/test_windows.c` (distinct exit code 13) and planted-fault mutations in `tests/test_boundary.py` reading attribute 20 back with `DwmGetWindowAttribute` across system light, system dark (verified before `ShowWindow`), forced light, forced dark, high contrast, live runtime theme change (`IM_THEME_CHANGED` + live `im_window_set_theme_mode`), invalid-mode/NULL/closed refusals, and unsupported-attribute graceful degradation. Done when: tests pass on Windows and fail on planted faults.

- [x] Apply `DWMWA_USE_IMMERSIVE_DARK_MODE` (attribute 20) in `src/window.c` on window creation (before show), on `IM_THEME_CHANGED`, and on explicit app light/dark override while leaving high contrast to the system and ignoring missing attribute support cleanly. Done when: `DwmGetWindowAttribute(hwnd, 20, ...)` matches system light, system dark, forced light, forced dark, contrast, and live change. Cheaper substitute: setting attribute 20 only after `ShowWindow` or omitting runtime updates.
- [x] Add regression tests in `tests/fixtures/test_windows.c` and `tests/test_boundary.py` and update `docs/guide/first-window.md`. Done when: targeted tests and four-shard CI pass and planted faults fail. Cheaper substitute: checking return value without reading back via `DwmGetWindowAttribute`.
- [x] Commit: `win: sync DWMWA_USE_IMMERSIVE_DARK_MODE with appearance and app theme override`

**Test checkpoint:** Targeted Windows window/boundary tests pass, planted faults fail, and four-shard `build.yml` CI passes.

> **Verified:** 2026-12-19 | §31 | ab1f00b6d63e0479497f8a3e7563fadcb5b90260
> **Review:** `docs/reviews/d07-t01-s31.json`

## 32. Private desktop test launcher

> **Started:** 2026-12-18T21:37Z

**Corrected 2026-12-18:** re-planned with `todo-graph.py replan`; the build first began at 2026-12-18T21:30Z; its review chain is kept as `docs/reviews/07-windows/D07-T01-s32-chain1.md`.

Add `tools/private_desktop.py` so every local Windows test run (via `tools/prove.py`, `tools/build.py`, `tools/app_build.py`, WSL-launched `.exe` tests, and app template scripts) runs on a private invisible Windows desktop (`CreateDesktopW` + `STARTUPINFOW.lpDesktop = "WinSta0\\<name>"`) inside a `JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE` Job Object, passing stdout, stderr, and exit code through while never opening windows on the operator's screen or stealing keyboard focus.

**Requested-by:** impossible/watcher 1797628871322972-1dc9ac
**Phase:** 3
**Needs:** windows-host
**Surface:** no
**Threat model:** Trusted local Windows 10/11 x64 and WSL2 test execution (desktop visibility isolation to prevent window/focus interference, explicitly NOT a security sandbox); covers abrupt WSL owner death (stdin-pipe EOF watcher thread on Windows triggering `TerminateJobObject` plus independent Windows `--timeout` and Linux `IMPOSSIBLE_TREE_PGID_FD` registration), atomic creation-time job membership via `STARTUPINFOEXW` + `PROC_THREAD_ATTRIBUTE_JOB_LIST` (eliminating the creation-to-assignment orphan window on abrupt launcher death), fail-closed desktop and Job Object setup (dynamic window-station prefix via `GetProcessWindowStation` + `GetUserObjectInformationW(UOI_NAME)`, explicit desktop access rights, non-inheritable handles, collision-resistant `im-test-<pid>-<tid>-<hex>` naming, zero silent fallback to visible desktop, injected negative tests at every resource/resume boundary), restricted handle inheritance via `PROC_THREAD_ATTRIBUTE_HANDLE_LIST` (parent closes child pipe endpoints immediately, `TerminateJobObject` runs before joining pipe reader threads, handles large binary streams and broken output consumers), lossless WSL/Windows path and `WSLENV` bridging with `lpApplicationName` + `list2cmdline` + `CREATE_UNICODE_ENVIRONMENT` + `STARTF_USESHOWWINDOW`/`wShowWindow`, explicit desktop-selection precedence (`--force-private` > `IMPOSSIBLE_DISPLAY` strictly in `("desktop", "vm")` > `IMPOSSIBLE_VISIBLE_DESKTOP=1` > `CI`/`GITHUB_ACTIONS` > validated `IMPOSSIBLE_PRIVATE_DESKTOP_ACTIVE=1` comparing `current_desktop_name()` against `OpenInputDesktop()` > local private desktop default), EVERY standalone and suite-level Windows `.exe` launch (`tools/prove.py`, `tools/build.py`, `tools/app_build.py`, `tests/test_boundary.py`, `tests/test_apps.py`, `tests/test_ui.py`, `tests/test_seed.py`, `tests/test_gpu.py`, `tests/test_parts.py`, `tests/test_text.py`, `tests/test_file_storage.py`), deterministic pixel-oracle capture parity (`test-dirty.exe` exact pixel readback + planted 1-pixel mismatch), and real multi-monitor cross-DPI moves on mixed-DPI hosts.

**Corrected 2026-12-18 (replan):** Replanned onto a single `gemini-4-neon-medium` review chain after folding all 6 second-pass Astra findings from `docs/reviews/07-windows/D07-T01-s32-chain1.md`: (1) covers every standalone Windows `.exe` test launch including `test_gpu.py`, `test_parts.py`, `test_text.py`, `test_file_storage.py`, `test_ui.py`, `test_seed.py`, `test_boundary.py`, and `test_apps.py` (preserving async/explicit-kill semantics); (2) uses `PROC_THREAD_ATTRIBUTE_JOB_LIST` inside `STARTUPINFOEXW` for atomic creation-time job assignment so abrupt launcher death cannot orphan an unassigned suspended child; (3) restricts `IMPOSSIBLE_DISPLAY` bypass strictly to `("vm", "desktop")` and validates `IMPOSSIBLE_PRIVATE_DESKTOP_ACTIVE=1` against `OpenInputDesktop()` name (not merely `!= "Default"`); (4) adds injected negative tests for `CreateDesktopW`, `CreateJobObjectW`, `SetInformationJobObject`, `CreateProcessW`, `ResumeThread`, broken pipe consumers, and large binary streams; (5) proves capture parity with `test-dirty.exe` exact pixel readback (independent expected pixels, dimensions, controlled DPI/theme, recorded desktop name, and planted 1-pixel mismatch); (6) asserts destination `HMONITOR`, actual `GetDpiForWindow`, delivered `WM_DPICHANGED`, independently rounded client dimensions, bounded message pump, and zero logical-size drift on return in real multi-monitor cross-DPI moves, reporting `ran` vs `skipped` separately and recording mixed-DPI workstation evidence.

**Corrected 2026-12-18 (plan review):** Folds all 5 Neon-chain Astra plan findings from `docs/reviews/07-windows/D07-T01-s32.md`: (1) extends wiring to `tests/test_thread.py`, `tests/test_file_reader.py`, and `tests/test_shaders.py` alongside `prove.py`, `build.py`, `app_build.py`, `test_boundary.py`, `test_apps.py`, `test_ui.py`, `test_seed.py`, `test_gpu.py`, `test_parts.py`, `test_text.py`, and `test_file_storage.py`; (2) updates `tools/new_app.py` template so generated app `tests/test_smoke.py` routes `engine-tests.exe` through `tools/private_desktop.py` when present; (3) explicitly sets `EXTENDED_STARTUPINFO_PRESENT` in `CreateProcessW` and `STARTF_USESTDHANDLES` in `STARTUPINFOEXW.StartupInfo.dwFlags` with a creation-boundary test verifying job containment before `ResumeThread`; (4) separates the WSL owner-liveness pipe (wrapper stdin) from the child's stdin (`NUL` or dedicated `--stdin-file` when `input` is supplied); (5) adds selection-precedence matrix tests (conflicting settings, invalid `IMPOSSIBLE_DISPLAY`, stale `IMPOSSIBLE_PRIVATE_DESKTOP_ACTIVE=1`, nested reuse, `--force-private` under `CI=true`, and visible-mode tree containment) in `tests/test_private_desktop.py`.

**Build order:**

1. Implement `tools/private_desktop.py` (CLI + importable module) with fail-closed Win32 `ctypes` (`CreateDesktopW` with dynamic window-station prefix via `GetProcessWindowStation` + `GetUserObjectInformationW(UOI_NAME)`, explicit access rights and collision-resistant name; `CreateJobObjectW` + `JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE`; `STARTUPINFOEXW` with both `PROC_THREAD_ATTRIBUTE_HANDLE_LIST` and `PROC_THREAD_ATTRIBUTE_JOB_LIST` for atomic creation-time job assignment; `CreateProcessW` with `CREATE_NO_WINDOW | CREATE_SUSPENDED | CREATE_UNICODE_ENVIRONMENT` and merged `STARTF_USESHOWWINDOW`/`wShowWindow`; `ResumeThread`; stdin-EOF owner-loss watcher thread; `TerminateJobObject` before pipe-reader join; `CloseDesktop`) on Windows and idempotent `wslpath -w` + `WSLENV` merging + Linux `IMPOSSIBLE_TREE_PGID_FD` process-group cleanup on WSL, enforcing the explicit precedence table (`IMPOSSIBLE_DISPLAY` strictly in `("vm", "desktop")`, `IMPOSSIBLE_PRIVATE_DESKTOP_ACTIVE=1` validated against `OpenInputDesktop()`). Done when: `tests/test_private_desktop.py` passes timeout, Ctrl-C, abrupt-parent-death, surviving-grandchild, injected resource/resume failures, broken-consumer, quoting, large-binary-stream, parallel-launch, and private-desktop/foreground isolation proofs.
2. Wire `tools/prove.py`, `tools/build.py` (covering `tools/app_build.py`), and every standalone Windows `.exe` test launcher (`tests/test_boundary.py`, `tests/test_apps.py`, `tests/test_ui.py`, `tests/test_seed.py`, `tests/test_gpu.py`, `tests/test_parts.py`, `tests/test_text.py`, `tests/test_file_storage.py`, preserving async/explicit-kill semantics) through `tools/private_desktop.py`; add real multi-monitor cross-DPI move test (fresh per-monitor-aware window, both directions, asserting destination `HMONITOR`, actual `GetDpiForWindow`, delivered `WM_DPICHANGED`, independently rounded client dimensions, bounded message pump, zero drift on return, explicit `ran` vs `skipped` reporting) to `test_dpi_logical_client_size` in `tests/fixtures/test_windows.c`; and prove capture pixel-oracle parity via `test-dirty.exe` (exact pixel readback + recorded desktop name + planted 1-pixel mismatch) in `tests/test_private_desktop.py`. Done when: `tests/test_private_desktop.py` and targeted tests pass on this mixed-DPI host and on four-Windows + two-Linux + live `build.yml` CI.

- [x] Implement `tools/private_desktop.py` with fail-closed Win32 `CreateDesktopW` + `STARTUPINFOEXW` (`HANDLE_LIST` + `JOB_LIST`) + `JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE` + owner-loss detection and WSL wrapper. Done when: local `.exe` and `python.exe` runs execute invisibly on a non-input private desktop with unchanged foreground window, exact stdout/stderr/exit-code pass-through, and zero leaked descendants on timeout, cancel, or abrupt parent death. Cheaper substitute: `SW_HIDE` or moving windows off-screen (still steals focus).
- [x] Wire `tools/prove.py`, `tools/build.py`, and all standalone Windows `.exe` tests (`test_boundary.py`, `test_apps.py`, `test_ui.py`, `test_seed.py`, `test_gpu.py`, `test_parts.py`, `test_text.py`, `test_file_storage.py`) to `tools/private_desktop.py`, add real multi-monitor DPI move coverage in `tests/fixtures/test_windows.c`, and add `tests/test_private_desktop.py` with capture pixel-oracle parity. Done when: `tests/test_private_desktop.py` and targeted tests pass invisibly on this mixed-DPI host and four-Windows + two-Linux + live `build.yml` CI passes. Cheaper substitute: wiring only one script or omitting negative/tree-kill tests.
- [x] Commit: `tools: run local Windows tests on a private invisible desktop`

**Test checkpoint:** `tests/test_private_desktop.py` passes (including private-desktop isolation, foreground preservation, atomic job tree-kill, negative injection, and `test-dirty.exe` capture pixel parity), mixed-DPI host logs `real-dpi-move: ran`, and four-Windows + two-Linux + live `build.yml` CI passes.

> **Verified:** 2026-12-19 | §32 | 6789cfc0bfd9d06862ec30135bb76ae11c13fa21
> **Review:** `docs/reviews/d07-t01-s32.json`

## 33. Local private visual test page

> **Started:** 2026-12-19T07:00Z

Keep all WinUI visual comparison frames strictly private on the operator's PC (zero CI uploads, zero Pages publishing, zero artifacts): after a push to `main` turns green, build the visual comparison page locally from a clean checkout of its own (never touching the active working tree), running only the visual comparison tests against stored reference frames (never live `InjectTouchInput` WinUI captures, which cannot run on a private desktop) through Bosun on the private desktop of §32, and atomically replace `build/linux/visual` (where the desktop shortcut "Impossible SDK - Visual tests" points) with commit SHA, build timestamp, pass/fail status (still publishing failed comparisons marked as failed), and a stale-behind-main indicator while coalescing queued commits to the newest one.

**Requested-by:** impossible/watcher 1797630087017151-a11c06, 1797630400914914-934244
**Phase:** 3
**Needs:** windows-host
**Surface:** no
**Threat model:** Local-only operator workstation (WSL/Linux and Windows, Python 3.13) with public GitHub repository (`build.yml`, `pages.yml`, `site-live.yml`, `icons.yml` must never upload or publish visual comparison pages, WinUI reference frames, or artifacts); `tools/visual_page.py` acquires a single-instance file lock (`updater.lock`) under an external persistent store (`~/.cache/impossible-sdk/visual-pages/<repo-key>` or `IMPOSSIBLE_VISUAL_STORE`, completely outside `build/linux` so working-tree builds and cleans never delete published snapshots), fetches `origin/main` in its own detached git clone (`<store>/repo`, never touching the active working tree or `.git`), queries GitHub Actions `build.yml` completed runs for `main` to select only the newest green commit (`green_sha`, coalescing any intermediate commits) and records current `origin/main` (`main_sha`, computing `behind_main = (green_sha != main_sha)`), configures CMake and builds only the visual-comparison target (`cmake --build <store>/build --target control-shots`) in an isolated `<store>/build` directory, and runs only the stored-reference visual comparison tests (`test_ui.Drawing.test_rounded_clips_and_group_opacity_100_to_300`, `test_ui.Drawing.test_buttons_match_real_winui`, never `test_live` or `reference/run.py`) through `bosun run --` (resolved via PATH or `$HOME/bin/bosun`, failing explicitly if missing unless `--no-bosun` is passed for unit tests) with `CI`, `GITHUB_ACTIONS`, `IMPOSSIBLE_VISIBLE_DESKTOP`, and `IMPOSSIBLE_DISPLAY` stripped so §32 `tools/private_desktop.py` runs invisibly and `IMPOSSIBLE_BUILD=<store>/build`, `IMPOSSIBLE_VISUAL_DUMP=1`, `IMPOSSIBLE_VISUAL_DUMP_RUN_ID=<run_id>`; `tests/test_ui.py` routes `test_buttons_match_real_winui`'s `control-shots.exe` call through `tools/private_desktop.py` and collects per-case failures (via `subTest` or deferred assertion) so an early comparison failure still dumps every remaining case to the page; `tests/frames.py` refuses `dump_visual_case` when the visual root is a symlink (protecting published immutable releases from accidental working-tree writes) and exposes `render_visual_index(root, meta=...)` called once by `tools/visual_page.py` after the test run to stamp `manifest.json` and `index.html` with `commit`, `commit_short`, `commit_subject`, `built_at` (UTC), `ci_run_id`, `overall_status` (`PASS`/`FAIL`), `test_exit_code`, `failure_summary`, `main_sha`, and `behind_main` banner (publishing even when visual comparisons fail, marked `FAIL`, and creating a new immutable release snapshot on behind-`main` metadata refresh); publication moves/copies the staged output into an immutable `<store>/releases/<run_id>` directory and atomically swaps `<store>/current` and `<repo>/build/linux/visual` via single-syscall relative symlink `os.replace` on POSIX (verified over `\\wsl.localhost\Ubuntu\...`, with safe one-time migration of any legacy directory; staged swap on Windows), while `tools/build.py` preserves/restores the `build/linux/visual` link if `<store>/current/index.html` exists and `build/linux/visual` is absent; `install-schedule`/`uninstall-schedule` manages an idempotent tagged user crontab entry (`*/2 * * * *`) with explicit `PATH` including `$HOME/bin` so cron invokes `bosun`, `gh`, and `python3` reliably without touching active sessions.

**Build order:**

1. Extend `tests/frames.py` to add `render_visual_index(root, meta=None)` rendering commit SHA, UTC timestamp, `PASS`/`FAIL` badge, failure summary, and behind-`main` banner into `manifest.json` and `index.html` (backwards-compatible with existing `dump_visual_case` callers) and to refuse `dump_visual_case` when the target visual root is a symlink; update `tests/test_ui.py` so `test_buttons_match_real_winui` uses `tools/private_desktop.py` and both `test_rounded_clips_and_group_opacity_100_to_300` and `test_buttons_match_real_winui` dump all cases even when an early case fails. Done when: `tests/test_ui.py` visual-dump and button tests pass unchanged.
2. Implement `tools/visual_page.py` (`update`, `status`, `install-schedule`, `uninstall-schedule`, `restore-link`) with single-instance locking, external store + isolated clean detached checkout + isolated CMake `--target control-shots` build dir, newest-green-commit discovery & coalescing, `bosun run --` + §32 private-desktop execution of visual-only tests (stripping `CI`/`GITHUB_ACTIONS`/`IMPOSSIBLE_DISPLAY`/`IMPOSSIBLE_VISIBLE_DESKTOP`), failed-run publication marked `FAIL`, immutable behind-`main` metadata refresh, atomic relative symlink swap to `build/linux/visual`, and `tools/build.py` non-visual link restoration; add `tests/test_visual_page.py`. Done when: `python3 -m unittest tests.test_visual_page -v` passes all checks (zero CI upload, atomic swap, legacy migration, symlink write protection, build/clean resilience, failed-run full-case publication, behind-main notice, coalescing, clean-checkout isolation, bosun + private-desktop + no-live invocation, and schedule idempotency) and a live local run updates `build/linux/visual/index.html` cleanly without showing any window.

- [ ] Extend `tests/frames.py` with `render_visual_index(root, meta=None)` and symlink write protection, and update `tests/test_ui.py` to use `tools/private_desktop.py` in `test_buttons_match_real_winui` and dump all cases even on early failure. Done when: existing visual-dump tests pass and rendered HTML shows commit SHA, UTC time, PASS/FAIL badge, and behind-main banner. Cheaper substitute: mutating `index.html` in place without metadata or stopping on first failing case.
- [ ] Add `tools/visual_page.py` (clean detached checkout, visual-only `control-shots` build + tests via Bosun on §32 private desktop, newest-green coalescing, failed-run publication, atomic `build/linux/visual` relative symlink swap, build/clean restoration in `tools/build.py`, and idempotent user crontab schedule with full `PATH`) plus `tests/test_visual_page.py` with zero CI uploads/artifacts. Done when: `tests.test_visual_page` passes and the local desktop shortcut opens an up-to-date `build/linux/visual/index.html` without showing windows on screen. Cheaper substitute: uploading visual frames to public CI/Pages or mutating the active working tree.
- [ ] Commit: `tools: build private local visual test page after green main pushes`

**Test checkpoint:** `python3 -m unittest tests.test_visual_page -v` passes (atomic swap, failed-run marking, behind-main notice, coalescing, clean-checkout isolation, build/clean resilience, zero CI upload) and CI publishes zero visual artifacts or frames.

## 34. Mouse buttons, held mask and double-click

> **Started:** 2026-12-19T00:16Z

Expose changed mouse button, held button mask, and system double-click on down in `im_event` (`include/impossible/window.h`, `src/window.c`), delivering primary, secondary, and middle down/up with client capture held until the last button releases, capture-loss cancel, and zero touch duplication (needed by Minesweeper for flag, middle, left+right in either order, and double-click chords in `D01 T01 §13`).

**Requested-by:** impossible/minesweeper 1797637135132581-0a5013
**Phase:** 3
**Needs:** windows-host, display-session
**Surface:** no
**Threat model:** Windows 10/11 x64 (`user32.dll` Tier 1, adding only `GetMessageExtraInfo` to `abi/tiers.json` to filter legacy `MI_WP_SIGNATURE` touch/pen-synthesized mouse messages alongside `WM_POINTER*` consumption) with C23/C++23 callers; `im_mouse_button` (`IM_MOUSE_BUTTON_NONE = 0`, `IM_MOUSE_BUTTON_PRIMARY = 1`, `IM_MOUSE_BUTTON_SECONDARY = 2`, `IM_MOUSE_BUTTON_MIDDLE = 3`), `IM_MOUSE_BUTTON_MASK_PRIMARY` (`0x01u`), `IM_MOUSE_BUTTON_MASK_SECONDARY` (`0x02u`), `IM_MOUSE_BUTTON_MASK_MIDDLE` (`0x04u`), and appended `im_event` fields (`mouse_button`, `mouse_buttons`, `is_double_click`) preserving all existing x64 offsets `0..73` and zero-default initialization (callers rebuild for the new `sizeof(im_event)`); `WNDCLASSEXW.style` includes `CS_DBLCLKS` so system double-click delivers `IM_POINTER_DOWN` with `is_double_click == true` on primary, secondary, and middle buttons; simultaneous multi-button chords (left+right in either order, plus middle) retain `SetCapture` until `held_mouse_buttons == 0u` (the final held button releases), then release capture and reconcile hover/leave; `WM_CAPTURECHANGED` and `im_window_cancel_capture` clear `held_mouse_buttons`, release capture, drain leading stale mouse button-up messages (`WM_LBUTTONUP`/`WM_RBUTTONUP`/`WM_MBUTTONUP`) ahead of subsequent button-down messages while preserving `WM_QUIT`, and emit `IM_POINTER_CANCEL` on unexpected capture loss; touch/pen-synthesized mouse messages (`(GetMessageExtraInfo() & 0xFFFFFF00u) == 0xFF515700u`) are ignored cleanly with zero duplicate `IM_POINTER_*` delivery and zero capture theft.

**Corrected 2026-12-19 (plan review):** Folds all 9 Astra plan-review findings from `docs/reviews/07-windows/D07-T01-s34.md`: (1) updates `im_win_event_to_input` in `src/host.c` to ignore `IM_MOUSE_BUTTON_SECONDARY` and `IM_MOUSE_BUTTON_MIDDLE` on `IM_POINTER_DOWN`/`IM_POINTER_UP` (preserving `PRIMARY` and zero-initialized `NONE`) so right/middle clicks never activate `ui/controls/*` or terminate a primary press; (2) separates unexpected `WM_CAPTURECHANGED` (clears local `held_mouse_buttons` and `mouse_captured` without calling `ReleaseCapture()`, emitting one `IM_POINTER_CANCEL`) from explicit `im_window_cancel_capture` (preserves `held_mouse_buttons` on `ReleaseCapture` failure, emits no spurious cancel); (3) explicitly scopes multi-button/double-click events to top-level `im_window` callbacks matching `IM_POINTER_LEAVE` while proving owned pop-ups remain isolated; (4) specifies and tests post-transition `mouse_buttons` on down/up, current mask on move, `NONE` on unrelated events, `is_double_click` only on `WM_*BUTTONDBLCLK`, all press/release order permutations (L+R/R+L x L/R up, plus middle), unmatched releases, callback recapture/close/transfer, and hover/leave transitions; (5) drains leading stale `WM_LBUTTONUP`/`WM_RBUTTONUP`/`WM_MBUTTONUP` across `[WM_LBUTTONDOWN..WM_MBUTTONDBLCLK]` stopping at any button-down/double-click or `WM_QUIT` (preserving exit code), updating existing `cancel_capture` mutation anchors; (6) verifies `CS_DBLCLKS` via `GetClassLongPtrW(hwnd, GCL_STYLE)` plus ordinary down/up -> dblclk down/up per button; (7) adds `im_win_test_set_message_extra_info` seam testing touch (`0xFF515780`), pen (`0xFF515700`), varying low bytes, genuine mouse (`0`), and near-miss signatures (`0xFF515600`) across move/buttons/wheel; (8) locks canonical names `IM_MOUSE_BUTTON_MASK_*` and x64 layout (`mouse_button` 76, `mouse_buttons` 80, `is_double_click` 84, `sizeof(im_event) == 88`, `alignof == 4`), updates C11/C++23 ABI probes and unmodified-compiles-first ABI mutation fixture in `tests/test_boundary.py`, and documents caller rebuild in `docs/guide/first-window.md`; (9) adds dedicated planted-fault mutations (premature release, missing `CS_DBLCLKS`, omitted `WM_RBUTTONDOWN`/`WM_MBUTTONDOWN`, leaked `is_double_click`, omitted `MI_WP_SIGNATURE` filter, and secondary-button activation in `im_win_event_to_input`) failing exit code 14.

**Build order:**

1. Append mouse button kind (`IM_MOUSE_BUTTON_NONE`/`PRIMARY`/`SECONDARY`/`MIDDLE`), held button bitmask (`IM_MOUSE_BUTTON_MASK_*`), and double-click flag (`is_double_click`) to `im_event` in `include/impossible/window.h` (preserving all existing offsets and C23/C++23 ABI checks), enable `CS_DBLCLKS` and handle `WM_LBUTTONDBLCLK`, `WM_RBUTTONDOWN`/`UP`/`DBLCLK`, `WM_MBUTTONDOWN`/`UP`/`DBLCLK` in `src/window.c` with client capture retained until the final held button releases, clean `WM_CAPTURECHANGED` / `im_window_cancel_capture` cancellation, and zero touch-to-mouse duplication; update `docs/guide/first-window.md`. Done when: `tools/header_check.py`, `tools/check_parts.py`, and `tools/site/build.py --check` pass.
2. Add native Windows regression tests in `tests/fixtures/test_windows.c` and planted-fault mutations in `tests/test_boundary.py` covering primary, secondary, middle, simultaneous left+right in both orders, capture held until last release, capture-loss cancel, system double-click on down, and touch non-duplication. Done when: targeted tests and four-shard CI pass and planted faults fail.

- [x] Expose changed mouse button, held mask, and system double-click on `im_event` in `include/impossible/window.h` and `src/window.c` with simultaneous-button capture until last release, loss cancel, and zero touch duplication. Done when: primary, secondary, middle, left+right in either order, and double-click deliver exact button/mask/double-click fields. Cheaper substitute: left-button-only events or releasing capture on the first button up.
- [x] Add regression tests in `tests/fixtures/test_windows.c` and `tests/test_boundary.py` and update `docs/guide/first-window.md`. Done when: targeted tests and four-shard CI pass and planted faults fail. Cheaper substitute: synthetic single-button test only.
- [x] Commit: `win: expose mouse buttons, held mask, simultaneous capture and double-click`

**Test checkpoint:** Targeted Windows boundary tests pass, planted faults fail, and four-shard `build.yml` CI passes.

> **Verified:** 2026-12-19 | §34 | 780eaeaa39af479cf70eb7b1e186770c4c566db7
> **Review:** `docs/reviews/d07-t01-s34.json`

## 35. CI-only real keyboard and mouse input tests

Add a small suite of real `SendInput` keyboard and mouse tests that run strictly on GitHub's hosted Windows runners (never on the operator's local PC) to prove the real input-desktop path that posted messages on a private desktop cannot cover.

**Requested-by:** impossible/watcher 1797637860361339-46f804
**Phase:** 3
**Needs:** windows-host, display-session
**Surface:** no

**Build order:**

1. First run a hosted-runner probe calling `OpenInputDesktop` and `SendInput` (one key and one mouse click to its own window) and recording what the window received; if the hosted runner refuses injected input, document the evidence in this section and answer `impossible/watcher` without ever falling back to the operator's PC. Done when: hosted runner probe evidence is recorded.
2. Add a small CI-only test suite gated strictly to hosted GitHub Actions runners (refusing to start locally and reporting skipped with that reason, while treating any input refusal on the hosted runner as a failure) with message-driven waits (no fixed sleeps) covering: overlapping-window click routing (top window, hole/close fall-through), focus and activation movement between two windows by click and Alt+Tab with keyboard following, typed text, modifier shortcut, mouse-capture drag leaving the window, wheel, hover enter/leave, and one injected tap if touch is supported. Done when: local run reports skipped with the CI-only reason and hosted `build.yml` Windows CI passes cleanly without retries.

- [ ] Probe `OpenInputDesktop` + `SendInput` on GitHub's hosted Windows runner and record evidence (never falling back to the operator's PC). Done when: hosted runner either delivers real input to the probe window or refusal is recorded and answered to `impossible/watcher`. Cheaper substitute: running `SendInput` on the operator's desktop.
- [ ] Add CI-only real keyboard, mouse, and optional touch input tests with event-driven waits (no fixed sleeps) and strict local skip guard. Done when: local run skips cleanly and hosted Windows CI passes. Cheaper substitute: fixed sleeps or retries on flake.
- [ ] Commit: `test: add CI-only real keyboard and mouse input tests`

**Test checkpoint:** Local run reports skipped (hosted-CI-only reason) and hosted `build.yml` Windows CI passes.

## Verification

- Each service works from `samples/services/` on Windows, and the same tests pass on the fakes.
- `python3 scripts/todo-graph.py validate` and `python3 scripts/todo-graph.py plan --check` pass.
