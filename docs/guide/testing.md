<!-- page: group="Guide" order=4 sources=tools/visual_page.py,reference/run.py,.github/workflows/build.yml,scripts/build_scope.py,reference/live_job.py,tools/prove.py,tools/build.py,tools/check_imports.py,tools/header_check.py,tests/test_seed.py,tests/test_ui.py,tools/winvm/live.py reviewed=2026-12-21T23:30 -->
# Testing on Windows

How do you prove a program works? Build it in WSL or on Windows, and let Windows itself run the tests against the same files.

## What does the build check?

| Check | When |
| --- | --- |
| Exported headers carry no Windows types or unmarked `void *` (`tools/header_check.py`) | Before every SDK build |
| The program's effective tier (imports plus linked parts from `parts.json`) fits its tier (`tools/tiers.py`, `tools/check_imports.py`) | Every program, after linking |
| Every `LoadLibrary*` and `GetProcAddress` call in `src/*.c` is in `resolved` | With the SDK's tests |
| Warnings are errors | Every file |
| `ui/` builds without floating point or system calls | With the SDK's tests |
| `ImpossibleCxx` archive members, symbol inventory, pinned compiler and cache-flag isolation, and `IMPOSSIBLE_LLVM_RUNTIMES` snapshot immutability match | With the SDK's tests |
| Generated WinUI theme and control template tables match the pinned commit | With the SDK's tests |
| Buttons match real WinUI within [stated limits](button.md), pixel by pixel | With the SDK's tests |
| Reference store (`tests/reference/`) digests, layout/automation dumps, scripts, and `reference/package.json` match | With the SDK's tests |

## How do you run the tests?

Run `python3 -m unittest tests.test_ui.BenchmarkStability` to check the benchmark's 5 percent limit without measuring the host. The test supplies fixed readings and checks how the benchmark handles a retry.

```sh
python tools/build.py                  # the SDK
python tools/build.py --tests test_seed,test_ui   # only these test modules, after the build
python tools/app_build.py ../Hello     # a program in its own repository
python3 tools/winvm/live.py            # reproduce a red live job, in the test machine (WSL)
```

Every push to main gets a Build run that programs can check before pinning the SDK. When the entire push changes only `todo/` or `docs/reviews/`, the `scope` job verifies the six build shards and live job of the newest code ancestor and links that run in its summary. Missing or unsuccessful proof fails the run. Site and pre-commit must also pass on the pushed commit. Every other push to main and every pull request runs the full suite.

Live tests move the mouse and press keys, so they run in CI. The `live` job of `.github/workflows/build.yml` runs `reference/live_job.py`. It captures real WinUI, holds it against `tests/reference/`, and runs `tests/test_live.py`; a difference, a failure or a skip turns the build red. To reproduce a red job, `tools/winvm/live.py` runs the same pass in a Hyper-V machine that takes its turn and turns itself off; exit 75 means not now: the machine is busy or memory is short. `[winvm]` in `.conclave/local.toml` names the machine, and `tools/winvm/vm.ps1 -Build` makes it.

Captures that refresh `tests/reference/` use the desktop of the person who asks for them:

```sh
IMPOSSIBLE_DISPLAY=desktop python3 reference/run.py               # fresh WinUI captures in build/reference/out
IMPOSSIBLE_DISPLAY=desktop python3 reference/run.py --update-store # refresh tests/reference/ atomically
```

After an interrupted update, run the same command again. The publisher recovers the store and pending specifications before choosing the baseline. If access to the journal or manifest fails, leave the files in place and retry once they are readable.

Today the 16 100-percent button cases and 10 corner-radius probes have a matching SDK pixel test (`control-shots.exe`), and the element-tree layout engine (`ui/tree.c`, `ui/layout.c`) is verified offline against `tests/fixtures/layout_reference.json` at five scales (100, 125, 150, 200, and 300 percent) while the `live` job verifies both the stored frames and the five-scale panel layout oracle directly against real WinUI 3.

## How does the local visual page refresh?

`python3 tools/visual_page.py update` selects the newest successful Build push on main reachable through either parent of a merge. The build and comparisons share one Bosun slot. Their ten-minute limit starts when the slot opens. If the comparison misses a case, the previous page stays available. Run `python3 tools/visual_page.py status` to see the published commit and the last error.

## What is a proof?

In WSL, `prove.py` builds the committed work, runs the WSL-only portable, toolchain, shader, and Linux ThreadSanitizer suites (`Portable`, `PortableParts`, `CxxThreading.test_cxx_threading_tsan`, `tests.test_thread.ThreadSanitizerHost`, `TestBuildPathToolchain`, and `tests.test_shaders`, which verify the generated private-name import library `generated/libim_win.a`, per-source `-include` scope, `tools/link_check.py` / `objects.json` gating, and deterministic DXBC Shader Model 5.0 shader builds) with full descendant-tree teardown on every exit path (cooperative `SIGTERM`, pre-exec inherited PGID pipe registration, original process-group `SIGKILL`, and `/proc` cleanup), and then ensures Windows' pinned toolchain is bootstrapped and verified (honouring `IMPOSSIBLE_WINDOWS_TOOLS` when set to isolate the Windows tool cache) before Windows' own Python runs the full test suite against those programs on WSL's disk. It refuses uncommitted changes, because a proof is of a commit.

```sh
python3 tools/prove.py .
```

## How do you check one program's imports?

```sh
python tools/check_imports.py --tier 1 build/windows/hello-window.exe
python tools/check_imports.py --tier 6 --part gpu build/windows/my-gpu-app.exe
```

It reads the finished file as Windows' loader does and computes the program's effective tier through `tools/tiers.py` (`effective_tier(imports, parts)`), taking the highest of the tier measured from static PE imports and the tiers declared by its linked parts in `parts.json` (during a CMake build, `ImpossibleSDK.cmake` passes `--parts-file <out>/.im-parts/targets.txt --target <name>` with CMake's evaluated `TRANSITIVE_LINK_PROPERTIES` so direct, transitive, and config-conditional part links are included automatically). Besides functions and linked parts outside the tier, it refuses imports by ordinal, delay-loaded DLLs, bound imports, thread-local storage, a DLL that is loaded for nothing, and internal test-only PE builds marked with the `.imtest` section (unless `--allow-test-build` is passed for internal SDK fixtures built under `build/<host>/test/`). Shipping targets also run `tools/link_check.py prepare-link` pre-link (resolving the target's exact Ninja rule in `build.ninja` and `CMakeFiles/rules.ninja`), scan every link input with `llvm-nm -u` against `parts.json`'s `windows_layer` and pinned `windows_sources_sha256` using ordered archive member provenance verified by `llvm-ar t`, and run `verify-link` post-build (against `.objects/.link-verified/`) to prove the executable was linked through the `objects.json` gate with no unrecorded inputs, external library flags, unauthorized private names, or launcher overrides; single-object compiles keep `objects.json` current and fall back to a full authoritative receipt rebuild on malformed manifest reads (`parts.json` and `parts/cxx/runtime_sources.json` are tracked in `LINK_DEPENDS`).
