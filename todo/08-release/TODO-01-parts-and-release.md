---
schema_version: 1
id: parts-and-release
domain: 08-release
status: active
title: "TODO-01 -- Parts, Packaging and Release"
---

# TODO-01 -- Parts, Packaging and Release

> **Goal:** Programs are packaged, installed, updated and removed on Windows, the SDK is documented and versioned, and a first release exists.

> **Current state:** **Corrected 2026-11-24:** §8 and §9 have a start: `tools/site/build.py` makes the API reference from the headers with the pinned clang, refuses a public name without a comment and a guide example that does not build, and publishes `docs/guide/` at sdk.impossibleos.co on every push (`.github/workflows/pages.yml`, `tests/test_site.py`). Open there: thread and failure for each function, and the guide's chapters for parts that do not exist yet. Measured 2026-11-23 at `e06ab3a`. `tools/new_app.py` makes a program repository and `tools/app_build.py` builds it. 41 repositories carry an `app.json` (Heliograph among them) and nothing reads `opens`. There is no version, installer, API reference or release.

## Inputs

- `docs/specs/2026-11-23-interface-and-apps-design.md`: parts, `app.json`, and that the installer tool reads it on Windows.
- `tools/new_app.py`, `tools/app_build.py`, `tools/contribute.py`.
- -> XREF: D09 T01 §5 -- the `cxx` part is one more entry in `parts.json`, checked the same way
- -> XREF: D09 T02 §13 -- the one effective-tier calculation that `tools/app_build.py` calls
- -> XREF: D09 T05 §1 -- the stable external interface of the `draw` and `text` parts this section publishes

## Outcome

- A program built with the SDK installs, opens its file types, updates and leaves nothing behind.
- A stranger can write, build and package a program from the guide alone.

**Adjacency:** all=not-applicable (build tools and documents hold no user records; the installer keeps only what it needs to remove a program)

**Adjacency rationale:** What an installed program keeps is its own; the installer records only its own files.

## Implementation Order

| Order | Section | Deliverable | Depends On | Status |
| ----- | ------- | ----------- | ---------- | ------ |
| 1 | §1 | Parts for drawing, text and controls | D02 T01 §1, D05 T02 §22, D06 T01 §1 | [ ] |
| 2 | §2 | The `app.json` format | -- | [x] |
| 3 | §3 | Package builder | §2, D06 T01 §2 | [ ] |
| 4 | §4 | Installer | §3, D06 T01 §2 | [ ] |
| 5 | §5 | File types | §4, D07 T01 §15 | [ ] |
| 6 | §6 | Update and removal | §4, §5 | [ ] |
| 7 | §7 | Program template on Impossible UI | D05 T01 §30, D05 T03 §5, D07 T01 §14 | [ ] |
| 8 | §8 | API reference | §1 | [ ] |
| 9 | §9 | Programming guide | §7, §8 | [ ] |
| 10 | §10 | Versions and compatibility | §8 | [ ] |
| 11 | §11 | Whole-program proof | §6, §7, D05 T02 §22, D07 T01 §5, D07 T01 §7, D07 T01 §9, D07 T01 §12, D07 T01 §16, D07 T02 §7 | [ ] |
| 12 | §12 | Release archive | §9, §10, §11 | [ ] |
| 13 | §13 | First public release | §12 | [ ] |
| 14 | §14 | Shared Windows capture helper for WSL test runners | -- | [x] |
| 15 | §15 | Bound serialized supervisor error payload to PIPE_BUF | §14 | [ ] |

## 1. Parts for drawing, text and controls

The OS imports one part at a commit without the rest.

**Phase:** 6
**Needs:** none
**Surface:** no

**Build order:**

1. Write `tools/check_parts.py` with its first item. Done when: the first item below passes.
2. Cover it in `tests/test_parts.py`. Done when: the checks fail on a planted fault.

- [ ] List `base`, `draw`, `text`, `ui`, `controls`, `dialogs` and the Windows layer in `parts.json`. Done when: `tools/check_parts.py` refuses an undeclared include. Cheaper substitute: one part.
- [ ] Build each alone with its declared parts in `tests/test_parts.py`. Done when: removing any other folder still builds it. Cheaper substitute: together.
- [ ] Copy one part and its needs to a folder in `tools/copy_part.py`. Done when: the copy builds and its tests pass alone. Cheaper substitute: a manual copy.
- [ ] Record licence notices per part in `parts.json`. Done when: each copied part carries its own. Cheaper substitute: one notice.
- [ ] Commit: `parts: drawing, text and controls`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

## 2. The `app.json` format

> **Started:** 2026-12-08 (commit bfbcaac)

One checked format for what every program says about itself.

**Phase:** 6
**Needs:** none
**Surface:** no

**Build order:**

1. Write `tools/app_json.py` with its first item. Done when: the first item below passes.
2. Cover it in `tests/test_apps.py`. Done when: the checks fail on a planted fault.

- [x] Write the rules in `docs/app-json.md` and `tools/app_json.py`: name, label, version, tier, `opens`, `needs`, icon, publisher. Done when: a table of 60 good and bad files is judged right. Cheaper substitute: a sample.
- [x] Check fixed copies of every kind of `app.json` in `tests/fixtures/apps/`. Done when: they pass or fail as listed, in a clone with nothing beside it. Cheaper substitute: the sibling folders.
- [x] Measure that the tier equals the program's imports in `tools/app_build.py`. Done when: a program above or below its tier is named. Cheaper substitute: trusting it.
- [x] Read `needs` as `tools/new_app.py` documents it, `id` and `what`, with an optional `fallback`, in `tools/app_json.py`. Done when: an existing declaration passes `tools/app_json.py`'s public loader unchanged and a wrong id is refused; the end-to-end `tools/package.py` assertion lands in §3 when `tools/package.py` is created. Cheaper substitute: a new format.
- [x] Let one `app.json` declare more than one program, each with its own name, entry executable and tier, as Recto ships `Recto.exe` and `recto-cli.exe` from one package (design record `docs/specs/2026-11-27-sdk-as-platform-design.md`), in `tools/app_json.py`. Done when: a two-program fixture in `tests/fixtures/apps/` passes, each program's tier is measured from its own executable, and a declaration naming a missing executable is refused. Cheaper substitute: one `app.json` per program.
- [x] Report on the programs of a named folder by `tools/app_json.py --all <folder>`, as a tool and not a test. Done when: each fault is named with file and field, and none changes this repository's result. Cheaper substitute: a build step.
- [x] Commit: `tools: the app.json format`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

> **Verified:** 2026-12-08 | §2 | 732545eed894a15e095ac886b23d4bca5414feba
> **Review:** `docs/reviews/d08-t01-s2.json`

## 3. Package builder

One installable file from a built program.

**Phase:** 6
**Needs:** windows-host
**Surface:** no

**Build order:**

1. Write `tools/package.py` with its first item. Done when: the first item below passes.
2. Cover it in `tests/test_ui.py`. Done when: the checks fail on a planted fault.

- [ ] Collect the program, its icon, licences and `app.json` in `tools/package.py`, preserving existing `needs` declarations from §2 unchanged. Done when: the same inputs give the same bytes and a fixture carrying an existing `needs` declaration passes `tools/package.py` unchanged. Cheaper substitute: a folder.
- [ ] Compress through the SDK's own deflate in `tools/package.py`. Done when: the package opens in Windows as a ZIP after its header. Cheaper substitute: uncompressed.
- [ ] Refuse a program that fails its import check, tests or version in `tools/package.py`. Done when: each planted fault stops it. Cheaper substitute: a warning.
- [ ] Refuse a tier-valid executable marked as a test-only build (`.imtest` section, such as `test-host.exe` from `D09 T02 §1`) in `tools/package.py` using the shared `tools/check_imports.py` check. Done when: `tools/package.py` rejects it by filename and marker reason and produces no package. Cheaper substitute: relying on output directory names.
- [ ] Sign when a certificate is configured, and say so when none is, in `tools/package.py`. Done when: both paths are tested with a test certificate. Cheaper substitute: always unsigned and silent.
- [ ] Commit: `tools: the package builder`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

## 4. Installer

Installs for the current user without administrator rights.

**Phase:** 6
**Needs:** windows-host, display-session
**Surface:** yes
**Fidelity:** the content dialog of `todo/05-controls/TODO-01-controls.md` §15; its state matrix rows are the reference.
**Job:** the user installs a program in one step.
**Treatment:** WinUI's own states, sizes, timings and focus visual; Selawik or Segoe text in the same rectangle.
**Chrome:** a content dialog of its own.

**Build order:**

1. Write `tools/installer/main.c` with its first item. Done when: the first item below passes.
2. Cover it in `tests/test_ui.py`. Done when: the checks fail on a planted fault.

- [ ] Write the setup program in `tools/installer/main.c` with its own list `abi/installer.json`, since it is for Windows only. Done when: a function outside the list fails its build. Cheaper substitute: an unchecked program.
- [ ] Copy to a new version folder and switch in one step in `tools/installer/install.c`. Done when: killing it at any moment leaves the old or the new program whole. Cheaper substitute: overwriting.
- [ ] Refuse a damaged or changed package in `tools/installer/install.c`. Done when: every flipped byte is refused before anything is written. Cheaper substitute: at the first use.
- [ ] Check the signature and its publisher before anything is written in `tools/installer/trust.c`. Done when: a wrong, removed or foreign signature on a signed program is refused. Cheaper substitute: a checksum.
- [ ] Say plainly that an unsigned package has no known publisher, and refuse one as the update of a signed program, in `tools/installer/trust.c`. Done when: both are tested. Cheaper substitute: installing silently.
- [ ] Refuse paths that leave the program's folder in `tools/installer/install.c`. Done when: a table of 40 hostile names writes nothing. Cheaper substitute: trusting names.
- [ ] Add Start entries and the Windows list of installed programs in `tools/installer/register.c`. Done when: both show name, version, icon and publisher. Cheaper substitute: files only.
- [ ] Show progress and errors with Impossible UI, and run without a window on request, in `tools/installer/main.c`. Done when: both ways give the same result and code. Cheaper substitute: a console.
- [ ] Commit: `installer: install`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

## 5. File types

The types a program says it opens.

**Phase:** 6
**Needs:** windows-host, display-session
**Surface:** no

**Build order:**

1. Write `tools/installer/register.c` with its first item. Done when: the first item below passes.
2. Cover it in `tests/test_installer.py`. Done when: the checks fail on a planted fault.

- [ ] Register each type of `opens` for the user in `tools/installer/register.c`. Done when: the program is in Open With for each and no default is taken. Cheaper substitute: changing defaults.
- [ ] Give each type its icon and name in `tools/installer/register.c`. Done when: Explorer shows them. Cheaper substitute: the program's icon.
- [ ] Open the file through the running copy in `tests/test_installer.py`. Done when: a double click opens the file once. Cheaper substitute: a second copy.
- [ ] Leave other programs' entries as they were in `tools/installer/register.c`. Done when: a snapshot before and after differs only by ours. Cheaper substitute: a rewrite.
- [ ] Commit: `installer: file types`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

## 6. Update and removal

A newer version replaces the old; removal leaves nothing.

**Phase:** 6
**Needs:** windows-host, display-session
**Surface:** no

**Build order:**

1. Write `tools/installer/update.c` with its first item. Done when: the first item below passes.
2. Cover it in `tests/test_ui.py`. Done when: the checks fail on a planted fault.

- [ ] Replace a running program after it closes in `tools/installer/update.c`. Done when: the open window goes on and the next start is new. Cheaper substitute: a forced stop.
- [ ] Keep the user's files and settings in `tools/installer/update.c`. Done when: they are equal before and after. Cheaper substitute: a fresh start.
- [ ] Return to the old version when the new one does not start in `tools/installer/update.c`. Done when: a planted broken version is undone. Cheaper substitute: leaving it.
- [ ] Refuse an older version unless asked in `tools/installer/update.c`. Done when: the refusal is named. Cheaper substitute: installing it.
- [ ] Remove files, entries and types, and ask about the user's data, in `tools/installer/remove.c`. Done when: a snapshot before installing equals the one after removing. Cheaper substitute: leaving entries.
- [ ] Commit: `installer: update and removal`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

## 7. Program template on Impossible UI

`tools/new_app.py` starts a program with the look and parts of the others.

**Phase:** 6
**Needs:** windows-host, display-session
**Surface:** no
**Requested-by:** `impossible/main` (`1797448269324382-71e767`, operator permanent rule 2026-12-16: one owner for interface symbols in the guide, `tools/new_app.py`, and `tools/app_build.py`; Impossible repositories only)

**Build order:**

1. Write `tools/new_app.py` with its first item. Done when: the first item below passes.
2. Cover it in `tests/test_new_app.py`. Done when: the checks fail on a planted fault.

- [ ] Write a window with title bar, menu, settings page and about box in `tools/new_app.py`. Done when: a new program builds, passes its tests and follows the theme. Cheaper substitute: a blank window.
- [ ] Include open, save, recent files and unsaved-changes questions for document programs in `tools/new_app.py`. Done when: the template's script loses no text. Cheaper substitute: a note.
- [ ] Add tests that run without Windows through the fakes in `tools/new_app.py`. Done when: they run in WSL alone. Cheaper substitute: Windows only.
- [ ] Document the permanent one-owner interface-symbols rule (`1797448269324382-71e767`: Impossible SDK owns Impossible Symbols, Iodine carries approved glyphs, programs never ship own symbol drawings or PUA look-alikes, plus steps to request a missing symbol and hand over an operator design) in `docs/guide/own-program.md` (or `icons/README.md`), have `tools/new_app.py` emit the one-line rule in every new program's `AGENTS.md` and assign its own Heliograph lane `impossible/<name>` (not `apps`), and make `tools/app_build.py` refuse any program whose `src/` names a Private Use code point (`U+E000` to `U+F8FF`), `Segoe Fluent Icons`, or `Segoe MDL2 Assets` (telling the author to ask `impossible/apps`), tested both ways in `tests/test_new_app.py` / `tests/test_apps.py` (Impossible repos only, never Conclave SDK kits). Done when: the guide, template, and build refusal pass both positive and negative tests. Cheaper substitute: prose-only rule without build enforcement.
- [ ] Prove it in `tests/test_new_app.py`. Done when: each kind of program is made, built and run. Cheaper substitute: one kind.
- [ ] Commit: `tools: the program template`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

## 8. API reference

Every public name explained, from the headers.

**Phase:** 6
**Needs:** none
**Surface:** no

**Build order:**

1. Write `tools/api_docs.py` with its first item. Done when: the first item below passes.
2. Cover it in `tests/test_site.py`. Done when: the checks fail on a planted fault.

- [ ] Read the headers with the pinned clang in `tools/site/headers.py`. Done when: every public type, function and value is in the site's reference, new headers of `include/` and `ui/` included. Cheaper substitute: by hand.
- [ ] Refuse a public name without a comment in `tests/test_site.py`. Done when: a planted bare function fails. Cheaper substitute: a warning.
- [ ] State tier, thread and failure for each function in `include/impossible/`. Done when: the check names one that does not. Cheaper substitute: prose.
- [ ] Build each example in the reference in `tools/site/build.py`. Done when: a planted wrong example fails. Cheaper substitute: unbuilt text.
- [ ] Commit: `docs: API reference`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

## 9. Programming guide

From nothing to an installed program.

**Phase:** 6
**Needs:** windows-host
**Surface:** no

**Build order:**

1. Write `tools/guide_check.py` with its first item. Done when: the first item below passes.
2. Cover it in `tests/test_site.py`. Done when: the checks fail on a planted fault.

- [ ] Write the guide in `docs/guide/`: first window, layout, controls, commands, text, files, settings, threads, printing, packaging. Done when: each chapter's program builds and runs in `tests/test_site.py`. Cheaper substitute: an outline.
- [ ] Write the rules for keyboard, screen reader, contrast, scale and right-to-left in `docs/guide/`. Done when: each rule names its check. Cheaper substitute: advice.
- [ ] Refresh `README.md` and its status table from the stamped sections. Done when: the table test fails when it disagrees with the plan. Cheaper substitute: by memory.
- [ ] Follow the guide in a clean machine image in `tools/guide_check.py`. Done when: it ends with an installed program. Cheaper substitute: reading it.
- [ ] Commit: `docs: the programming guide`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

## 10. Versions and compatibility

A version that means something.

**Phase:** 6
**Needs:** none
**Surface:** no

**Build order:**

1. Write `tools/api_diff.py` with its first item. Done when: the first item below passes.
2. Cover it in `tests/test_ui.py`. Done when: the checks fail on a planted fault.

- [ ] Keep one version in `VERSION` and build it in. Done when: `im_version()` and the package agree. Cheaper substitute: several places.
- [ ] Compare the public API with the last release in `tools/api_diff.py`. Done when: a removed or changed name without a major version fails. Cheaper substitute: review.
- [ ] Build the fixture programs of `tests/fixtures/apps/`, and on request the programs named with their revisions in a file, by `tools/check_apps.py`. Done when: a clone with nothing beside it passes, and a program that breaks is named. Cheaper substitute: the folders beside it.
- [ ] Write `CHANGELOG.md` entries per change that a program can see. Done when: the check refuses an API change without one. Cheaper substitute: commit titles.
- [ ] Commit: `release: versions and compatibility`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

## 11. Whole-program proof

One program that uses everything, as a user would.

**Phase:** 6
**Needs:** windows-host, display-session
**Surface:** no

**Build order:**

1. Write `samples/notes/` with its first item. Done when: the first item below passes.
2. Cover it in `tests/test_whole.py`. Done when: the checks fail on a planted fault.

- [ ] Write a notes program with text, lists, tabs, settings, search, pictures and sound in `samples/notes/`. Done when: it works by pointer, keyboard, touch and screen reader alone. Cheaper substitute: the gallery.
- [ ] Run it for an hour of random use in `tools/soak.py`. Done when: memory, handles and windows return to the start. Cheaper substitute: a minute.
- [ ] Package, install, open a file, print, update and remove it in `tests/test_whole.py`. Done when: each step reads back its result. Cheaper substitute: by hand.
- [ ] Compile its portable part with the OS flags in `tests/test_whole.py`. Done when: no undefined symbol beyond the four memory routines. Cheaper substitute: Windows only.
- [ ] Find no item of any `docs/os-roadmap/` file without an answer by `tools/check_roadmap.py --all`. Done when: it exits 0. Cheaper substitute: the graphics files.
- [ ] Commit: `release: the whole-program proof`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

## 12. Release archive

Everything a release needs, built by one command.

**Phase:** 6
**Needs:** windows-host
**Surface:** no
**Requested-by:** `impossible/main` (`1796808598314900-26dcb5`, importable SDK release with finished interface engine ahead of Isotone and Office)

**Build order:**

1. Write `tools/release.py` with its first item. Done when: the first item below passes.
2. Cover it in `tests/test_release.py`. Done when: the checks fail on a planted fault.

- [ ] Build the archive of headers, sources, libraries, tools, guide and notices in `tools/release.py`. Done when: two machines give equal bytes. Cheaper substitute: a ZIP by hand.
- [ ] Refuse a dirty tree, a failing test or a wrong version in `tools/release.py`. Done when: each planted fault stops the build. Cheaper substitute: a warning.
- [ ] Refuse to mark an archive for publication while any section of phases 1 to 6 but this one is open, in `tools/release.py --publishable`. Done when: an open section is named, and building for the proof below still works. Cheaper substitute: one switch for both.
- [ ] Write hashes and a list of contents in `tools/release.py`. Done when: `tools/release.py --check` verifies them. Cheaper substitute: none.
- [ ] Build a program from the archive alone in `tests/test_release.py`. Done when: it runs on Windows. Cheaper substitute: from the repository.
- [ ] Commit: `release: the archive`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

## 13. First public release

Publishing is the owner's step.

**Phase:** 99
**Needs:** operator
**Surface:** no

**Build order:**

1. Write `tools/release.py` with its first item. Done when: the first item below passes.
2. Cover it in `tests/test_ui.py`. Done when: the checks fail on a planted fault.

- [ ] Publish the archive of `tools/release.py` with its notes on GitHub. Done when: the download's hash equals the archive's. Cheaper substitute: a draft.
- [ ] Build `samples/notes/` from the published archive on a clean machine. Done when: it runs, and `README.md` names the version. Cheaper substitute: trusting the upload.
- [ ] Commit: `release: first public release`

**Test checkpoint:** `python3 tools/build.py` exits 0 and the new tests fail when their production change is reverted.

## 14. Shared Windows capture helper for WSL test runners

> **Started:** 2026-12-19T13:32Z

**Corrected 2026-12-19:** re-planned with `todo-graph.py replan`; the build first began at 2026-12-19T12:22Z; its review chain is kept as `docs/reviews/08-release/D08-T01-s14-chain1.md`.

Provide a shared Python helper in `tools/windows_capture.py` for launching trusted Windows test executables from WSL (or directly on Windows) with Windows output path conversion, bounded timeouts, private-desktop isolation via `tools/private_desktop.py`, and full descendant process-tree teardown on normal exit, timeout, and cancellation, replacing duplicated helpers in `Calculator/tools/windows_capture.py` and `Minesweeper/tools/check_native.py`.

**Requested-by:** impossible/minesweeper 1797475040106357-87e490
**Phase:** 6
**Needs:** windows-host
**Surface:** no
**Threat model:** Platforms: WSL2 Linux (Python 3.10+) launching Windows 10/11 x64 executables via `tools/private_desktop.py` (`find_windows_python`: `WINDOWS_PYTHON` -> `python.exe` -> `py.exe -3` -> `/mnt/c/Windows/py.exe -3`, validated as Python 3.10+) and native Windows (Python 3.10+ on `windows-latest` CI and local PC), plus POSIX `run_tree` for Linux/native helper scripts; zero hardcoded user paths, zero `shell=True`, and private invisible desktop isolation by default via the single containment owner `tools/private_desktop.py` (`force_private=True`) so test windows never flash on the operator's screen or steal focus. Process-tree and cancellation hazards: orphaned grandchild processes that outlive a timed-out or abruptly cancelled (`SIGKILL`) test runner, handled on Windows by `tools/private_desktop.py`'s atomic `CREATE_SUSPENDED` + `AssignProcessToJobObject` (`JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE`) before resuming the target plus stdin-EOF / owner-socket death teardown, and on Linux/POSIX by `start_new_session=True`, `os.killpg(pid, SIGKILL)` in `finally`, `PR_SET_PDEATHSIG`, and a per-run `--_linux-pgid-guard` guardian that `SIGKILL`s the entire child process group even if the runner itself receives `SIGKILL`; bounded output draining (`max_output_bytes`, default 4 MiB) prevents stderr floods from exhausting memory or hanging on inherited pipe EOF. Path, exit-code, and input hazards: WSL paths (including not-yet-existing output files inside an existing parent directory, spaces, and relative paths) converted via `wslpath -w` (passing already-Windows `C:\...` and UNC `\\...` paths through untouched), rejecting empty/NUL-containing paths and non-finite/non-positive timeouts cleanly with `ValueError`, lossless exit-code transport via `--exit-code-file` + `--timeout-marker` (with POSIX CLI mapping of non-zero `rc & 0xFF == 0` such as `256` to `1` and optional `--exit-code-file`), and override-only `env` forwarding across WSL interop via `WSLENV` without leaking unrelated host variables.

**Corrected 2026-12-19 (plan review):** Folds all 7 Astra plan-review findings (`docs/reviews/08-release/D08-T01-s14.md`) and all 6 `plan-advice.sh` findings: (1) drop the duplicated `--_win-worker` sidecar and second Job Object in `tools/windows_capture.py` and make `tools/windows_capture.py` a clean wrapper over the single containment layer in `tools/private_desktop.py` (`force_private=True` by default); (2) fix the four owning-layer gaps directly in `tools/private_desktop.py`: interpreter discovery (`find_windows_python` checking `WINDOWS_PYTHON` -> `python.exe` -> `py.exe -3` -> `/mnt/c/Windows/py.exe -3`, raising `FileNotFoundError` when absent), explicit `env` override-only forwarding via `WSLENV` in `run()` (preserving existing `WSLENV` direction flags and keeping unrelated host variables private), unambiguous exit-code transport via `--exit-code-file` alongside `--timeout-marker` so genuine exit codes `0`, `124`, `125`, and `256` (avoiding WSL 256->0 truncation) are never misreported as `0` or `TimeoutExpired`, and POSIX normal-exit `os.killpg` in `finally` plus Linux `PR_SET_PDEATHSIG(SIGKILL)` and concurrent bounded output draining (`max_output_bytes`, default 4 MiB) so flooding children never exhaust memory or hang on inherited pipe EOF; (3) add `capture_temp_dir()` in `tools/windows_capture.py` returning a Windows-local scratch directory (avoiding `\\wsl.localhost\...` UNC path failures for atomic SDK publication) alongside `to_windows_path`, `find_windows_python`, `run_windows_capture`, `run_tree`, and CLI; (4) test finite positive timeout validation (`0`, negative, `NaN`, `inf` -> `ValueError`), exact exit codes `0`/`124`/`125`/`256` and genuine timeout, bounded stderr flood, POSIX normal-exit and abrupt-parent-`SIGKILL` teardown, independent planted-fault mutations for POSIX `killpg` and Windows containment, and a recorded WSL run with zero skips proving real private-desktop identity, explicit env isolation, and capture output in `capture_temp_dir()`.

**Build order:**

1. Write `tools/windows_capture.py` as a clean wrapper over the single containment owner `tools/private_desktop.py`, exporting `to_windows_path`, `find_windows_python`, `capture_temp_dir`, `run_windows_capture`, `run_tree`, and the CLI (`--exit-code-file`, non-zero 8-bit truncation guard), with `force_private=True` by default, atomic Job Object containment + stdin-EOF teardown on Windows, lossless exit-code transport distinguishing genuine exit `124` from timeout, and `--_linux-pgid-guard` grandchild teardown on POSIX. Done when: `tools/windows_capture.py` imports cleanly on Linux, WSL, and Windows and runs trusted Windows capture executables without flashing windows or leaking descendants.
2. Add `tests/test_windows_capture.py` covering path conversion (WSL, Windows, UNC, spaces, non-existent leaf, invalid NUL/empty), timeout enforcement, cancellation/parent-EOF teardown, and a real descendant-teardown regression (spawning a grandchild process that stays alive past parent exit/timeout and proving zero surviving descendants after teardown, plus a planted-fault mutation disabling teardown that fails the test). Done when: `python3 -m unittest tests.test_windows_capture -v` passes on Linux/WSL and Windows CI.

- [x] Implement `tools/windows_capture.py` with WSL-to-Windows output path conversion, bounded timeout, private-desktop execution via `tools/private_desktop.py`, and full descendant process-tree teardown on exit, timeout, and cancellation. Done when: Calculator and Minesweeper can import one SDK helper instead of duplicating process-tree and path-conversion logic. Cheaper substitute: per-app copies.
- [x] Add `tests/test_windows_capture.py` covering path conversion, timeout termination, cancellation teardown, and descendant teardown (confirming no grandchild survives teardown, and failing when descendant cleanup is disabled). Done when: tests pass and a planted unkilled child fails the test. Cheaper substitute: happy-path launch only.
- [x] Commit: `tools: shared Windows capture helper for WSL test runners`

**Test checkpoint:** `python3 -m unittest tests.test_windows_capture -v` and `build.yml` exit 0, and the helper's teardown test fails when descendant cleanup is disabled.

> **Verified:** 2026-12-19 | §14 | d8e4627ee8c4de561f943a44b17e70b6a533fea2
> **Review:** `docs/reviews/d08-t01-s14.json`

## 15. Bound serialized supervisor error payload to PIPE_BUF

Follow-up P3 from `D08 T01 §14` (`docs/reviews/08-release/D08-T01-s14.md`): bound the serialized UTF-8/ASCII JSON byte length of `--_linux-pgid-exec` launch-error status payloads in `tools/private_desktop.py` to `<= 4096` bytes even when paths contain supplementary Unicode characters that `json.dumps()` escapes into 12 ASCII bytes each, and add a regression in `tests/test_windows_capture.py`.

**Phase:** 6
**Needs:** none
**Surface:** no

**Build order:**

1. Bound the serialized JSON payload byte length in `tools/private_desktop.py` `--_linux-pgid-exec` error reporting to `<= 4096` bytes and add a 512-emoji path regression in `tests/test_windows_capture.py`. Done when: launching a missing executable whose path contains 512 supplementary Unicode characters returns `OSError` immediately rather than blocking on the status pipe.

- [ ] Bound serialized JSON status payload bytes to `<= 4096` in `tools/private_desktop.py` and add regression in `tests/test_windows_capture.py`. Done when: 512-emoji missing path returns `OSError` without blocking. Cheaper substitute: character-count truncation only.
- [ ] Commit: `tools: bound supervisor JSON status payload bytes`

**Test checkpoint:** `python3 -m unittest tests.test_windows_capture -v` exits 0.

## Verification

- The whole-program proof passes from the release archive on a machine without the repository.
- `python3 scripts/todo-graph.py validate` and `python3 scripts/todo-graph.py plan --check` pass.
