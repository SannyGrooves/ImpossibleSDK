# This fork

`SannyGrooves/ImpossibleSDK` is a fork of `rizonesoft/ImpossibleSDK`. It tracks upstream `main` and adds only fork-specific notes and tools. This folder records how the fork differs from upstream and how it is kept in step. It is outside `docs/guide/`, so the site build does not publish it. The analysis is [report.md](report.md), the plan [development.md](development.md), the Phase 1 baseline [baseline.md](baseline.md), where each phase stands [progress.md](progress.md), and the fork's own tool is SDK Studio ([studio.md](studio.md)).

## Remotes

| Remote | URL | Use |
| --- | --- | --- |
| `origin` | `https://github.com/SannyGrooves/ImpossibleSDK` | the fork: pull and push |
| `upstream` | `https://github.com/rizonesoft/ImpossibleSDK` | fetch only; push URL set to `no-push-to-upstream` |

The Impossible OS fork (`SannyGrooves/impossible-os`) has the same two remotes, with pushing to upstream disabled the same way.

## Keeping in step with upstream

`py -3.15 tools/studio/studio.py sync` does the steps below; `--dry-run` only fetches and counts.

1. `git fetch upstream`.
2. `git merge --no-edit upstream/main` on a clean `main`. The fork's commits are already on its GitHub `main`, so they are merged with upstream, never rebased: a rebase would need a force-push.
3. On a conflict in the generated plan (`todo/implementation-plan.md`), take upstream's copy and regenerate it with `scripts/todo-graph.py plan --sync`. Any other conflict undoes the merge and is settled by hand. Never merge a generated file by hand.
4. `scripts/todo-graph.py validate --all` and `plan --check`, then the tests the merge touches (`studio build --changed --base <the commit before the merge>`), then push to `origin` once.

Decision (2026-12-21): merge instead of the rebase this file first described, because the fork's commits are published and the house rules forbid a force-push. Reversal cost: low for future syncs; history already merged stays merged.

README links, badges and `project.json` keep pointing upstream: they describe the project, and the fork's differences live here.

## This machine

| Item | State |
| --- | --- |
| Clone | `impossible-os\SDK` on Windows, beside the OS sources |
| OS repository | ignores `/SDK/` through its local `.git/info/exclude` (never committed) |
| Toolchain | Windows host, in `%LOCALAPPDATA%\ImpossibleSDK`; `bootstrap.py --check` exits 0 (2026-12-21) |
| Python | `py -3.15`; the `python` on PATH is 3.11, below the SDK's 3.12 minimum |
| Test packages | `pillow 13.0.0`, `resvg-py 0.5.0` for Python 3.15 |
| First build | `py -3.15 tools\build.py --no-test`: 356 steps, 11 programs, import checks passed |
| WinUI references | `tools/winui/fetch.py`: `~/.cache/impossible-sdk/winui` and `~/.nuget/packages` |
| Host C compiler | none on PATH; `build.py` names the pinned clang as `CC` for the tests that compile host programs |
| WSL | Ubuntu 26.04: Python 3.14, git, QEMU, `/dev/kvm`; no `clang-19`, `ld.lld-19`, `nasm` for the OS |
| Git identity | not set in this clone; set `user.name` and `user.email` before committing |

Decision: this clone builds with the Windows toolchain, not in WSL. It lives on NTFS beside the OS checkout, and building from `/mnt/c` in WSL is slow. The `windows-latest` CI shards build the same way, and the `ubuntu-latest` shards prove the Linux half on every push. Reversal cost is low: clone into `~/impossible/SDK` in WSL and run `python3 tools/bootstrap.py` there.

The OS plans its own pinned copy of the SDK at `src/libs/impossible-sdk/` (`todo/imports.json` in the OS). This clone is the working copy that pin will be taken from.

## Upstream tools this fork does not have

Upstream's `AGENTS.md` assumes the owner's machine. These parts of it do not apply here until the tool exists:

| Tool | Upstream use | Here |
| --- | --- | --- |
| Heliograph (`helio`) | requests between the Impossible repositories | none; requests come as GitHub issues |
| Bosun (`bosun run --`) | queues heavy local builds | run the command directly |
| Codex CLI, GPT-6.3 Astra | the pinned independent reviewer | missing; see [review.md](review.md) |
| Antigravity (`agy`) | second writer, plan advice | missing; `scripts/plan-advice.sh` does not run |
| `~/.conclave`, 1Password | secrets for unattended runs | none; no unattended runs |
| `scripts/unattended-run.py`, `codex-runner.sh` | unattended runs | not used |

## Continuous integration

GitHub Actions starts disabled on a fork. The owner enables it once in the fork's Actions tab. After that every push to `main` runs `build.yml` (four Windows shards, two Ubuntu shards and the `live` WinUI job), `pre-commit-commits.yml` and `pages.yml`. Hosted runners are free for public repositories. Push once per finished piece of work: a full Build takes about an hour, and a newer push cancels a waiting run.
