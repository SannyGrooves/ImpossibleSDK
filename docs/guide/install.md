<!-- page: group="Start here" order=1 sources=tools/bootstrap.py,tools/build.py,toolchain.json reviewed=2026-12-21 -->
# Install

What do you need? Windows or WSL on 64-bit x86, Python 3.12 or newer, and Git. Nothing else is installed system-wide.

## How do you get it?

In WSL the command is `python3`.

```sh
git clone https://github.com/rizonesoft/ImpossibleSDK.git SDK
cd SDK
python tools/bootstrap.py          # installs the pinned toolchain and LLVM runtime sources
python tools/bootstrap.py --check  # verifies installed tools and sources offline
python tools/winui/fetch.py        # the pinned WinUI sources and package the tests compare with
python tools/build.py              # builds into build/<host> and runs the tests
```

`bootstrap.py` downloads the compiler, `llvm-dlltool`, CMake, Ninja, Windows Flex/Bison (on Windows) and pinned sources (`llvm-runtimes` and `vkd3d`) named in the [toolchain](site:toolchain.html), checks every archive's SHA-256, verifies each host tool's pin receipt and pinned executable, module-scanner, and compiler-library hashes (`--verify-llvm` also checks `IMPOSSIBLE_LLVM` directly during CMake configure before probing any compiler), verifies each pinned source's receipt and full extracted tree digest, and keeps one verified copy for every program on the machine: in `%LOCALAPPDATA%\ImpossibleSDK` on Windows, in `~/.cache/impossible-sdk` in WSL and on Linux. In an SDK checkout, it also mirrors the verified source folders into `build/`, while `build.py` strips ambient compiler/flag environment overrides (including cached generic, Release, and static-archiver flags) and passes the verified cache path to CMake via `IMPOSSIBLE_LLVM_RUNTIMES` so pinned external apps build `ImpossibleCxx` without modifying their SDK snapshot. Set `IMPOSSIBLE_TOOLS` to keep the machine cache somewhere else, and run `python tools/bootstrap.py --check` to verify every pinned tool and source tree offline without downloading or writing to the cache. `tools/winui/fetch.py` puts the WinUI sources pinned in `tools/winui/pin.json` in `~/.cache/impossible-sdk/winui` and the pinned WinUI package in `~/.nuget/packages` (`--check` reports them without fetching); CI fetches them the same way. On Windows with no `cc`, `clang` or `gcc` on the path, `build.py` hands the tests the pinned `clang` and `clang++` as `CC` and `CXX`. Non-GPU programs need only Python and Git; building Tier 6 GPU shaders compiles the pinned `vkd3d` shader compiler on demand into the tool cache (using the pinned `winflexbison` and `llvm-mingw` on Windows, or host `cc`, `bison`, and `flex` on Linux and WSL).

## How do you know it worked?

The last line of the tests is `OK`, and these two programs run:

| Program | What it does |
| --- | --- |
| `hello-console.exe` | Prints one line, with an accent and an emoji |
| `hello-window.exe` | Opens a window with light under the pointer |

They are in `build/windows`, or in `build/linux` when you built in WSL. Both folders hold Windows programs.

## Does it work on plain Linux?

The programs build. The tests that start them are skipped, because plain Linux cannot run a Windows program.

## Why does WSL sometimes not start a Windows program?

`UtilAcceptVsock ... accept4 failed` means the Linux kernel found no unbroken 512 KB of memory for the connection. `dmesg` then shows `page allocation failure: order:7`. Set `vm.min_free_kbytes = 262144` and `vm.compaction_proactiveness = 60` in `/etc/sysctl.d/`. The tests report it and do not hide it.
