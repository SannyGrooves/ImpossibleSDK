# Impossible SDK: state of the repository and what needs doing

Analysis date: 2026-12-21. Clone: `https://github.com/SannyGrooves/ImpossibleSDK` (a fork of `rizonesoft/ImpossibleSDK`, in sync with it at `044896e9`) into `impossible-os/SDK`. Companion plan: [development.md](development.md).

## 1. Summary

Impossible SDK is a small freestanding C kit for 64-bit Windows programs that Impossible OS is meant to run unchanged. A program has no C runtime, paints its own pixels, and may import only the Windows functions listed in `abi/tiers.json` (208 functions across tiers 0 to 6). The build reads each finished executable's import table and fails on anything off the list. Beside the kit sits Impossible UI (`ui/`), a portable reimplementation of Windows 11 controls whose values are generated from WinUI's MIT source and whose drawing is compared pixel by pixel with real WinUI.

Where it stands:

- **The foundation is done and well tested.** The interface engine (26 of 26 sections) and first controls (13 of 13) are complete; text shaping, fonts, icons, clipboard, window management, UI Automation, the C++ runtime part and the PNG, GIF, BMP, ICO and deflate parts are in.
- **The breadth is not.** 100 of 278 roadmap sections are verified (574 of 1,987 checklist items). Most WinUI controls, all networking, all web parsing, all printing, packaging, the installer and the first release are still open.
- **Nothing runs on Impossible OS yet.** The OS has not imported the SDK (no pinned commit anywhere), the 21 OS sections that implement the SDK's tier functions are all open, and the OS PE loader's execution step is open, so an SDK program cannot start there today.
- **The process is heavy and the CI is saturated.** In the 85 hours before this analysis, upstream `main` triggered 100 Builds: 36 passed, 17 failed, 46 were cancelled. A full Build takes a median 63 minutes and pushes arrive at 1.2 per hour, so most commits never get their own full run.
- **This fork cannot run the workflow as written.** The repository's rules assume the upstream operator's machine: WSL at `~/impossible`, Heliograph, Bosun, Codex with GPT-6.3 Astra as the pinned reviewer, Antigravity, 1Password and `~/.conclave`. None of these exist here, and GitHub Actions has never run on the fork.

## 2. How this was analysed

| Evidence | Source |
| --- | --- |
| Structure, sizes, history | `git ls-files`, `git log` on the clone (1,709 commits, 2026-11-23 to 2026-12-21) |
| Roadmap state | `scripts/todo-graph.py validate --all`, `plan --check`, `query stats`, `query ready` |
| CI health | GitHub REST API, last 100 `build.yml` runs on upstream `main`, plus job and step outcomes |
| OS side | `impossible-os` checkout: `todo/imports.json`, `TODO-13-program-needs`, `TODO-15-imported`, `TODO-07` |
| Code checks | targeted greps of `ui/`, `src/`, `include/`; reading of `src/file.c` and `include/impossible/window.h` |

Not done, so not claimed: the SDK was **not built** and its **tests were not run** on this machine. The pinned toolchain is not installed (`tools/bootstrap.py --check` exits 1: llvm-mingw 20260922 missing), installing it is a download of several hundred MB that was not authorised, and an attempt to run the toolchain-free Python test modules was blocked by the session's permission check. Upstream CI is the only test evidence used below.

## 3. What the repository holds

| Area | Path | Size (tracked text lines) | Notes |
| --- | --- | ---: | --- |
| Public headers | `include/impossible/` | 1,371 | 15 headers: base, text, file, window, clipboard, uia, gpu |
| Windows layer | `src/` | 17,107 | The only code allowed to call Windows; 20 sources in `parts.json` |
| Impossible UI | `ui/` | 94,304 | 112 files; includes generated `icon_data.c` (21K), `theme_data.c` (10K) |
| Parts | `parts/` | 77,475 | unicode, png, gif, bmp, ico, inflate, deflate, checksum, image, cxx, gpu |
| Tier list | `abi/tiers.json` | 649 | 208 functions: T0 67, T1 60, T2 21, T3 13, T4 22, T5 23, T6 2 |
| Tools | `tools/` | 31,909 | bootstrap, build, import check, prove, new_app, app_build, WinUI generators |
| Tests | `tests/` | 114,480 | 32 `unittest` modules plus fixtures and reference captures |
| WinUI reference | `reference/` | 14,116 | The real WinUI program the drawing is compared with |
| Machinery | `scripts/` | 45,867 | Review dispatch, unattended runner, todo graph, guards and their tests |
| Docs and site | `docs/`, `site/` | 57,365 | Guides, specs, 103 review records, site generator input |
| Roadmap | `todo/` | 9,463 | 9 domains, 23 TODO files, generated `implementation-plan.md` |

Toolchain is pinned by version and SHA-256 in `toolchain.json`: llvm-mingw 20260922 (clang 23), CMake 4.5.0, Ninja 1.13.2, winflexbison 2.5.26, plus LLVM 23.1.2 runtime sources and vkd3d 2.2 sources. CI runs on `windows-latest` (4 shards) and `ubuntu-latest` (2 shards) with Python 3.13, plus a `live` job that captures real WinUI.

## 4. What is done

### 4.1 Roadmap by phase

| Phase | Name | Verified | Open |
| --- | --- | ---: | ---: |
| 1 | Interface engine | 26 / 26 | 0 |
| 2 | First controls | 13 / 13 | 0 |
| 3 | All controls | 26 / 123 | 97 |
| 4 | Formats and services | 7 / 41 | 34 |
| 5 | Printing | 0 / 7 | 7 |
| 6 | Parts and release | 2 / 14 | 12 |
| 7 | Platform for outside toolkits | 25 / 50 | 25 |
| 99 | Manual, operator only | 1 / 4 | 3 |
| | **Total** | **100 / 278** | **178** |

`todo-graph.py` reports the tree valid (278 sections), the generated plan current, 56 sections ready to build now and 122 blocked on dependencies.

### 4.2 Capabilities in `main`

- **Kit:** start-up without a CRT, memory, UTF-8 text, files with safe replacement, console, threads and workers, settings and per-user storage, appearance and system settings.
- **Windows:** several windows and pop-ups, DPI moves, live resize, activation, minimise and lock events, placement save and restore, pointer, touch, pen and touchpad, mouse buttons and double-click, clipboard (text, file lists, private formats), UI Automation provider.
- **Impossible UI engine:** element tree and layout, panels, visual states and animation, theme transitions, dirty rectangles and frame timing, clips, opacity, layers, transforms, pictures, shadows and materials, paths, arcs, gradients, exact corner smoothing, drawing speed budgets.
- **Text:** bundled fonts and lookup, glyph cache, variable fonts, fallback, GSUB substitution, GPOS positioning, line, word and grapheme breaking, paragraph layout, caret, hit testing and selection, Unicode data, an original icon set (Impossible Symbols, Phase A).
- **Controls:** button, toggle switch, text box, list view, title bar, tooltips, pop-ups and light dismissal, automation peers, inventory and authoring contract. The menu flyout (D05 T01 §12) is being finished in review today.
- **Formats:** inflate, deflate, checksums, PNG, BMP, GIF decoders, PNG and BMP writers, ICO and CUR both ways.
- **C++ and boundary:** C++23-clean headers, LLVM libc++ runtime as the `cxx` part with exceptions, RTTI, emulated TLS and static constructors, a private-name import library, exported-header checks, one effective tier for build and packaging.
- **GPU tier groundwork:** the tier entry, a method list, a shader bytecode compiler via vkd3d, a generated header and run-time loading of the `gpu` part.
- **App tooling:** `new_app.py` scaffolds a program repository pinned to an SDK commit (`sdk.json`), `app_build.py` builds it, `contribute.py` sends changes back, `app.json` format is defined.

### 4.3 Properties verified during this analysis

- `ui/` keeps its portability rule: no system headers, and every `float` or `double` match (6) is inside a comment. `tests/test_parts.py` compiles parts with `-mno-sse -mno-sse2` OS flags.
- No `TODO`, `FIXME`, `XXX` or `HACK` markers in any `.c` or `.h` file; open work lives only in `todo/`.
- `.gitattributes` forces LF (`* text=auto eol=lf`), so the Windows clone with `core.autocrlf=true` still has LF files.
- The roadmap is mechanically consistent: validation passes and the generated plan matches its sources.

## 5. Findings: what needs to be done or fixed

Priority: **P1** blocks the SDK's purpose (programs running on Impossible OS) or this fork's ability to work; **P2** is a defect or risk to fix before a release; **P3** is improvement.

### 5.1 Integration with Impossible OS

| ID | Pri | Finding | Evidence |
| --- | --- | --- | --- |
| OS-1 | P1 | The OS has never imported the SDK | `imports.json`: SDK `commit: null`; no `src/libs/impossible-sdk/` |
| OS-2 | P1 | None of the 42 sources in the OS import ledger is pinned | every `sources.*.commit` is `null` |
| OS-3 | P1 | All 21 OS sections for SDK tier functions are open | `TODO-13-program-needs.md` |
| OS-4 | P1 | OS PE loader cannot execute programs yet | `TODO-07`: only §3, §4, §10 done; §5 to §9 open |
| OS-5 | P1 | All 23 OS import sections (SDK, parts, 18 programs) are open | `11-apps/TODO-15-imported-programs.md` |
| OS-6 | P2 | OS roadmap names a header the SDK does not have | `TODO-08` lines 12, 33, 62, row 13: `ixui.h` |
| OS-7 | P2 | Two pins of one library are planned | OS vendors Mbed TLS 3.6.2; SDK D03 T01 §3 pins its own |
| OS-8 | P3 | Parallel implementations of shared formats | OS vendors miniz, cJSON; SDK has deflate, plans JSON |
| OS-9 | P2 | This clone sits untracked inside the OS working tree | `git status` in `impossible-os` shows `?? SDK/` |

OS-1 to OS-5 form one chain: an SDK program reaches Impossible OS only when the PE loader executes (OS-4), tier 0 functions exist (OS-3), and the SDK is imported at a commit (OS-1). The SDK itself declares that it never waits for the OS, which is right for the SDK, but nothing currently drives the chain from either side, and this fork is the one place both repositories sit together.

OS-6: the SDK's interface library is Impossible UI (`ui/`, `im_` prefix, headers under `include/impossible/`); `ixui.h` appears nowhere in the SDK. OS-7 and OS-8 matter because the OS rule is "build once": a TLS fix should land in one pinned copy, and the import must not bring a second Mbed TLS version into the OS.

OS-9: a `git add -A` in the OS repository would record `SDK/` as an embedded repository (gitlink) by accident. The OS plans the SDK at `src/libs/impossible-sdk/`, so this working clone should be excluded locally (`.git/info/exclude`) or moved beside the OS checkout.

### 5.2 This fork and machine

| ID | Pri | Finding | Evidence |
| --- | --- | --- | --- |
| FK-1 | P1 | GitHub Actions has never run on the fork | Actions API: 0 runs (forks start disabled) |
| FK-2 | P1 | The review pipeline cannot run here | `reviewers.toml` pins Codex `gpt-6.3-astra`; no `codex`, `agy` |
| FK-3 | P1 | Coordination tools are missing | no `helio`, `bosun`; AGENTS.md needs them |
| FK-4 | P1 | The pinned toolchain is not installed | `tools/bootstrap.py --check` exit 1 |
| FK-5 | P2 | Default Python is too old | `python` is 3.11; the SDK needs 3.12+ (`py -3.15` is present) |
| FK-6 | P2 | The workflow assumes WSL at `~/impossible` | AGENTS.md; this clone is on NTFS under the OS checkout |
| FK-7 | P2 | Links, badges and the site point upstream | README badges, `project.json` (`rizonesoft`) |
| FK-8 | P3 | Test-only Python packages are not installed | `pillow==13.0.0`, `resvg-py==0.5.0` (CI installs them) |

FK-6: WSL Ubuntu 26.04 and 24.04 are installed but stopped. Building from an NTFS path through WSL is slow; the SDK's own guidance keeps the tree inside the WSL file system.

FK-7 is a policy choice, not a bug: while the fork tracks upstream, its README should keep upstream links, and fork-specific facts belong in a separate fork note.

### 5.3 CI and process health (upstream)

| ID | Pri | Finding | Evidence |
| --- | --- | --- | --- |
| CI-1 | P1 | Push rate exceeds CI throughput | 1.18 Builds/hour against a 63-minute median (max 128) full Build |
| CI-2 | P1 | Almost half of main Builds are cancelled | 46 of 100; a newer queued run replaces the older pending one |
| CI-3 | P2 | One Build in six fails | 17 of 100; failures in `Build and test` on both OSes and the `live` capture job |
| CI-4 | P2 | Machinery is half the size of the kit | `scripts/` 45,867 lines; kit about 113,000 |
| CI-5 | P2 | Review chains are long | D05 T01 §12: plan, round, completion, 4 reconciliations, 2 redesigns |
| CI-6 | P3 | Commit volume is very high | 1,709 commits in 28 days; many are review-record commits |

CI-1 and CI-2 combine: the `build` concurrency group lets one run proceed and one wait, and every newer push cancels the waiting one. Commits that are cancelled are covered only by the scope job's "nearest green code ancestor" rule, which turns a red result on a later commit into a bisection over several unproven commits.

CI-3: in the five most recent failed runs the failing step is `Build and test` (the whole suite) on both operating systems, and in three of them also the `live` WinUI capture job. Job logs were not read. The fix commits that followed ("remove undependable Alt+Tab shell step", "run visual comparisons in one admitted slot") point at desktop input and visual comparison tests that depend on timing on hosted runners.

CI-4 to CI-6 echo the measurement the OS repository itself recorded (69% of review passes going to infrastructure). For a fork maintained by one person without the operator's tools, most of `scripts/` is overhead to keep in sync rather than to run.

### 5.4 Code and API

| ID | Pri | Finding | Evidence |
| --- | --- | --- | --- |
| CD-1 | P2 | `im_write` can publish or delete another program's bytes | `src/file.c:630-656`; `findings.md` 1 |
| CD-2 | P2 | A Bosun wrapper's children are misattributed | `scripts/campaign_guard.py:959`; `findings.md` 2 |
| CD-3 | P2 | Text API is UTF-8, some public fields UTF-16 | 9 public-header lines use `wchar_t` (window title) |
| CD-4 | P2 | No version, tag or compatibility policy | 0 tags; D08 T01 §10 "Versions and compatibility" open |
| CD-5 | P3 | Opaque-window follow-ups are open | D09 T02 §3, §4 open; 551 lines of `window.c` use `window->` |
| CD-6 | P3 | Portability is checked only where it is declared | D09 T02 §12 "Portable parts stay portable" open |

CD-1 is the only recorded data-safety defect in the kit. `im_write` stages `<path>.<unique>.part` with `CREATE_NEW`, closes it, then renames by name. Between close and rename another program can replace or remove the staging file, and a leftover from a refused cleanup makes the next write with the same `unique` fail. The file already has a guarded staging scheme (`.imtx-<hex>.part`, `src/file.c:281`) used elsewhere; the durable fix is a rename through the open handle (`SetFileInformationByHandle` with `FileRenameInfo`), which means adding that function to tier 0 and, therefore, to OS TODO-13. Two earlier attempts were withdrawn, so this needs a design first.

CD-3 and CD-4 should be settled together before any public release: once programs ship against the headers, changing a field type is an ABI break.

### 5.5 Feature gaps (open roadmap, grouped)

| Group | Open sections | Most important first |
| --- | ---: | --- |
| Controls (D05) | 83 | menu flyout, check box, radio, combo box, scroll view, content dialog, navigation view |
| Text (D01 T02) | 6 | right-to-left and bidi, joining scripts, Indic, colour emoji, Symbols B and C |
| Windows services (D07 T01) | 16 | input methods, drop target, file watching, sound, settings, starting programs |
| Formats (D02) | 6 | JPEG decoder, WebP, animated playback, JPEG writer, orientation |
| Shared parts (D06) | 11 | hashes, text buffer, time zones, locale data and formatting, sound codecs, SSH |
| Network (D03) | 5 | random and secrets, connections, TLS, HTTP, JSON |
| Web readers (D04) | 5 | HTML tokenizer and tree, safe subset, CSS selectors and cascade |
| Printing (D07 T02) | 7 | tier entry, printers, jobs, layout, progress, preview, dialog |
| Release (D08) | 13 | package builder, installer, file types, update, template, API reference, release |
| Platform (D09) | 25 | GPU device and loss handling, arm64 target, toolkit interfaces |
| Interface engine (D01 T01) | 1 | native 150% DPI layout (operator only) |

The menu section's own plan records that Calculator and Minesweeper both need pop-ups and menus (D05 T01 §3 done, §12 in progress), so finishing §12 is what unblocks those programs on the SDK side.

## 6. Skills needed

### 6.1 Engineering expertise

| Work | Expertise |
| --- | --- |
| Kit, Windows layer, CD-1 | Win32 (kernel32, user32, gdi32), file system semantics, PE/COFF imports |
| Impossible UI and controls | Freestanding C23, fixed-point graphics, rasterisation, WinUI/XAML templates |
| Text | OpenType (GSUB, GPOS, variable fonts), Unicode bidi and segmentation, shaping |
| Accessibility | UI Automation providers, patterns and events; screen reader behaviour |
| Formats and shared parts | DEFLATE, JPEG, WebP/VP8L, audio codecs, CLDR locale data, tzdata |
| Network | Sockets, Mbed TLS integration, X.509 validation, HTTP/1.1 and 2 |
| GPU tier | Direct3D 11, DXGI device loss, DXBC shaders, vkd3d |
| Build and release | CMake, llvm-mingw cross builds, reproducible archives, installers and uninstallers |
| Tooling and CI | Python 3.12+, `unittest`, GitHub Actions matrices, concurrency, caching |
| OS bridge | Impossible OS PE loader, Win32 surface sections, QEMU smoke tests |
| Fork upkeep | Git upstream sync and rebase, conflict resolution in generated files |

### 6.2 Agent skills already available

The SDK ships its own skills in `.claude/skills/` (mirrored in `.agents/skills/` and `.codex/skills/`); the OS ships a different set in its `.claude/skills/`.

| Task | SDK skill | OS skill |
| --- | --- | --- |
| File new work in the right place | `add-todo`, `create-todo` | `create-todo`, `gap-audit-todo` |
| Build one roadmap section | `process-todo-section` | `implement-todo-section` |
| Review a section and stamp it | `review-todo-section`, `independent-review` | `review-todo-section` |
| Run a whole phase or plan | `process-phase`, `process-plan` | `overnight-sequencer` |
| Close a finished TODO file | `process-todo-file` | `complete-todo-file` |
| Harden the plan before a run | `groom-plan` | `todo-pipeline`, `validate-todo-file` |
| Safe local tool and WSL work | `local-tool-safety` | n/a |
| User-mode code quality on the OS side | n/a | `userland-code-quality` |
| Win32 surface on the OS side | n/a | `implement-ssdt-range`, `kernel-code-quality` |
| Debugging failures | `debug-evidence` agent | `debug-session`, `diagnose-serial-log` |
| Generic review of a diff | `/code-review` (Claude Code) | `/code-review` (Claude Code) |

Caveats for this fork: `independent-review` and both `review-todo-section` skills dispatch Codex with the Astra model, which is not installed (FK-2); `unattended-run` and the Heliograph request rules need `helio` and `bosun` (FK-3). Until a reviewer is configured, the built-in `/code-review` is the available substitute.

Also installed for Claude Code before this analysis (user level, `~/.claude/skills/`, mostly from `mohitmishra786/low-level-dev-skills`, `trailofbits/skills` and `obra/superpowers`): `clang`, `llvm`, `make`, `gdb`, `sanitizers`, `static-analysis`, `fuzzing`, `fuzzing-dictionary`, `fuzzing-obstacles`, `memory-safe-c-cpp`, `binary-hardening`, `simd-intrinsics`, `cpu-cache-opt`, `memory-model`, `concurrency-debugging`, `abi-and-calling-conventions`, `assembly-x86`, `elf-inspection`, `os-dev-scratch`, `qemu-kvm`, `qemu-for-kernel-development`, `security-review`, `systematic-debugging`, `test-driven-development`, `verification-before-completion`, `requesting-code-review`, `receiving-code-review`. Together these cover C, debugging, fuzzing, sanitizers, SIMD and the OS side.

### 6.3 Skills added from skills.sh (2026-12-21)

The gaps between the work in this report and the skills above were searched on skills.sh. Only skills from well-known publishers were considered. Each candidate was downloaded at a pinned commit and read in full before installing. All were installed globally for Claude Code with the skills.sh CLI (`npx skills add ... -g -a claude-code --copy`), are tracked in `~/.agents/.skill-lock.json`, and match the reviewed copies apart from line endings.

| Skill | Source at commit | Used for |
| --- | --- | --- |
| `cmake` | `mohitmishra786/low-level-dev-skills@92ded2dd` | `cmake/ImpossibleSDK.cmake`, program builds |
| `linkers-lto` | `mohitmishra786/low-level-dev-skills@92ded2dd` | lld links and the D09 T02 link checks |
| `modern-c-cpp-standards` | `mohitmishra786/low-level-dev-skills@92ded2dd` | C23 headers, C++23 consumers (D09 T01) |
| `lldb` | `mohitmishra786/low-level-dev-skills@92ded2dd` | debugging programs with the toolchain's `lldb.exe` |
| `harness-writing` | `trailofbits/skills@c8b88217` | fuzz targets for decoders and parsers (Phase 6) |
| `sharp-edges` | `trailofbits/skills@c8b88217` | misuse-resistant API review before 1.0 (CD-1, CD-3) |
| `github-actions-efficiency` | `github/awesome-copilot@ff621dad` | CI throughput and cancellations (CI-1, CI-2) |

skills.sh's own audit rated all seven safe. It flagged `github-actions-efficiency` as medium risk with one issue, most likely its advice to prove changes with a live test push; its references contain no push or write commands, and pushing still needs the owner's yes under the SDK's rules.

Considered and left out: `dynamic-linking` (ELF only), `reverse-engineering` (Ghidra, radare2), `c-review` (needs a Workflow tool and helper scripts missing from the skill folder), `mutation-testing` (needs Trail of Bits' mewt or muton; the SDK has its own mutation checks), `supply-chain-risk-auditor` (bundled Python scripts, aimed at package ecosystems). Search hits from unknown repositories whose names did not match their content (for example a `win32-api` skill inside an "ai-image-generation" kit) were not considered: they look like name squatting.

### 6.4 Needs with no trustworthy skill on skills.sh

No skill from a known publisher covers these. They are where the work is most specific to this project, so they are better written as project skills, from the SDK's own contracts, than installed:

| Need | Best source to write it from |
| --- | --- |
| Win32 and PE imports, adding a tier function | `abi/tiers.json`, `tools/check_imports.py`, OS `TODO-13` |
| Porting a WinUI control 1:1 | `docs/control-contract.md`, `tools/check_control.py`, `tools/winui/` |
| OpenType shaping, bidi, Unicode data | `ui/gsub.c`, `ui/gpos.c`, `ui/bidi.c`, `tools/gen_unicode.py` |
| UI Automation providers | `src/uia*.c`, `ui/peer*.c` |
| Image and sound codecs, TLS, Direct3D 11 | the matching roadmap sections when each phase starts |

### 6.5 Project skills that would pay off

- **sdk-os-bridge:** pin an SDK commit into the OS (`src/libs/impossible-sdk/`, `todo/imports.json`), regenerate OS needs from `abi/tiers.json`, and report which tier functions the OS implements.
- **fork-sync:** fetch upstream, rebase the fork's own commits, regenerate `todo/implementation-plan.md` and other generated files instead of hand-merging them.
- **ci-triage:** read a red Build by job and step, separate flaky desktop-timing failures from real regressions, and file the result.
- **tier-function:** add a Windows function to a tier on purpose: the tiers entry, the import check, the OS need, the test.
- **winui-control-port:** the control contract as a step-by-step skill: template values, states, peer, pixel comparison, `check_control.py`.

## 7. Recommendations in brief

1. Make the fork workable first: exclude or move this clone, install the toolchain in WSL, enable Actions, choose a reviewer that exists here (FK-1 to FK-6, OS-9).
2. Get one green full Build on the fork and record it as the baseline.
3. Build the bridge to the OS: import the SDK at a pinned commit and run the console sample on Impossible OS as early as the PE loader allows (OS-1 to OS-5).
4. Fix CD-1 and decide CD-3 and CD-4 before anything is released.
5. Then work the roadmap in the order the first programs need it.

The phases, exit criteria and the proposed SDK development app are in [development.md](development.md).
