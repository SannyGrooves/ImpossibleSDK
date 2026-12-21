# Progress on the development plan

Where each phase of [development.md](development.md) stands, what was done, and what is left. Updated 2026-12-21.

| Phase | State | Done | Left |
| :-: | --- | --- | --- |
| 0 | Done here | clones, remotes, toolchain, fork notes | enable Actions on the fork (owner) |
| 1 | Local half done | full suite run, every failure traced and fixed | three green Builds on the fork |
| 2 | Done | SDK Studio, 12 commands, 46 tests | none |
| 3 | Import done | SDK imported on an OS branch, roadmap corrected, needs filed | OS build, PE path, smoke leg |
| 4 | Partly done | CD-1 fixed, CD-4 started, CD-3 decided | CD-5, CD-6 are upstream sections |
| 5 to 7, 9 | Tracked | upstream builds them; the fork verifies | native Studio (Phase 5), deferred |
| 8 | Waiting | none | needs Phase 3 and the OS toolchain |

## Decision: what the fork builds and what it tracks

Phases 4 to 7 and 9 were written as if the fork would build the SDK's roadmap sections (D01 to D09) itself. Upstream's own runner builds those same sections every day: about 28 Builds a day, 100 of 278 sections verified, and its ready list includes D09 T02 §3, §4, §9 and §12, the sections CD-5 and CD-6 name. Building them in the fork would duplicate that work and conflict on every sync.

So the fork builds what is its own and tracks the rest (decided 2026-12-21):

- **The fork builds:** SDK Studio (Phase 2, and its native version in Phase 5), the bridge to Impossible OS (Phases 3 and 8, in the OS fork), fixes for faults found while working here (CD-1), and the release pieces upstream has not started that the bridge needs (the version of CD-4).
- **The fork tracks:** every other roadmap section. `studio sync` merges upstream, `studio build --changed` and the full suite verify it on this machine, and what fails here is fixed at its cause and offered upstream.
- **The fork proposes, not diverges:** a change to the public API (CD-3) is filed in `todo/findings.md` for upstream rather than made only here, so syncs stay mechanical.

Reversal cost: low. If upstream stops building a section the fork needs, the fork builds it, as the plan first said.

## Phase 1

The full suite ran on this desktop at `ae605edd`: 456 tests, 380 passed, 13 failed or errored, 63 skipped by design ([baseline.md](baseline.md)). Every failure was traced: 11 came from setup that only CI had (a host C compiler, the WinUI references) and from two broken fallbacks no CI path reached, all fixed in `5404159d` and `40bcda5f`. One app-build test passes its time bound only on a faster machine, and one UI Automation test is rerun alone. The fork's CI has not run: GitHub Actions is off on the fork, and turning it on is the owner's step.

## Phase 2

`tools/studio/studio.py` ([studio.md](studio.md)): `doctor` reports 12 checks, none failed on this machine; `needs` maps all 210 tier functions (with upstream's `AdjustWindowRectExForDpi` and the fork's `SetFileInformationByHandle`) to their OS sections; `os-pin` stages the SDK through the OS's own import tool, also into a checkout inside WSL; `sync` merged upstream's 28 newer commits cleanly on 2026-12-21.

## Phase 3

In the OS fork, branch `claude/sdk-bridge` (pushed to `SannyGrooves/impossible-os`; worked in WSL at `~/impossible/impossible-os`):

- `5375695e` names a roadmap section by subject in a kernel test comment, which lint flagged on `main`.
- `bf6558bf` adds the twelve top-level entries Impossible SDK has gained to the import's `from` list, without which the OS refuses the import, and moves TODO-08 §13 (IxUI, never built) and §15 (developer SDK) to Impossible SDK (`todo/answers.md` Q181).
- `09a94856` sets one Mbed TLS pin for both repositories, 3.6.2 (Q182); the SDK side is `6fe907aa`.
- `c1245c36` files TODO-13 §22 and §23 for the two new tier functions, written by the OS's own `imports.py --file-needs`; `--needs` now names nothing unanswered.
- `8c28b8eb` stops the lint's TODO-shorthand check from judging vendored code, as every other check already did.
- `c75c2b29` imports Impossible SDK at `4014b384` into `src/libs/impossible-sdk` (1,550 files, 32 MB) with `studio os-pin`, and adds its `PROVENANCE.md` and `CREDITS.md` rows.

The OS checks pass on the branch (`imports.py --check`, `todo-plan.py --check`, the staged TODO check, the site check, the roadmap graph); `lint.sh` leaves the two errors `main` also has, which need `scripts/setup.sh`. By the OS's rules an import lands on `main` only after its review passes (a Claude read plus the pinned Astra passes), which this session cannot run, so it stays on the branch.

Left: building the SDK's parts in the OS build and running its tests here (TODO-15 §1 and §2), the PE loader sections of OS TODO-07 (§5 relocations, §6 imports, §7 execution), and the OS smoke leg with the console sample. All of it needs `clang-19`, `ld.lld-19`, `nasm` and the LLVM tools in WSL, which `bash scripts/setup.sh` installs with `sudo`.

## Phase 4

| Item | State |
| --- | --- |
| CD-1 `im_write` | fixed (`89dbedf8`, reclaim removed after review); the test fails on the old code |
| CD-3 UTF-16 in headers | decided: three uses deliberate, three filed for upstream in `todo/findings.md` |
| CD-4 versions | `b4f11230`: version 0.1.0 in `project.json`, `base.h`, `im_version()`, changelog |
| CD-5, CD-6 | upstream sections D09 T02 §3, §4, §9, §12, ready there; tracked |
| CD-2 Bosun wrapper | not used by the fork (no Bosun here); left to upstream |

## Phase 5

The native SDK Studio is deferred, not dropped. It is a thin window over the CLI's views, and nothing blocks it technically: tier 2 has `CreateProcessW`, and the CLI's output can be read through an inheritable file handle. But Impossible UI is still a low-level layer (host, element tree, canvas), and the controls a Studio window wants, text fields, a scroll view and a command bar (D05 T01 §31, §2, §13), are upstream sections not built yet. The command line and `studio serve` already show every view, so it waits for those controls rather than drawing its own.

