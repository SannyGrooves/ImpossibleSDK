# Impossible SDK: development plan for this fork

Date: 2026-12-21. Read with [report.md](report.md); finding IDs (OS-1, FK-2, CD-1...) refer to it.

## Goal

Turn the Impossible SDK fork into a solid, maintainable development kit for Impossible OS: one that builds and tests green on this machine and on the fork's CI, ships a versioned release, and gets its programs running on Impossible OS. The vehicle is **SDK Studio**, a development app that puts every SDK and OS-bridge task behind one front door, so that maintaining both repositories is a routine rather than an expedition through two sets of scripts.

## Principles

- **Proof before progress.** Every phase ends on an exit check that is a command and its result, not a judgement. Nothing counts until it is green on the fork's CI.
- **Fork, not rewrite.** The fork tracks `rizonesoft/ImpossibleSDK`. Fork-only work lives in clearly named places (`tools/studio/`, `docs/fork/`) so upstream syncs stay mechanical. Generated files (`todo/implementation-plan.md`) are regenerated after a sync, never hand-merged.
- **Use what exists.** The SDK already has the pieces: `bootstrap.py`, `build.py`, `check_imports.py`, `prove.py`, `new_app.py`, `app_build.py`, `todo-graph.py`. SDK Studio wraps them; it does not replace them.
- **The SDK never waits for the OS, and the OS bridge is driven from here.** SDK work follows the SDK roadmap; the bridge phases push the OS side forward in the OS fork.
- **House rules apply to everything written:** no Unicode dashes, no hard-wrapped Markdown, table rows of at most 120 characters, a test that fails before a fix, `ui/` stays free of system calls, floating point and the C library.

## Phase overview

| Phase | Name | Size | Depends on | Main findings closed |
| :-: | --- | :-: | --- | --- |
| 0 | Workspace and fork hygiene | S | none | FK-1 to FK-8, OS-9 |
| 1 | Green baseline and CI budget | S | 0 | CI-1 to CI-3 on the fork |
| 2 | SDK Studio, command line | M | 1 | tooling gap, FK-2 workaround |
| 3 | Bridge to Impossible OS | L | 1, 2 (`needs`, `os-pin`) | OS-1 to OS-8 |
| 4 | Kit hardening before 1.0 | M | 1 | CD-1 to CD-6 |
| 5 | Controls and text for the first programs | L | 1, 4 | D05, D01 T02 gaps |
| 6 | Formats, services and network | L | 5 (partly parallel) | D02, D03, D06, D07 gaps |
| 7 | Packaging and first release | M | 4, 5 | D08, CD-4 |
| 8 | Programs running on Impossible OS | L | 3, 7 | OS-3, OS-5 |
| 9 | Platform reach | L | 7 | D09, D04, D07 T02 |

Sizes: S is days, M is weeks, L is a month or more of focused work. Phases 4, 5 and 6 can overlap once Phase 1 is green; Phase 3 runs alongside them in the OS fork.

Decision (2026-12-21, after Phase 2): upstream's own runner builds the roadmap sections Phases 4 to 7 and 9 name, so the fork builds what is its own (SDK Studio, the bridge to Impossible OS, fixes for faults found here) and tracks, verifies and proposes the rest. Where each phase stands: [progress.md](progress.md).

## Phase 0: Workspace and fork hygiene

**Goal:** both repositories build on this machine without stepping on each other, and the fork's CI runs.

Steps:

1. **Place the clones.** Recommended: keep both in WSL as siblings, `~/impossible/impossible-os` and `~/impossible/SDK`, which is the layout the SDK's own rules and `new_app.py` assume (an SDK clone beside the program or OS). If the Windows clone stays at `impossible-os/SDK`, add `SDK/` to the OS repository's `.git/info/exclude` so it can never be committed as an embedded repository (OS-9).
2. **Add the upstream remote:** `git remote add upstream https://github.com/rizonesoft/ImpossibleSDK`, and the same for the OS fork. Sync rule: fetch upstream, merge it (the fork's commits are published, so never rebased), regenerate generated files, run the Phase 1 check (`studio sync`).
3. **Python:** use 3.12 or newer everywhere (`python3` in WSL, `py -3.15` on Windows, never the 3.11 default) (FK-5). Install the test packages CI uses: `pillow==13.0.0`, `resvg-py==0.5.0` (FK-8).
4. **Toolchain:** `python3 tools/bootstrap.py` then `python3 tools/bootstrap.py --check` in WSL, and once on Windows for the tests Windows must run (FK-4).
5. **Enable GitHub Actions on the fork** (repository Settings, Actions). Public repositories get hosted runner minutes free, so six shards per full Build cost nothing (FK-1).
6. **Choose a reviewer that exists here** (FK-2). The pinned Astra reviewer needs the Codex CLI and an OpenAI account. Until that is set up, use Claude Code's `/code-review` on each section diff and record its result in the section's review file with the reviewer named honestly. Do not change `.conclave/reviewers.toml` on `main` of the fork while it tracks upstream; record the substitute in `docs/fork/review.md`.
7. **Write `docs/fork/README.md`:** what differs from upstream (reviewer, missing Heliograph and Bosun, CI owner), and that README links keep pointing upstream (FK-7).

**Exit check:**

- `python3 tools/bootstrap.py --check` exits 0 in WSL.
- `git status --short` in the OS checkout shows no `SDK/` line.
- The fork's Actions tab shows a completed Build run.

**Skills:** Git remotes and rebasing, WSL, Python environments. Agent skill: SDK `local-tool-safety`.

## Phase 1: Green baseline and CI budget

**Goal:** a known-good starting point, and a CI that can keep up with the push rate.

Steps:

1. Run `python3 tools/build.py` once in WSL and `python3 tools/prove.py .` for the Windows half. Save the per-module pass counts and durations to `docs/fork/baseline.md`.
2. Push to the fork and get one full Build green on all six shards plus `live`. If `live` cannot run on hosted runners for the fork, say so in the baseline and keep it running on a schedule rather than dropping it.
3. **Batch pushes:** one push per finished section, never per commit. Upstream's 46% cancellation rate (CI-2) comes from pushing every ~50 minutes into a ~63-minute Build; one push per section keeps every pushed head proved.
4. **Flaky tests are tracked, not hidden.** For any test that fails on CI and passes on re-run, file it with `add-todo` as an owned item naming the test, the runner and the failure, and keep it in the suite. A failure that repeats is a bug.
5. Record `todo-graph.py query stats` as the roadmap baseline (100 of 278 verified on 2026-12-21).

**Exit check:**

- Three consecutive full Builds on the fork are green.
- `docs/fork/baseline.md` lists test counts, Build duration and any flaky tests with their owner items.

**Skills:** GitHub Actions (matrices, concurrency, caches), Python `unittest`, reading CI logs. Agent skills: SDK `test-runner` and `debug-evidence` agents; Claude Code `/code-review`.

## Phase 2: SDK Studio, the development app (command line)

**Goal:** one tool that answers "what can I build, does it build, what does the OS still lack, and is everything green" for both repositories.

### Design decisions

| Decision | Choice | Reversal cost |
| --- | --- | --- |
| Where it lives | `tools/studio/` in the SDK fork | Low: a folder move; it only calls existing tools |
| Language | Python 3.12+, standard library only | Low; matches every other SDK tool |
| Interface order | Command line first, local web page second, native app last | None: each layer reuses the one below |
| Safety | Never commits or pushes; writes only `build/`, scratch, and paths named | Low |
| OS access | Takes the OS checkout path as an argument or from local config | None |

The web page follows the pattern of the OS fork's ISO Studio (a local page on 127.0.0.1). The native app comes in Phase 5 as a real Impossible UI program, so the SDK proves itself on its own developer tool.

### Commands

| Command | What it does | Wraps |
| --- | --- | --- |
| `studio doctor` | Python, WSL or Windows, toolchain pins, test packages, reviewer, OS path | `bootstrap.py --check` |
| `studio build [--changed]` | Build; `--changed` runs only the test modules a change touches | `build.py`, `git diff` |
| `studio prove` | Run the Windows half of the tests on the committed tree | `prove.py` |
| `studio new <dir>` | Start a program repository pinned to this SDK commit | `new_app.py` |
| `studio app <dir>` | Build and test a program repository | `app_build.py` |
| `studio imports <exe>` | List each import with its tier and its OS status | `check_imports.py`, OS TODO-13 |
| `studio needs <os>` | Every tier function: OS section, done or open | `abi/tiers.json`, OS `imports.json` |
| `studio plan` | Ready sections this machine can build, by phase | `todo-graph.py query ready` |
| `studio ci` | Last Builds on fork and upstream, failing jobs and steps | GitHub REST API |
| `studio os-pin <os>` | Stage the SDK at this commit into the OS tree, with ledger rows | copies, `imports.json` |
| `studio sync` | Fetch upstream, merge it, regenerate the plan, check | `git`, `todo-graph.py plan` |
| `studio serve` | The same views as a local web page on 127.0.0.1 | all of the above |

`studio build --changed` implements the test cadence the SDK's AGENTS.md already asks for (targeted tests while building a section, full suite on CI) without having to remember which module covers what. `studio needs` turns OS-3 from a reading exercise into a list: for each of the 208 tier functions, the OS section that owns it and whether it is done.

**Exit check:**

- `python3 -m unittest discover -s tools/studio/tests` passes, with each command tested against fixtures (a fake OS checkout, a built sample, a recorded CI response).
- `studio doctor` on this machine prints every Phase 0 item green.
- `studio needs ../impossible-os` reports 208 functions, each mapped to a section or flagged as unmapped.

**Skills:** Python CLI design, PE import parsing, GitHub REST API, test fixtures. Agent skills: SDK `add-todo` (file Studio as sections in the fork), `process-todo-section`.

## Phase 3: Bridge to Impossible OS

**Goal:** the OS imports the SDK at a pinned commit, the two roadmaps agree, and the shortest path to an SDK program running on the OS is under way. Work happens in the OS fork, following that repository's rules.

Steps:

1. **Import the SDK** (OS `11-apps/TODO-15` §1): `studio os-pin` stages the SDK into `src/libs/impossible-sdk/`, sets `commit` and `tree` in `todo/imports.json`, adds rows to `src/libs/PROVENANCE.md` and `CREDITS.md` (MIT, compatible with GPL-3.0-only). Review the import as the OS rules require for any vendored code (OS-1, OS-2).
2. **Build the parts inside the OS** (TODO-15 §2): compile `ui/` and `parts/` with the OS's own flags in the OS build, which the SDK already proves in `tests/test_parts.py`.
3. **Correct the OS roadmap's SDK references** (OS-6): replace `ixui.h` in `TODO-08-win32-api-surface.md` with Impossible UI and its real headers, or record why a separate native toolkit header is still wanted.
4. **One pin per library** (OS-7, OS-8): make SDK D03 T01 §3 pin the same Mbed TLS release the OS vendors (3.6.2 today), and decide in one place whether JSON and deflate come from the SDK parts or the OS's cJSON and miniz. Record the decision in both roadmaps.
5. **Drive the PE path** (OS-4): OS `TODO-07` §5 relocations, §6 imports, §7 execution, then `TODO-13` §1 and its tier 0 follow-ups (§10, §11, §18, §20). Use `studio needs` to keep the list exact.
6. **Add an OS smoke leg** that boots the image with `samples/console` from the SDK on it and expects its `Hello from Impossible SDK` line.

**Exit check:**

- `todo/imports.json` in the OS fork has a non-null `commit` for `impossible-sdk`, and the OS build compiles the SDK parts.
- The SDK console sample prints its line on Impossible OS under QEMU (TCG and KVM, 1 and 2 CPUs, as the OS smoke matrix requires).

**Skills:** PE/COFF loading, Win32 kernel32 semantics, x86-64 freestanding kernel C, QEMU. Agent skills: OS `implement-todo-section`, `review-todo-section`, `kernel-code-quality`, `userland-code-quality`, `debug-session`, `diagnose-serial-log`.

## Phase 4: Kit hardening before 1.0

**Goal:** close the known defects and settle every decision that becomes an ABI promise at release.

| Item | Work | Decision taken here | Reversal cost |
| --- | --- | --- | --- |
| CD-1 | Rename the staged file through its handle | Add `SetFileInformationByHandle` to tier 0 | Medium: an OS need |
| CD-3 | One text encoding in public headers | UTF-8 `const char *`; convert in `src/` | High after release, low now |
| CD-4 | Versions and compatibility (D08 T01 §10) | Semantic versions for headers and tier list | Low before release |
| CD-5 | Opaque-window callers and test accessors | Finish D09 T02 §3 and §4 | Low |
| CD-6 | Portable parts stay portable | Finish D09 T02 §9 and §12 | Low |
| CD-2 | Bosun wrapper attribution | Fix only if the fork keeps `campaign_guard.py` | Low |

CD-1 needs a design note first, because two earlier fixes were withdrawn: write the failure cases (refused cleanup, replaced staging file, disk full, rename across volumes) as tests, then implement against them. Every item follows the SDK's section flow: plan, build, targeted tests, review, full Build, stamp.

**Exit check:**

- `todo/findings.md` has no unscheduled entries.
- A test exists that fails on the old `im_write` and passes on the new one.
- `grep wchar_t include/impossible/*.h` returns nothing, or each remaining use is recorded as deliberate.
- `IMPOSSIBLE_SDK_VERSION` exists and `CHANGELOG.md` follows it.

**Skills:** Win32 file semantics, API design and versioning, C23. Agent skills: SDK `process-todo-section`, `review-todo-section`, `add-todo`.

## Phase 5: Controls and text for the first programs

**Goal:** the controls and text features that real programs need, in the order they need them, each matching WinUI within the stated limits.

Order (by the programs that wait for them):

1. Menu flyout and context menu (D05 T01 §12, in review upstream now): Calculator and Minesweeper need it.
2. Check box, radio buttons, combo box, slider, progress bar and ring (D05 T01 §7, §33, §11, §8, §35, §36).
3. Scroll view and scroll bars, text box fields and multi-line text, number and password boxes (§2, §31, §9, §10, §37).
4. Content dialog, info bar, command bar, menu bar, navigation view (§15, §16, §13, §41, §18).
5. Text: right-to-left and mixed direction, joining scripts, Indic scripts, colour emoji (D01 T02 §9, §12, §13, §14).
6. **SDK Studio, native:** a tier 2 Impossible UI program showing `doctor`, `plan`, `needs` and `ci` views, built from these controls. It is the first whole program the SDK ships besides its samples.

Each control follows `docs/control-contract.md`: template values from the pinned WinUI commit, visual states, keyboard and pointer behaviour, an automation peer, a pixel comparison against the reference program, and a `tools/check_control.py` pass.

**Exit check:**

- The native SDK Studio runs on Windows, passes its own tests, and imports only tier 2 functions (`check_imports.py`).
- Each control in the list is stamped in `todo/implementation-plan.md`.

**Skills:** WinUI/XAML templates and visual states, fixed-point rasterisation, OpenType shaping, Unicode bidi, UI Automation. Agent skills: SDK `process-phase` (Phase 3 of the SDK plan), `process-todo-section`, `review-todo-section`.

## Phase 6: Formats, services and network

**Goal:** the shared parts every second program needs, built once.

Order:

1. Formats: JPEG decoder, WebP lossless and lossy, picture scaler, orientation (D02 T01 §4, §7, §8, §12; D06 T01 §11).
2. Shared: hashes, text buffer, pinned locale data with numbers, dates and collation, time zones (D06 T01 §3, §4, §12 to §15, §6).
3. Windows services: input methods, dropping into a window, watching files, program settings, starting programs and links, durable saving, sound playback (D07 T01 §5, §6, §11, §14, §15, §18, §12).
4. Network: random numbers and kept secrets, connections, TLS on the shared Mbed TLS pin, HTTP, JSON (D03 T01 §1 to §5).

Every decoder and parser of untrusted bytes gets a fuzz target in `tests/fuzz/` and a seed corpus, as the existing GIF and deflate corpora do. Every new Windows function is added to `abi/tiers.json` on purpose and appears in `studio needs` as an OS section.

**Exit check:**

- Each part compiles alone with the OS flags (`tests/test_parts.py`).
- Fuzz targets run for their budget on CI without a finding.

**Skills:** codec internals (JPEG, VP8, VP8L), CLDR and tzdata, Mbed TLS, HTTP, fuzzing with libFuzzer and sanitizers. Agent skills: SDK `process-todo-section`, `groom-plan` before the phase.

## Phase 7: Packaging and first release

**Goal:** a versioned SDK that someone else can download, build with and install programs from.

Order (D08 T01): parts for drawing, text and controls (§1), package builder (§3), installer (§4), file types (§5), update and removal (§6), program template on Impossible UI (§7), API reference (§8), programming guide (§9), whole-program proof (§11), release archive (§12), then the first public release (§13, the owner's step).

**Exit check:**

- A tagged release on the fork with an archive whose published hash matches the built one.
- `samples/` and the native SDK Studio build from the archive on a clean Windows machine and in a clean WSL.
- `python3 tools/site/build.py --check` passes, so the documentation describes what shipped.

**Skills:** reproducible builds, installers, release engineering, technical writing. Agent skills: SDK `process-todo-file` to close the release file.

## Phase 8: Programs running on Impossible OS

**Goal:** an SDK program with a window runs on Impossible OS, from the same executable that runs on Windows.

Steps:

1. Tier 1 functions on the OS (`TODO-13` §2 and §13, §14, §16, §17, §19, §21), checked with `studio needs`.
2. `samples/window` on the OS smoke matrix, then the native SDK Studio.
3. The first imported program (`TODO-15` §3 Command, then a tier 1 program such as Minesweeper or Clock) built from its own repository at a pinned SDK commit, added to the OS image and to an ISO Studio install profile.
4. A bare-metal run of the same image: the OS rules accept nothing less as done.

**Exit check:**

- The OS smoke matrix passes with the SDK window sample leg.
- One imported program is in the OS image and starts from the shell.

**Skills:** Win32 user32 and gdi32 semantics, compositor integration, OS boot validation. Agent skills: OS `implement-todo-section`, `review-todo-section`, `debug-session`.

## Phase 9: Platform reach

Later work, taken in the order programs ask for it: GPU device, resources and device loss (D09 T03 §6 to §12), arm64 target (D09 T04), printing (D07 T02), HTML and CSS readers (D04), toolkit interfaces for outside toolkits (D09 T05), remaining controls (D05 T02, T03). Each is already a roadmap section with its own exit checks.

## Maintenance routine

| When | What | Command |
| --- | --- | --- |
| Before a session | Environment and CI state | `studio doctor`, `studio ci` |
| While building a section | Targeted tests only | `studio build --changed` |
| Section finished | One push, then wait for the full Build | `git push`, `studio ci` |
| Weekly | Sync with upstream, regenerate, re-run checks | `studio sync` |
| Weekly | OS needs report, file what is unmapped | `studio needs ../impossible-os` |
| Per SDK release | Pin the new SDK into the OS fork | `studio os-pin ../impossible-os` |
| Monthly | Toolchain and WinUI pin review | `bootstrap.py --check`, `tools/winui/pin.json` |

## Skills by phase

Installed skills and the gaps no published skill covers are listed in `report.md` section 6.

| Phase | Engineering expertise | Agent skills |
| :-: | --- | --- |
| 0 | Git, WSL, Python environments | `local-tool-safety` |
| 1 | GitHub Actions, `unittest`, CI triage | `github-actions-efficiency`, `debug-evidence`, `/code-review` |
| 2 | Python CLI, PE imports, REST APIs | `add-todo`, `process-todo-section`, `linkers-lto` |
| 3 | PE loading, kernel32, kernel C, QEMU | OS `implement-todo-section`, `kernel-code-quality` |
| 4 | Win32 files, API versioning | `sharp-edges`, `modern-c-cpp-standards`, `process-todo-section` |
| 5 | WinUI templates, raster, OpenType, UIA | `process-phase`, `review-todo-section` |
| 6 | Codecs, locale data, TLS, fuzzing | `harness-writing`, `fuzzing`, `sanitizers`, `groom-plan` |
| 7 | Release engineering, installers, docs | `cmake`, `process-todo-file` |
| 8 | user32 and gdi32, compositor, boot tests | OS `debug-session`, `diagnose-serial-log` |
| 9 | Direct3D 11, arm64, printing, HTML/CSS | `process-phase` |

## First week, concretely

1. Phase 0 steps 1 to 7.
2. Phase 1: first local build in WSL, first green Build on the fork, `docs/fork/baseline.md`.
3. File SDK Studio in the fork's roadmap with `add-todo` (a new TODO file under `todo/08-release/` or a fork-only domain), one section per command group, so the run and the plan see it.
4. Start `studio doctor` and `studio needs`, the two commands that remove the most guesswork.
