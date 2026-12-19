## Plan review: none

- Writer: agy
- Writer model: gemini-4-neon-medium
- Run: 2026-12-19T12:23:20Z
- Candidate: 37e8316642d25174116d9b895bf5026ad2b332b7
- Effort: medium
- Lenses: plan
- Skipped: astra (incomplete: no final plan verdict line)
- Lines: 17
- Digest: 6937ae8bbc1b0c13

1. **P1.** POSIX cancellation can orphan descendants. **Path:** A runner is killed while its helper or a nested session is active. `finally` cannot run after SIGKILL, and killing one process group misses nested sessions. **Evidence:** traced `TODO-01-parts-and-release.md:354`, `tools/prove.py:223-260`, `tools/private_desktop.py:785-807`. Require parent-death containment, nested-group registration and a real abrupt-parent-death regression.

2. **P1.** Windows exit codes can produce false success or false timeouts. **Path:** A capture executable returns 256 or 124. WSL can truncate 256 to zero, while 124 collides with the worker timeout sentinel. **Evidence:** traced `TODO-01-parts-and-release.md:358`, `../Minesweeper/tools/windows_capture.py:42-46`, `tools/private_desktop.py:986-990`. Require unambiguous worker result transport and regressions for 0, 124, 125, 256 and genuine timeout.

3. **P1.** Flooding stderr remains unbounded. **Path:** A faulty capture executable continuously emits diagnostics before its deadline. **Evidence:** traced `TODO-01-parts-and-release.md:354-359`, `tools/private_desktop.py:389-405,649-666`. Require concurrent draining with bounded retention, cleanup before waiting for inherited pipe EOF, and a bounded flood regression.

4. **P2.** Desktop isolation and Job Object failure paths lack acceptance tests. **Path:** CI or visible-desktop overrides are active, or Windows refuses desktop creation or job assignment. **Evidence:** traced `TODO-01-parts-and-release.md:358-362`, `tools/private_desktop.py:436-446`, `tests/test_private_desktop.py:56-68,218-240,666`. Require actual desktop identity through the new API and fail-closed tests proving no uncontained target launches.

5. **P2.** Interpreter discovery and environment forwarding are underspecified. **Path:** A WSL installation has only `py.exe -3`, a configured interpreter containing spaces, or existing `WSLENV` entries with direction flags. **Evidence:** traced `TODO-01-parts-and-release.md:354-359`, `tools/private_desktop.py:129-137,897-901,922-938`. Define interpreter precedence, version validation, unavailable-interpreter errors, override-only forwarding and tests proving unrelated environment values stay private.

6. **P2.** The teardown mutation can pass without exercising the Windows owner. **Path:** The private-desktop inner job independently cleans descendants after the outer worker's containment is disabled. **Evidence:** traced `TODO-01-parts-and-release.md:359-365`, `tools/private_desktop.py:721-725`, `tests/test_private_desktop.py:302-331`. Require independent mutations for POSIX cleanup, worker containment and EOF handling, with confirmed live descendants before cancellation and independent fixture cleanup.

7. **P2.** The completion checkpoint does not prove WSL interoperability or consumer compatibility. **Path:** Native Linux and Windows CI pass while WSL-specific tests skip or the two applications cannot use the API consistently. **Evidence:** traced `TODO-01-parts-and-release.md:358-365`, `.github/workflows/build.yml:33-39`, `../Calculator/tools/check_native.py:43-67`, `../Minesweeper/tools/check_native.py:24-63`. Specify signatures, return values, exception semantics, finite timeout validation, and require a real WSL capture plus both consumer invocation patterns.

LENS plan: findings
HIGHEST: P1
PLAN: findings

## Plan review: none

- Writer: agy
- Writer model: gemini-4-neon-medium
- Run: 2026-12-19T12:32:28Z
- Candidate: 37e8316642d25174116d9b895bf5026ad2b332b7
- Effort: medium
- Lenses: plan
- Skipped: astra (incomplete: no final plan verdict line)
- Lines: 21
- Digest: faa250cfafa8fa87

1. **P1.** Abrupt POSIX cancellation can orphan grandchildren. Path: A runner is killed while its capture launcher has a live helper. Evidence: traced `tools/private_desktop.py:834-856,931` and `tests/test_windows_capture.py:169-187`. `PDEATHSIG` protects only the immediate child, and SIGKILL prevents the runner's `finally` from executing. Require independent group cleanup and a real three-generation cancellation test. Preserve the nested-group registration used by `tools/prove.py:223-256`.

2. **P1.** The Windows descendant test can pass with a surviving process. Path: Every Windows timeout regression. Evidence: ran `python3 -B -c` to compile the embedded `_win_pid_alive` probe at `tests/test_windows_capture.py:47-63`. It returned `SyntaxError` at `if h:`. Every probe error becomes “dead.” Require a successful live observation before teardown, distinguish probe failure from death, and mutate the actual containment path instead of the separate demonstration at lines 302-340.

3. **P1.** Exit-code transport fails open. Path: A full disk, sharing violation or interrupted marker write during WSL capture. Evidence: traced `tools/private_desktop.py:1080-1088,1414-1419,1433-1439`. Failed status writes and invalid reads silently fall back to the truncated process status. Exit 256 can become success. Require validated status delivery, explicit transport failure and fault-injection tests. The CLI also truncates 256 at `tools/windows_capture.py:286-296`.

4. **P1.** Native Windows capture remains vulnerable to output flooding. Path: A capture executable repeatedly writes stderr. Evidence: traced `tools/private_desktop.py:389-399,1144-1161`. Windows accumulates every chunk before slicing the result. The flood test is POSIX-only at `tests/test_windows_capture.py:122,194-205`. Require bounded retention during Windows reads, including timeout and error paths.

5. **P2.** Environment isolation lacks a meaningful regression. Path: A WSL runner supplies partial overrides or inherits an existing `WSLENV` secret entry. Evidence: traced `tools/private_desktop.py:985-986,1013-1034` and `tests/test_windows_capture.py:248-267`. The test copies the environment before injecting its secret, so the secret never enters the supplied mapping. Define override precedence, inherited forwarding restrictions and direction-flag handling. Test each explicitly.

6. **P2.** Windows-local scratch is not guaranteed. Path: Python 3.10 with local configuration, Windows-formatted scratch settings, or unavailable mounted drives. Evidence: traced `tools/windows_capture.py:109-141` against `tools/prove.py:45-78`. `tomllib` requires Python 3.11, configured Windows paths lack conversion, and fallback can return WSL `/tmp`. Require compatible configuration parsing, verified local storage, explicit refusal when unavailable and observable cleanup failures.

7. **P2.** The build instructions contradict the corrected architecture. Path: An implementer follows section 14 literally. Evidence: traced `todo/08-release/TODO-01-parts-and-release.md:354-360`. The correction removes the second sidecar and preserves genuine exit 124, while the build order still requires both the sidecar and treating 124 as timeout. Specify one containment owner, retain atomic Job assignment at `tools/private_desktop.py:545-580`, and distinguish genuine exit from timeout throughout.

8. **P2.** The acceptance checkpoint cannot establish end-to-end cancellation or adoption. Path: Linux and Windows CI pass while WSL interop remains broken. Evidence: traced `todo/08-release/TODO-01-parts-and-release.md:361-367`, `tests/test_windows_capture.py:208-210,270-300` and `tests/test_private_desktop.py:513-514,629-631`. Existing owner-death tests exercise `popen` or the wrapper directly. Require the public capture API through real WSL owner death, private-by-default execution without an explicit override, relative-path conversion, and both consumer import contracts. Make the recorded zero-skip WSL run an explicit completion criterion.

The threat model needs the POSIX grandchild, status-transport failure, native output-bound and scratch-unavailability cases above. Review only. No files changed.

LENS plan: findings
HIGHEST: P1
PLAN: findings

## Plan review: astra (`gpt-6.3-astra` via `codex`)

- Writer: agy
- Writer model: gemini-4-neon-medium
- Run: 2026-12-19T12:35:05Z
- Candidate: 37e8316642d25174116d9b895bf5026ad2b332b7
- Effort: medium
- Lenses: plan
- Lines: 16
- Digest: f557a58d7284f19a

The single-containment architecture is correct. `tools/private_desktop.py` should own process isolation and teardown, with `tools/windows_capture.py` providing the capture API. Section 14 still has five gaps.

1. **P1.** Abrupt POSIX cancellation can orphan grandchildren. **Path:** A test runner receives `SIGKILL` while its helper has spawned another process. **Evidence:** traced `tools/private_desktop.py:849-873,944-949` and `tests/test_windows_capture.py:178-196`. The parent-death signal protects only the direct child, and the killed runner cannot execute `finally`. Require independent descendant cleanup and a regression that verifies a live grandchild dies after runner cancellation.

2. **P1.** The CLI can report a failed capture as successful. **Path:** A WSL caller invokes the CLI with an executable returning 256. **Evidence:** ran `python3 -B -c 'import sys; sys.exit(256)'; echo $?`, observed `0`. `tools/windows_capture.py:307-317` returns the raw code through that boundary. Require lossless CLI result transport or a documented nonzero mapping, with CLI-level regressions for 124, 125, 256 and genuine timeout.

3. **P2.** The binding threat model and build order contradict the correction. **Path:** An implementer follows the prescribed worker and Job Object instructions. **Evidence:** traced `todo/08-release/TODO-01-parts-and-release.md:354,356,360`. The threat model requires sidecar self-assignment, the correction removes the duplicate worker, and step 1 reinstates it. Rewrite both conflicting passages to specify one Windows containment owner, atomic target membership and EOF-triggered teardown.

4. **P2.** Cancellation and mutation checks can pass without proving the Windows owner works. **Path:** WSL terminates while a Windows capture and grandchild remain active. **Evidence:** traced `todo/08-release/TODO-01-parts-and-release.md:356,361,367`, `tools/private_desktop.py:683-694` and `tests/test_windows_capture.py:279-349`. The standalone uncontained fixture does not disable the actual owner's cleanup. Require independent mutations of production Job Object containment and EOF handling, each failing the same survivor assertion after confirmed descendant startup.

5. **P2.** Consumer compatibility and interpreter suitability remain unproved. **Path:** Calculator and Minesweeper adopt the helper on a machine with only the Python launcher or an incompatible configured interpreter. **Evidence:** traced `../Calculator/tools/check_native.py:43-47`, `../Minesweeper/tools/check_native.py:37-55`, `tools/private_desktop.py:800-823` and `todo/08-release/TODO-01-parts-and-release.md:363-367`. Discovery accepts configured paths without proving Python 3.10+ availability. The checkpoint also lacks both consumer invocation patterns. Require executable discovery validation, explicit refusal behaviour and representative capture calls proving output publication and error propagation.

LENS plan: findings
HIGHEST: P1
PLAN: gaps
OVERALL: needs-attention
