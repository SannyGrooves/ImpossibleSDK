# This fork

`SannyGrooves/ImpossibleSDK` is a fork of `rizonesoft/ImpossibleSDK`. It tracks upstream `main` and adds only fork-specific notes and tools. This folder records how the fork differs from upstream and how it is kept in step. It is outside `docs/guide/`, so the site build does not publish it. The plan behind it is `development.md` (Phase 0) at the repository root.

## Remotes

| Remote | URL | Use |
| --- | --- | --- |
| `origin` | `https://github.com/SannyGrooves/ImpossibleSDK` | the fork: pull and push |
| `upstream` | `https://github.com/rizonesoft/ImpossibleSDK` | fetch only; push URL set to `no-push-to-upstream` |

The Impossible OS fork (`SannyGrooves/impossible-os`) has the same two remotes, with pushing to upstream disabled the same way.

## Keeping in step with upstream

1. `git fetch upstream`
2. `git rebase upstream/main` on `main`, so the fork's own commits stay on top.
3. On a conflict in a generated file (`todo/implementation-plan.md`, the README's generated parts), take upstream's copy and regenerate: `py -3.15 scripts/todo-graph.py plan --sync`, `py -3.15 tools/site/build.py --sync`. Never merge a generated file by hand.
4. Run the checks of Phase 1 (`development.md`) before pushing to `origin`.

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
| WSL | Ubuntu 26.04 and 24.04 installed, not set up for the SDK yet |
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
