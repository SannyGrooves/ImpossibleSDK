# Phase 1 baseline

Recorded 2026-12-21 for the fork at `ae605edd` (upstream `044896e9` plus the fork notes). Phase 1 of `development.md`: a known-good starting point, and a CI that keeps up with the push rate.

## Roadmap

`py -3.15 scripts/todo-graph.py query stats`: 278 sections, 100 verified, 0 withdrawn, 56 ready, 122 blocked. Of the 56 ready sections, 16 need no Windows host or display session. Checklist: 574 of 1,987 items done.

## Local build and tests

`py -3.15 tools/build.py` on this Windows 11 desktop (Python 3.15; CI uses 3.13), at `ae605edd`, 2026-12-21 19:34 to 21:26: the build passed (356 steps, 11 programs, every import check), and the suite ran 456 tests in 6,691 s (112 minutes): 380 passed, 7 failed, 6 errors, 63 skipped.

### Failures, each traced to its cause

| Tests | Cause | Fixed in |
| --- | --- | --- |
| 4 control tests (menu, title bar, tooltip) | no host C compiler on PATH; CI images carry one | `5404159d` |
| `test_control_menu` `test_pinned_styles` | WinUI sources were fetched by the workflow only | `5404159d` |
| `test_apps` `test_compiler_pin_payload_...` | no host C compiler: CMake stopped before the SDK's check | `5404159d` |
| 4 `test_ui` peer, popup and tooltip tests | fallback called the missing `bootstrap.ensure_llvm()` | `40bcda5f` |
| `test_ui` `test_new_control_passes_...` | `check_control.py` hid that error in a bare `except` | `40bcda5f` |
| `test_apps` `test_single_and_multi_...` | `app_build.py` passed its 300 s bound in the full run | open, below |
| `test_uia` `test_windows_uia_idle_client_...` | gallery tree mismatch, `focus_ok=0`, desktop in use | open, below |

Fixing them turned up two more bugs in the same fallback, both fixed in `40bcda5f`: the C++ peer test compiled the kit's C files with `clang++`, and with the pinned clang 23 its driver tripped `-Wunused-but-set-global` because two callback counters were counted and never checked (they are checked now; unhooking the text callback fails the test).

### Skipped, by reason

| Skipped | Why |
| ---: | --- |
| 27 | live tests take the mouse and keyboard; the `live` job runs them |
| 25 | Linux or WSL only: process groups, sanitizers, `prove.py`, WSL repositories |
| 3 | no WinUI checkout or no host compiler (fixed since; they run now) |
| 2 | GitHub-hosted runners only: real `SendInput`, live clipboard |

### Tracked, not hidden

- **App build timeout.** `test_single_and_multi_program_tier_measurement_and_refusals` builds the SDK libraries from scratch in a fresh folder up to four times, each call bounded at 300 s. Alone it passes (the two app tests took 1,180 s together); inside the full run on this desktop one call passed the bound. Owner: the fork's Phase 1, as a measured limit; it is not raised, because CI passes it and a faster machine is the remedy, not a longer wait.
- **UI Automation focus.** `test_windows_uia_idle_client_lifetime_and_fault_injection` reported `sdk_count=0 tree_exact=1 focus_ok=0` from its gallery while other work ran on the desktop. It is rerun alone before the fork's first Build (result below when recorded).

## CI on the fork

GitHub Actions is not enabled on the fork yet (the Actions API reports 0 runs), so no Build has run there. Before enabling it, disable `pages.yml` on the fork's Actions page: it deploys the site under upstream's domain, which a fork cannot do. `site-live.yml` only runs on a schedule, and GitHub keeps scheduled workflows off on forks. With those two out, each push runs `build.yml` (four Windows shards, two Ubuntu shards and `live`), `pre-commit-commits.yml` and, when icon sources change, `icons.yml`.

## CI budget

Measured on upstream `main` through the GitHub REST API on 2026-12-21, using the `github-actions-efficiency` skill's method. The `gh` CLI is not installed, so no run log was read, and the anonymous API limit ended the sampling early. Numbers are from the last 100 runs of each workflow.

### Waste sources

| Source | Evidence |
| --- | --- |
| Runs that never finish | `build.yml`: 38 passed, 16 failed, 46 cancelled in 85 hours (28 runs a day) |
| Minutes in cancelled runs | 43 of the 46 had started jobs: 6,106 runner minutes, about 1,700 a day |
| One module sets the critical path | Windows shard 1/4 runs only `test_apps`: 62 minutes, others 28 to 51 |
| Cost of one full Build | about 297 runner minutes (4 Windows shards, 2 Ubuntu shards, `live`) |
| Site deploy on every push | `pages.yml`: 30 runs a day, about 15 runner minutes each, 9 of them on Windows |

Why runs are cancelled: `build.yml` never cancels a run in progress (`cancel-in-progress: false`). Upstream's Codex runner is told to cancel a superseded failed run with `gh run cancel` after pushing its fix (`docs/codex-runner-prompt.md`, line 57), and a job that reaches its 120-minute limit is also reported as cancelled. So most cancelled runs are probably failing runs, and the true failure rate is above the 16% that shows as failed. Not verified run by run: that needs the job logs.

Why shards are unbalanced: `tools/build.py` splits by whole test module, weighted by `_MODULE_WEIGHTS`. `test_apps` is one module and cannot be split, so its shard is the longest whatever the weights say.

### Proposed fixes

| Fix | Kind | Where |
| --- | --- | --- |
| One push per finished piece of work, with the targeted tests green first | Practice | This fork |
| Disable `pages.yml` on the fork | Setting | Fork's Actions page |
| Split `test_apps` across shards by test class, refresh the weights | Code | Upstream, as a contribution |

1. **Fewer red pushes.** A red push costs its own Build and, through the cancel-and-repush cycle, the minutes of the run it replaces. On the fork, push once per finished piece and run the affected test modules locally first, which `AGENTS.md` already asks for.
2. **No site deploy on the fork.** It cannot succeed there, and the site checks still run inside Build (`tests/test_site.py` runs `tools/site/build.py --check`). What the fork loses is the deploy-time accessibility audit, which only matters for the published site.
3. **Balance the shards.** Shard by test class (or by test id) instead of by module, so `test_apps` spreads over several runners, and regenerate `_MODULE_WEIGHTS` from measured times. This changes upstream's tooling, so it belongs upstream as a pull request, not as a fork-only edit that would conflict on every sync.

Each fix keeps every check: nothing is removed from the suite, and no matrix leg is dropped.

### Validation

Nothing is proven live yet: the fork's Actions are off and `gh` is not installed. The measurements are upstream's own runs. The cancellation cause is the documented rule plus the fact that the runs had started jobs, not a per-run log reading.

### Impact

| Change | Expected effect |
| --- | --- |
| Shards balanced by test class | Wall clock of a full Build from about 62 to about 45 minutes, same runner minutes |
| No site deploy on the fork | About 15 runner minutes and one failing workflow saved per push on the fork |
| Fewer red pushes upstream | Up to about 1,700 runner minutes a day now spent in cancelled runs |

The 45-minute figure is an estimate: the four Windows shards spend about 175 minutes in total, of which about 12 per shard is setup and compiling, so an even split of the test time gives roughly 44 minutes. It holds only if `test_apps` splits cleanly by class.
