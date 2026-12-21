# SDK Studio

SDK Studio is the fork's development app (Phase 2 of [development.md](development.md)): one front door for building and proving the SDK and for its bridge to Impossible OS. It is a command line today; `serve` shows the same views on a local page, and a native Impossible UI version is Phase 5.

```
py -3.15 tools/studio/studio.py <command> [--json]
```

Use `python3` in WSL. Every command that reports takes `--json`.

## Commands

| Command | What it does | Wraps |
| --- | --- | --- |
| `doctor [--os PATH]` | Python, toolchain, test packages, compiler, WinUI references, remotes | `bootstrap.py` |
| `build [--changed]` | Build and test; `--changed` runs only the test modules a change touches | `build.py --tests` |
| `prove ...` | The Windows half of the tests on the committed tree | `prove.py` |
| `new ...`, `app ...` | Start or build a program repository | `new_app.py`, `app_build.py` |
| `imports <exe>` | Each import of a program, its tier, and its state on Impossible OS | `check_imports.py` |
| `needs [--all] [--strict]` | Every tier function, the OS section answering it, done or open | OS ledger |
| `plan [--all]` | Roadmap sections this machine can build now, by phase | `todo-graph.py query` |
| `ci [--repo owner/name]` | Last Builds on the fork and upstream, with failed jobs and steps | GitHub API |
| `os-pin [--dry-run]` | Stage this SDK commit into the OS tree with the OS's own import tool | OS `imports.py` |
| `sync [--dry-run]` | Fetch upstream, merge it, regenerate the plan, check the graph | `git`, `todo-graph.py` |
| `serve [--port N]` | Doctor, plan, needs and CI as a read-only page on 127.0.0.1 | all of the above |

Studio never pushes. It writes `build/`, scratch, and the paths a command names; the one commit it makes is the merge `sync` exists for. In the OS checkout `os-pin` only stages; the change is reviewed and committed there under the OS's rules.

## Finding the OS checkout

`--os PATH` wins, then `IMPOSSIBLE_OS`, then `[studio] os` in `.conclave/local.toml` (template: `.conclave/local.example.toml`), then the folder holding this clone, then an `impossible-os` folder beside it. A path that is not an OS checkout (no `todo/imports.json` and `scripts/imports.py`) is refused, not ignored.

## How `build --changed` chooses tests

A test module runs when it is itself changed, or when its text names a changed file by its path from the repository root or by its file name (names of four letters or more). A change to shared build machinery (`CMakeLists.txt`, `toolchain.json`, `parts.json`, `abi/tiers.json`, `cmake/`, `tools/build.py`, `tools/bootstrap.py`) runs every module. `--base <commit>` compares with that commit instead of `HEAD`; `--dry-run` names the modules and runs nothing. This is the targeted-test cadence of the SDK's `AGENTS.md`; the full suite stays CI's job.

## How `needs` reads the OS

The OS keeps one ledger row per tier section in `todo/imports.json` (needs whose id starts `impossible-sdk-tier-N`). A function is answered by an item of such a section that names it as `` `dll`: `F`, `G` `` or `` `F` of `dll` ``, which is how the OS's own `scripts/imports.py --needs` reads it. An item ticked `[x]` makes the function done; `[ ]` and `[/]` leave it open; a function no section names is unmapped, and `--strict` exits 1 for it. Measured 2026-12-21: 208 functions in 7 tiers, all mapped, none done.

## What `os-pin` checks first

The OS's import tool refuses a pull for reasons Studio can see beforehand, so `os-pin` names them and runs nothing until they are gone: uncommitted SDK work, a commit not yet on the fork's `main`, and a top-level SDK entry that the OS ledger's `from` list lacks (the OS copies only listed entries and refuses unlisted ones). On Windows the OS tool runs in WSL (`[studio] wsl_distro` picks the distribution), with `IMPOSSIBLE_REMOTE` pointing at the fork's owner, so the commit is fetched from the fork.

## Tests

`py -3.15 -m unittest discover -s tools/studio/tests` runs them alone; `tests/test_studio.py` brings them into the full suite and CI. Each command is tested against fixtures: a small OS checkout built in a temporary folder, the built console sample, and Build responses recorded from GitHub (`tools/studio/tests/fixtures/`).
